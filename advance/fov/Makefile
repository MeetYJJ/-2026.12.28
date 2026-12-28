include ../archive/CUR03/look/Makefile
.DEFAULT_GOAL:=fov
.PHONY: fov
fov: run
intervene.hpp: assemble.py ../archive/ASK01/matched/sim.cpp
	/usr/bin/python3 assemble.py
run: sim.cpp intervene.hpp ../archive/CUR03/look/dual.hpp
	$(CXX) $(CXXFLAGS) $(COMMON) $< $(LDLIBS) -o $@.tmp && mv $@.tmp $@

