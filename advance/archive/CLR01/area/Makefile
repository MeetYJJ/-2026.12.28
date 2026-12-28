include ../archive/WAC01/workarc/Makefile
.DEFAULT_GOAL:=area
.PHONY: area
area: generator controller probe
generator: generator.cpp ../archive/CUR01/curve/generator.cpp $(wildcard $(ARC)/*.hpp)
	$(CXX) $(CXXFLAGS) $(COMMON) $< -o $@ $(LDLIBS)
controller.cpp solve.hpp: assemble.py ../archive/CUR01/curve/overlay/bounds.hpp ../archive/WAC01/workarc/sim.cpp
	/usr/bin/python3 assemble.py
controller: controller.cpp solve.hpp margin.hpp $(wildcard $(ARC)/*.hpp)
	$(CXX) $(CXXFLAGS) $(COMMON) -I../archive/WAC01/workarc $< -o $@ $(LDLIBS)
probe: probe.cpp margin.hpp $(wildcard $(ARC)/*.hpp)
	$(CXX) $(CXXFLAGS) $(COMMON) $< -o $@ $(LDLIBS)

