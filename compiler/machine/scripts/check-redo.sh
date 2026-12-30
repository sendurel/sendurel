#!/bin/bash
# compiler/machine/scripts/check-redo.sh [windows]
# Search, kept continuations and `pull` where the
# open calls of a block are done again
# (compiler/runtime cont.sndl). On Linux with
# SNDL_REDO=1, which forces it. With `windows`, in
# WSL, as Windows programs, whose shadow stack asks
# for it; then once more with SNDL_REDO=0, where a
# processor with a shadow stack must stop the
# program. A file fails too when it leaves more
# objects live than live-objects.txt says. Without
# SNDL_POISON, because it keeps no stack for the
# next block. MACHINE names the tool. Run from the
# root.
M=${MACHINE:-out/p6/machine}
tmp=$(mktemp -d "$PWD/out/redo.XXXXXX")
topts=""
if [ "$1" = windows ]; then
  topts="--target windows-x64"
  export WSLENV="SNDL_REDO:SNDL_POISON:SNDL_LIVE:$WSLENV"
else export SNDL_REDO=1; fi
files="tests/lang/tests/effects/resume_kept.sndl
tests/lang/tests/effects/dropped_cleanup.sndl
tests/lang/tests/effects/resume_copy.sndl
std/core/tests/pull.sndl
std/search/tests/order.sndl
tests/lang/tests/search/choose_require.sndl
tests/lang/tests/search/first_all.sndl
tests/lang/tests/search/search_state.sndl
tests/lang/tests/effects/resume_many.sndl
tests/lang/tests/search/in_tasks.sndl
tests/lang/tests/search/joined.sndl
tests/programs/tests/workloads/classical.sndl
tests/programs/tests/workloads/logic.sndl
tests/programs/tests/workloads/puzzle.sndl
tests/programs/tests/workloads/backtracking_parser.sndl
tests/programs/tests/compiler/tools/resolve.sndl
tests/lang/tests/effects/exit_around_resume.sndl
tests/lang/tests/effects/multishot_same_name.sndl
tests/lang/tests/samples/orelse_and_marks.sndl
tests/lang/tests/samples/passes.sndl
tests/lang/tests/samples/effects.sndl"
one() {
  n=$(echo "$1" | tr / _)
  known=$(sed -n "s#^\([0-9]*\) $1\$#\1#p" \
    compiler/machine/tests/live-objects.txt)
  if ! SNDL_RUN_OUT="$tmp/$n" $M test $topts "$1" > "$tmp/$n.log" 2>&1
  then bad=1
  else
    left=$(sed -n 's/^alive: \([0-9]*\) .* at the end of the run.*/\1/p' \
      "$tmp/$n.log")
    [ "${left:-0}" -le "${known:-0}" ]; bad=$?
  fi
  if [ $bad = 0 ]
  then echo "pass $1: $(grep '^tests:' "$tmp/$n.log")"
  else
    echo "FAIL $1"
    grep -v '^pass' "$tmp/$n.log" | head -8 | sed 's/^/    /'
  fi
}
# four at a time
i=0
for f in $files; do
  one "$f" &
  i=$((i + 1))
  [ $((i % 4)) = 0 ] && wait
done > "$tmp/all"
wait
cat "$tmp/all"
if [ "$1" = windows ]; then
  echo "with SNDL_REDO=0, stopped when there is a shadow stack:"
  SNDL_REDO=0 one std/search/tests/order.sndl
fi
bad=$(grep -c '^FAIL' "$tmp/all")
echo "redo: $(echo "$files" | wc -l) files, $bad fail"
rm -rf "$tmp"
[ "$bad" = 0 ]
