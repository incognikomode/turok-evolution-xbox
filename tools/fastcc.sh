#!/bin/bash
# fastcc.sh: compiles fast/*.c, links build/turok_fast.exe (the PC program with them)
source "$(dirname "$0")/../tools/env.sh"; cd "$ROOT"; export MSYS2_ARG_CONV_EXCL='*'; mkdir -p fastobj
S="$(cygpath -w "$ROOT/base")"; X="$S\\xboxrecomp"
new=(); for f in fast/recomp_0*.c; do o=fastobj/$(basename $f).obj; [ $o -nt $f ] || new+=($f); done
if [ ${#new[@]} -gt 0 ]; then
 printf '%s\n' "${new[@]}" | xargs -P $JOBS -I{} sh -c 'cl /nologo /c /DNOMINMAX /DWIN32_LEAN_AND_MEAN /DXBOXRECOMP_HOST_RENDERER=1 "/I$1\src\recomp\gen" "/I$1\src" "/I$1\src\recomp" "/I$2\include" "/I$2\src\kernel" "/I$2\src" "/I$2\src\config" "/I$2\src\d3d" /O2 /Ob2 /DNDEBUG /MD /bigobj /w /we4013 ${FASTFLAGS} {} "/Fofastobj/$(basename {}).obj"' _ "$S" "$X" > fastobj/cl.log 2>&1; grep -E 'error' fastobj/cl.log | cut -c1-200 | sort | uniq -c | sort -rn | head -${1:-12}; fi
cd build; ninja -t compdb -x > ../fastlink.json; $PY ../tools/linkargs.py
link /nologo @../fastlink.rsp > ../fastlink.log 2>&1; grep -E 'error|unresolved' ../fastlink.log | head -5 | cut -c1-200; ls -la turok_fast.exe
