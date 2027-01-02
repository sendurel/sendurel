#!/bin/bash
# tools/ci/native.sh
# The native cases
# (compiler/machine/tests/native.d/) built and run
# on the system of this machine, as many at a time
# as there are processors, then the totals. SNDL
# is the tool (default out/ci/sndl). POISON=1 fills
# the memory a case frees. Exits with 1
# when a case fails. Run from the root.
set -uo pipefail
SNDL=${SNDL:-out/ci/sndl}
# CI names the archive's target in it; the cases
# are built for the machine that runs them
unset TARGET SNDL_POISON
export MACHINE=$SNDL SNDL_HOME=$PWD SNDL_CONFIG=
jobs=${JOBS:-$(getconf _NPROCESSORS_ONLN 2> /dev/null || echo 2)}
X=compiler/machine/tests/native.d
case "$(uname -s)" in
  MINGW* | MSYS*) files=("$X"/*.sndl "$X"/windows.d/*.sndl "$X"/*.pkg) ;;
  *) files=("$X"/*.sndl "$X"/*.pkg) ;;
esac
log=$(mktemp)
trap 'rm -f "$log"' EXIT
for f in "${files[@]}"; do
  f=${f##*/}
  # check-native.sh names a package with its ending
  echo "${f%.sndl}"
done | xargs -P "$jobs" -n 20 \
  compiler/machine/scripts/check-native.sh > "$log" 2>&1
bad=$?
grep -v '^native: ' "$log"
awk '/^native: / { n += $2; p += $4; f += $7 }
  END { print "native: " n " programs, " p " as expected, " f " not" }' "$log"
exit $((bad != 0))
