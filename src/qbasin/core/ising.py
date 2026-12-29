"""Units-neutral signed Ising model. Pair coefficients are counted once."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from qbasin.landscape import IsingLandscape


@dataclass(frozen=True)
class SignedIsing:
    J: np.ndarray
    h: np.ndarray

    def __post_init__(self):
        J, h = (
            np.array(self.J, dtype=float, copy=True),
            np.array(self.h, dtype=float, copy=True),
        )
        if h.ndim != 1 or J.ndim != 2 or J.shape != (h.size, h.size) or not h.size:
            raise ValueError("J must be NxN and h length N")
        if not np.all(np.isfinite(J)) or not np.all(np.isfinite(h)):
            raise ValueError("coefficients must be finite")
        if not np.allclose(J, J.T) or not np.allclose(np.diag(J), 0):
            raise ValueError(
                "J must be symmetric with zero diagonal; upper triangle is counted once"
            )
        J.setflags(write=False)
        h.setflags(write=False)
        object.__setattr__(self, "J", J)
        object.__setattr__(self, "h", h)

    @classmethod
    def gaussian(
        cls,
        n: int,
        *,
        seed: int = 0,
        mean: float = 0,
        std: float = 1,
        sk_normalization: bool = True,
    ):
        if n < 2 or std <= 0:
            raise ValueError("n>=2 and std>0 required")
        rng = np.random.default_rng(seed)
        upper = np.triu(rng.normal(mean, std, (n, n)), 1)
        J = upper + upper.T
        if sk_normalization:
            J /= np.sqrt(n)
        return cls(J, np.zeros(n))

    def energy(self, spins):
        spins = np.asarray(spins)
        if spins.shape != self.h.shape or np.any(abs(spins) != 1):
            raise ValueError("spins must be length-N +/-1")
        return float(0.5 * spins @ self.J @ spins + self.h @ spins)

    def occupation_model(self):
        """Return (landscape, constant): E_Ising = E_occupation + constant."""
        return (
            IsingLandscape(
                4 * self.J,
                2 * self.J.sum(axis=1) - 2 * self.h,
                tuple(f"q{i}" for i in range(len(self.h))),
            ),
            float(np.triu(self.J, 1).sum() - self.h.sum()),
        )

    def gauge(self, signs):
        signs = np.asarray(signs)
        if signs.shape != self.h.shape or np.any(abs(signs) != 1):
            raise ValueError("gauge must be length-N +/-1")
        return SignedIsing(self.J * np.outer(signs, signs), self.h * signs)
