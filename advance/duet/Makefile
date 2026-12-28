include ../archive/WAC01/workarc/Makefile
.DEFAULT_GOAL:=duet
.PHONY: duet
duet: choose fixture
choose fixture: %: %.cpp duet.hpp ../archive/YLD01/corridor/gate.hpp $(wildcard $(ARC)/*.hpp)
	$(CXX) $(CXXFLAGS) $(COMMON) -I../archive/YLD01/corridor -I../archive/WAC01/workarc $< -o $@ $(LDLIBS)
