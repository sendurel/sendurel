#!/bin/sh
# compiler/eval/scripts/check-cases.sh
# Runs each `// run: <fn> [args] => <text>` line
# of the cases under tests/cases/ with the tool
# and compares the first line it prints with the
# text. Prints one line of totals. Run from the
# root of the repository, after
#   out/p9/sndl build -o out/p3/eval \
#     compiler/eval/tools/main.sndl
M=${MAIN:-out/p3/eval}
n=0; same=0; diff=0
for f in compiler/eval/tests/cases/*.sndft; do
  grep '^// run: ' "$f" | sed 's|^// run: ||' > /tmp/eval-runs.$$
  while IFS= read -r line; do
    call=${line%% => *}
    want=${line#* => }
    fn=${call%% *}
    args=""
    [ "$fn" != "$call" ] && args=${call#* }
    n=$((n + 1))
    # shellcheck disable=SC2086
    got=$(timeout 20 "$M" sndft "$f" --fn "$fn" $args 2>&1 | head -1)
    if [ "$got" = "$want" ]; then
      same=$((same + 1))
    else
      diff=$((diff + 1))
      echo "DIFFERENT $f: $call"
      echo "  want: $want"
      echo "  got:  $got"
    fi
  done < /tmp/eval-runs.$$
done
rm -f /tmp/eval-runs.$$
echo "cases: $n runs, $same the same, $diff different"
[ $diff -eq 0 ]
