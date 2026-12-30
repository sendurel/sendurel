#!/bin/bash
# ext/scripts/count.sh <package folder>...
# Builds each program in <package>/bench/ and
# counts the instructions of one run with
# valgrind. Prints a line for each: the file,
# the count in millions, the seconds of a plain
# run, and what the program printed.
# SNDL names the tool, else out/p9/sndl.
# Run from the root.
set -euo pipefail
SNDL=${SNDL:-out/p9/sndl}
export SNDL_HOME=${SNDL_HOME:-$(pwd)}
D=$(mktemp -d)
for P in "$@"; do
  for F in "$P"/bench/${ONLY:-}*.sndl; do
    N=$(basename "$F" .sndl)
    "$SNDL" build -o "$D/$N" "$F" > /dev/null
    S=$(date +%s.%N)
    OUT=$("$D/$N" | tr '\n' ' ')
    E=$(date +%s.%N)
    I=$(valgrind --tool=cachegrind --cache-sim=no \
      --cachegrind-out-file=/dev/null "$D/$N" 2>&1 \
      > /dev/null | awk '/I *refs:/ { gsub(",", "", $NF); print $NF }')
    awk -v f="$F" -v i="$I" -v s="$S" -v e="$E" -v o="$OUT" \
      'BEGIN { printf "%-40s %9.1f M  %6.2f s  %s\n", f, i / 1e6, e - s, o }'
  done
done
rm -rf "$D"
