# source this: project folder, Visual Studio compiler, Windows SDK, CMake, Ninja, Python
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"; W="$(cygpath -m "$ROOT")"; w() { cygpath -w "$1"; }
VC=$(ls -d /c/Program\ Files*/Microsoft\ Visual\ Studio/*/*/VC/Tools/MSVC/* 2>/dev/null | sort -V | tail -1); [ -n "$VC" ] || { echo "Visual Studio with the C++ tools was not found"; exit 1; }
VSROOT="${VC%/VC/Tools/*}"; K="/c/Program Files (x86)/Windows Kits/10"; V=$(basename "$(ls -d "$K"/Include/10.* | sort -V | tail -1)")
CM="$VSROOT/Common7/IDE/CommonExtensions/Microsoft/CMake"; NINJA="$CM/Ninja/ninja"; [ -x "$NINJA" ] || NINJA="$CM/Ninja/ninja.exe"
export INCLUDE="$(w "$VC/include");$(for x in ucrt um shared winrt cppwinrt; do printf '%s;' "$(w "$K/Include/$V/$x")"; done)" LIB="$(w "$VC/lib/x64");$(w "$K/Lib/$V/ucrt/x64");$(w "$K/Lib/$V/um/x64")"
export PATH="$VC/bin/Hostx64/x64:$K/bin/$V/x64:$CM/CMake/bin:$CM/Ninja:$PATH" WINKIT_BIN="$(w "$K/bin/$V/x64")"
PY=${PYTHON:-python}; JOBS=${JOBS:-$(nproc)}
