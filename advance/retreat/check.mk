include ../hull/current.mk
appear: appear.cpp $(wildcard $(ARC)/*.hpp)
	$(CXX) $(CXXFLAGS) $(COMMON) $< $(LDLIBS) -o $@
