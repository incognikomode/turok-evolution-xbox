#!/bin/bash
# link.sh: links the PC build's own object files once more as an Xbox app
source "$(dirname "$0")/../tools/env.sh"; cd "$ROOT/xbox"; export MSYS2_ARG_CONV_EXCL='*'; mkdir -p out pkg; rm -f pkg/App.exe
cl /nologo /c /std:c++20 /O2 /EHsc /MD /utf-8 /bigobj /D_WIN32_WINNT=0x0A00 /DUNICODE /D_UNICODE app.cpp /Foout/app.obj > out/cl.log 2>&1 || { grep error out/cl.log | cut -c1-250 | head -20; exit 1; }
N=; for l in kernel32 user32 gdi32 advapi32 shell32 ole32 oleaut32 winmm version comdlg32 libcmt dbghelp psapi iphlpapi ws2_32 bcrypt mf mfplat mfreadwrite xinput xinput9_1_0 xaudio2 imm32 setupapi dinput8 winspool dxgi; do N="$N /nodefaultlib:$l.lib"; done
O=../build/CMakeFiles/turok_recomp.dir/src; B=../${LB:-build}/xboxrecomp
link /nologo /out:pkg/App.exe /pdb:out/App.pdb /map:out/App.map /debug /incremental:no ${LX:-/opt:ref} /subsystem:windows /entry:wWinMainCRTStartup /appcontainer $N out/app.obj $O/*.obj ../${FO:-fastobj}/*.obj $O/recomp/gen/recomp_[a-z]*.obj $B/src/*/*.lib $B/third_party/miniupnp/miniupnpc/libminiupnpc.lib WindowsApp.lib d3d11.lib d3dcompiler.lib dxguid.lib uuid.lib oldnames.lib /ignore:4217,4286,4049 > out/link.log 2>&1; r=$?
grep unresolved out/link.log | sed -E 's/.*external symbol ("[^"]*" )?\(?([^ )]+).*/\2/' | sort -u | tr '\n' ' '; grep error out/link.log | grep -v unresolved | cut -c1-220 | head; ls -la pkg/App.exe; exit $r
