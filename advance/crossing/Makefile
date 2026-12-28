include ../archive/WAC01/workarc/Makefile
.DEFAULT_GOAL:=cross
cross: sim.cpp order.hpp $(wildcard ../archive/WAC01/workarc/*.hpp) $(wildcard $(ARC)/*.hpp)
	$(CXX) $(CXXFLAGS) $(COMMON) -I../archive/WAC01/workarc sim.cpp -o $@ $(LDLIBS) -lcrypto
