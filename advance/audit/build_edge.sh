#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
sha256sum -c --quiet manifests/final-inputs.lock
g++ -I/usr/include/eigen3 -I/usr/include/jsoncpp -DEIGEN_DONT_PARALLELIZE \
  -std=c++17 -O3 -ffp-contract=off -Wall -Wextra -Wpedantic -Wno-class-memaccess \
  -Iarchive/F01/src -Iarchive/F01/baseline audit/edge_probe.cpp -ljsoncpp -o audit/edge_probe

