"""Small-state numerical convergence audit, independent of finite-shot noise."""

import argparse
from pathlib import Path
from time import perf_counter

import numpy as np
from emu_mps import MPSBackend, MPSConfig
from emu_sv import SVBackend, SVConfig
from pulser.backend import StateResult
from pulser_simulation import QutipBackendV2

from qbasin.geometry import build_geometry
from qbasin.io import write_csv
from qbasin.pulse import PulseParameters, build_sequence


def amplitudes(state):
    if hasattr(state, "to_qobj"):
        values = state.to_qobj().full().ravel()
    elif hasattr(state, "data"):
        values = state.data.detach().cpu().numpy().ravel()
    else:
        import torch

        tensor = state.factors[0]
        for factor in state.factors[1:]:
            tensor = torch.tensordot(tensor, factor, dims=([-1], [0]))
        values = tensor.detach().cpu().numpy().ravel()
    # emu-sv/mps 2.9.1 sample raw indices as binary occupations (0=g).
    # Their inherited eigenstates labels do NOT describe the internal tensor
    # ordering. QuTiP uses its eigenstates order (r,g); convert that only.
    if not hasattr(state, "to_qobj"):
        return values
    # Never assume QuTiP and torch agree about |g>,|r> basis ordering.
    mapped = np.empty_like(values)
    for i, value in enumerate(values):
        symbols = state.get_basis_state_from_index(i)
        bits = "".join("1" if str(s) == "r" else "0" for s in symbols)
        mapped[int(bits, 2)] = value
    return mapped


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--n", type=int, default=6)
    p.add_argument("--geometry", default="triangular")
    p.add_argument("--output", type=Path, required=True)
    a = p.parse_args()
    if not 2 <= a.n <= 12:
        raise ValueError("dense validation requires 2<=N<=12")
    seq = build_sequence(
        build_geometry({"kind": a.geometry, "n_atoms": a.n, "spacing": 5}),
        PulseParameters(rise_ns=100, sweep_ns=200, fall_ns=100),
    )
    observable = StateResult(evaluation_times=[1.0])
    cfg = QutipBackendV2.default_config.with_changes(observables=[observable])
    started = perf_counter()
    ref = amplitudes(QutipBackendV2(seq, config=cfg).run().get_result("state", 1.0))
    rows = [
        {
            "backend": "qutip",
            "dt_ns": None,
            "bond": None,
            "seconds": perf_counter() - started,
            "norm": float(np.linalg.norm(ref)),
            "infidelity_to_qutip": 0,
            "probability_TV_to_qutip": 0,
        }
    ]
    for backend in ["emu_sv", "emu_mps"]:
        for dt in [10, 5, 2]:
            for bond in [None] if backend == "emu_sv" else [8, 32]:
                kw = {"dt": dt, "observables": [observable], "log_level": 30}
                if backend == "emu_sv":
                    B, C = SVBackend, SVConfig
                    kw.update(gpu=False)
                else:
                    B, C = MPSBackend, MPSConfig
                    kw.update(
                        num_gpus_to_use=0,
                        max_bond_dim=bond,
                        precision=1e-9,
                        optimize_qubit_ordering=False,
                    )
                started = perf_counter()
                state = B(seq, config=C(**kw)).run().get_result("state", 1.0)
                amp = amplitudes(state)
                fidelity = abs(np.vdot(ref, amp)) ** 2 / (
                    np.vdot(ref, ref).real * np.vdot(amp, amp).real
                )
                rows.append(
                    {
                        "backend": backend,
                        "dt_ns": dt,
                        "bond": bond,
                        "seconds": perf_counter() - started,
                        "norm": float(np.linalg.norm(amp)),
                        "infidelity_to_qutip": float(max(0, 1 - fidelity)),
                        "probability_TV_to_qutip": float(
                            0.5 * abs(abs(ref) ** 2 - abs(amp) ** 2).sum()
                        ),
                    }
                )
    write_csv(a.output, rows)
    print(rows)


if __name__ == "__main__":
    main()
