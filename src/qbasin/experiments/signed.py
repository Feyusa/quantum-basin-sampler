"""Small exact signed-Ising campaigns, one isolated task per disorder instance."""

from __future__ import annotations

import hashlib
import json
from collections import Counter
from pathlib import Path
from time import perf_counter

import numpy as np

from qbasin.analysis.plateaus import POLICY, exact_plateaus
from qbasin.classical import run_classical_sampler
from qbasin.core.graphs import signed_instance
from qbasin.io import read_json, write_csv, write_json
from qbasin.simulation.statevector import evolve


def seed(root, *parts):
    return int.from_bytes(
        hashlib.sha256(json.dumps([root, *parts]).encode()).digest()[:4], "little"
    )


def validate(config):
    allowed = {
        "seed",
        "disorder_seeds",
        "graph",
        "quantum",
        "shots",
        "classical",
        "exact_max_spins",
        "low_energy_excess_per_spin",
        "discovery_budgets",
    }
    if config.keys() - allowed:
        raise ValueError(f"unknown config keys: {config.keys() - allowed}")
    seeds = config["disorder_seeds"]
    if (
        not seeds
        or len(set(seeds)) != len(seeds)
        or any(not isinstance(s, int) or s < 0 for s in seeds)
    ):
        raise ValueError("disorder_seeds must be distinct nonnegative integers")
    limit = config.get("exact_max_spins", 12)
    if not isinstance(limit, int) or not 1 <= limit <= 16:
        raise ValueError("exact_max_spins must be in 1..16")
    model, _ = signed_instance(config["graph"], disorder_seed=seeds[0])
    if not 2 <= len(model.h) <= limit:
        raise ValueError("need 2<=N<=exact_max_spins")
    if not isinstance(config.get("seed", 7), int) or config.get("seed", 7) < 0:
        raise ValueError("seed must be a nonnegative integer")
    shots = config.get("shots", 256)
    if not isinstance(shots, int) or shots <= 0:
        raise ValueError("shots must be positive integer")
    q = config["quantum"]
    if q.keys() - {
        "duration",
        "steps",
        "a_start",
        "a_end",
        "b_start",
        "b_end",
        "max_memory_mib",
    }:
        raise ValueError("unsupported quantum protocol options")
    if (
        not isinstance(q["steps"], int)
        or q["steps"] <= 0
        or not np.isfinite(q["duration"])
        or q["duration"] <= 0
    ):
        raise ValueError("positive duration and integer steps required")
    if "a_start" not in q:
        raise ValueError("quantum.a_start must be explicit")
    memory = q.get("max_memory_mib", 512)
    if (
        not np.isfinite(memory)
        or memory <= 0
        or 128 * (1 << len(model.h)) > memory * 2**20
    ):
        raise ValueError("invalid or insufficient evolution memory budget")
    specs = config.get("classical", [])
    names = [s["name"] for s in specs]
    if len(set(names)) != len(names) or "quantum" in names:
        raise ValueError("method names must be unique")
    required_temperatures = {
        "uniform_random": [],
        "metropolis": ["temperature_J"],
        "simulated_annealing": ["temperature_start_J", "temperature_end_J"],
        "parallel_tempering": ["temperature_min_J", "temperature_max_J"],
    }
    for spec in specs:
        if spec["name"] not in required_temperatures:
            raise ValueError("unsupported classical sampler")
        if any(key not in spec for key in required_temperatures[spec["name"]]):
            raise ValueError("all sampler temperatures must be explicit in J units")
        if any(key.endswith("_mhz") for key in spec):
            raise ValueError("signed configs require J temperature units")
    for key in ["a_start", "a_end", "b_start", "b_end"]:
        if key in q and not np.isfinite(q[key]):
            raise ValueError("schedule values must be finite")
    tolerance = config.get("low_energy_excess_per_spin", 0.25)
    if not np.isfinite(tolerance) or tolerance < 0:
        raise ValueError("invalid low-energy tolerance")
    for k in config.get("discovery_budgets", [16, 64, shots]):
        if not isinstance(k, int) or not 1 <= k <= shots:
            raise ValueError("discovery budgets must be 1..shots")
    return {
        "n_spins": len(model.h),
        "tasks": len(seeds),
        "basin_policy": POLICY,
        "initial_state": "plus",
        "energy_unit": "J",
        "time_unit": "hbar/J",
        "hardware_constraints": False,
    }


