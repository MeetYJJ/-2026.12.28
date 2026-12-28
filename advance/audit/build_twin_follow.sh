#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
sha256sum --quiet -c manifests/final-inputs.lock
g++ -std=c++17 -O3 -ffp-contract=off -Wall -Wextra -Wpedantic -Wno-class-memaccess \
 -DEIGEN_DONT_PARALLELIZE -I/usr/include/eigen3 -I/usr/include/jsoncpp \
 -Iarchive/F01/src -Iarchive/F01/baseline audit/twin_follow.cpp -ljsoncpp -o audit/twin_follow

