#!/bin/sh
# cli/scripts/bootstrap.sh <kept> [out]
# Builds the sndl tool from a kept one, with no
# other compiler. <kept> is the unpacked kept
# archive: std/ and the runtime, and the tool,
# the one file in bin/, whatever its name. A
# checkout with a tool does too: KEPT_TOOL names
# the tool then.
#   1  the kept tool, with its own library and
#      runtime, builds the compiler of this tree
#   2  that compiler builds the tool, with this
#      tree's library and runtime
#   3  the tool builds itself, twice; both must
#      have the same bytes
# So the source under compiler/ uses only what the
# kept library has. docs/internals/07-kept-compiler.md has the
# rule. The tool goes to [out], out/p9/sndl when it
# is left out. When [out] ends in .exe, so does each
# program built on the way. Run from the root.
set -e
KEPT=${1:?usage: bootstrap.sh <kept> [out]}
OUT=${2:-out/p9/sndl}
case "$OUT" in *.exe) X=.exe ;; *) X= ;; esac
TOOL=${KEPT_TOOL:-$(ls "$KEPT"/bin/* 2> /dev/null | head -1)}
D=out/bootstrap
rm -rf $D
mkdir -p $D "$(dirname "$OUT")"
export SNDL_CONFIG= SNDL_CACHE_DIR=$(pwd)/$D/cache
unset SNDL_OUT SNDL_RUNTIME SNDL_LIBC
echo "1: the kept tool builds the compiler"
SNDL_HOME=$KEPT "$TOOL" build -o $D/compiler$X \
  compiler/machine/tools/main.sndl
echo "2: that compiler builds the tool"
# the compiler builds for Linux x64 when no
# target is named, so the machine's own is
# named: SNDL_HOST, as tools/ci/host.py takes
# it, else what uname says
H=${SNDL_HOST:-}
if [ -z "$H" ]; then
  case "$(uname -s)" in
    Darwin) H=macos ;;
    Linux) H=linux ;;
    *) H=windows ;;
  esac
  # on Windows on ARM64 the shell may be an x64
  # program, and then uname names x86_64: MSYSTEM
  # names the machine there
  case "$(uname -m):${MSYSTEM:-}" in
    arm64:* | aarch64:* | *:*ARM64) H=$H-arm64 ;;
    *) H=$H-x64 ;;
  esac
fi
H=${H%-musl}
H=${H%-glibc}
$D/compiler$X build --target "$H" -o $D/gen0$X cli
export SNDL_HOME=$(pwd)
echo "3: the tool builds itself"
# both under one name, in a folder each: the
# signature of a macOS program holds its name
$D/gen0$X build -o $D/gen1/sndl$X cli
$D/gen1/sndl$X build -o $D/gen2/sndl$X cli
if ! cmp -s $D/gen1/sndl$X $D/gen2/sndl$X; then
  echo "bootstrap: gen1 and gen2 differ"
  exit 1
fi
cp $D/gen2/sndl$X "$OUT"
echo "bootstrap: $OUT, $(wc -c < "$OUT") bytes"