def _metrics(counts, partition, threshold, n):
    total = sum(counts.values())
    basins = Counter()
    strict = Counter()
    for bit, count in counts.items():
        i = int(bit, 2)
        basins[int(partition.labels[i])] += count
        strict[int(partition.strict_labels[i])] += count
    low = {
        partition.component_representatives[c]
        for c in partition.minimum_components
        if partition.energies[partition.component_representatives[c]]
        <= threshold + 1e-10
    }
    probabilities = np.array(list(basins.values())) / total
    return {
        "samples": total,
        "raw_unique_configurations": len(counts),
        "strict_endpoint_count": len(strict),
        "minimum_plateaus_found": len(basins),
        "low_energy_plateaus_found": len(set(basins) & low),
        "low_energy_plateau_coverage": len(set(basins) & low) / len(low),
        "low_energy_basin_mass": sum(v for k, v in basins.items() if k in low) / total,
        "mean_raw_energy_per_spin": sum(
            partition.energies[int(k, 2)] * v for k, v in counts.items()
        )
        / total
        / n,
        "mean_basin_energy_per_spin": sum(
            partition.energies[k] * v for k, v in basins.items()
        )
        / total
        / n,
        "basin_entropy_nats": float(-np.sum(probabilities * np.log(probabilities))),
        "basin_counts": {format(k, f"0{n}b"): v for k, v in basins.items()},
        "strict_endpoint_counts": {format(k, f"0{n}b"): v for k, v in strict.items()},
    }


