include ../archive/WAC01/workarc/Makefile
.DEFAULT_GOAL:=generator
generator: generator.cpp ../archive/CUR01/curve/generator.cpp $(wildcard $(ARC)/*.hpp)
	$(CXX) $(CXXFLAGS) $(COMMON) $< -o $@ $(LDLIBS)

