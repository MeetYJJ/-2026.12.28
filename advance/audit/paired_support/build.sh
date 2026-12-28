#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/../.."
cmp hull/support.hpp archive/HG02/hull/support.hpp
g++ -std=c++17 -O3 -ffp-contract=off -Wall -Wextra -Wpedantic -Wno-class-memaccess \
 -Iarchive/HG02/hull -Iarchive/CUR01/curve/overlay -Iarchive/F01/baseline -I/usr/include/eigen3 -I/usr/include/jsoncpp \
 -DEIGEN_DONT_PARALLELIZE audit/paired_support/compare.cpp -ljsoncpp -o audit/paired_support/compare
