#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
export PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=scripts OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
sha256sum --quiet -c manifests/final-inputs.lock
g++ -O3 -std=c++17 -Wall -Wextra -Wpedantic -fno-fast-math -ffp-contract=off audit/cable_hessian.cpp -o audit/cable_hessian
/usr/bin/python3 audit/proof.py
g++ -std=c++17 -O3 -ffp-contract=off -Wall -Wextra -Wpedantic -Wno-class-memaccess \
 -DEIGEN_DONT_PARALLELIZE -I/usr/include/eigen3 -I/usr/include/jsoncpp \
 -Iarchive/F01/src -Iarchive/F01/baseline audit/span_examples.cpp -ljsoncpp -o audit/span_examples
/usr/bin/python3 - <<'PY'
from common import *
data=json.loads(subprocess.check_output(['audit/span_examples']))
path=Path('analysis/mechanisms/span_examples.json')
if path.exists():assert read(path)==data
else:dump(path,data)
print('PASS net, total variation, direct error',data['net'],data['variation'],data['error'])
print('static cases',[(v['angle'],v['peak_mm'],v['result']) for v in data['uniform']])
print('slew',data['change']['peak_mm'],data['rejected'])
PY

