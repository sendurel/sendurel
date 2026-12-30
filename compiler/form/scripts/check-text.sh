#!/bin/sh
# compiler/form/scripts/check-text.sh
# Reads and writes every case of tests/cases/
# with the tool, compares the bytes with the
# case, and runs the checker of the form on each.
# Prints one line of totals. Run from the root of
# the repository, after
#   out/p9/sndl build -o out/p3/form \
#     compiler/form/tools/main.sndl
M=${MAIN:-out/p3/form}
n=0; same=0; diff=0; ok=0; refused=0
tmp=$(mktemp -d)
for f in compiler/form/tests/cases/*.sndft; do
  n=$((n + 1))
  if "$M" print "$f" > "$tmp/out" 2> "$tmp/err" \
      && cmp -s "$f" "$tmp/out"; then
    same=$((same + 1))
  else
    diff=$((diff + 1))
    echo "DIFFERENT $f"
    cat "$tmp/err"
  fi
  if "$M" check "$f" 2> "$tmp/err"; then
    ok=$((ok + 1))
  else
    refused=$((refused + 1))
    echo "REFUSED $f"
    cat "$tmp/err"
  fi
done
rm -rf "$tmp"
echo "text: $n cases, $same the same, $diff different," \
  "$ok pass the checker, $refused refused"
[ $diff -eq 0 ] && [ $refused -eq 0 ]
