"""Assign distinct disorder instances to single-thread SLURM tasks without MPI."""
import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from qbasin.experiments.signed import run_campaign

p = argparse.ArgumentParser()
p.add_argument("--config", required=True)
p.add_argument("--output", required=True)
p.add_argument("--rank", type=int, required=True)
p.add_argument("--workers", type=int, required=True)
a = p.parse_args()
seeds = json.loads(Path(a.config).read_text())["disorder_seeds"]
if not 0 <= a.rank < a.workers or len(seeds) < a.workers:
    p.error("require valid rank and at least one disorder instance per allocated worker")
for seed in seeds[a.rank::a.workers]:
    run_campaign(Path(a.config), a.output, only=seed)
