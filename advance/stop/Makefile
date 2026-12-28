CXX=g++
F=../archive/F01
A=../archive/ARC01/continuum/build
COMMON=-I$(F)/baseline -I/usr/include/eigen3 -I/usr/include/jsoncpp -DEIGEN_DONT_PARALLELIZE
CXXFLAGS=-std=c++17 -O3 -ffp-contract=off -Wall -Wextra -Wpedantic -Wno-class-memaccess
LDLIBS=-ljsoncpp
.PHONY: all
all: rigid arc check
rigid: main.cpp cover.hpp $(wildcard $(F)/src/*.hpp)
	$(CXX) $(CXXFLAGS) -I$(F)/src $(COMMON) $< $(LDLIBS) -o $@
arc: main.cpp cover.hpp $(wildcard $(A)/*.hpp)
	$(CXX) $(CXXFLAGS) -I$(A) $(COMMON) $< $(LDLIBS) -o $@
check: check.cpp cover.hpp $(wildcard $(A)/*.hpp)
	$(CXX) $(CXXFLAGS) -I$(A) $(COMMON) $< $(LDLIBS) -o $@
