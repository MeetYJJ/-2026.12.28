#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
dir=review/curve_build
mkdir -p "$dir"
exec 3>"$dir/compile.lck"
flock -n 3
for key in F01 ARC01 CUR01 CUR02 CUR03; do
    /usr/bin/python3 scripts/freeze.py --verify "$key"
done
sha256sum --quiet -c manifests/look.lock
common=(-std=c++17 -O3 -ffp-contract=off -DEIGEN_DONT_PARALLELIZE -Iarchive/F01/baseline -I/usr/include/eigen3 -I/usr/include/jsoncpp)
for which in generator sim transfer; do
    case "$which" in
        generator)
            ref=archive/CUR01/curve/generator
            cpp=archive/CUR01/curve/generator.cpp
            inc=(-Iarchive/ARC01/continuum/build)
            ;;
        sim)
            ref=archive/CUR03/look/sim
            cpp=archive/CUR03/look/sim.cpp
            inc=(-Iarchive/CUR02/sight -Iarchive/CUR01/curve/overlay)
            ;;
        transfer)
            ref=archive/F01/bin/generate
            cpp=archive/F01/src/generate.cpp
            inc=(-Iarchive/F01/src)
            ;;
    esac
    g++ "${inc[@]}" "${common[@]}" "$cpp" -ljsoncpp -o "$dir/$which.new"
    mv "$dir/$which.new" "$dir/$which"
    sha256sum "$dir/$which" "$ref"
    if command -v objcopy >/dev/null; then
        objcopy --strip-all "$dir/$which" "$dir/$which.stripped"
        objcopy --strip-all "$ref" "$dir/$which.reference"
        if cmp -s "$dir/$which.stripped" "$dir/$which.reference"; then
            echo "MATCH stripped $which"
        else
            echo "Build differs. Replay will compare every requested state and score."
        fi
    fi
done
date -u

