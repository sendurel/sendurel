#!/bin/sh
# compiler/passes/scripts/check-chains.sh [n] [seed]
# The pass `chains` against the walks of core: a program
# of n random chains (chains_random.py, 400 when it is
# not said), run three ways. All three must print the
# same lines:
#   as native code with the passes,
#   as native code with `--no-passes`, where each step
#     is a call of the runtime,
#   on the interpreter, which runs no pass.
# The native programs must end with no live object.
# MACHINE is the machine tool (out/p6/machine) and
# EVAL the interpreter (out/p3/eval), or SNDL a tool
# that has both. Run from the root. Under a minute.
set -e
M=${MACHINE:-out/p6/machine}
E=${EVAL:-out/p3/eval}
n=${1:-400}
seed=${2:-1}
D=out/p7/chains-$seed
mkdir -p $D
SNDL_HOME=$(pwd)
export SNDL_HOME
python3 compiler/passes/scripts/chains_random.py $D/c.sndl $n $seed
build() {
  $M build "$@" $D/c.sndl > $D/build.log 2>&1 || {
    cat $D/build.log; exit 1; }
}
build -o $D/c
build --no-passes -o $D/c-plain
if [ -n "$SNDL" ]; then $SNDL eval $D/c.sndl > $D/eval.out
else $E run $D/c.sndl > $D/eval.out; fi
SNDL_LIVE=1 $D/c > $D/passes.out 2> $D/live
$D/c-plain > $D/plain.out
bad=0
for w in passes plain; do
  cmp -s $D/$w.out $D/eval.out || {
    echo "chains: $w and the interpreter differ:"
    diff $D/$w.out $D/eval.out | head -8
    bad=1; }
done
grep -q "^live objects: 0$" $D/live || { cat $D/live; bad=1; }
[ $bad = 0 ] || exit 1
echo "chains: $n chains, $(grep -c '' $D/eval.out) lines, the same three ways"
