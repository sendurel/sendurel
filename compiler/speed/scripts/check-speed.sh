#!/bin/sh
# compiler/speed/scripts/check-speed.sh [--accept]
# Counts what the compiler does in four fixed jobs,
# and what a program it built does in a fifth,
# and fails when one takes more than 2 percent more
# instructions than the approved count, or more
# memory than its limit. With --accept the counts of
# this run become the approved ones: that is the
# whole update, and the files under
# compiler/speed/baselines/ are then committed.
#
# The compiler measured is the `sndl` tool of the
# working tree, built by itself. SNDL names a tool to
# start from, else out/p9/fp/gen2 of
# cli/scripts/fixed-point.sh. Valgrind counts the
# instructions. The compiler's jobs run side by side,
# for about five minutes, and then the program runs.
# Run from the root.
set -e
START=${SNDL:-out/p9/fp/gen2}
D=out/speed
P=compiler/speed
case "$1" in ""|--accept) ;; *)
  echo "usage: check-speed.sh [--accept]"; exit 2;; esac
command -v valgrind > /dev/null || {
  echo "speed: valgrind is not installed"; exit 2; }
[ -x "$START" ] || {
  echo "speed: $START is not there: name a sndl tool with SNDL"; exit 2; }
rm -rf $D/numbers $D/work $D/run
mkdir -p $D/numbers $D/work $D/run
# every path is from the root, so the counts do not
# depend on where the repository is
export SNDL_HOME=. SNDL_CONFIG= SNDL_HASH_SEED=1
# one thread: on several, the count moves by about
# 1 percent from run to run
export SNDL_BUILD_THREADS=1
unset SNDL_OUT SNDL_NOT_BUILT SNDL_LINKER

# the tool twice: the first is this source compiled by
# the tool given, the second by this source
for step in "$START $D/first" "$D/first $D/sndl"; do
  set -- "$1" $step
  echo "building $3"
  SNDL_CACHE_DIR=$D/cache "$2" build -o "$3" cli > $D/work/build.log 2>&1 || {
    cat $D/work/build.log; exit 1; }
done
T=$D/sndl

cp -r $P/data/program $D/run/program
cp $P/data/hello.sndl $D/run/hello.sndl
E=$D/run/edited
cp -r $D/run/program $E
# the caches a job starts from
SNDL_CACHE_DIR=$D/run/hello-cache $T build -o $D/run/warm $D/run/hello.sndl \
  > $D/work/warm.log 2>&1
cp -a $D/run/hello-cache $D/run/program-cache
SNDL_CACHE_DIR=$D/run/program-cache $T build -o $D/run/warm $E \
  >> $D/work/warm.log 2>&1
# the edit: one more line in the body of a function
python3 - $E/src/syntax/lexer.sndl << 'X'
import re, sys
s = open(sys.argv[1]).read()
new, n = re.subn(r"(\nfn [^\n]*=\n)(  )", r"\1  let edited = 1\n  let _ = edited\n\2", s, count=1)
assert n == 1, "no function to edit"
open(sys.argv[1], "w").write(new)
X

# job <name> <cache it starts from, or -> <args...>:
# once as it is, for its memory, then once counted
job() {
  n=$1; from=$2; shift 2
  for way in memory instructions; do
    c=$D/run/$n-$way
    mkdir -p $c
    if [ "$from" != - ]; then cp -a $D/run/$from $c/cache; fi
    if [ $way = memory ]; then
      SNDL_CACHE_DIR=$c/cache python3 -c '
import resource, subprocess, sys
r = subprocess.run(sys.argv[2:])
u = resource.getrusage(resource.RUSAGE_CHILDREN)
open(sys.argv[1], "w").write("%d\n" % u.ru_maxrss)
sys.exit(r.returncode)' $D/numbers/$n.memory $T "$@" > $c/log 2>&1
    else
      SNDL_CACHE_DIR=$c/cache valgrind --tool=cachegrind --cache-sim=no \
        --cachegrind-out-file=$D/work/$n.cachegrind $T "$@" > $c/log 2>&1
    fi || { echo "speed: the job $n failed"; cat $c/log; return 1; }
  done
  # the count is written last: a job that was
  # stopped has none
  sed -n 's/^==[0-9]*== I *refs: *//p' $c/log | tr -d , > $D/work/$n
  [ -s $D/work/$n ] || { echo "speed: $n has no count"; return 1; }
  mv $D/work/$n $D/numbers/$n.instructions
}
echo "counting four jobs"
job check - check $D/run/program & a=$!
job hello - build -o $D/run/hello $D/run/hello.sndl & b=$!
job build hello-cache build -o $D/run/built $D/run/program & c1=$!
job edit program-cache build -o $D/run/changed $E & d=$!
bad=0
for p in $a $b $c1 $d; do wait $p || bad=1; done
[ $bad = 0 ] || exit 1
# the program built, at work: it parses its own
# sources three times over, as one file and without
# the imports, and prints the tree
echo "counting the built program"
LC_ALL=C sh -c 'cat "$1"/*.sndl' - $D/run/program/src/syntax \
  | grep -v '^import ' > $D/run/once.sndl
cat $D/run/once.sndl $D/run/once.sndl $D/run/once.sndl > $D/run/input.sndl
# it ends with 1 when the file has messages, as this
# one does: names are declared three times
status=0
valgrind --tool=cachegrind --cache-sim=no \
  --cachegrind-out-file=$D/work/run.cachegrind --log-file=$D/work/run.valgrind \
  $D/run/built ast $D/run/input.sndl > $D/work/run.out 2> $D/work/run.log \
  || status=$?
[ $status -le 1 ] && [ $(wc -l < $D/work/run.out) -gt 10000 ] || {
  echo "speed: the built program failed with $status"
  head -20 $D/work/run.log; exit 1; }
sed -n 's/^==[0-9]*== I *refs: *//p' $D/work/run.valgrind | tr -d , \
  > $D/numbers/run.instructions
[ -s $D/numbers/run.instructions ] || { echo "speed: run has no count"; exit 1; }
wc -c < $D/run/hello > $D/numbers/hello.bytes
wc -c < $D/run/built > $D/numbers/build.bytes
for f in $D/numbers/*; do echo "$(basename $f) $(cat $f)"; done
SNDL_CACHE_DIR=$D/cache $T test $1 $P
