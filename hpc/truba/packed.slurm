#!/bin/bash
#SBATCH --job-name=qbasin-ensemble
#SBATCH --partition=orfoz
#SBATCH --nodes=1
#SBATCH --ntasks=56
#SBATCH --cpus-per-task=1
#SBATCH --mem-per-cpu=1G
#SBATCH --time=00:30:00
#SBATCH --no-requeue
set -euo pipefail
: "${QBasIn_SOURCE:?}" "${QBasIn_RESULTS:?}" "${QBasIn_CONFIG:?}"
[[ -n ${SLURM_JOB_ID:-} ]] || exit 1
export QBasIn_THREADS=1
# signed-plan must have succeeded with exactly the same source and environment.
[[ -f $QBasIn_RESULTS/campaign/manifest.json ]] || { echo 'Run signed-plan first.' >&2; exit 1; }
# Each srun rank receives distinct seeds; no MPI library or distributed Hamiltonian.
srun --cpu-bind=cores bash -c '
    result_path="$QBasIn_RESULTS/campaign"
    [[ -z ${QBasIn_IMAGE:-} ]] || result_path=/results/campaign
    exec bash "$QBasIn_SOURCE/hpc/truba/run.sh" hpc/truba/packed-worker.py \
        --config "$QBasIn_CONFIG" --output "$result_path" \
        --rank "$SLURM_PROCID" --workers "$SLURM_NTASKS"
'
