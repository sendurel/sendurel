#!/bin/bash
# dist/release/try-archive.sh <archive> <target>
# Unpacks a release archive in a folder with a space
# in its name and uses it as a new user does, with no
# variable set: the files are there, a first package
# is made, built from ready-built objects, run and
# tested, a program that owes a notice gets it, and
# nothing is written into the toolchain. The target
# must be one this machine runs. Needs bash and
# python3. Run from the root.
set -uo pipefail
PY=$(command -v python3 || command -v python)
A=$1 T=$2
case "$T" in windows-*) EXE=.exe ;; *) EXE="" ;; esac
W=$(mktemp -d)
trap 'rm -rf "$W"' EXIT
bad=0
check() { # <what> <command...>
  local what=$1; shift
  if "$@" > "$W/log" 2>&1; then echo "pass  $what"
  else bad=1; echo "FAIL  $what"; sed 's/^/      /' "$W/log"; fi
}
mkdir "$W/a folder"
check "it unpacks" "$PY" dist/release/unpack.py "$A" "$W/a folder"
H=$(ls -d "$W/a folder"/sendurel-*)
Q=$H/bin/sndl$EXE
state() { (cd "$H" && find . -type f | sort | while read -r f; do cksum "$f"; done); }
state > "$W/before"
check "a notice of each other project" sh -c \
  'for w in musl compiler-rt std/math std/text runtime; do
     grep -q "^$w" "$1/THIRD-PARTY-NOTICES" || exit 1; done' - "$H"
unset SNDL_HOME SNDL_MUSL SNDL_OUT SNDL_NOT_BUILT
export SNDL_CONFIG="" SNDL_CACHE_DIR=$W/cache
cd "$W" || exit 1
check "sndl new" "$Q" new acme/hello
cd hello || exit 1
"$Q" build --verbose --target "$T" > "$W/build" 2>&1
cat "$W/build"
check "the first build takes the ready-built objects" \
  grep -q "the runtime's forms ready-built" "$W/build"
check "its own objects are the only ones it makes" \
  grep -Eq "^[0-9]+ modules: [12] made" "$W/build"
says() { [ "$("$@" 2>/dev/null | tr -d '\r')" = Hello ]; }
check "the program runs" says "out/bin/hello$EXE"
check "sndl run" says "$Q" run --target "$T"
check "sndl test" "$Q" test --target "$T"
N=out/bin/hello$EXE.notices.txt
check "the notices of the runtime" grep -q "^sndl/runtime" "$N"
case "$T" in
  *-musl) check "the notice of musl" grep -q "^musl 1" "$N" ;;
  *) check "no notice of musl" sh -c '! grep -q "^musl" "$1"' - "$N" ;;
esac
check "no notice of a package it does not use" \
  sh -c '! grep -q "^std/math" "$1"' - "$N"
cat > trig.sndl <<'X'
import std/math

fn main() =
  print("{math.exp(0.0)}")
X
check "a program with std/math" "$Q" build --target "$T" trig.sndl
check "carries its notice" \
  grep -q "David Schultz" "out/bin/trig$EXE.notices.txt"
# an extra, when the archive has one
E=$(cd "$H" && ls -d ext/*/ 2>/dev/null | head -1)
E=${E%/}
if [ -n "$E" ]; then
  cd "$W/hello" || exit 1
  check "sndl add of $E" "$Q" add "$E"
  check "a program with a line for $E builds" "$Q" build --target "$T"
  check "the lockfile is not written for it" sh -c '! [ -e package.lock ]'
fi
state > "$W/after"
check "the toolchain is as it was" cmp "$W/before" "$W/after"
exit $bad
