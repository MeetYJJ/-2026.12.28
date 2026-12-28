CXX=g++
F=../archive/F01
C=../archive/CUR01/curve/overlay
CPPFLAGS=-I$(F)/baseline -I/usr/include/eigen3 -I/usr/include/jsoncpp -DEIGEN_DONT_PARALLELIZE
CXXFLAGS=-std=c++17 -O3 -Wall -Wextra -Wno-class-memaccess -ffp-contract=off -Wpedantic
.PHONY: all
all: rigid arc
rigid: first.cpp $(wildcard $(F)/src/*.hpp)
	$(CXX) $(CXXFLAGS) $(CPPFLAGS) -I$(F)/src first.cpp -ljsoncpp -o $@
arc: first.cpp $(wildcard $(C)/*.hpp)
	$(CXX) $(CXXFLAGS) $(CPPFLAGS) -I$(C) first.cpp -ljsoncpp -o $@

