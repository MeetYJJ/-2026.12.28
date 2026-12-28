CXX=g++
CXXFLAGS=-std=c++17 -O3 -Wall -Wextra -Wpedantic -ffp-contract=off
.PHONY: all
all: layer.so
layer.so: layer.cpp ../studio/brush.cpp
	$(CXX) $(CXXFLAGS) -fPIC -shared $< -o $@.tmp && mv $@.tmp $@
