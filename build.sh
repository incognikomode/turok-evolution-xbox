#!/bin/bash
# build.sh [version]: disc -> C -> Windows program -> Xbox app (xbox/out/turok.msix)
set -e; cd "$(dirname "$0")"; source tools/env.sh
[ -f lifted ] || { $PY base/scripts/build.py --game "$W/disc" --no-build > lift.log 2>&1 || { tail -20 lift.log; exit 1; }; $PY tools/postgen.py; touch lifted; }   # refuses any other version of the game
bash tools/mk.sh; $PY tools/fastgen.py base/src/recomp/gen fast; bash tools/fastcc.sh; [ -f build/turok_fast.exe ]
bash xbox/link.sh; [ -f xbox/pkg/App.exe ]; bash xbox/pack.sh ${1:-0.3.1.0}
echo "done: copy everything in disc to a folder TurokEvolution on the USB drive, install xbox/out/turok.msix through the Xbox Device Portal"
