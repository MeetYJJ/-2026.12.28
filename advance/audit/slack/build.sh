#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/../.."
sha256sum --quiet -c manifests/{slack-plan,corridor}.lock
/usr/bin/python3 audit/slack/widen.py
p=audit/slack/trace
g++ -std=c++17 -O3 -ffp-contract=off -Wall -Wextra -Wpedantic -Wno-class-memaccess -DEIGEN_DONT_PARALLELIZE \
 -Iarchive/YLD01/corridor -Iarchive/CUR03/look -Iarchive/CUR02/sight -Iarchive/STOP01/stop \
 -Iarchive/CUR01/curve/overlay -Iarchive/F01/baseline -Iarchive/WAC01/workarc \
 -I/usr/include/eigen3 -I/usr/include/jsoncpp "$p.cpp" -o "$p.tmp" -ljsoncpp
mv "$p.tmp" "$p"
sha256sum "$p"

