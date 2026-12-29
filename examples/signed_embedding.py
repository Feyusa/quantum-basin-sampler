"""Generate or load dense signed J and export an abstract embedding audit."""

import argparse
from pathlib import Path

from qbasin.embedding import (
    SignedIsing,
    auxiliary_graph,
    minimum_negative_gauge,
    repulsive_gauge,
    verify_auxiliary_graph,
)
from qbasin.io import read_json, write_json

p = argparse.ArgumentParser()
p.add_argument("--n", type=int, default=8)
p.add_argument("--seed", type=int, default=7)
p.add_argument(
    "--input", type=Path, help="JSON with J and h in rad/us, symmetric J, zero diagonal"
)
p.add_argument("--output", type=Path, required=True)
a = p.parse_args()
m = (
    SignedIsing(**read_json(a.input))
    if a.input
    else SignedIsing.gaussian(a.n, seed=a.seed)
)
g = minimum_negative_gauge(m) if len(m.h) <= 18 else None
e = auxiliary_graph(m, gauge=g)
report = {
    "convention": "sum_i<j J_ij*s_i*s_j + sum_i h_i*s_i; s=2*n-1",
    "J": m.J,
    "h": m.h,
    "seed": a.seed if not a.input else None,
    "gauge_optimized": g is not None,
    "all_positive_gauge_exists": repulsive_gauge(m) is not None,
    "encoding": e,
}
if e["physical_atoms"] <= 20:
    report["exhaustive_verification"] = verify_auxiliary_graph(m, e)
write_json(a.output, report)
print(
    f"{len(m.h)} logical spins -> {e['physical_atoms']} abstract atoms; hardware_ready=False"
)
