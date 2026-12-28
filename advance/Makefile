CXX = g++
CPPFLAGS = -Isrc -Ibaseline -I/usr/include/eigen3 -I/usr/include/jsoncpp -DEIGEN_DONT_PARALLELIZE
CXXFLAGS = -std=c++17 -O3 -ffp-contract=off -Wall -Wextra -Wpedantic -Wno-class-memaccess
LDLIBS = -ljsoncpp
HEADERS = $(wildcard src/*.hpp) $(wildcard baseline/*.hpp)
.PHONY: all check
all: bin/test_core bin/generate bin/sim bin/test_cloud bin/test_lp bin/ood bin/counter bin/challenge bin/impact bin/rim_probe bin/unfiltered
bin/%: src/%.cpp $(HEADERS)
	mkdir -p bin
	$(CXX) $(CPPFLAGS) $(CXXFLAGS) $< $(LDLIBS) -o $@
bin/test_%: tests/%.cpp $(HEADERS)
	mkdir -p bin
	$(CXX) $(CPPFLAGS) $(CXXFLAGS) $< $(LDLIBS) -o $@
check: all
	bin/test_core
	bin/test_cloud

