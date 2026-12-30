#!/bin/bash
# tools/ci/tool.sh <target>
# Builds the tool of this tree for a target, from
# the kept compiler that tools/ci/kept.sh unpacked
# in out/ci/kept/, or that KEPT names. The kept rule
# and its fixed point are cli/scripts/bootstrap.sh's.
# A target that is not the machine's default, as
# glibc, takes two builds more: the tool for that
# target must build itself to the same bytes. The
# tool is out/ci/sndl, .exe on Windows. Run from the
# root.
set -euo pipefail
T=$1
case "$T" in windows-*) EXE=.exe ;; *) EXE="" ;; esac
D=$(pwd)/out/ci
KEPT=${KEPT:-$(ls -d "$D"/kept/*-*)}
HOST=$(python3 tools/ci/host.py 2>/dev/null || python tools/ci/host.py)
# the machine's target is the one host.py names,
# not what the shell's uname says
SNDL_HOST=$HOST sh cli/scripts/bootstrap.sh "$KEPT" "$D/sndl$EXE"
[ "$T" = "$HOST" ] && exit 0
export SNDL_CONFIG="" SNDL_CACHE_DIR=$D/cache
SNDL_HOME=$(pwd)
export SNDL_HOME
# one name in two folders, as in bootstrap.sh
mkdir -p "$D/gen"
"$D/sndl$EXE" build --target "$T" -o "$D/gen/a/sndl$EXE" cli
# with no cache, so the new tool makes every object
"$D/gen/a/sndl$EXE" build --no-cache --target "$T" -o "$D/gen/b/sndl$EXE" cli
if ! cmp "$D/gen/a/sndl$EXE" "$D/gen/b/sndl$EXE"; then
  echo "tool: the one for $T builds other bytes" >&2
  exit 1
fi
echo "tool: the one for $T builds itself to the same bytes"
cp "$D/gen/a/sndl$EXE" "$D/sndl$EXE"
