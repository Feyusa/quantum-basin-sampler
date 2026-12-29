"""Run from repository root with PYTHONPATH=src. No campaign files written."""

import json
from collections import Counter
from itertools import product
from pathlib import Path

import numpy as np

from qbasin.analysis.plateaus import exact_plateaus
from qbasin.core.graphs import signed_instance
from qbasin.simulation.statevector import evolve


def audit():
    config = json.loads(Path("configs/signed_small.json").read_text())
    for seed in config["disorder_seeds"]:
        model, edges = signed_instance(config["graph"], disorder_seed=seed)
        n = len(model.h)
        landscape, offset = model.occupation_model()
        part = exact_plateaus(landscape, constant=offset)
        direct = np.array(
            [
                sum(model.J[i, j] * s[i] * s[j] for i, j in edges)
                for s in product((-1, 1), repeat=n)
            ]
        )
        np.testing.assert_array_equal(part.energies, direct)
        comp = part.components
        # Invert an entire minimum component, then take its canonical label.
        labels = part.labels
        assert np.all(direct[labels] == direct.min())
        assert len(set(labels)) == 2
        inv = len(labels) - 1 - labels
        mismatch = np.count_nonzero(comp[labels[::-1]] != comp[inv])
        # Control: distribute weight equally among tied steepest boundary edges.
        # Each row is an absorption distribution over terminal components.
        sinks = sorted(set(labels.tolist()))
        kernel = np.zeros((len(labels), len(sinks)))
        for cid in sorted(set(comp), key=lambda c: direct[comp == c][0]):
            group = np.flatnonzero(comp == cid)
            out = [
                x ^ (1 << k)
                for x in group
                for k in range(n)
                if direct[x ^ (1 << k)] < direct[x]
            ]
            if out:
                best = min(direct[out])
                kernel[group] = kernel[[y for y in out if direct[y] == best]].mean(
                    axis=0
                )
            else:
                kernel[group, sinks.index(int(group.min()))] = 1
        np.testing.assert_allclose(kernel.sum(axis=1), 1)
        assert comp[-1 - sinks[0]] == comp[sinks[1]]
        np.testing.assert_allclose(kernel, kernel[::-1, ::-1], atol=1e-14)
        print(
            seed,
            direct.min(),
            len(set(part.strict_labels)),
            sorted(Counter(labels).values()),
            mismatch,
        )
        if seed == 0:
            q = config["quantum"]
            p = abs(evolve(direct, **q)) ** 2
            fine = abs(evolve(direct, **dict(q, steps=2 * q["steps"]))) ** 2
            np.testing.assert_allclose(p, p[::-1], atol=1e-13, rtol=0)
            print("split masses", p @ kernel)
            print("raw ground probability", p[direct == direct.min()].sum())
            print("edges", [(i, j, int(model.J[i, j])) for i, j in edges])
            print("volumes", Counter(labels.tolist()))
            print("masses", {i: float(part.masses(p)[i]) for i in labels.tolist()})
            print("TV", abs(p - fine).sum() / 2, abs(part.masses(p - fine)).sum() / 2)


if __name__ == "__main__":
    audit()
