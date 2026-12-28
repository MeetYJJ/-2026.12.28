include ../archive/WAC01/workarc/Makefile
.DEFAULT_GOAL:=sil
.PHONY: sil
sil: generator controller test
generator: generator.cpp ../archive/CUR01/curve/generator.cpp $(wildcard $(ARC)/*.hpp)
	$(CXX) $(CXXFLAGS) $(COMMON) $< -o $@ $(LDLIBS)
controller: controller.cpp cones.hpp sweepview.hpp $(wildcard $(ARC)/*.hpp)
	$(CXX) $(CXXFLAGS) $(COMMON) -I../archive/WAC01/workarc $< -o $@ $(LDLIBS)
test: test.cpp cones.hpp $(wildcard $(ARC)/*.hpp)
	$(CXX) $(CXXFLAGS) $(COMMON) $< -o $@ $(LDLIBS)

