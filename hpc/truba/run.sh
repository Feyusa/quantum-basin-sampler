#!/bin/bash
set -euo pipefail
repo=${QBasIn_SOURCE:?Set QBasIn_SOURCE to the absolute repository path}
out=${QBasIn_RESULTS:?Set QBasIn_RESULTS to the absolute run output directory}
[[ $repo = /* && $out = /* ]] || { echo 'Use absolute source and result paths.' >&2; exit 1; }
mkdir -p "$out"
export OMP_NUM_THREADS=${QBasIn_THREADS:-1} OPENBLAS_NUM_THREADS=${QBasIn_THREADS:-1}
export MKL_NUM_THREADS=${QBasIn_THREADS:-1} NUMEXPR_NUM_THREADS=${QBasIn_THREADS:-1}
export OMP_DYNAMIC=FALSE MKL_DYNAMIC=FALSE PYTHONDONTWRITEBYTECODE=1 PYTHONNOUSERSITE=1 MPLBACKEND=Agg
export MPLCONFIGDIR=${TMPDIR:-/tmp}/qbasin-mpl-${SLURM_JOB_ID:-local}
if [[ -n ${QBasIn_IMAGE:-} ]]; then
    if [[ ${1:-} == *.py && $1 != /* ]]; then set -- "/work/$1" "${@:2}"; fi
    image_hash=$(sha256sum "$QBasIn_IMAGE" | cut -d ' ' -f 1)
    exec apptainer exec --cleanenv --no-home --bind "$repo:/work:ro" --bind "$out:/results" \
        --pwd /results --env "PYTHONPATH=/work/src,OMP_NUM_THREADS=$OMP_NUM_THREADS,OPENBLAS_NUM_THREADS=$OPENBLAS_NUM_THREADS,MKL_NUM_THREADS=$MKL_NUM_THREADS,NUMEXPR_NUM_THREADS=$NUMEXPR_NUM_THREADS,OMP_DYNAMIC=FALSE,MKL_DYNAMIC=FALSE,MPLCONFIGDIR=$MPLCONFIGDIR,QBasIn_IMAGE_SHA256=$image_hash" \
        "$QBasIn_IMAGE" python "$@"
fi
# Explicit alternate route using a verified central module. Never install under /arf.
if [[ -n ${QBasIn_MODULE:-} ]]; then
    module purge
    module load "$QBasIn_MODULE"
fi
export PYTHONPATH="$repo/src"
if [[ ${1:-} == *.py && $1 != /* ]]; then set -- "$repo/$1" "${@:2}"; fi
cd "$out"
exec "${QBasIn_PYTHON:-python3}" "$@"
