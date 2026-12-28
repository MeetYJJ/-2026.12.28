CXX=g++
P=../archive/CUR03
COMMON=-I$(P)/look -I$(P)/sight -I$(P)/curve/overlay -I../archive/F01/baseline -I/usr/include/eigen3 -I/usr/include/jsoncpp -DEIGEN_DONT_PARALLELIZE
CXXFLAGS=-std=c++17 -O3 -ffp-contract=off -Wall -Wextra -Wpedantic -Wno-class-memaccess
LDLIBS=-ljsoncpp
.PHONY: all
all: generator sim
.refresh: assemble.py $(P)/look/dual.hpp $(P)/curve/generator.cpp $(P)/look/sim.cpp
	/usr/bin/python3 assemble.py
	touch $@
generator: .refresh
	$(CXX) $(CXXFLAGS) $(COMMON) generator.cpp $(LDLIBS) -o $@
sim: .refresh gate.hpp
	$(CXX) $(CXXFLAGS) $(COMMON) sim.cpp $(LDLIBS) -o $@

