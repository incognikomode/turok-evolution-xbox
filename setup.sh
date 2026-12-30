#!/bin/bash
# setup.sh <your Turok Evolution (USA) .iso>: fetches the open base, adds our changes, unpacks your own disc
set -e; source "$(dirname "$0")/tools/env.sh"; ISO="$1"; [ -f "$ISO" ] || { echo "usage: bash setup.sh <your Turok Evolution .iso>"; exit 1; }; ISO="$(cygpath -m "$(realpath "$ISO")")"; cd "$ROOT"
BASE=https://github.com/danfreitas97/turok-evolution-recomp; REV=3e5425b5f3b53b181d990db5a7b2309e28ec339d
if [ ! -f base/.patched ]; then
	[ -d base/.git ] || { mkdir -p base; git -C base init -q; git -C base remote add origin $BASE; }
	git -C base config core.autocrlf false; git -C base fetch -q --depth 1 origin $REV; git -C base checkout -q -f FETCH_HEAD; git -C base submodule update -q --init --recursive --depth 1
	git -C base apply --whitespace=nowarn ../port/base.patch; touch base/.patched
fi
$PY -m pip install -q -r tools/requirements.txt
[ -f disc/default.xbe ] || (cd base/xboxrecomp && $PY -m tools.xiso unpack "$ISO" -o "$W/disc")
echo "ready: now run  bash build.sh"
