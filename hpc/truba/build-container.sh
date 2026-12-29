#!/bin/bash
set -euo pipefail
# Call from hpc/truba. Build on a compute node or local machine with Apptainer.
if [[ -d /arf && -z ${SLURM_JOB_ID:-} ]]; then
    echo 'Acquire an interactive debug compute allocation before building.' >&2
    exit 1
fi
target=${1:?Usage: bash build-container.sh /absolute/path/to/new-image.sif}
[[ $target = /* && ! -e $target && ! -e $target.sha256 ]] || { echo 'Choose a new absolute image filename.' >&2; exit 1; }
command -v apptainer >/dev/null
build_tmp=$(mktemp -d /tmp/qbasin-build.XXXXXXXX)
export APPTAINER_CACHEDIR="$build_tmp/cache" APPTAINER_TMPDIR="$build_tmp/tmp" TMPDIR="$build_tmp/tmp"
mkdir -p "$APPTAINER_CACHEDIR" "$APPTAINER_TMPDIR" "$(dirname "$target")"
# No automatic deletion: preserve build files for diagnosis and user-directed cleanup.
echo "Build workspace: $build_tmp"
apptainer build --fakeroot "$target" qbasin.def
sha256sum "$target" > "$target.sha256"
apptainer exec --cleanenv "$target" python -m pip freeze --all > "$target.freeze.txt"
echo 'Archive the built SIF: the Docker base tag is mutable; future rebuilds can differ.'
