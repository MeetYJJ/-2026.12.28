CXX = g++
BASE = ../archive/F01
HEADERS = $(wildcard $(BASE)/src/*.hpp) $(wildcard $(BASE)/baseline/*.hpp)
CPPFLAGS = -I$(BASE)/src -I$(BASE)/baseline -I/usr/include/eigen3 -I/usr/include/jsoncpp -DEIGEN_DONT_PARALLELIZE
CXXFLAGS = -std=c++17 -O3 -ffp-contract=off -Wall -Wextra -Wpedantic -Wno-class-memaccess
LDLIBS = -ljsoncpp
poses: poses.cpp solver.hpp $(HEADERS)
	$(CXX) $(CPPFLAGS) $(CXXFLAGS) $< $(LDLIBS) -o $@

poses.cpp: assemble.py ../snapshot/poses.cpp
	/usr/bin/python3 assemble.py
