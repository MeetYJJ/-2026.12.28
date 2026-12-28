CXX=g++
ARC=../archive/CUR01/curve/overlay
F=../archive/F01
CPPFLAGS=-I$(ARC) -I$(F)/baseline -I/usr/include/eigen3 -I/usr/include/jsoncpp -DEIGEN_DONT_PARALLELIZE
CXXFLAGS=-std=c++17 -O3 -ffp-contract=off -Wall -Wextra -Wpedantic -Wno-class-memaccess
sim: sim.cpp section.hpp $(wildcard $(ARC)/*.hpp) $(wildcard $(F)/baseline/*.hpp)
	$(CXX) $(CXXFLAGS) $(CPPFLAGS) $< -ljsoncpp -o $@

