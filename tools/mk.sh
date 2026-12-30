#!/bin/bash
# mk.sh: builds the Windows version (build/turok_recomp.exe); its object files are used again for the Xbox
source "$(dirname "$0")/../tools/env.sh"; 
cd "$ROOT"; [ -f build/build.ninja ] || cmake -G Ninja -DCMAKE_BUILD_TYPE=Release -S base -B build > cmake.log 2>&1 || { tail -20 cmake.log; exit 1; }
ninja -C build -j $JOBS turok_recomp > build.log 2>&1; r=$?; grep -E 'error|FAILED' build.log | cut -c1-240 | head -20; tail -1 build.log | cut -c1-150; exit $r
