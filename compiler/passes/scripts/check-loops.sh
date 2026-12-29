#!/bin/sh
# compiler/passes/scripts/check-loops.sh
# The pass `loops` against the walk of a range: the
# program of loops_edges.py, about 33,000 loops at the
# ends of six types, run three ways. All three must
# print the same lines:
#   as native code with the passes,
#   as native code with `--no-passes`, where a `for`
#     walks a range of the runtime,
#   on the interpreter, which runs no pass.
# MACHINE is the machine tool (out/p6/machine) and
# EVAL the interpreter (out/p3/eval). With
# TARGET=linux-arm64 and RUNNER="qemu-aarch64" the
# native programs are built for that target.
# Run from the root. About two minutes.
set -e
M=${MACHINE:-out/p6/machine}
E=${EVAL:-out/p3/eval}
T=${TARGET:+--target $TARGET}
D=out/p7/loops
mkdir -p $D
export SNDL_HOME=$(pwd)
python3 compiler/passes/scripts/loops_edges.py $D/edges.sndl
$M build $T -o $D/edges $D/edges.sndl > $D/build.log 2>&1 || {
  cat $D/build.log; exit 1; }
$M build $T --no-passes -o $D/edges-plain $D/edges.sndl > $D/build.log 2>&1 || {
  cat $D/build.log; exit 1; }
$RUNNER $D/edges > $D/passes.out
$RUNNER $D/edges-plain > $D/plain.out
$E run $D/edges.sndl > $D/eval.out
n=$(grep -c '' $D/eval.out)
if cmp -s $D/passes.out $D/eval.out && cmp -s $D/plain.out $D/eval.out; then
  echo "loops: $n lines, the same three ways"
else
  diff $D/passes.out $D/eval.out | head -5
  diff $D/plain.out $D/eval.out | head -5
  echo "loops: the three runs differ"
  exit 1
fi
