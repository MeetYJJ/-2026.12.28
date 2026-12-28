CXX = g++
BASE = ../archive/F01
CPPFLAGS = -Ibuild -I$(BASE)/baseline -I/usr/include/eigen3 -I/usr/include/jsoncpp -DEIGEN_DONT_PARALLELIZE
CXXFLAGS = -std=c++17 -O3 -ffp-contract=off -Wall -Wextra -Wpedantic -Wno-class-memaccess
LDLIBS = -ljsoncpp
.PHONY: all check
all: pcc unit
build/ready: assemble.py $(wildcard *.inc) $(wildcard $(BASE)/src/*.hpp) $(wildcard $(BASE)/baseline/*.hpp)
	/usr/bin/python3 assemble.py
	touch $@
pcc: build/ready
	$(CXX) $(CPPFLAGS) $(CXXFLAGS) build/pcc.cpp $(LDLIBS) -o $@
unit: unit.cpp build/ready
	$(CXX) $(CPPFLAGS) $(CXXFLAGS) unit.cpp $(LDLIBS) -o $@
check: all
	cd .. && continuum/unit

