#!/bin/bash
# Only completed confirmations are read. This script has no retry or wait loop.
set -euo pipefail
cd "$(dirname "$0")/.."
workers="$1"
shift
export PYTHONPATH=scripts PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
sha256sum --quiet -c manifests/pool-plan.lock
sha256sum --quiet -c manifests/pool-code.lock
for batch in "$@"; do
    case "$batch" in
        curve_test|workarc_test|curve_cross|curve_room|curve_area|curve_plane|curve_fov) ;;
        *) echo 'unknown batch' >&2;exit 2;;
    esac
    label="analysis/pool/$batch.csv.gz"
    if [ -f "$label.done" ]; then
        sha256sum --quiet -c "$label.done"
        echo "RECEIPT $batch"
        continue
    fi
    test -s "analysis/results/$batch/trace.json"
    /usr/bin/python3 -u audit/pool_runs.py run "$workers" "$batch"
    sha256sum "$label" "data/$batch/index.json" "analysis/results/$batch/trace.json" manifests/pool-code.lock >"$label.temp"
    mv -- "$label.temp" "$label.done"
done

