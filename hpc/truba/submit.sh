#!/bin/bash
set -euo pipefail
action=${1:?Usage: bash submit.sh validate|benchmark|plan|array|aggregate [sbatch options]}
shift
case "$action" in validate|benchmark|plan|array|aggregate) ;; *) exit 2 ;; esac
: "${QBasIn_ACCOUNT:?Verify the permitted SLURM account first}"
: "${QBasIn_SOURCE:?}" "${QBasIn_RESULTS:?}"
[[ $QBasIn_RESULTS == /arf/scratch/"$USER"/* ]] || { echo 'Set a run directory under /arf/scratch/$USER/.' >&2; exit 1; }
[[ -n ${QBasIn_IMAGE:-} || -n ${QBasIn_MODULE:-} ]] || { echo 'Select a built SIF or a verified central module.' >&2; exit 1; }
if [[ -n ${QBasIn_IMAGE:-} ]]; then [[ -f $QBasIn_IMAGE ]] || exit 1; fi
mkdir -p "$QBasIn_RESULTS/logs" "$QBasIn_RESULTS/checkpoints"
export QBasIn_ACTION="$action"
config_root="$QBasIn_SOURCE"
[[ -z ${QBasIn_IMAGE:-} ]] || config_root=/work
export QBasIn_CONFIG=${QBasIn_CONFIG:-$config_root/configs/signed_small.json}
# debug is for the inexpensive pilot only. Production queue policies must be checked live.
exec sbatch --account="$QBasIn_ACCOUNT" --partition="${QBasIn_PARTITION:-debug}" \
    --chdir="$QBasIn_RESULTS" \
    --output="$QBasIn_RESULTS/logs/%x-%A_%a.out" --error="$QBasIn_RESULTS/logs/%x-%A_%a.err" \
    "$@" "$QBasIn_SOURCE/hpc/truba/job.slurm"
