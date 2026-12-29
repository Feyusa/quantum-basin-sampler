"""Signed-Ising algebra and embedding diagnostics, NOT a hardware compiler.

Convention: E(s)=sum_{i<j} J[i,j] s[i] s[j] + h@s, s=2*n-1.
The auxiliary construction preserves minimized classical energies, not dynamics.
"""

from __future__ import annotations

import numpy as np
from scipy.optimize import least_squares

from qbasin.core.ising import SignedIsing
from qbasin.landscape import IsingLandscape


def repulsive_gauge(model: SignedIsing):
    """Find g with J_ij*g_i*g_j>=0, or None for an inconsistent signed cycle."""
    J = model.J
    signs = np.zeros(len(J), dtype=int)
    for root in range(len(J)):
        if signs[root]:
            continue
        signs[root] = 1
        stack = [root]
        while stack:
            i = stack.pop()
            for j in np.flatnonzero(J[i]):
                required = signs[i] * int(np.sign(J[i, j]))
                if signs[j] and signs[j] != required:
                    return None
                if not signs[j]:
                    signs[j] = required
                    stack.append(int(j))
    return signs


def minimum_negative_gauge(model: SignedIsing, *, exact_limit: int = 18):
    """Exact minimum number of negative edges for small N (global gauge fixed)."""
    n = len(model.h)
    if n > exact_limit:
        raise ValueError(
            "exact gauge search is exponential; lower N or use a heuristic"
        )
    i, j = np.triu_indices(n, 1)
    best_count, best = len(i) + 1, None
    for mask in range(1 << (n - 1)):
        g = np.ones(n, dtype=int)
        g[1:] = 1 - 2 * ((mask >> np.arange(n - 1)) & 1)
        count = np.count_nonzero(model.J[i, j] * g[i] * g[j] < 0)
        if count < best_count:
            best_count, best = count, g
    return best


def auxiliary_graph(model: SignedIsing, *, gauge=None) -> dict:
    """Replace -K*s_i*s_j by K*s_i*a + K*a*s_j, one auxiliary per negative edge.

    min_a [K*a*(s_i+s_j)] = -K*s_i*s_j-K. All spin
    couplings are positive. This is an ABSTRACT graph: arbitrary distances,
    zero nonedges and required site detunings may be impossible on RUBY.
    """
    n = len(model.h)
    gauge = np.ones(n, dtype=int) if gauge is None else np.asarray(gauge)
    gauged = model.gauge(gauge)
    negative = [(i, j) for i in range(n) for j in range(i + 1, n) if gauged.J[i, j] < 0]
    m = n + len(negative)
    physical = np.zeros((m, m))
    physical[:n, :n] = np.maximum(gauged.J, 0)
    fields = np.zeros(m)
    fields[:n] = gauged.h
    offset = 0.0
    for a, (i, j) in enumerate(negative, start=n):
        K = -gauged.J[i, j]
        physical[i, a] = physical[a, i] = K
        physical[j, a] = physical[a, j] = K
        offset += K
    physical_model = SignedIsing(physical, fields)
    occupations, constant = physical_model.occupation_model()
    return {
        "logical_spins": n,
        "auxiliary_atoms": len(negative),
        "physical_atoms": m,
        "fits_atom_count_only": m <= 100,
        "hardware_ready": False,
        "gauge": gauge.tolist(),
        "negative_edges": negative,
        "physical_J": physical.tolist(),
        "physical_h": fields.tolist(),
        "interaction_rad_per_us": occupations.interaction.tolist(),
        "required_detunings_rad_per_us": occupations.delta_vector.tolist(),
        "logical_energy_equals_min_physical_plus": offset,
        "logical_energy_equals_min_occupation_plus": offset + constant,
        "preserves": "classical energies after auxiliary minimization",
        "does_not_certify": [
            "Euclidean geometry",
            "available local detuning",
            "sampling distribution",
            "basins/barriers",
            "quantum dynamics",
        ],
    }


def verify_auxiliary_graph(
    model: SignedIsing, encoding: dict, *, max_physical: int = 20
):
    """Exhaustive verification; refuses exponential allocations above guard."""
    n, m = len(model.h), encoding["physical_atoms"]
    if m > max_physical:
        raise ValueError("exhaustive verification exceeds physical atom limit")
    physical = SignedIsing(encoding["physical_J"], encoding["physical_h"])
    occupations, constant = physical.occupation_model()
    energies = occupations.all_energies(max_spins=max_physical) + constant
    energies = energies.reshape(1 << n, 1 << (m - n)).min(axis=1)
    target = np.array(
        [
            model.energy(
                (2 * np.array(list(map(int, format(k, f"0{n}b")))) - 1)
                * np.asarray(encoding["gauge"])
            )
            for k in range(1 << n)
        ]
    )
    errors = energies + encoding["logical_energy_equals_min_physical_plus"] - target
    return {
        "max_abs_energy_error": float(np.max(abs(errors))),
        "configurations_checked": 1 << m,
        "passed": bool(np.allclose(errors, 0, atol=1e-9, rtol=0)),
    }


def fit_repulsive_geometry(
    interaction,
    *,
    c6: float,
    min_distance: float = 5,
    max_radius: float = 38,
    seed: int = 0,
    max_nfev: int = 2000,
):
    """Heuristic full-tail C6/r6 least-squares diagnostic, never a certificate.

    All pairs including requested zero edges are fitted; no cutoff conceals
    unwanted tails. Hard constraints are reported after fitting soft penalties.
    """
    V = np.asarray(interaction, dtype=float)
    IsingLandscape(V, 0, tuple(map(str, range(len(V)))))  # validate
    if np.any(V < 0) or c6 <= 0 or min_distance <= 0 or max_radius <= 0:
        raise ValueError(
            "requires nonnegative interactions and positive geometry constants"
        )
    n = len(V)
    i, j = np.triu_indices(n, 1)
    if n < 2 or not np.any(V[i, j]):
        raise ValueError("need at least one nonzero pair")
    scale = max(V[i, j])
    rng = np.random.default_rng(seed)
    xy = rng.normal(size=(n, 2)) * min_distance * np.sqrt(n)

    def residual(x):
        x = x.reshape(n, 2)
        x = x - x.mean(axis=0)
        d = np.linalg.norm(x[i] - x[j], axis=1)
        fitted = c6 / np.maximum(d, min_distance * 0.1) ** 6
        return np.concatenate(
            (
                (fitted - V[i, j]) / scale,
                10 * np.maximum(0, min_distance - d) / min_distance,
                10 * np.maximum(0, np.linalg.norm(x, axis=1) - max_radius) / max_radius,
            )
        )

    fit = least_squares(residual, xy.ravel(), max_nfev=max_nfev)
    xy = fit.x.reshape(n, 2)
    xy -= xy.mean(axis=0)
    d = np.linalg.norm(xy[i] - xy[j], axis=1)
    actual = c6 / np.maximum(d, 1e-12) ** 6
    return {
        "coordinates_um": xy.tolist(),
        "relative_pair_l2_error": float(
            np.linalg.norm(actual - V[i, j]) / np.linalg.norm(V[i, j])
        ),
        "max_pair_error": float(max(abs(actual - V[i, j]))),
        "min_distance_um": float(min(d)),
        "radius_um": float(max(np.linalg.norm(xy, axis=1))),
        "geometry_constraints_pass": bool(
            min(d) >= min_distance - 1e-6
            and max(np.linalg.norm(xy, axis=1)) <= max_radius + 1e-6
        ),
        "optimizer_success": bool(fit.success),
        "hardware_ready": False,
    }
