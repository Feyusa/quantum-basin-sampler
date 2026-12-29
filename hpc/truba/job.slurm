#!/bin/bash
#SBATCH --job-name=qbasin-check
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=1
#SBATCH --mem=1G
#SBATCH --time=00:10:00
#SBATCH --no-requeue
set -euo pipefail
[[ -n ${SLURM_JOB_ID:-} ]] || { echo 'Submit with submit.sh.' >&2; exit 1; }
: "${QBasIn_SOURCE:?}" "${QBasIn_RESULTS:?}" "${QBasIn_ACTION:?}"
echo "Job=$SLURM_JOB_ID Nodes=$SLURM_JOB_NODELIST Started=$(date -u +%FT%TZ)"
runner="$QBasIn_SOURCE/hpc/truba/run.sh"
suite=hpc/truba/suite.py
results="$QBasIn_RESULTS"
[[ -z ${QBasIn_IMAGE:-} ]] || results=/results
case "$QBasIn_ACTION" in
    validate) srun --cpu-bind=cores bash "$runner" "$suite" validate --output "$results/validation-$SLURM_JOB_ID.json" ;;
    benchmark) srun --cpu-bind=cores bash "$runner" "$suite" benchmark --label "truba-${SLURM_JOB_PARTITION}-threads${QBasIn_THREADS:-1}" --output "$results/benchmark-$SLURM_JOB_ID.json" ;;
    plan) srun --cpu-bind=cores bash "$runner" -m qbasin.cli signed-plan --config "$QBasIn_CONFIG" --output "$results/campaign" ;;
    array)
        # Map array index to actual seed through config, rather than assuming equality.
        seed=$(bash "$runner" -c 'import json,sys; c=json.load(open(sys.argv[1])); print(c["disorder_seeds"][int(sys.argv[2])])' "$QBasIn_CONFIG" "$SLURM_ARRAY_TASK_ID")
        srun --cpu-bind=cores bash "$runner" -m qbasin.cli signed-run --config "$QBasIn_CONFIG" --output "$results/campaign" --only "$seed"
        ;;
    aggregate) srun --cpu-bind=cores bash "$runner" -m qbasin.cli signed-aggregate --output "$results/campaign" ;;
    *) echo 'Unknown action' >&2; exit 1 ;;
esac
echo "Finished=$(date -u +%FT%TZ)"
