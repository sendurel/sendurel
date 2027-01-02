#!/bin/bash
# cli/scripts/check-copies.sh
# `sndl run --copies` (compiler/runtime/src/runtime/
# copies.sndl), and the message of a tool with no
# standard library:
# 1. A line that copies a shared list is listed with
#    its bytes and its copies; the program's own
#    output and code stay as they are.
# 2. A program that copies nothing says so.
# 3. Without the flag nothing is listed.
# 4. Threads count into one list, and the changes of
#    counts that they share are listed too.
# SNDL=path names the tool (default
# out/p9/sndl). Run from the root.
S=$(realpath "${SNDL:-out/p9/sndl}")
export SNDL_HOME=${SNDL_HOME:-$(pwd)} SNDL_CONFIG=
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
export SNDL_CACHE_DIR=$tmp/cache
bad=0
expect() {
  if [ "$2" = "$3" ]; then echo "ok   $1"
  else echo "FAIL $1: expected '$2', got '$3'"; bad=1; fi
}
cat > "$tmp/many.sndl" <<'P'
fn changed(xs: List<Int>, i: Int): Int =
  var ys = xs
  ys[i] = 7
  ys[i] + xs.size

fn main(): U8 =
  let xs = (0..1000).toList
  var sum = 0
  for i in 0..10
    sum += changed(xs, i)
  print(sum)
  3
P
cat > "$tmp/none.sndl" <<'P'
fn main() =
  var xs = (0..3).toList
  xs[0] = 7
  print(xs[0])
P
cat > "$tmp/threads.sndl" <<'P'
import std/sync { parMap }

fn changed(xs: List<Int>, i: Int): Int =
  var ys = xs
  ys[i] = 7
  ys[i] + xs.size

fn main() =
  with Async = threadPool(4)
  let xs = (0..1000).toList
  let all = (0..40).toList.parMap(i => changed(xs, i))
  print(all.sum)
P
cd "$tmp" || exit 1
out=$("$S" run --copies many.sndl 2> err)
expect "the code of the program" 3 $?
expect "the output of the program" 10070 "$out"
expect "the line, its bytes and its copies" \
  "80000 10 many.sndl:3" \
  "$(grep 'many.sndl:' err | awk '{print $1, $2, $3}')"
"$S" run --copies none.sndl > /dev/null 2> err
expect "a program with no copy" "copies: none" "$(cat err)"
"$S" run many.sndl > /dev/null 2> err
expect "without the flag" "" "$(cat err)"
"$S" run --copies threads.sndl > /dev/null 2> err
expect "the copies of threads" "320000 40 threads.sndl:5" \
  "$(sed -n '/^copies:/,/^counts:/p' err | grep 'threads.sndl:5' \
    | awk '{print $1, $2, $3}')"
expect "the counts that threads share" yes \
  "$(sed -n '/^counts:/,$p' err | grep -q 'threads.sndl:[0-9]' && echo yes)"
mkdir empty
SNDL_HOME=$tmp/empty "$S" run none.sndl > /dev/null 2> err
expect "no standard library, the code" 2 $?
expect "no standard library, one line" 1 "$(wc -l < err | tr -d ' ')"
[ $bad = 0 ] && echo "check-copies: all passed"
exit $bad
