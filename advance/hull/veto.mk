include current.mk
mock: veto/sim.cpp veto/filter.hpp support.hpp fixed/choice.hpp $(wildcard $(ARC)/*.hpp)
	$(CXX) $(CXXFLAGS) -Ifixed $(COMMON) $< $(LDLIBS) -o $@
filtered: veto/sim.cpp veto/filter.hpp support.hpp new/choice.hpp $(wildcard $(ARC)/*.hpp)
	$(CXX) $(CXXFLAGS) -Inew $(COMMON) $< $(LDLIBS) -o $@

