#!/bin/bash
# Drive the frozen scripts. The 17 supplemental methods in comparison
# contain no R2. R2 comes from confirm on exactly the same 6400 inputs.
set -euo pipefail
cd "$(dirname "$0")/.."
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
sha256sum --quiet -c manifests/final-inputs.lock
if [ "$#" -eq 0 ]; then
    set -- limiting confirm comparison stress foreign barrier removal variation
fi
for key in "$@"; do
    case "$key" in
        limiting|confirm|comparison|stress|foreign|barrier|removal|variation) ;;
        *) echo "未知批次 $key" >&2;exit 2 ;;
    esac
    report="analysis/results/$key/trace.json"
    case "$key" in
        limiting) report=analysis/results/limiting/margins.csv ;;
        comparison) report=analysis/results/main/trace.json ;;
        variation) report=analysis/results/variation/within.csv ;;
    esac
    if [ -e "analysis/$key/summary.lock.json" ] && [ -f "$report" ]; then
        /usr/bin/python3 - "$key" <<'CHECK'
import sys
from progress import status
from metrics import check_all,digest,read
name=sys.argv[1]
assert status(name,True)['state']=='有汇总'
cfg,rows=check_all(name)
assert all(digest(x['file'])==x['hash'] for x in rows)
print(name,'已核实',len(rows),'个分片，跳过已完成批次')
CHECK
        continue
    fi
    if [ "$key" = comparison ]; then
        echo "$(date -u '+%FT%TZ') start $key"
        /usr/bin/python3 -u scripts/batch.py config/comparison.json -j 7 >>logs/comparison.log 2>&1
        /usr/bin/python3 -u scripts/metrics.py comparison -j 4 >>logs/comparison-stats.txt 2>&1
        if [ ! -e analysis/confirm/summary.lock.json ]; then
            scripts/locked_runs.sh confirm
        fi
        /usr/bin/python3 -u scripts/inference.py main >>logs/main-stats.txt 2>&1
        echo "$(date -u '+%FT%TZ') complete $key (joint inference main)"
    else
        scripts/locked_runs.sh "$key"
    fi
done

