#!/usr/bin/env python3
"""Scientific checks and isolated, end-to-end QBasIn campaign benchmarks."""
from __future__ import annotations

import argparse
import contextlib
import hashlib
import importlib.metadata
import io
import json
import os
from pathlib import Path
import platform
import resource
import statistics
import subprocess
import sys
import tempfile
import time
import traceback

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
SIZES = {"small": (2, 3), "medium": (3, 3), "large": (3, 4)}


def save(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    # Never replace prior measurements or validation reports.
    with path.open("x") as f:
        json.dump(data, f, indent=2, sort_keys=True, allow_nan=False)


def provenance():
    import numpy as np
    import scipy
    files = sorted((ROOT / "src/qbasin").rglob("*.py"))
    files += [ROOT / "pyproject.toml", ROOT / "configs/signed_small.json", Path(__file__).resolve()]
    hashes = {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in files}
    def command(args):
        p = subprocess.run(args, cwd=ROOT, capture_output=True, text=True)
        return p.stdout.strip() if p.returncode == 0 else None
    with contextlib.redirect_stdout(io.StringIO()) as capture:
        np.show_config()
        scipy.show_config()
    cpu = "unknown"
    if Path("/proc/cpuinfo").exists():
        cpu = next((s.split(":", 1)[1].strip() for s in Path("/proc/cpuinfo").read_text().splitlines() if s.startswith("model name")), cpu)
    return {
        "utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "python": sys.version, "platform": platform.platform(), "cpu_model": cpu,
        "logical_cpus": os.cpu_count(),
        "affinity": sorted(os.sched_getaffinity(0)) if hasattr(os, "sched_getaffinity") else None,
        "lscpu": command(["lscpu"]),
        "meminfo": Path("/proc/meminfo").read_text() if Path("/proc/meminfo").exists() else None,
        "packages": {d.metadata["Name"]: d.version for d in importlib.metadata.distributions()},
        "libraries": capture.getvalue(), "git_head": command(["git", "rev-parse", "HEAD"]),
        "source_files": hashes,
        "source_sha256": hashlib.sha256(json.dumps(hashes, sort_keys=True).encode()).hexdigest(),
        "environment": {k: v for k, v in os.environ.items() if k.startswith("SLURM_") or k in ["OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS", "QBasIn_IMAGE_SHA256"]},
        "gpu_used": False,
    }


def validation():
    import numpy as np
    from scipy.integrate import solve_ivp
    from scipy.linalg import eigh
    from qbasin.core.graphs import signed_instance
    from qbasin.simulation.statevector import apply_hamiltonian, evolve
    from qbasin.analysis.plateaus import exact_plateaus
    checks = []
    def check(name, fn):
        try:
            detail = fn()
            checks.append({"name": name, "pass": True, "detail": detail})
        except Exception:
            checks.append({"name": name, "pass": False, "error": traceback.format_exc()})
    def compatibility():
        assert sys.version_info >= (3, 11), "QBasIn declares Python >=3.11"
        for name, minimum in [("numpy", (1,26)), ("scipy", (1,11)), ("matplotlib", (3,8))]:
            version = importlib.metadata.version(name)
            assert tuple(int(x) for x in version.split(".")[:2]) >= minimum, (name, version, minimum)
        return "Python and all declared core dependencies satisfy project minimum versions"
    check("Declared Python and package compatibility", compatibility)
    def physics():
        details = []
        for seed in [17, 29]:
            spec = {"kind": "triangular", "rows": 2, "cols": 3}
            model, edges = signed_instance(spec, disorder_seed=seed)
            repeat, _ = signed_instance(spec, disorder_seed=seed)
            np.testing.assert_array_equal(model.J, repeat.J)
            landscape, constant = model.occupation_model()
            E = landscape.all_energies() + constant
            n, dim = len(model.h), len(E)
            spins = np.array([[2 * int(x) - 1 for x in format(i, f"0{n}b")] for i in range(dim)])
            direct = sum(model.J[i,j] * spins[:,i] * spins[:,j] for i,j in edges)
            np.testing.assert_allclose(E, direct, atol=1e-12, rtol=0)
            np.testing.assert_array_equal(E, E[::-1])
            for i in range(dim):
                x = landscape.occupations(format(i, f"0{n}b"))
                costs = [E[i ^ (1 << (n - 1 - bit))] - E[i] for bit in range(n)]
                np.testing.assert_allclose(landscape.flip_costs(x), costs, atol=1e-12)
            # Independent dense Kronecker driver, used only for 64-dimensional reference.
            X = np.array([[0., 1.], [1., 0.]])
            driver = np.zeros((dim, dim))
            for site in range(n):
                op = np.array([[1.]])
                for k in range(n):
                    op = np.kron(op, X if k == site else np.eye(2))
                driver += op
            H = np.diag(E) - 0.7 * driver
            np.testing.assert_allclose(H, H.T, atol=1e-13)
            rng = np.random.default_rng(seed)
            v = rng.normal(size=dim) + 1j * rng.normal(size=dim)
            np.testing.assert_allclose(apply_hamiltonian(v, E, .7, 1), H @ v, atol=1e-12)
            initial = np.ones(dim, complex) / np.sqrt(dim)
            values, vectors = eigh(H)
            reference = vectors @ (np.exp(-.6j * values) * (vectors.conj().T @ initial))
            errors = []
            for steps in [20, 40, 80]:
                psi = evolve(E, duration=.6, steps=steps, a_start=.7, a_end=.7, b_start=1, b_end=1)
                errors.append(float(np.linalg.norm(psi - reference)))
            assert errors[1] < errors[0] / 3 and errors[2] < errors[1] / 3, errors
            assert errors[-1] < 5e-4, errors
            duration = .4
            sol = solve_ivp(lambda t, v: -1j * ((t / duration) * E * v - (1 - t / duration) * driver @ v), [0, duration], initial, method="DOP853", rtol=1e-11, atol=1e-13)
            assert sol.success
            psi = evolve(E, duration=duration, steps=256, a_start=1)
            error = float(np.linalg.norm(psi - sol.y[:, -1]))
            assert error < 2e-5, error
            p = abs(psi)**2
            assert abs(p.sum() - 1) < 1e-10 and np.all(p >= 0)
            np.testing.assert_allclose(p, p[::-1], atol=1e-10)
            partition = exact_plateaus(landscape, constant=constant)
            assert np.all(partition.energies[partition.labels] <= E + 1e-10)
            np.testing.assert_array_equal(partition.labels[partition.labels], partition.labels)
            assert abs(partition.masses(p).sum() - 1) < 1e-10
            for cid in partition.minimum_components:
                states = np.flatnonzero(partition.components == cid)
                for bit in range(n):
                    assert np.all(E[states ^ (1 << bit)] >= E[states] - 1e-10)
            details.append({"seed": seed, "constant_H_errors": errors, "time_dependent_error": error, "norm": float(p.sum()), "mean_energy": float(p @ E)})
        return details
    check("Hamiltonian energies flips symmetry reference dynamics and plateau basins", physics)
    def limits():
        E = np.array([-1., 1., 1., -1.])
        psi = evolve(E, duration=.5, steps=10, a_start=0, b_start=1)
        np.testing.assert_allclose(psi, np.exp(-.5j * E)/2, atol=1e-12)
        psi = evolve(E, duration=.5, steps=10, a_start=2, a_end=2, b_start=0, b_end=0)
        np.testing.assert_allclose(psi, np.exp(2j)*np.ones(4)/2, atol=1e-12)
        try:
            evolve(np.ones(8), duration=1, steps=1, a_start=1, max_memory_mib=.0001)
        except ValueError:
            return "analytic limits and memory guard passed"
        raise AssertionError("memory guard did not reject")
    check("Analytic limits and resource guard", limits)
    def campaign():
        a = workload("small")
        b = workload("small")
        agreement(a["scientific"], b["scientific"])
        return {"seeds": [17,29], "methods": list(a["scientific"][0]["counts"]), "repeat": "matched within atol=1e-10 rtol=1e-9"}
    check("Repeated complete workflow with four classical samplers", campaign)
    return {"pass": all(c["pass"] for c in checks), "checks": checks, "provenance": provenance()}


def configuration(size):
    cfg = json.loads((ROOT / "configs/signed_small.json").read_text())
    rows, cols = SIZES[size]
    cfg.update(graph={"kind": "square", "rows": rows, "cols": cols, "J": 1., "positive_probability": .5}, disorder_seeds=[17,29], shots=64, discovery_budgets=[16,64])
    cfg["quantum"].update(steps=64, max_memory_mib=256)
    return cfg


def workload(size):
    import numpy as np
    from qbasin.experiments.signed import run_task, validate
    cfg = configuration(size)
    validate(cfg)
    outputs, stages = [], []
    start, cpu = time.perf_counter(), time.process_time()
    # Includes run_task I/O and temporary output cleanup, excludes imports and validation.
    with tempfile.TemporaryDirectory(prefix="qbasin-bench-") as tmp:
        for seed in cfg["disorder_seeds"]:
            folder = Path(tmp) / str(seed)
            folder.mkdir()
            run_task(cfg, folder, seed)
            with np.load(folder / "quantum_probabilities.npz") as f:
                p, pf = f["probabilities"], f["refined_probabilities"]
            with np.load(folder / "reference.npz") as f:
                E, labels = f["energies"], f["labels"]
            q = json.loads((folder / "quantum.json").read_text())
            methods = ["quantum"] + [s["name"] for s in cfg["classical"]]
            counts = {m: json.loads((folder / f"{m}.json").read_text())["raw_counts"] for m in methods}
            assert np.all(np.isfinite(p)) and np.all(p >= 0) and abs(p.sum()-1) < 1e-10
            assert np.all(E[labels] <= E + 1e-10)
            assert all(sum(c.values()) == cfg["shots"] for c in counts.values())
            # Discretization accuracy has its own gate, separate from cross-machine agreement.
            refinement_tv = float(.5 * abs(p-pf).sum())
            assert refinement_tv < .03, refinement_tv
            outputs.append({"seed": seed, "probabilities": p.tolist(), "refined_probabilities": pf.tolist(), "energies": E.tolist(), "labels": labels.tolist(), "counts": counts, "mean_energy": float(p @ E), "refinement_tv": refinement_tv})
            ref = json.loads((folder / "reference.json").read_text())
            stages.append({"seed": seed, "plateaus_seconds": ref["reference_seconds"], "coarse_evolution_seconds": q["metadata"]["evolution_seconds"], "classical_seconds": {m: json.loads((folder / f"{m}.json").read_text())["metadata"]["wall_seconds"] for m in methods[1:]}})
    return {"size": size, "config": cfg, "wall_seconds": time.perf_counter()-start, "cpu_seconds": time.process_time()-cpu, "peak_rss_mib": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/(1024 if sys.platform != "darwin" else 2**20), "stages": stages, "scientific": outputs, "pass": True}


def agreement(a, b):
    import numpy as np
    assert len(a) == len(b)
    for x,y in zip(a,b):
        assert x["seed"] == y["seed"]
        for key in ["energies", "labels"]:
            np.testing.assert_array_equal(x[key], y[key])
        for key in ["probabilities", "refined_probabilities", "mean_energy", "refinement_tv"]:
            np.testing.assert_allclose(x[key], y[key], atol=1e-10, rtol=1e-9)
        assert x["counts"] == y["counts"], "fixed-seed counts changed; investigate numerical/RNG differences"


def benchmark(args):
    # Isolate dense validation references: their peak RSS must not propagate into
    # benchmark children through the fork/exec high-water accounting on Linux.
    with tempfile.TemporaryDirectory(prefix="qbasin-check-") as tmp:
        report_path = str(Path(tmp) / "validation.json")
        subprocess.run([sys.executable, str(Path(__file__).resolve()), "validate", "--output", report_path], capture_output=True, text=True)
        check = json.loads(Path(report_path).read_text())
    if not check["pass"]:
        save(args.output, {"validation": check, "pass": False})
        raise RuntimeError("scientific validation failed; benchmark skipped")
    result = {"label": args.label, "validation": check, "provenance": provenance(), "repetitions": args.repeats, "workloads": {}}
    for size in args.sizes:
        runs = []
        # Fresh child for each repetition makes ru_maxrss attributable to this workload.
        for rep in range(args.repeats + 1):
            child = subprocess.run([sys.executable, str(Path(__file__).resolve()), "worker", "--size", size], capture_output=True, text=True, check=True)
            run = json.loads(child.stdout)
            if rep == 0:
                warm = run
                continue
            agreement(warm["scientific"], run["scientific"])
            runs.append(run)
        times = [r["wall_seconds"] for r in runs]
        result["workloads"][size] = {"median_seconds": statistics.median(times), "min_seconds": min(times), "max_seconds": max(times), "stdev_seconds": statistics.stdev(times) if len(times)>1 else 0, "warmup_seconds": warm["wall_seconds"], "runs": runs}
        print(f"{size}: median {statistics.median(times):.4f}s [{min(times):.4f}, {max(times):.4f}]", flush=True)
    result["pass"] = True
    save(args.output, result)


def compare(args):
    a, b = [json.loads(Path(p).read_text()) for p in [args.local, args.remote]]
    assert a["pass"] and b["pass"]
    assert a["provenance"]["source_sha256"] == b["provenance"]["source_sha256"], "source revision mismatch"
    rows = []
    for size in SIZES:
        if size not in a["workloads"] or size not in b["workloads"]:
            rows.append({"workload": size, "status": "not measured in both environments"})
            continue
        x,y = a["workloads"][size], b["workloads"][size]
        assert x["runs"][0]["config"] == y["runs"][0]["config"]
        agreement(x["runs"][0]["scientific"], y["runs"][0]["scientific"])
        rows.append({"workload": size, "local_seconds": x["median_seconds"], "truba_seconds": y["median_seconds"], "speedup": x["median_seconds"]/y["median_seconds"], "correctness": "pass"})
    save(args.output, {"rows": rows, "local_provenance": a["provenance"], "remote_provenance": b["provenance"]})
    print(json.dumps(rows, indent=2))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="action", required=True)
    v = sub.add_parser("validate"); v.add_argument("--output", required=True)
    b = sub.add_parser("benchmark"); b.add_argument("--output", required=True); b.add_argument("--label", required=True); b.add_argument("--repeats", type=int, default=3); b.add_argument("--sizes", nargs="+", choices=SIZES, default=list(SIZES))
    w = sub.add_parser("worker"); w.add_argument("--size", choices=SIZES, required=True)
    c = sub.add_parser("compare"); c.add_argument("--local", required=True); c.add_argument("--remote", required=True); c.add_argument("--output", required=True)
    args = p.parse_args()
    if args.action == "worker":
        print(json.dumps(workload(args.size), allow_nan=False))
    elif args.action == "validate":
        try:
            report = validation()
        except Exception:
            report = {"pass": False, "error": traceback.format_exc()}
        save(args.output, report)
        print(json.dumps({"pass": report["pass"], "output": args.output}))
        return 0 if report["pass"] else 1
    elif args.action == "benchmark":
        if args.repeats < 3:
            p.error("use at least three measured repetitions")
        benchmark(args)
    else:
        compare(args)
    return 0


if __name__ == "__main__":
    sys.exit(main())
