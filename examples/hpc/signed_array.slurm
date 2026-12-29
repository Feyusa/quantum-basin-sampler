#!/bin/bash
#SBATCH --job-name=qbasin-signed
#SBATCH --cpus-per-task=1
#SBATCH --mem=2G
#SBATCH --time=00:10:00
#SBATCH --array=0-15%4
#SBATCH --output=logs/signed-%A_%a.out
set -euo pipefail
# Supply account/partition on sbatch; verify availability with TRUBA.
# Submit from repository root after activating your environment, making logs/,
# and running signed-plan. This template matches signed_small.json seeds 0..15.
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MPLBACKEND=Agg
python -m qbasin.cli signed-run --config configs/signed_small.json \
  --output results/truba_signed --only "${SLURM_ARRAY_TASK_ID}"
# After the entire array finishes, run signed-aggregate once on a separate command.
