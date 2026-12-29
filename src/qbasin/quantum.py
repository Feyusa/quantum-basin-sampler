"""Local Pulser backends; this module never submits cloud or QPU jobs."""

from __future__ import annotations

import random
from collections import Counter
from contextlib import contextmanager
from dataclasses import dataclass
from importlib.metadata import version
from time import perf_counter
from typing import Any

import numpy as np

from qbasin.geometry import Geometry
from qbasin.pulse import PulseParameters, blockade_ratio, build_sequence


@dataclass(frozen=True)
class QuantumSampleResult:
    counts: Counter[str]
    shots: int
    wall_seconds: float
    device_profile: str
    atom_order: tuple[str, ...]
    pulse: PulseParameters
    blockade_ratio: float
    seed: int
    backend: str
    backend_options: dict[str, Any]
    backend_version: str

    def metadata(self) -> dict[str, Any]:
        return {key: value for key, value in vars(self).items() if key != "counts"} | {
            "pulse": self.pulse.to_dict(),
            "atom_order": list(self.atom_order),
            "execution": "local",
            "timing_scope": "backend construction, evolution and sampling",
        }


@contextmanager
def _seeded(seed: int, torch_module=None):
    """Restore legacy RNGs; run parallel jobs in processes, never threads."""
    numpy_state, python_state = np.random.get_state(), random.getstate()
    np.random.seed(seed)
    random.seed(seed)
    try:
        if torch_module is None:
            yield
        else:
            with torch_module.random.fork_rng():
                torch_module.manual_seed(seed)
                yield
    finally:
        np.random.set_state(numpy_state)
        random.setstate(python_state)


def run_local_sequence(
    sequence,
    *,
    shots: int,
    backend: str = "qutip",
    backend_options: dict[str, Any] | None = None,
    seed: int = 0,
):
    """Return native Results, elapsed seconds and effective JSON options.

    Explicit option allowlists prevent misspelled configuration values and
    prevent custom interaction matrices from silently changing the experiment.
    Noise and arbitrary initial states should use the native backend directly.
    """
    if shots <= 0:
        raise ValueError("shots must be positive")
    options = dict(backend_options or {})
    allowed = {
        "qutip": {"with_modulation"},
        "emu_sv": {
            "dt",
            "gpu",
            "krylov_tolerance",
            "max_krylov_dim",
            "with_modulation",
        },
        "emu_mps": {
            "dt",
            "num_gpus_to_use",
            "precision",
            "max_bond_dim",
            "extra_krylov_tolerance",
            "max_krylov_dim",
            "with_modulation",
            "optimize_qubit_ordering",
        },
    }
    if backend not in allowed:
        raise ValueError(f"unknown local backend {backend!r}; choose {sorted(allowed)}")
    if options.keys() - allowed[backend]:
        raise ValueError(
            f"unsupported {backend} options: {sorted(options.keys() - allowed[backend])}"
        )
    if backend != "qutip":
        options = {"dt": 10.0, "with_modulation": False, **options}
        if not np.isfinite(options["dt"]) or options["dt"] <= 0:
            raise ValueError("dt must be positive and finite (ns)")
    else:
        options = {"with_modulation": False, **options}
    if backend == "emu_mps" and len(sequence.register.qubit_ids) < 2:
        raise ValueError("Emu-MPS requires at least two atoms; use Emu-SV for one atom")
    torch = None
    from pulser.backend import BitStrings

    try:
        if backend == "qutip":
            from pulser_simulation import QutipBackendV2 as Backend

            config = Backend.default_config.with_changes(
                default_num_shots=shots, **options
            )
        else:
            import torch

            if backend == "emu_sv":
                from emu_sv import SVBackend as Backend
                from emu_sv import SVConfig as Config

                options = {"gpu": False, **options}
            else:
                from emu_mps import MPSBackend as Backend
                from emu_mps import MPSConfig as Config

                options = {
                    "num_gpus_to_use": 0,
                    "precision": 1e-9,
                    "max_bond_dim": 128,
                    **options,
                }
            config = Config(
                observables=[BitStrings(evaluation_times=[1.0], num_shots=shots)],
                log_level=30,
                **options,
            )
    except ImportError as exc:
        raise RuntimeError(
            "Install local emulators with `pip install -e '.[emulators]'`."
        ) from exc
    with _seeded(seed, torch):
        started = perf_counter()
        results = Backend(sequence, config=config).run()
        elapsed = perf_counter() - started
    if isinstance(results, list):
        if len(results) != 1:
            raise RuntimeError("expected one noiseless sequence result")
        results = results[0]
    return results, elapsed, options


def simulate_quantum_samples(
    geometry: Geometry,
    pulse: PulseParameters,
    *,
    shots: int,
    device_profile: str = "ruby_proxy",
    seed: int = 0,
    backend: str = "qutip",
    backend_options: dict[str, Any] | None = None,
    max_statevector_gib: float = 1.0,
) -> QuantumSampleResult:
    """Sample the same physical sequence with a selectable local backend.

    The memory guard is for ONE complex128 state, not total process memory.
    Krylov vectors and solver workspace require substantially more memory.
    """
    if not np.isfinite(max_statevector_gib) or max_statevector_gib <= 0:
        raise ValueError("max_statevector_gib must be positive and finite")
    if backend in {"qutip", "emu_sv"}:
        if 16 * (1 << geometry.n_atoms) > max_statevector_gib * 2**30:
            raise ValueError(
                "single state exceeds max_statevector_gib; use MPS or explicitly raise budget"
            )
        if backend == "qutip" and geometry.n_atoms > 20:
            raise ValueError("QuTiP guard: use Emu-SV/MPS above N=20")
    sequence = build_sequence(geometry, pulse, device_profile)
    results, elapsed, options = run_local_sequence(
        sequence,
        shots=shots,
        backend=backend,
        backend_options=backend_options,
        seed=seed,
    )
    counts = Counter(results.final_bitstrings)
    order = tuple(results.atom_order)
    expected = tuple(sequence.register.qubit_ids)
    if order != expected:
        if set(order) != set(expected) or len(order) != len(expected):
            raise RuntimeError("backend atom order does not match register")
        permutation = [order.index(qid) for qid in expected]
        counts = Counter(
            {
                "".join(state[i] for i in permutation): count
                for state, count in counts.items()
            }
        )
    if sum(counts.values()) != shots or any(
        len(state) != geometry.n_atoms or set(state) - {"0", "1"} or count <= 0
        for state, count in counts.items()
    ):
        raise RuntimeError("invalid bitstrings or shot total from backend")
    package = {"qutip": "pulser-simulation", "emu_sv": "emu-sv", "emu_mps": "emu-mps"}[
        backend
    ]
    return QuantumSampleResult(
        counts,
        shots,
        elapsed,
        device_profile,
        expected,
        pulse,
        blockade_ratio(geometry, pulse, device_profile),
        seed,
        backend,
        options,
        version(package),
    )
