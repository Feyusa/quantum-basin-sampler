"""Resumable local experiment matrix with per-job isolation and wall limits."""

from __future__ import annotations

import csv
import hashlib
import itertools
import json
import os
import platform
import shutil
import subprocess
import sys
from copy import deepcopy
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
from time import perf_counter

from qbasin.io import read_json, write_csv, write_json
from qbasin.pulse import expand_pulse_grid


def fingerprint() -> dict:
    packages = {}
    for name in (
        "numpy",
        "scipy",
        "pulser-core",
        "pulser-simulation",
        "emu-sv",
        "emu-mps",
        "torch",
    ):
        try:
            packages[name] = version(name)
        except PackageNotFoundError:
            packages[name] = None
    source = hashlib.sha256()
    for path in sorted(Path(__file__).parent.glob("*.py")):
        source.update(path.name.encode())
        source.update(path.read_bytes())
    return {
        "source_sha256": source.hexdigest(),
        "packages": packages,
        "python": sys.version,
        "platform": f"{platform.system()} {platform.release()} {platform.machine()}",
        "threads": {
            k: os.environ.get(k)
            for k in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS")
        },
    }


def expand_sweep(spec: dict) -> list[dict]:
    """Expand physical N, geometries, emulator configurations, pulse points, seeds."""
    base = deepcopy(spec["experiment"])
    points = expand_pulse_grid(base["pulse_grid"])
    jobs = []
    for n, geometry, backend, seed, pulse in itertools.product(
        spec["sizes"],
        spec["geometry_templates"],
        spec["backends"],
        spec.get("seeds", [7]),
        points,
    ):
        if not isinstance(n, int) or n < 2:
            raise ValueError("sizes must be integers >=2")
        name = backend["name"]
        if name not in {"qutip", "emu_sv", "emu_mps"}:
            raise ValueError("sweep supports local emulators only")
        config = deepcopy(base)
        geometry = dict(geometry, n_atoms=n)
        if geometry["kind"] in {"jittered_kagome", "vacancy_kagome", "amorphous"}:
            geometry.setdefault("seed", seed)
        config.update(
            geometries=[geometry],
            quantum_backend=name,
            backend_options=backend.get("options", {}),
            seed=seed,
            replicates=1,
            pulse_grid={k: v for k, v in vars(pulse).items()},
        )
        identity = hashlib.sha256(
            json.dumps(config, sort_keys=True).encode()
        ).hexdigest()[:16]
        jobs.append(
            {
                "id": identity,
                "n_atoms": n,
                "geometry": geometry["kind"],
                "backend": name,
                "seed": seed,
                "config": config,
            }
        )
    if len({j["id"] for j in jobs}) != len(jobs):
        raise ValueError("duplicate sweep jobs; remove repeated matrix entries")
    return jobs


def run_sweep(
    config_path: Path,
    output: Path,
    *,
    dry_run: bool = False,
    limit: int | None = None,
    only: str | None = None,
) -> dict:
    spec = read_json(config_path)
    jobs = expand_sweep(spec)
    if only is not None:
        jobs = [job for job in jobs if job["id"] == only]
        if not jobs:
            raise ValueError("unknown --only job id")
    if limit is not None:
        if limit <= 0:
            raise ValueError("limit must be positive")
        jobs = jobs[:limit]
    timeout = float(spec.get("timeout_seconds", 600))
    if not 0 < timeout < float("inf"):
        raise ValueError("timeout_seconds must be positive and finite")
    output.mkdir(parents=True, exist_ok=True)
    provenance = fingerprint()
    matrix_digest = hashlib.sha256(
        json.dumps(spec, sort_keys=True).encode()
    ).hexdigest()
    manifest = {"matrix_sha256": matrix_digest, "provenance": provenance}
    manifest_path = output / "sweep_manifest.json"
    if manifest_path.exists() and read_json(manifest_path) != manifest:
        raise ValueError(
            "configuration/code/environment changed; use a new output directory"
        )
    write_json(manifest_path, manifest)
    snapshot = output / "source_snapshot"
    snapshot.mkdir(exist_ok=True)
    for source in Path(__file__).parent.glob("*.py"):
        shutil.copy2(source, snapshot / source.name)
    write_json(output / "sweep_configuration.json", spec)
    # Always record the complete matrix; --only/--limit select execution only.
    write_csv(
        output / "plan.csv",
        [{k: v for k, v in j.items() if k != "config"} for j in expand_sweep(spec)],
    )
    for job in jobs:
        folder = (
            output
            / job["geometry"]
            / f"N{job['n_atoms']:03d}"
            / job["backend"]
            / job["id"]
        )
        folder.mkdir(parents=True, exist_ok=True)
        write_json(folder / "input.json", job["config"])
        status_file = folder / "status.json"
        if dry_run or (
            status_file.exists() and read_json(status_file).get("status") == "completed"
        ):
            continue
        write_json(status_file, {"status": "running", "job_id": job["id"]})
        if fingerprint() != provenance:
            raise RuntimeError(
                "code/environment changed during sweep; restart in a new output directory"
            )
        started = perf_counter()
        with (folder / "execution.log").open("w") as log:
            try:
                process = subprocess.run(
                    [
                        sys.executable,
                        "-m",
                        "qbasin.cli",
                        "scan",
                        "--config",
                        str((folder / "input.json").resolve()),
                        "--output",
                        str((folder / "artifacts").resolve()),
                    ],
                    check=False,
                    stdout=log,
                    stderr=subprocess.STDOUT,
                    timeout=timeout,
                    env={**os.environ, "MPLBACKEND": "Agg"},
                )
                status = "completed" if process.returncode == 0 else "failed"
                returncode = process.returncode
            except subprocess.TimeoutExpired:
                status, returncode = "timeout", None
        write_json(
            status_file,
            {
                "job_id": job["id"],
                "status": status,
                "returncode": returncode,
                "wall_seconds": perf_counter() - started,
                **{k: v for k, v in job.items() if k not in {"id", "config"}},
            },
        )
        _collect(output)
    return _collect(output)


def _collect(output: Path) -> dict:
    statuses, summaries = [], []
    for path in sorted(output.glob("*/N*/*/*/status.json")):
        status = read_json(path)
        statuses.append(status | {"folder": str(path.parent.relative_to(output))})
        summary = path.parent / "artifacts" / "summary.csv"
        if status["status"] == "completed" and summary.exists():
            with summary.open() as handle:
                summaries.extend(
                    {
                        **row,
                        "job_id": status["job_id"],
                        "backend": status["backend"],
                        "seed": status["seed"],
                    }
                    for row in csv.DictReader(handle)
                )
    write_csv(output / "status.csv", statuses)
    write_csv(output / "summary.csv", summaries)
    return {
        "output": str(output),
        "completed": sum(s["status"] == "completed" for s in statuses),
        "failed": sum(s["status"] == "failed" for s in statuses),
        "timeout": sum(s["status"] == "timeout" for s in statuses),
        "summary_rows": len(summaries),
    }
