#!/bin/sh
# compiler/machine/scripts/check-growth.sh [name...]
# The programs of compiler/machine/tests/growth/,
# each a case of a change in place that once
# copied (the ports' "slow by more than a
# constant"). Each is built by the machine tool
# (out/p6/machine, or $MACHINE) and run at two
# sizes, n and 4n: `// n: N` in the file, else
# 100000. The time is the CPU time of the run
# (user and system), the least of three. In a
# straight line the ratio is near 4; a copy at
# each step makes it near 16. A ratio above
# $BOUND (default 6), or a run past $LIMIT
# seconds (default 30), fails. The output at
# size n must be `<name>.out` beside it. Ends
# with the totals. Run from the root.
M=${MACHINE:-out/p6/machine}
D=compiler/machine/tests/growth
BOUND=${BOUND:-6}
LIMIT=${LIMIT:-30}
tmp=$(mktemp -d)
only="$*"
pick() {
  [ -z "$only" ] && return 0
  for w in $only; do [ "$w" = "$1" ] && return 0; done
  return 1
}
# cpu <out> <limit> <cmd...>: the least CPU
# time of three runs, or "timeout"
cpu() {
  python3 -c '
import resource, subprocess, sys
best = None
for _ in range(3):
    before = resource.getrusage(resource.RUSAGE_CHILDREN)
    try:
        with open(sys.argv[1], "w") as out:
            subprocess.run(sys.argv[3:], stdout=out,
                           timeout=float(sys.argv[2]))
    except subprocess.TimeoutExpired:
        print("timeout"); sys.exit(0)
    after = resource.getrusage(resource.RUSAGE_CHILDREN)
    t = (after.ru_utime - before.ru_utime) + (after.ru_stime - before.ru_stime)
    best = t if best is None or t < best else best
print("%.3f" % best)' "$@"
}
total=0; passed=0; failed=0
printf '%-20s %9s %9s %9s %6s\n' program n "t(n)" "t(4n)" ratio
for f in $D/*.sndl; do
  name=$(basename "$f" .sndl)
  pick "$name" || continue
  total=$((total + 1))
  n=$(sed -n 's#^// n: \([0-9]*\)$#\1#p' "$f" | head -1)
  [ -z "$n" ] && n=100000
  n4=$((n * 4))
  if ! $M build -o "$tmp/$name" "$f" > "$tmp/build" 2>&1; then
    echo "$name: does not build"; head -5 "$tmp/build"
    failed=$((failed + 1)); continue
  fi
  t1=$(cpu "$tmp/out1" "$LIMIT" "$tmp/$name" "$n")
  t4=$(cpu "$tmp/out4" "$LIMIT" "$tmp/$name" "$n4")
  ok=1
  if [ -f "$D/$name.out" ] && ! cmp -s "$tmp/out1" "$D/$name.out"; then
    echo "$name: output differs from $name.out"; ok=0
  fi
  if [ "$t1" = timeout ] || [ "$t4" = timeout ]; then
    ratio=-; ok=0
  else
    ratio=$(awk -v a="$t1" -v b="$t4" \
      'BEGIN { if (a < 0.001) a = 0.001; printf "%.1f", b / a }')
    awk -v r="$ratio" -v m="$BOUND" 'BEGIN { exit !(r > m) }' && ok=0
  fi
  printf '%-20s %9s %9s %9s %6s\n' "$name" "$n" "$t1" "$t4" "$ratio"
  if [ $ok -eq 1 ]; then passed=$((passed + 1)); else failed=$((failed + 1)); fi
done
echo "$total programs, $passed in a straight line, $failed failed" \
  "(bound $BOUND)"
rm -rf "$tmp"
[ $failed -eq 0 ]
