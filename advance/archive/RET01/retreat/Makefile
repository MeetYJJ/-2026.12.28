include ../hull/current.mk
.DEFAULT_GOAL:=trial
trial: sim.cpp lift.hpp ../hull/new/choice.hpp ../hull/new/spacing.hpp ../hull/support.hpp $(wildcard $(ARC)/*.hpp)
	$(CXX) $(CXXFLAGS) $(COMMON) $< $(LDLIBS) -o $@
