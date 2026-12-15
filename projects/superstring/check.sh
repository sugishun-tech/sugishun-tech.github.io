#!/bin/bash
set -eu
mkdir -p build
for test in check check_pants check_quintic; do
 g++ -std=c++17 -O3 "$test.cpp" -o "build/$test"
 "build/$test"
done
