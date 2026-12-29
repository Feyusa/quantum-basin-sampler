"""Exact Hilbert-space split-operator evolution with explicit timestep error.

H(t) = B(t)*E(Z) - A(t)*sum X. Start |+>^N. A and energies
are in J units, times in hbar/J. Midpoint Strang splitting is second order.
"""

from __future__ import annotations

import numpy as np


def apply_hamiltonian(vector, energies, a: float, b: float):
    out = b * energies * vector
    indices = np.arange(len(vector))
    for bit in range(len(vector).bit_length() - 1):
        out = out - a * vector[indices ^ (1 << bit)]
    return out


def evolve(
    energies,
    *,
    duration: float,
    steps: int,
    a_start: float,
    a_end: float = 0,
    b_start: float = 0,
    b_end: float = 1,
    max_memory_mib: float = 512,
):
    energies = np.asarray(energies, dtype=float)
    size = len(energies)
    if (
        energies.ndim != 1
        or size < 2
        or size & (size - 1)
        or not np.all(np.isfinite(energies))
    ):
        raise ValueError("energies must be a finite vector of power-of-two length >=2")
    if (
        not isinstance(steps, int)
        or steps <= 0
        or not np.isfinite(duration)
        or duration <= 0
    ):
        raise ValueError("steps must be positive integer and duration finite positive")
    if (
        not all(
            np.isfinite(x) for x in [a_start, a_end, b_start, b_end, max_memory_mib]
        )
        or max_memory_mib <= 0
    ):
        raise ValueError("schedule and memory budget must be finite; budget positive")
    # Conservative working-array estimate; this is not total process RSS.
    if size * 128 > max_memory_mib * 2**20:
        raise ValueError("estimated evolution workspace exceeds max_memory_mib")
    state = np.full(size, 1 / np.sqrt(size), dtype=complex)
    dt = duration / steps
    n = size.bit_length() - 1
    for step in range(steps):
        fraction = (step + 0.5) / steps
        a = a_start + (a_end - a_start) * fraction
        b = b_start + (b_end - b_start) * fraction
        phase = np.exp(-0.5j * dt * b * energies)
        state *= phase
        c = np.cos(dt * a)
        s = 1j * np.sin(dt * a)
        for bit in range(n):
            view = state.reshape(-1, 2, 1 << bit)
            left = view[:, 0, :].copy()
            right = view[:, 1, :].copy()
            view[:, 0, :] = c * left + s * right
            view[:, 1, :] = s * left + c * right
        state *= phase
    norm = float(np.vdot(state, state).real)
    if abs(norm - 1) > 1e-8:
        raise RuntimeError(f"norm drift: {norm}")
    return state
