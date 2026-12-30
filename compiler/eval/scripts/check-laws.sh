#!/bin/sh
# compiler/eval/scripts/check-laws.sh
# Runs `test` on the package
# compiler/eval/tests/laws.d, whose givens keep and
# break laws, and compares what it prints with its
# expected.txt. The program is the
# tool of sndl.eval (out/p3/eval), or the `sndl` tool
# named by SNDL: both print the same blocks, and the
# headings and the counts by file are left out.
# Run from the root.
set -u
D=compiler/eval/tests/laws.d
OUT=${OUT:-out/p3/laws.txt}
mkdir -p "$(dirname "$OUT")"
if [ -n "${SNDL:-}" ]; then
  "$SNDL" test $D > "$OUT.all" 2>&1
else
  ./out/p3/eval test $D > "$OUT.all" 2>&1
fi
# only a compiled program says where a block failed
grep -v -e '^== ' -e '^all: ' -e '^  at ' "$OUT.all" > "$OUT"
if [ "${1:-}" = "--update" ]; then
  cp "$OUT" $D/expected.txt
  exit 0
fi
if diff "$D/expected.txt" "$OUT"; then
  echo "laws: the same"
else
  echo "laws: different"
  exit 1
fi
