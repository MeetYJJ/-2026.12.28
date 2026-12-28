include ../archive/WAC01/workarc/Makefile
.DEFAULT_GOAL:=mixed
.PHONY: mixed
mixed: generator steer inspect
geometry.inc: assemble.py ../archive/JCT01/junction/generator.cpp ../archive/XFR01/external/generator.cpp
	/usr/bin/python3 assemble.py
generator: generator.cpp geometry.inc ../archive/CUR01/curve/generator.cpp
	$(CXX) $(CXXFLAGS) $(COMMON) $< -o $@ $(LDLIBS)
OPTIONS=-I../transit/edition -I../archive/WAC01/workarc $(COMMON)
steer inspect: %: %.cpp mixed.hpp ../transit/strategy.hpp ../transit/section.hpp ../corridor/gate.hpp $(wildcard ../transit/edition/*.hpp)
	$(CXX) $(CXXFLAGS) $(OPTIONS) $< -o $@ $(LDLIBS)

