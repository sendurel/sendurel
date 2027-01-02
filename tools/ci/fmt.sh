#!/bin/bash
# tools/ci/fmt.sh
# Fails when a source file is not in the layout of
# `sndl fmt`, and names it. Two files of the suite
# test what the formatter takes out, a byte order
# mark and carriage returns; they must have it still.
# SNDL names the tool. Run from the root.
set -uo pipefail
SNDL=$(realpath "${SNDL:-out/ci/sndl}")
export SNDL_HOME=$PWD SNDL_CONFIG=
W=tests/lang/tests/syntax
bad=0
[ "$(head -c 3 $W/source_bom.sndl | od -An -tx1 | tr -d ' ')" = efbbbf ] || {
  echo "fmt: $W/source_bom.sndl has lost its byte order mark"; bad=1; }
grep -q $'\r' $W/source_crlf.sndl || {
  echo "fmt: $W/source_crlf.sndl has lost its carriage returns"; bad=1; }
left=$({ ls -d std/*/ ext/*/ compiler/*/ cli/ tests/*/ 2>/dev/null || true; } \
  | sed 's|/$||' | xargs -P 4 -n 1 "$SNDL" fmt --check 2>&1 \
  | awk -v left="^$W/source_(bom|crlf)[.]sndl$" \
    '/^[^-+@ ]/ { skip = $0 ~ left } !skip')
[ -z "$left" ] || { echo "$left"; echo "fmt: run \`sndl fmt\` on these"; bad=1; }
[ $bad = 0 ] && echo "fmt: all in the layout"
exit $bad
