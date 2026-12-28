include veto.mk
CFILES=new/choice.hpp new/spacing.hpp
cycle: new/sim.cpp support.hpp $(CFILES) $(wildcard $(ARC)/*.hpp)
	$(CXX) $(CXXFLAGS) $(COMMON) $< $(LDLIBS) -o $@
filtered: new/spacing.hpp
circlecheck: circlecheck.cpp new/spacing.hpp
	$(CXX) $(CXXFLAGS) $< -o $@

