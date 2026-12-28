include ../archive/WAC01/workarc/Makefile
.DEFAULT_GOAL:=yieldstudy
.PHONY: yieldstudy
yieldstudy: choose fixture
choose fixture: %: %.cpp gate.hpp $(wildcard $(ARC)/*.hpp) ../archive/WAC01/workarc/driver.hpp
	$(CXX) $(CXXFLAGS) $(COMMON) -I../archive/WAC01/workarc $< -o $@ $(LDLIBS)
