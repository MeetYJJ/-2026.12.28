CXX=g++
ARC=../archive/CUR01/curve/overlay
OLD=../archive/F01
COMMON=-I$(ARC) -I$(OLD)/baseline -I/usr/include/eigen3 -I/usr/include/jsoncpp -DEIGEN_DONT_PARALLELIZE
CXXFLAGS=-std=c++17 -O3 -ffp-contract=off -Wall -Wextra -Wpedantic -Wno-class-memaccess
LDLIBS=-ljsoncpp
.PHONY: all
all: solid
solid: fixed/sim.cpp support.hpp fixed/choice.hpp $(wildcard $(ARC)/*.hpp)
	$(CXX) $(CXXFLAGS) $(COMMON) $< $(LDLIBS) -o $@