def run_task(config, folder, disorder_seed):
    model, edges = signed_instance(config["graph"], disorder_seed=disorder_seed)
    n = len(model.h)
    landscape, constant = model.occupation_model()
    started = perf_counter()
    partition = exact_plateaus(
        landscape, constant=constant, max_spins=config.get("exact_max_spins", 12)
    )
    task_started = started
    reference_seconds = perf_counter() - started
    write_json(
        folder / "instance.json",
        {
            "J": model.J,
            "h": model.h,
            "edges": edges,
            "disorder_seed": disorder_seed,
            "convention": "sum_i<j J_ij*s_i*s_j + h@s; s=2*n-1",
        },
    )
    np.savez_compressed(
        folder / "reference.npz",
        energies=partition.energies,
        labels=partition.labels,
        components=partition.components,
        strict_labels=partition.strict_labels,
    )
    write_json(
        folder / "reference.json",
        {
            "policy": POLICY,
            "minimum_plateaus": len(partition.minimum_components),
            "component_representatives": partition.component_representatives,
            "minimum_components": partition.minimum_components,
            "reference_seconds": reference_seconds,
        },
    )
    q = config["quantum"]
    started = perf_counter()
    psi = evolve(partition.energies, **q)
    elapsed = perf_counter() - started
    fine = evolve(partition.energies, **dict(q, steps=2 * q["steps"]))
    p = np.abs(psi) ** 2
    p /= p.sum()
    pf = np.abs(fine) ** 2
    pf /= pf.sum()
    basin_p = partition.masses(p)
    basin_pf = partition.masses(pf)
    root = config.get("seed", 7)
    shots = config.get("shots", 256)
    sample_seed = seed(root, disorder_seed, "quantum_measurement")
    draws = np.random.default_rng(sample_seed).choice(len(p), size=shots, p=p)
    quantum = Counter(format(int(i), f"0{n}b") for i in draws)
    np.savez_compressed(
        folder / "quantum_probabilities.npz", probabilities=p, refined_probabilities=pf
    )
    counts = {"quantum": quantum}
    metadata = {
        "quantum": {
            "seed": sample_seed,
            "initial_state": "plus",
            "solver": "midpoint_strang",
            "steps": q["steps"],
            "refined_steps": 2 * q["steps"],
            "evolution_seconds": elapsed,
            "norm": float(np.vdot(psi, psi).real),
            "probability_tv_refinement": float(0.5 * abs(p - pf).sum()),
            "basin_tv_refinement": float(0.5 * abs(basin_p - basin_pf).sum()),
            "estimated_workspace_mib": len(p) * 128 / 2**20,
            "exact_basin_probabilities": {
                format(i, f"0{n}b"): float(v) for i, v in enumerate(basin_p) if v > 0
            },
        }
    }
    for raw in config.get("classical", []):
        spec = dict(raw)
        name = spec["name"]
        # Legacy samplers multiply their temperature by 2*pi. Convert at the
        # boundary so temperature_J has exactly the same units as model energy.
        for key in list(spec):
            if key.endswith("_J"):
                spec[key[:-2] + "_mhz"] = float(spec.pop(key)) / (2 * np.pi)
            elif key.endswith("_mhz"):
                raise ValueError("signed configs require temperatures in J, not MHz")
        result = run_classical_sampler(
            landscape, spec, n_samples=shots, seed=seed(root, disorder_seed, name)
        )
        counts[name] = result.counts
        metadata[name] = {**result.metadata(), "parameters": raw, "energy_unit": "J"}
    threshold = float(
        partition.energies.min() + n * config.get("low_energy_excess_per_spin", 0.25)
    )
    summaries = []
    discovery = []
    for method, raw_counts in counts.items():
        metrics = _metrics(raw_counts, partition, threshold, n)
        # Counts do not retain trajectory order. Hypergeometric subsampling
        # measures expected distinct coverage among k recorded draws, not mixing time.
        from scipy.special import gammaln

        basin_counts = metrics["basin_counts"]
        population = sum(basin_counts.values())
        for budget in sorted(set(config.get("discovery_budgets", [16, 64, shots]))):
            expected = 0.0
            for count in basin_counts.values():
                miss = (
                    0.0
                    if population - count < budget
                    else np.exp(
                        gammaln(population - count + 1)
                        - gammaln(budget + 1)
                        - gammaln(population - count - budget + 1)
                        - gammaln(population + 1)
                        + gammaln(budget + 1)
                        + gammaln(population - budget + 1)
                    )
                )
                expected += 1 - miss
            discovery.append(
                {
                    "disorder_seed": disorder_seed,
                    "method": method,
                    "samples": budget,
                    "expected_plateaus_in_subsample": float(expected),
                }
            )
        write_json(
            folder / f"{method}.json",
            {
                "raw_counts": raw_counts,
                "metadata": metadata[method],
                "metrics": metrics,
                "threshold_energy_J": threshold,
            },
        )
        # Retain raw Hamming overlap and basin-representative overlap diagnostics.
        from qbasin.basins import overlap_distribution

        write_json(
            folder / f"{method}_overlaps.json",
            {
                "raw": overlap_distribution(raw_counts, n),
                "plateau_representatives": overlap_distribution(
                    metrics["basin_counts"], n
                ),
            },
        )
        summaries.append(
            {
                "disorder_seed": disorder_seed,
                "method": method,
                "n_spins": n,
                "low_energy_threshold_J": threshold,
                "generation_seconds": metadata[method].get(
                    "wall_seconds", metadata[method].get("evolution_seconds")
                ),
                "generation_energy_difference_evaluations": metadata[method].get(
                    "energy_difference_evaluations"
                ),
                "analysis_reference_seconds_shared": reference_seconds,
                **{k: v for k, v in metrics.items() if not isinstance(v, dict)},
            }
        )
    write_csv(folder / "summary.csv", summaries)
    write_csv(folder / "discovery.csv", discovery)
    return {
        "status": "completed",
        "disorder_seed": disorder_seed,
        "wall_seconds": perf_counter() - task_started,
    }


