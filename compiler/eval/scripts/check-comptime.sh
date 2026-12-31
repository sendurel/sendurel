#!/bin/sh
# compiler/eval/scripts/check-comptime.sh
# Runs `test` of the tool on each program under
# scripts/comptime/, a test block of which compile
# time refuses, and looks for each line `// error: <text>` of
# the program in what the tool writes. Prints one
# line of totals. Run from the root of the
# repository, after building out/p3/eval.
M=${MAIN:-out/p3/eval}
n=0; bad=0
for f in compiler/eval/scripts/comptime/*.sndl; do
  n=$((n + 1))
  out=$(timeout 120 "$M" test "$f" 2>&1)
  miss=0
  grep '^// error: ' "$f" | sed 's|^// error: ||' > /tmp/ct-want.$$
  while IFS= read -r want; do
    case "$out" in
      *"$want"*) ;;
      *) miss=1; printf '%s\n  missing: %s\n' "== $f" "$want" ;;
    esac
  done < /tmp/ct-want.$$
  rm -f /tmp/ct-want.$$
  if [ $miss -ne 0 ]; then
    bad=$((bad + 1))
    printf '%s\n' "$out" | sed 's/^/  /'
  fi
done
echo "comptime: $n files, $((n - bad)) as expected, $bad not"
[ $bad -eq 0 ]
