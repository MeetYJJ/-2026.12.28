#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/../.."
sha256sum --quiet -c manifests/proximity-plan.lock
sha256sum --quiet -c manifests/area.lock
store=review/proximity-build
if [ "$#" -gt 0 ];then store="$1"; fi
case $store in review/proximity-*) ;; *) echo "输出必须在 review/proximity-* 下" >&2; exit 2;; esac
mkdir -p "$store"
sed '/^struct Audit {/,$d' audit/arc_guard.cpp >"$store/geometry.hh"
flags=(-std=c++17 -O3 -ffp-contract=off -Wall -Wextra -Wpedantic -Wno-class-memaccess
 -I/usr/include/eigen3 -I/usr/include/jsoncpp -DEIGEN_DONT_PARALLELIZE)
g++ "${flags[@]}" -I"$store" audit/proximity/measure.cpp -ljsoncpp -o "$store/measure"
g++ "${flags[@]}" -Iarchive/CLR01/area -Iarchive/WAC01/workarc -Iarchive/CUR03/look -Iarchive/CUR02/sight \
 -Iarchive/STOP01/stop -Iarchive/CUR01/curve/overlay -Iarchive/F01/baseline audit/proximity/choose.cpp -ljsoncpp -o "$store/choose"
sha256sum "$store"/{measure,choose,geometry.hh}
