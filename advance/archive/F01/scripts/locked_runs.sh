#!/bin/bash
# Batch-only replay. Summary and supplementary audit scripts are separate.
set -euo pipefail
cd "$(dirname "$0")/.."
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
sha256sum --status -c manifests/final-inputs.lock
procs=7
if [ "$#" -eq 0 ]; then
    set -- limiting confirm comparison stress foreign barrier removal variation
fi
for key in "$@"; do
    case "$key" in
        limiting|confirm|comparison|stress|foreign|barrier|removal|variation) ;;
        *) echo 'unknown batch' >&2; exit 2 ;;
    esac
    echo "$(date -u '+%FT%TZ') start $key"
    /usr/bin/python3 -u scripts/batch.py "config/$key.json" -j "$procs" >>"logs/$key.log" 2>&1
    /usr/bin/python3 -u scripts/metrics.py "$key" -j 4 >>"logs/$key-stats.txt" 2>&1
    /usr/bin/python3 -u scripts/inference.py "$key" >>"logs/$key-stats.txt" 2>&1
    if [ "$key" = comparison ] && [ -f analysis/confirm/summary.lock.json ]; then
        /usr/bin/python3 -u scripts/inference.py main >>logs/main-stats.txt 2>&1
    fi
    echo "$(date -u '+%FT%TZ') complete $key"
done

