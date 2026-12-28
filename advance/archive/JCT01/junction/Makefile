include ../archive/WAC01/workarc/Makefile
.DEFAULT_GOAL:=junction
.PHONY: junction
junction: generator steer probe
generator: generator.cpp ../archive/CUR01/curve/generator.cpp $(wildcard $(ARC)/*.hpp)
	$(CXX) $(CXXFLAGS) $(COMMON) $< -o $@ $(LDLIBS)


edition/linear.hpp: assemble.py $(wildcard $(ARC)/*.hpp)
	/usr/bin/python3 assemble.py
steer: steer.cpp transfer.hpp edition/linear.hpp
	$(CXX) $(CXXFLAGS) -Iedition $(COMMON) $< -o $@ $(LDLIBS)
probe: probe.cpp edition/linear.hpp
	$(CXX) $(CXXFLAGS) -Iedition $(COMMON) $< -o $@ $(LDLIBS)

