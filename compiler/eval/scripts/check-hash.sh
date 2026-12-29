#!/bin/sh
# compiler/eval/scripts/check-hash.sh
# Runs the native cases of the keyed hash with
# the tool, under the seed each names on its
# `// env:` line, and compares what it prints
# with the case's .out: the interpreter's `hash`
# must give the numbers of native code. Prints one line
# of totals. Run from the root of the
# repository, after building out/p3/eval.
M=${MAIN:-out/p3/eval}
D=compiler/machine/tests/native.d
n=0; bad=0
for c in hash_seed hash_parts; do
  n=$((n + 1))
  env=$(sed -n 's|^// env: ||p' "$D/$c.sndl")
  # shellcheck disable=SC2086
  if ! env $env timeout 60 "$M" run "$D/$c.sndl" 2>&1 \
      | diff - "$D/$c.out" > /tmp/eval-hash.$$; then
    bad=$((bad + 1)); echo "== $c"; cat /tmp/eval-hash.$$
  fi
done
rm -f /tmp/eval-hash.$$
echo "hash: $n cases, $((n - bad)) the same, $bad differ"
[ $bad -eq 0 ]
