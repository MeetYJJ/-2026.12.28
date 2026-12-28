#!/bin/bash
set -eu
cd "$(dirname "$0")/../.."
base=archive/MRY01
sha256sum --quiet -c manifests/retain.lock
sha256sum --quiet -c manifests/memory-points-plan.lock
target=audit/sources/resolve
g++ -std=c++17 -O3 -ffp-contract=off -Wall -Wextra -Wpedantic -Wno-class-memaccess -DEIGEN_DONT_PARALLELIZE \
    -I$base/memstudy/edition -Iarchive/CUR03/look -Iarchive/CUR02/sight \
    -Iarchive/STOP01/stop -Iarchive/CUR01/curve/overlay -Iarchive/F01/baseline \
    -I/usr/include/eigen3 -I/usr/include/jsoncpp "$target.cpp" -o "$target.tmp" -ljsoncpp
mv "$target.tmp" "$target"
sha256sum "$target"

