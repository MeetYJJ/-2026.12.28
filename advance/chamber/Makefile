CXX = g++
BASE = ../archive/F01
HEADERS = $(wildcard $(BASE)/src/*.hpp) $(wildcard $(BASE)/baseline/*.hpp)
CPPFLAGS = -I. -I$(BASE)/src -I$(BASE)/baseline -I/usr/include/eigen3 -I/usr/include/jsoncpp -DEIGEN_DONT_PARALLELIZE
CXXFLAGS = -std=c++17 -O3 -ffp-contract=off -Wall -Wextra -Wpedantic -Wno-class-memaccess
LDLIBS = -ljsoncpp
all: test sim
test: test.cpp aperture.hpp $(HEADERS)
	$(CXX) $(CPPFLAGS) $(CXXFLAGS) $< $(LDLIBS) -o $@
sim: sim.cpp engine.hpp aperture.hpp $(HEADERS)
	$(CXX) $(CPPFLAGS) $(CXXFLAGS) $< $(LDLIBS) -o $@
sim.cpp: assemble.py $(BASE)/src/engine.hpp $(BASE)/src/sim.cpp
	/usr/bin/python3 assemble.py
engine.hpp: sim.cpp
