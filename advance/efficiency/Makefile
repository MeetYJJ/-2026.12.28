CXX = g++
BASE = ../archive/F01
HEADERS = $(wildcard $(BASE)/src/*.hpp) $(wildcard $(BASE)/baseline/*.hpp)
CPPFLAGS = -I../inverse -I$(BASE)/src -I$(BASE)/baseline -I/usr/include/eigen3 -I/usr/include/jsoncpp -DEIGEN_DONT_PARALLELIZE
CXXFLAGS = -std=c++17 -O3 -ffp-contract=off -Wall -Wextra -Wpedantic -Wno-class-memaccess
LDLIBS = -ljsoncpp
all: count unique
count: count.cpp ../inverse/solver.hpp $(HEADERS)
	$(CXX) $(CPPFLAGS) $(CXXFLAGS) $< $(LDLIBS) -o $@
count.cpp: assemble.py ../inverse/poses.cpp
	/usr/bin/python3 assemble.py
unique: unique.cpp $(HEADERS)
	$(CXX) $(CPPFLAGS) $(CXXFLAGS) $< $(LDLIBS) -o $@
