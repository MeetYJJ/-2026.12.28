ARC=../../archive/CUR01/curve/overlay
CXXFLAGS=-std=c++17 -O3 -ffp-contract=off -Wall -Wextra -Wpedantic -Wno-class-memaccess -I$(ARC) -I../../archive/F01/baseline -I/usr/include/eigen3 -I/usr/include/jsoncpp -DEIGEN_DONT_PARALLELIZE
analyze: analyze.cpp $(wildcard $(ARC)/*.hpp)
	g++ $(CXXFLAGS) $< -ljsoncpp -o $@

