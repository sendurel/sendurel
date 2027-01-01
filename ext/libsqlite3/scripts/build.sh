#!/bin/sh
# ext/libsqlite3/scripts/build.sh <target>...
# Builds the static library of the package for each
# target named, as `linux-x64-musl`, into
# native/<target>/libsqlite3.a. S names the folder
# with sqlite3.c, the one file of SQLite's
# "amalgamation" of the version in package.toml;
# SQLITE3_SHA256 in this file is its sha256. CC_<target>,
# with `_` for `-`, names another C compiler than
# the usual one of the list below. README.md says
# what the switches do.
set -eu
cd "$(dirname "$0")/.."
: "${S:?S names the folder with sqlite3.c}"
SQLITE3_SHA256=d16663a4682aed21b2e595c68d94758b94c1efba655636093cf18f12b4c1df5a
GOT=$(sha256sum "$S/sqlite3.c" | cut -d' ' -f1)
if [ "$GOT" != "$SQLITE3_SHA256" ]; then
  echo "build: $S/sqlite3.c is not SQLite 3.55.0" >&2
  exit 1
fi
F="-O2 -fPIC -w -DSQLITE_THREADSAFE=1 -DSQLITE_DQS=0"
F="$F -DSQLITE_OMIT_LOAD_EXTENSION -DSQLITE_OMIT_DEPRECATED"
F="$F -DSQLITE_OMIT_SHARED_CACHE -DSQLITE_DEFAULT_MEMSTATUS=0"
F="$F -DSQLITE_LIKE_DOESNT_MATCH_BLOBS -DSQLITE_ENABLE_RTREE"
F="$F -DSQLITE_USE_URI=1"
for T in "$@"; do
  case "$T" in
    linux-x64-musl) C=musl-gcc ;;
    linux-x64-glibc) C=gcc ;;
    linux-arm64-musl) C=aarch64-linux-musl-gcc ;;
    linux-arm64-glibc) C=aarch64-linux-gnu-gcc ;;
    windows-x64) C=x86_64-w64-mingw32-gcc ;;
    windows-arm64) C=aarch64-w64-mingw32-gcc ;;
    *) echo "build: no target $T" >&2; exit 1 ;;
  esac
  eval "C=\${CC_$(echo "$T" | tr - _):-$C}"
  echo "build: $T"
  mkdir -p "native/$T"
  O=$(mktemp -d)
  $C $F -c -o "$O/sqlite3.o" "$S/sqlite3.c"
  rm -f "native/$T/libsqlite3.a"
  ar rcs "native/$T/libsqlite3.a" "$O/sqlite3.o"
  rm -rf "$O"
done
