include ../archive/WAC01/workarc/Makefile
.DEFAULT_GOAL:=sweep
.PHONY: sweep
sweep: generator pilot test verify
cut.inc: assemble.py ../archive/CLR01/area/generator.cpp $(wildcard ../transit/edition/*.hpp)
	/usr/bin/python3 assemble.py
generator: generator.cpp cut.inc ../archive/RLY01/relay/geometry.inc ../archive/CUR01/curve/generator.cpp
	$(CXX) $(CXXFLAGS) $(COMMON) $< -o $@ $(LDLIBS)
SGOPTIONS=-Iedition -I../archive/WAC01/workarc $(COMMON)
pilot test: %: %.cpp cut.inc controller.hpp envelope.hpp ../relay/mixed.hpp ../transit/strategy.hpp ../transit/section.hpp ../corridor/gate.hpp ../sil/sweepview.hpp ../sil/cones.hpp
	$(CXX) $(CXXFLAGS) $(SGOPTIONS) $< -o $@ $(LDLIBS)

verify: verify.cpp ../relay/mixed.hpp ../transit/strategy.hpp ../transit/section.hpp
	$(CXX) $(CXXFLAGS) -I../transit/edition -I../archive/WAC01/workarc $(COMMON) $< -o $@ $(LDLIBS)
