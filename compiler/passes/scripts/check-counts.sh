#!/bin/sh
# compiler/passes/scripts/check-counts.sh
# Runs the pass `counts` and its rule over the
# programs of compiler/machine/tests/native.d with
# the tool of sndl.passes, and prints one line
# per program the rule finds something in,
# then the totals. A program with `// build: fails`
# is left out. Run from the root, after
#   out/p9/sndl build -o out/p7/passes \
#     compiler/passes/tools/main.sndl
T=${PASSES:-out/p7/passes}
export T
out=$(grep -L '^// build: fails$' compiler/machine/tests/native.d/*.sndl |
  xargs -P "${JOBS:-4}" -I{} sh -c '"$T" counts --no-pos "$1" \
    > /dev/null 2>&1; echo "$? $1"' sh {} | sort -k 2)
count() { printf '%s\n' "$out" | grep -c "$1"; }
total=$(count .)
clean=$(count '^0 ')
found=$(count '^1 ')
crashed=$((total - clean - found))
printf '%s\n' "$out" | sed -e '/^0 /d' -e 's/^1 /found: /' \
  -e 's/^[0-9][0-9]* /crashed: /'
echo "counts: $total programs, $clean clean," \
  "$found with findings, $crashed crashed"
[ $total -gt 0 ] && [ $found -eq 0 ] && [ $crashed -eq 0 ]
