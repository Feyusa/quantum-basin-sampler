#!/usr/bin/env python3
"""Strong scaling of eight independent 12-spin disorder tasks on one node."""
import argparse
from concurrent.futures import ProcessPoolExecutor
import hashlib
import json
import multiprocessing
from pathlib import Path
import statistics
import tempfile
import time

import suite


def task(seed):
    import numpy as np
    from qbasin.experiments.signed import run_task
    cfg = suite.configuration("large")
    with tempfile.TemporaryDirectory(prefix="qbasin-ensemble-") as tmp:
        folder = Path(tmp)
        run_task(cfg, folder, seed)
        with np.load(folder / "quantum_probabilities.npz") as f:
            p, pf = f["probabilities"], f["refined_probabilities"]
        with np.load(folder / "reference.npz") as f:
            E, labels = f["energies"], f["labels"]
        methods = ["quantum"] + [s["name"] for s in cfg["classical"]]
        counts = {m: json.loads((folder / f"{m}.json").read_text())["raw_counts"] for m in methods}
        assert abs(p.sum()-1) < 1e-10
        tv = float(.5 * abs(p-pf).sum())
        assert tv < .03
        return {"seed": seed, "probabilities": p.tolist(), "refined_probabilities": pf.tolist(), "energies": E.tolist(), "labels": labels.tolist(), "counts": counts, "mean_energy": float(p@E), "refinement_tv": tv}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output", required=True)
    p.add_argument("--workers", type=int, choices=[1,2], required=True)
    p.add_argument("--reference", help="compare all results with a previous worker count")
    a = p.parse_args()
    seeds = [17,29,31,43,59,61,73,89]
    runs = []
    for rep in range(4):
        started = time.perf_counter()
        with ProcessPoolExecutor(max_workers=a.workers, mp_context=multiprocessing.get_context("spawn")) as pool:
            result = list(pool.map(task, seeds))
        elapsed = time.perf_counter()-started
        if rep == 0:
            reference = result
            continue
        suite.agreement(reference, result)
        runs.append(elapsed)
    if a.reference:
        previous = json.loads(Path(a.reference).read_text())
        assert previous["seeds"] == seeds
        assert previous["provenance"]["source_sha256"] == suite.provenance()["source_sha256"]
        assert previous["ensemble_sha256"] == hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
        suite.agreement(previous["scientific"], reference)
    report = {"pass": True, "workers": a.workers, "seeds": seeds, "wall_seconds": runs, "median_seconds": statistics.median(runs), "min_seconds": min(runs), "max_seconds": max(runs), "scientific": reference, "provenance": suite.provenance(), "ensemble_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(), "timing_scope": "pool startup, imports, 8 complete run_task calculations, task I/O and cleanup; excludes validation and queue wait"}
    suite.save(a.output, report)
    print(json.dumps({k:v for k,v in report.items() if k not in ["scientific", "provenance"]}))


if __name__ == "__main__":
    main()
