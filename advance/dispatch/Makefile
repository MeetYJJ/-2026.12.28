include ../archive/WAC01/workarc/Makefile
.DEFAULT_GOAL:=steer
FLAGS=$(CXXFLAGS) -I. -I../archive/TRN01/transit/edition $(COMMON)
strategy.hpp: assemble.py ../archive/TRN01/transit/strategy.hpp
	/usr/bin/python3 assemble.py
steer: steer.cpp strategy.hpp envelope.hpp
	$(CXX) $(FLAGS) $< -o $@.tmp $(LDLIBS) && mv $@.tmp $@

