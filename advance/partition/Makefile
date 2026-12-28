CXX = g++
CPPFLAGS = -I../src -I../baseline -I/usr/include/eigen3 -I/usr/include/jsoncpp -DEIGEN_DONT_PARALLELIZE
CXXFLAGS = -std=c++17 -O3 -ffp-contract=off -Wall -Wextra -Wpedantic -Wno-class-memaccess
LDLIBS = -ljsoncpp
sim: sim.cpp audit.hpp $(wildcard ../src/*.hpp) $(wildcard ../baseline/*.hpp)
	$(CXX) $(CPPFLAGS) $(CXXFLAGS) $< $(LDLIBS) -o $@
audit.hpp: structure.py ../src/engine.hpp ../opening/first.cpp
	/usr/bin/python3 structure.py