def run_campaign(config_path, output, *, only=None, plan_only=False):
    config = read_json(config_path)
    report = validate(config)
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    source = hashlib.sha256()
    for path in sorted(Path(__file__).parents[1].rglob("*.py")):
        source.update(str(path.relative_to(Path(__file__).parents[1])).encode())
        source.update(path.read_bytes())
    import sys

    import scipy

    manifest = {
        "configuration": config,
        "source_sha256": source.hexdigest(),
        "numpy": np.__version__,
        "scipy": scipy.__version__,
        "python": sys.version,
        "report": report,
    }
    path = output / "manifest.json"
    if only is not None and not path.exists():
        raise ValueError("run signed-plan once before array workers")
    if path.exists() and read_json(path) != manifest:
        raise ValueError(
            "source/environment/config changed; choose new output directory"
        )
    # Exclusive creation avoids a shared temporary-file race in job arrays.
    if not path.exists():
        try:
            with path.open("x") as handle:
                json.dump(manifest, handle, indent=2, sort_keys=True)
        except FileExistsError:
            if read_json(path) != manifest:
                raise ValueError("campaign manifest mismatch")
    if plan_only:
        import shutil

        snapshot = output / "source_snapshot"
        if not snapshot.exists():
            shutil.copytree(
                Path(__file__).parents[1],
                snapshot,
                ignore=shutil.ignore_patterns("__pycache__"),
            )
        write_json(
            output / "plan.json",
            {"tasks": [{"disorder_seed": s} for s in config["disorder_seeds"]]},
        )
        return {"planned_tasks": len(config["disorder_seeds"]), "output": str(output)}
    selected = config["disorder_seeds"] if only is None else [only]
    if any(s not in config["disorder_seeds"] for s in selected):
        raise ValueError("unknown disorder seed")
    for s in selected:
        folder = output / "tasks" / str(s)
        folder.mkdir(parents=True, exist_ok=True)
        status = folder / "status.json"
        if status.exists() and read_json(status).get("status") == "completed":
            continue
        lock = folder / "RUNNING.lock"
        try:
            with lock.open("x") as handle:
                import os

                handle.write(str(os.getpid()))
        except FileExistsError:
            raise RuntimeError(
                f"task {s} is locked; verify no live worker before removing {lock}"
            ) from None
        write_json(status, {"status": "running", "disorder_seed": s})
        try:
            result = run_task(config, folder, s)
        except Exception as exc:
            write_json(
                status, {"status": "failed", "error": str(exc), "disorder_seed": s}
            )
            raise
        finally:
            lock.unlink(missing_ok=True)
        write_json(status, result)
    # Only serial full-campaign invocations aggregate; array workers use --only.
    if only is None:
        aggregate(output)
    return {
        "output": str(output),
        "tasks_requested": len(selected),
        "validation": report,
    }


def aggregate(output):
    import csv

    output = Path(output)
    rows = []
    discovery = []
    for status in sorted(output.glob("tasks/*/status.json")):
        if read_json(status).get("status") != "completed":
            continue
        with (status.parent / "summary.csv").open() as f:
            rows.extend(csv.DictReader(f))
        with (status.parent / "discovery.csv").open() as f:
            discovery.extend(csv.DictReader(f))
    write_csv(output / "summary.csv", rows)
    write_csv(output / "discovery.csv", discovery)
    # Bootstrap complete disorder instances, never individual shots as disorder.
    groups = {}
    for row in rows:
        groups.setdefault(row["method"], []).append(row)
    rng = np.random.default_rng(12345)
    result = []
    for method, records in groups.items():
        for metric in [
            "low_energy_plateau_coverage",
            "low_energy_basin_mass",
            "minimum_plateaus_found",
            "mean_basin_energy_per_spin",
        ]:
            values = np.array([float(r[metric]) for r in records])
            mean = float(values.mean())
            if len(values) > 1:
                boot = values[rng.integers(0, len(values), (2000, len(values)))].mean(
                    axis=1
                )
                lo, hi = map(float, np.quantile(boot, [0.025, 0.975]))
            else:
                lo = hi = None
            result.append(
                {
                    "method": method,
                    "metric": metric,
                    "instances": len(values),
                    "mean": mean,
                    "instance_bootstrap_lower": lo,
                    "instance_bootstrap_upper": hi,
                }
            )
    write_csv(output / "disorder_summary.csv", result)
    if "quantum" in groups:
        paired = []
        quantum = {r["disorder_seed"]: r for r in groups["quantum"]}
        for name, records in groups.items():
            if name == "quantum":
                continue
            for metric in [
                "low_energy_plateau_coverage",
                "low_energy_basin_mass",
                "minimum_plateaus_found",
                "mean_basin_energy_per_spin",
            ]:
                differences = np.array(
                    [
                        float(quantum[r["disorder_seed"]][metric]) - float(r[metric])
                        for r in records
                    ]
                )
                if len(differences) > 1:
                    boot = differences[
                        rng.integers(0, len(differences), (2000, len(differences)))
                    ].mean(axis=1)
                    lo, hi = map(float, np.quantile(boot, [0.025, 0.975]))
                else:
                    lo = hi = None
                paired.append(
                    {
                        "baseline": name,
                        "metric": metric,
                        "instances": len(differences),
                        "quantum_minus_classical_mean": float(differences.mean()),
                        "lower": lo,
                        "upper": hi,
                    }
                )
        write_csv(output / "paired_effects.csv", paired)
    return {"completed_instances": len(list(output.glob("tasks/*/summary.csv")))}
