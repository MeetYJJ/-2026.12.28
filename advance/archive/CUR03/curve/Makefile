CXX=g++
ARC=../archive/ARC01/continuum/build
OLD=../archive/F01
COMMON=-I$(OLD)/baseline -I/usr/include/eigen3 -I/usr/include/jsoncpp -DEIGEN_DONT_PARALLELIZE
CXXFLAGS=-std=c++17 -O3 -ffp-contract=off -Wall -Wextra -Wpedantic -Wno-class-memaccess
LDLIBS=-ljsoncpp
.PHONY: all
all: generator
generator: generator.cpp $(ARC)/world.hpp $(ARC)/model.hpp
	$(CXX) $(CXXFLAGS) -I$(ARC) $(COMMON) $< $(LDLIBS) -o $@


all: select
overlay/assembled: assemble.py $(wildcard *.hpp) $(wildcard $(ARC)/*.hpp)
	/usr/bin/python3 assemble.py
	touch $@
select: overlay/assembled
	$(CXX) $(CXXFLAGS) -Ioverlay $(COMMON) overlay/select.cpp $(LDLIBS) -o $@

