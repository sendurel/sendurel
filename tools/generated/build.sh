#!/bin/bash
# tools/generated/build.sh
# Builds the two programs that run.py tests, from
# the source as it is now: the `sndl` tool as
# out/gen/sndl and the interpreter as out/gen/eval.
# SNDL names the `sndl` tool that builds them,
# out/p9/sndl when it is not set.
# Run from anywhere.
set -e
cd "$(dirname "$0")/../.."
export SNDL_HOME=$(pwd) SNDL_CONFIG=
O=out/gen
mkdir -p $O
SNDL=${SNDL:-out/p9/sndl}
if [ ! -x "$SNDL" ]; then
  echo "no $SNDL: build it with cli/scripts/bootstrap.sh, or name one in SNDL"
  exit 2
fi
"$SNDL" build cli -o $O/sndl.new
mv $O/sndl.new $O/sndl
$O/sndl build compiler/eval/tools/main.sndl -o $O/eval
echo "built $O/sndl and $O/eval"
