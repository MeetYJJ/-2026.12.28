CXX=g++
CXXFLAGS=-std=c++17 -O3 -Wall -Wextra -Wpedantic -ffp-contract=off
.PHONY: all
all: brush.so
brush.so: brush.cpp
	$(CXX) $(CXXFLAGS) -fPIC -shared $< -o $@.tmp && mv $@.tmp $@

