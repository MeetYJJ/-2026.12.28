include current.mk
measure: measure.cpp support.hpp $(wildcard $(ARC)/*.hpp)
	$(CXX) $(CXXFLAGS) $(COMMON) $< $(LDLIBS) -o $@
