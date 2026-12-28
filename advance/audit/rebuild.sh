#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
/usr/bin/python3 scripts/freeze.py --verify F01
sha256sum --quiet -c manifests/final-inputs.lock
folder=review/build
mkdir -p "$folder"
for name in generate sim; do
    flag=(-std=c++17 -O3 -ffp-contract=off -DEIGEN_DONT_PARALLELIZE -Iarchive/F01/src -Iarchive/F01/baseline -I/usr/include/eigen3 -I/usr/include/jsoncpp)
    g++ "${flag[@]}" "archive/F01/src/$name.cpp" -ljsoncpp -o "$folder/$name.new"
    mv "$folder/$name.new" "$folder/$name"
    sha256sum "$folder/$name" "archive/F01/bin/$name"
    if command -v objcopy >/dev/null; then
        objcopy --strip-all "$folder/$name" "$folder/$name.no_symbols"
        objcopy --strip-all "archive/F01/bin/$name" "$folder/$name.ref_no_symbols"
        sha256sum "$folder/$name"{.no_symbols,.ref_no_symbols}
        if cmp -s "$folder/$name"{.no_symbols,.ref_no_symbols}; then
            echo "IDENTICAL $name after removing symbol table"
        else
            echo "TOOLCHAIN DIFF $name even after removing symbol table, check outputs"
        fi
    fi
done
