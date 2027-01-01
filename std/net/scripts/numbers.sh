#!/bin/sh
# std/net/scripts/numbers.sh
# Checks the numbers of the sockets against the
# headers of each system, which `zig cc` carries:
# ZIG names it, `zig` when it is left out. Run from
# the root.
set -e
ZIG=${ZIG:-zig}
D=std/net/scripts
T=$(mktemp -d)
one() {
  $ZIG cc -target "$1" -c "$D/numbers_$2.c" -o "$T/$1.o"
  echo "ok   $1"
}
for t in x86_64-linux-musl aarch64-linux-musl \
    x86_64-linux-gnu aarch64-linux-gnu; do
  one $t linux
done
one aarch64-macos macos
one x86_64-windows-gnu windows
one aarch64-windows-gnu windows
rm -rf "$T"
