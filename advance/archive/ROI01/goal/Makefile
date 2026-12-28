CXX=g++
F=../archive/F01
COMMON=-I$(F)/baseline -I/usr/include/eigen3 -I/usr/include/jsoncpp -DEIGEN_DONT_PARALLELIZE
CXXFLAGS=-std=c++17 -O3 -ffp-contract=off -Wall -Wextra -Wpedantic -Wno-class-memaccess
LDLIBS=-ljsoncpp
.PHONY: all
all: rigid
rigid: main.cpp evaluate.hpp $(wildcard $(F)/src/*.hpp)
	$(CXX) $(CXXFLAGS) -I$(F)/src $(COMMON) $< $(LDLIBS) -o $@
