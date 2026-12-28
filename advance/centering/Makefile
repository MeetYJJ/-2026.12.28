CXX=g++
ARC=../archive/CUR01/curve/overlay
OLD=../archive/F01
COMMON=-I$(OLD)/baseline -I/usr/include/eigen3 -I/usr/include/jsoncpp -DEIGEN_DONT_PARALLELIZE
CXXFLAGS=-std=c++17 -O3 -ffp-contract=off -Wall -Wextra -Wpedantic -Wno-class-memaccess
LDLIBS=-ljsoncpp
.PHONY: all
all: rigid pcc
rigid: sim.cpp guidance.hpp $(wildcard $(OLD)/src/*.hpp)
	$(CXX) $(CXXFLAGS) -I$(OLD)/src $(COMMON) $< $(LDLIBS) -o $@
pcc: sim.cpp guidance.hpp $(wildcard $(ARC)/*.hpp)
	$(CXX) $(CXXFLAGS) -I$(ARC) $(COMMON) $< $(LDLIBS) -o $@
