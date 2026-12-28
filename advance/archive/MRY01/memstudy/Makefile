include ../archive/WAC01/workarc/Makefile
.DEFAULT_GOAL:=retain
BASE=../archive/TRN01/transit
edition/observed.hpp: assemble.py $(BASE)/strategy.hpp $(wildcard $(BASE)/edition/*.hpp) ../archive/CUR03/look/dual.hpp
	/usr/bin/python3 assemble.py
retain: $(BASE)/steer.cpp edition/observed.hpp
	$(CXX) $(CXXFLAGS) -Iedition -I. $(COMMON) $< -o $@ $(LDLIBS)

