#!/bin/bash
#SBATCH --job-name=qbasin-scaling
#SBATCH --partition=debug
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=2
#SBATCH --mem=2G
#SBATCH --time=00:05:00
#SBATCH --no-requeue
set -euo pipefail
: "${QBasIn_SOURCE:?}" "${QBasIn_RESULTS:?}"
export QBasIn_THREADS=1
result_path="$QBasIn_RESULTS"
[[ -z ${QBasIn_IMAGE:-} ]] || result_path=/results
runner="$QBasIn_SOURCE/hpc/truba/run.sh"
srun --cpu-bind=cores bash "$runner" hpc/truba/ensemble.py --workers 1 --output "$result_path/ensemble-one-$SLURM_JOB_ID.json"
srun --cpu-bind=cores bash "$runner" hpc/truba/ensemble.py --workers 2 --reference "$result_path/ensemble-one-$SLURM_JOB_ID.json" --output "$result_path/ensemble-two-$SLURM_JOB_ID.json"
