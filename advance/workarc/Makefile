CXX=g++
ARC=../archive/CUR01/curve/overlay
OLD=../archive/F01
COMMON=-I../archive/CUR03/look -I../archive/CUR02/sight -I../archive/STOP01/stop -I$(ARC) -I$(OLD)/baseline -I/usr/include/eigen3 -I/usr/include/jsoncpp -DEIGEN_DONT_PARALLELIZE
CXXFLAGS=-std=c++17 -O3 -ffp-contract=off -Wall -Wextra -Wpedantic -Wno-class-memaccess
LDLIBS=-ljsoncpp
.PHONY: all
all: sim trial
arcwork.hpp field.inc: assemble.py
	/usr/bin/python3 assemble.py
sim: sim.cpp driver.hpp differential.hpp arcwork.hpp field.inc
	$(CXX) $(CXXFLAGS) $(COMMON) $< -o $@ $(LDLIBS)
trial: trial.cpp differential.hpp arcwork.hpp
	$(CXX) $(CXXFLAGS) $(COMMON) $< -o $@ $(LDLIBS)

