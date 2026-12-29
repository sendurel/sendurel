#!/bin/bash
# tools/ci/shadow.sh [check]
# Says whether this machine gives the programs of
# Linux on x64 a shadow stack: `user_shstk` in
# /proc/cpuinfo. Not every runner does, and the tests
# of one that doesn't prove nothing about it. On
# another system it says nothing.
# With `check` it runs the native cases with it and
# without it (compiler/machine/scripts/), and the tests
# of the language, where there is one: about seven
# minutes on two processors. SNDL is the tool (default
# out/ci/sndl). Run from the root.
set -uo pipefail
[ "$(uname -s)-$(uname -m)" = Linux-x86_64 ] || exit 0
if ! grep -qw user_shstk "${CPUINFO:-/proc/cpuinfo}"; then
  echo "shadow stack: NOT TESTED, this machine has none (no user_shstk in /proc/cpuinfo)"
  [ "${1:-}" != check ] || [ -z "${GITHUB_ACTIONS:-}" ] ||
    echo "::warning title=Shadow stack not tested::This job ran on a machine that has none."
  exit 0
fi
echo "shadow stack: this machine has one (user_shstk in /proc/cpuinfo)"
[ "${1:-}" = check ] || exit 0
SNDL=$(realpath "${SNDL:-out/ci/sndl}")
SNDL_HOME=$(pwd)
export SNDL SNDL_HOME SNDL_CONFIG=""
# CI names a target of its own in it, and the checks
# take the plain names
unset TARGET SNDL_POISON
D=$(mktemp -d)
trap 'rm -rf "$D"' EXIT
export SNDL_CACHE_DIR=$D/cache MACHINE=$SNDL
bad=0
# each case is built and run once here, as many at a
# time as there are processors, and its program kept
for f in compiler/machine/tests/native.d/*.sndl compiler/machine/tests/native.d/*.pkg; do
  f=${f##*/}
  echo "${f%.sndl}"
done | KEEP=$D/programs xargs -P "$(nproc)" -n 40 \
  compiler/machine/scripts/check-native.sh || bad=1
PROGS=$D/programs sh compiler/machine/scripts/check-shadow.sh on || bad=1
# the tests of the language: effects, search, tasks
sh tests/check-suite.sh tests/lang || bad=1
[ "$bad" = 0 ] && echo "shadow stack: TESTED, nothing wrong"
exit "$bad"
