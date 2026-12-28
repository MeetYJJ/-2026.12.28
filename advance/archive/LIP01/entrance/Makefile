CXX = g++
CPPFLAGS = -I../archive/F01/src -I../archive/F01/baseline -I/usr/include/eigen3 -I/usr/include/jsoncpp -DEIGEN_DONT_PARALLELIZE
CXXFLAGS = -std=c++17 -O3 -ffp-contract=off -Wall -Wextra -Wpedantic -Wno-class-memaccess
LDLIBS = -ljsoncpp
sim: sim.cpp strategy.hpp ../audit/twin_follow.cpp $(wildcard ../archive/F01/src/*.hpp) $(wildcard ../archive/F01/baseline/*.hpp)
	$(CXX) $(CPPFLAGS) $(CXXFLAGS) $< $(LDLIBS) -o $@

