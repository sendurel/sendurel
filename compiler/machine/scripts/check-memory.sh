#!/bin/sh
# compiler/machine/scripts/check-memory.sh
# The program compiler/machine/tests/memory/full.sndl
# under a cap of its address space, at many caps:
# where the memory ends decides which code asks for
# the last of it. Each run must end with the bug
# "out of memory", its trace and code 101, and not
# by a signal. Linux only. MACHINE names the
# compiler (default out/p6/machine). Run from the
# root. The program is not in native.d, since a
# script with no cap would let it take some hundred
# megabytes.
M=${MACHINE:-out/p6/machine}
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
runs=0
bad=0
"$M" build -o "$tmp/full" compiler/machine/tests/memory/full.sndl || exit 1
for cap in 20 25 30 35 40 45 50 55 60 61 62 63 64 65 70 80 90 100; do
  runs=$((runs + 1))
  (ulimit -c 0; ulimit -v $((cap * 1024))
    exec "$tmp/full") > "$tmp/out" 2> "$tmp/err"
  r=$?
  [ $r = 101 ] && grep -q '^bug: out of memory$' "$tmp/err" &&
    grep -q '^  at .* in main$' "$tmp/err" && continue
  bad=$((bad + 1))
  echo "at $cap MB: exit $r"
  head -3 "$tmp/err" | sed 's/^/    /'
done
echo "memory: $runs runs, $((runs - bad)) as expected, $bad not"
[ $bad = 0 ]
