include ../archive/WAC01/workarc/Makefile
.DEFAULT_GOAL:=transit
.PHONY: transit
FLAGS=$(CXXFLAGS) -I. -I../archive/JCT01/junction/edition $(COMMON)
transit: evidence
evidence: evidence.cpp section.hpp
	$(CXX) $(FLAGS) $< -o $@ $(LDLIBS)


edition/bank.hpp: assemble.py $(wildcard ../archive/JCT01/junction/edition/*.hpp)
	/usr/bin/python3 assemble.py
steer: steer.cpp strategy.hpp section.hpp edition/bank.hpp
	$(CXX) -Iedition $(FLAGS) $< -o $@ $(LDLIBS)
transit: steer

