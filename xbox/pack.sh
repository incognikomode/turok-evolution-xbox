#!/bin/bash
# pack.sh <version>: the app as a signed package (contains recompiled game code: own console only, never to be shared)
set -e; source "$(dirname "$0")/../tools/env.sh"; cd "$ROOT/xbox"; CRT="$(ls -d "$VSROOT"/VC/Redist/MSVC/*/onecore/x64/Microsoft.VC*.CRT | sort -V | tail -1)"
for f in vcruntime140 vcruntime140_1 msvcp140 msvcp140_atomic_wait; do cp -u "$CRT/$f.dll" pkg/; done
mkdir -p pkg/shaders; cp -u shaders/*.bin pkg/shaders/ 2>/dev/null || true; rm -f pkg/App.exp pkg/App.lib; cp AppxManifest.xml ../LICENSE pkg/; W="$(cygpath -w $PWD)"; pwsh -NoProfile -File package.ps1 "$W\\pkg" "$W\\out\\turok.msix" $1; ls -la out/turok.msix
