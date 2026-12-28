CXX = g++
CPPFLAGS = -I/usr/include/eigen3 -I/usr/include/jsoncpp -DEIGEN_DONT_PARALLELIZE
CXXFLAGS = -std=c++17 -O3 -ffp-contract=off -Wall -Wextra -Wpedantic -Wno-class-memaccess
LDLIBS = -ljsoncpp
guard: guard.cpp
	$(CXX) $(CPPFLAGS) $(CXXFLAGS) $< $(LDLIBS) -o $@
jacobian redundancy: %: %.cpp $(wildcard ../src/*.hpp) $(wildcard ../baseline/*.hpp)
	$(CXX) $(CPPFLAGS) -I../src -I../baseline $(CXXFLAGS) $< $(LDLIBS) -o $@

reach grid intervene pinned: %: %.cpp $(wildcard ../archive/F01/src/*.hpp) $(wildcard ../archive/F01/baseline/*.hpp)
	$(CXX) $(CPPFLAGS) -I../archive/F01/src -I../archive/F01/baseline $(CXXFLAGS) $< $(LDLIBS) -o $@

grid.cpp: grid_build.py grid_suffix.inc ../snapshot/poses.cpp
	/usr/bin/python3 grid_build.py
reach: ../snapshot/poses.cpp
