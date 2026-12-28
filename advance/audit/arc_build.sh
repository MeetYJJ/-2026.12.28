#!/bin/bash
cd "$(dirname "$0")/.."
set -e
g++ -std=c++17 -O3 -ffp-contract=off -Wpedantic -Wall -Wextra -Wno-class-memaccess -I/usr/include/eigen3 -I/usr/include/jsoncpp -DEIGEN_DONT_PARALLELIZE audit/arc_guard.cpp -ljsoncpp -o audit/arc_guard
