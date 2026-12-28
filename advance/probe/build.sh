#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1
sha256sum --quiet -c snapshot/inputs.lock
(cd archive/F01 && sha256sum --quiet -c code.lock)
/usr/bin/python3 probe/assemble.py
g++ -Iprobe/derived/src -Iprobe/derived/baseline -I/usr/include/eigen3 -I/usr/include/jsoncpp -DEIGEN_DONT_PARALLELIZE -std=c++17 -O3 -ffp-contract=off -Wall -Wextra -Wpedantic -Wno-class-memaccess probe/derived/decisions.cpp -ljsoncpp -o probe/clocked
sha256sum probe/clocked

