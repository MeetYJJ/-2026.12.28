CXXFLAGS=-std=c++17 -O3 -ffp-contract=off -Wpedantic -Wall -Wextra -Wno-class-memaccess -I/usr/include/eigen3 -I/usr/include/jsoncpp -DEIGEN_DONT_PARALLELIZE
guard: guard.cpp
	g++ $(CXXFLAGS) $< -ljsoncpp -o $@
guard.cpp: assemble.py method.inc ../arc_guard.cpp ../prove_arcs.py
	/usr/bin/python3 assemble.py

