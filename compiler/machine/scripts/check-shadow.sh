#!/bin/sh
# compiler/machine/scripts/check-shadow.sh [on]
# The shadow stack of Linux x64 (SEC 2). Says
# whether the kernel gives a program one here,
# by `/proc/<pid>/status` of a native case that
# waits for its input, and whether SNDL_SHADOW=0
# leaves it off. Then the native cases
# (check-native.sh) as they are and with
# SNDL_SHADOW=0, the tests of the language about
# effects, search and tasks, and the time of a few
# native cases both ways, the best of five runs. With `on`
# it fails where the kernel gives none, for a
# machine that is known to have it.
# MACHINE and PROGS as for check-native.sh:
# with PROGS=dir nothing is built, and the tests of
# the language are left out. shadow-run.c does the same
# for one program on a machine with no shadow stack. Run
# from the root.
M=${MACHINE:-out/p6/machine}
X=compiler/machine/tests/native.d
tmp=$(mktemp -d)
prog() {
  if [ -n "$PROGS" ]; then cp "$PROGS/$1" "$tmp/$1"
  else $M build -o "$tmp/$1" "$X/$1.sndl" > /dev/null 2> "$tmp/berr" || {
    echo "$1: does not build"; head -3 "$tmp/berr"; exit 1; }
  fi
}
# the features of a program that waits
state() {
  mkfifo "$tmp/in.$1"
  env $2 "$tmp/input_lines" < "$tmp/in.$1" > /dev/null 2>&1 &
  pid=$!
  exec 9> "$tmp/in.$1"
  sleep 1
  got=$(sed -n 's/^x86_Thread_features:[[:space:]]*//p' /proc/$pid/status)
  exec 9>&-
  wait $pid
  case "$got" in *shstk*) echo on ;; *) echo off ;; esac
}
prog input_lines
with=$(state a SNDL_LIVE=0)
without=$(state b SNDL_SHADOW=0)
echo "kernel $(uname -r), $(grep -m1 'model name' /proc/cpuinfo | cut -d: -f2 | sed 's/^ //')"
echo "shadow stack: $with; with SNDL_SHADOW=0: $without"
bad=0
[ "$without" = off ] || bad=1
if [ "$1" = on ] && [ "$with" != on ]; then
  echo "the kernel gives no shadow stack here"
  bad=1
fi
echo "the native cases:"
compiler/machine/scripts/check-native.sh | tail -12 > "$tmp/with"
cat "$tmp/with"
grep -q ', 0 not ' "$tmp/with" || bad=1
echo "the native cases with SNDL_SHADOW=0:"
SNDL_SHADOW=0 compiler/machine/scripts/check-native.sh | tail -12 > "$tmp/without"
cat "$tmp/without"
grep -q ', 0 not ' "$tmp/without" || bad=1
if [ -z "$PROGS" ]; then
  echo "the tests of the language:"
  for f in tests/lang/tests/effects/*.sndl tests/lang/tests/search/*.sndl \
      tests/lang/tests/concurrency/*.sndl; do
    [ -f "$f" ] || continue
    SNDL_RUN_OUT="$tmp/test" $M test "$f" > "$tmp/out" 2>&1 && continue
    echo "  $f fails:"
    tail -3 "$tmp/out"
    bad=1
  done
fi
# the best of five, in milliseconds
best() {
  python3 -c '
import os, subprocess, sys, time
env = dict(os.environ)
env["SNDL_SHADOW"] = sys.argv[1]
t = []
for i in range(5):
    a = time.time()
    subprocess.run(sys.argv[2:], env=env, stdout=subprocess.DEVNULL,
                   stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL)
    t.append(time.time() - a)
print("%d" % (min(t) * 1000))' "$@"
}
echo "time in ms, as it is and with SNDL_SHADOW=0:"
for job in "generators_long 3000" "search_branches" "tasks" "deep" \
    "segments" "handlers" "hostfs"; do
  set -- $job
  prog "$1"
  n=$1; shift
  echo "  $job: $(best 1 "$tmp/$n" "$@") $(best 0 "$tmp/$n" "$@")"
done
rm -rf "$tmp"
exit $bad
