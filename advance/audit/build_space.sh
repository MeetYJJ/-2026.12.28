#!/bin/bash
set -eu
cd "$(dirname "$0")/.."
g++ -std=c++17 -O3 -ffp-contract=off -Wpedantic -Wall -Wextra -Wno-class-memaccess \
 -Iarchive/F01/src -Iarchive/F01/baseline -I/usr/include/eigen3 -I/usr/include/jsoncpp \
 -DEIGEN_DONT_PARALLELIZE audit/certify_space.cpp -ljsoncpp -o audit/certify_space
