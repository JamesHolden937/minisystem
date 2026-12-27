#!/bin/bash
# Builds logs/weather/weather, with the instruction set and float rules of our other game libraries.
set -e; cd "$(dirname "$(readlink -f "$0")")"; mkdir -p ../../logs/weather
clang++ -O3 -march=x86-64-v3 -ffast-math -fno-finite-math-only -fveclib=libmvec -std=c++17 -Wall -Wno-pass-failed "$@" -o ../../logs/weather/weather weather.cpp -lmvec -lm
