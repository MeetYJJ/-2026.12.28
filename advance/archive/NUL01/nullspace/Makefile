CXX = g++
ARC=../archive/CUR01/curve/overlay
BASE=../archive/F01
CPPFLAGS=-I$(ARC) -I../archive/WAC01/workarc -I$(BASE)/baseline -I/usr/include/eigen3 -I/usr/include/jsoncpp -DEIGEN_DONT_PARALLELIZE
CXXFLAGS=-std=c++17 -O3 -ffp-contract=off -Wall -Wextra -Wpedantic -Wno-class-memaccess
LDLIBS=-ljsoncpp
single: single.cpp mechanism.hpp $(ARC)/model.hpp ../archive/WAC01/workarc/differential.hpp
	$(CXX) $(CXXFLAGS) $(CPPFLAGS) $< -o $@ $(LDLIBS)
single.cpp: assemble.py ../snapshot/poses.cpp
	/usr/bin/python3 assemble.py

