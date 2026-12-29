"""Exact flat-component descent; the legacy strict descent remains unchanged."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

POLICY = "equal-energy-components-steepest-exit-lexicographic-v1"


@dataclass
class PlateauPartition:
    energies: np.ndarray
    labels: np.ndarray
    components: np.ndarray
    minimum_components: list[int]
    component_representatives: list[int]
    strict_labels: np.ndarray

    def masses(self, probabilities):
        return np.bincount(
            self.labels, weights=probabilities, minlength=len(self.energies)
        )


def exact_plateaus(
    landscape, *, constant: float = 0, max_spins: int = 12, tolerance: float = 1e-10
):
    if not 1 <= max_spins <= 16 or landscape.n_spins > max_spins:
        raise ValueError("exact plateau analysis needs N<=max_spins<=16")
    if not np.isfinite(tolerance) or tolerance < 0:
        raise ValueError("tolerance must be finite and nonnegative")
    energies = landscape.all_energies(max_spins=max_spins) + constant
    size = len(energies)
    components = np.full(size, -1, dtype=int)
    reps = []
    members = []
    masks = [1 << i for i in range(landscape.n_spins)]
    for start in range(size):
        if components[start] >= 0:
            continue
        cid = len(reps)
        reps.append(start)
        group = []
        stack = [start]
        components[start] = cid
        while stack:
            state = stack.pop()
            group.append(state)
            for mask in masks:
                other = state ^ mask
                if (
                    components[other] < 0
                    and abs(energies[other] - energies[state]) <= tolerance
                ):
                    components[other] = cid
                    stack.append(other)
        if np.ptp(energies[group]) > tolerance:
            raise ValueError("tolerance chains unequal energies; lower tolerance")
        members.append(group)
    targets = {}
    minimum = []
    for cid, group in enumerate(members):
        candidates = []
        for state in group:
            for mask in masks:
                other = state ^ mask
                delta = energies[other] - energies[state]
                if delta < -tolerance:
                    candidates.append((float(delta), state, other))
        if candidates:
            _, _, other = min(candidates)
            targets[cid] = int(components[other])
        else:
            minimum.append(cid)
    destinations = {cid: reps[cid] for cid in minimum}
    for cid in np.argsort([energies[r] for r in reps]):
        cid = int(cid)
        if cid not in destinations:
            destinations[cid] = destinations[targets[cid]]
    labels = np.array([destinations[int(cid)] for cid in components])
    strict = np.array(
        [
            int(landscape.descend(landscape.int_to_bitstring(s)).minimum, 2)
            for s in range(size)
        ]
    )
    return PlateauPartition(energies, labels, components, minimum, reps, strict)
