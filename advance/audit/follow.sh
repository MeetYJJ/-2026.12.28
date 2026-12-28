#!/bin/bash
# Auxiliary checks for completed batches. Logs are append-only.
set -euo pipefail
cd "$(dirname "$0")/.."
export PYTHONPATH="$PWD/scripts" OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
sha256sum --quiet -c manifests/final-inputs.lock
if [ "$#" = 0 ]; then set -- stress foreign barrier removal;fi
for key in "$@"; do
    case "$key" in stress|foreign|barrier|removal) ;; *) exit 2 ;; esac
    echo "$(date -u '+%FT%TZ') start $key"
    /usr/bin/python3 -u scripts/diagnostics.py "$key" >>"logs/$key-extra.txt" 2>&1
    /usr/bin/python3 -u audit/check_guard.py "$key" >>"logs/$key-guard.txt" 2>&1
    if [ "$key" != removal ]; then
        /usr/bin/python3 -u audit/entry.py "$key" >>"logs/$key-entry.txt" 2>&1
        /usr/bin/python3 -u audit/depth.py "$key,R2,12" >>"logs/$key-depth.txt" 2>&1
    fi
    echo "$(date -u '+%FT%TZ') done $key"
done

