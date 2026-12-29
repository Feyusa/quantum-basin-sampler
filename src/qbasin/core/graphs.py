"""Explicit graph generation and independent fixed-magnitude bond disorder."""

from __future__ import annotations

import numpy as np

from qbasin.core.ising import SignedIsing


def signed_instance(
    spec: dict, *, disorder_seed: int
) -> tuple[SignedIsing, list[tuple[int, int]]]:
    spec = dict(spec)
    kind = spec.pop("kind")
    magnitude = float(spec.pop("J", 1.0))
    p = float(spec.pop("positive_probability", 0.5))
    if not np.isfinite(magnitude) or magnitude <= 0 or not 0 <= p <= 1:
        raise ValueError("require finite J>0 and 0<=positive_probability<=1")
    if kind in {"square", "triangular"}:
        rows, cols = spec.pop("rows"), spec.pop("cols")
        if any(not isinstance(x, int) or x <= 0 for x in [rows, cols]):
            raise ValueError("rows and cols must be positive integers")
        n = rows * cols
        offsets = [(0, 1), (1, 0)] + ([(1, -1)] if kind == "triangular" else [])
        edges = [
            (r * cols + c, (r + dr) * cols + c + dc)
            for r in range(rows)
            for c in range(cols)
            for dr, dc in offsets
            if r + dr < rows and 0 <= c + dc < cols
        ]
    elif kind in {"chain", "explicit"}:
        n = spec.pop("n_spins")
        if not isinstance(n, int) or n < 1:
            raise ValueError("n_spins must be a positive integer")
        edges = (
            [(i, i + 1) for i in range(n - 1)] if kind == "chain" else spec.pop("edges")
        )
    else:
        raise ValueError("kind must be square, triangular, chain or explicit")
    if spec:
        raise ValueError(f"unknown graph options: {sorted(spec)}")
    normalized = []
    for pair in edges:
        if (
            len(pair) != 2
            or any(not isinstance(i, int) or not 0 <= i < n for i in pair)
            or pair[0] == pair[1]
        ):
            raise ValueError("edges must contain two distinct valid integer vertices")
        normalized.append(tuple(sorted(pair)))
    edges = sorted(set(normalized))
    if len(edges) != len(normalized):
        raise ValueError("duplicate undirected edges")
    reached = {0}
    while True:
        expanded = (
            reached
            | {v for u, v in edges if u in reached}
            | {u for u, v in edges if v in reached}
        )
        if expanded == reached:
            break
        reached = expanded
    if len(reached) != n:
        raise ValueError("interaction graph must be connected")
    rng = np.random.default_rng(disorder_seed)
    J = np.zeros((n, n))
    for i, j in edges:
        J[i, j] = J[j, i] = magnitude if rng.random() < p else -magnitude
    return SignedIsing(J, np.zeros(n)), edges
