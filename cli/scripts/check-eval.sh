#!/bin/sh
# cli/scripts/check-eval.sh
# `sndl eval` on a package, a file and
# expressions. SNDL is the tool. Run from the
# root.
SNDL=$(realpath "${SNDL:-out/p9/fp/gen2}")
export SNDL_HOME=$(pwd)
D=$(mktemp -d)
bad=0
expect() {
  if [ "$2" = "$3" ]; then echo "pass  $1"
  else bad=1; echo "FAIL  $1"; echo "  expected: $2"; echo "  found: $3"; fi
}
run() { out=$("$SNDL" eval "$@" 2>&1); code=$?; }

mkdir -p $D/app/src/app
cat > $D/app/package.toml <<'X'
[package]
name    = "ext/app"
version = "0.1.0"
kind    = "app"
X
cat > $D/app/src/app/main.sndl <<'X'
fn main(args: List<Str>): U8 =
  print("args {args.size}")
  7.toU8
X
cat > $D/bug.sndl <<'X'
fn main() =
  let xs = [1]
  print(xs[3])
X

run $D/app -- x y
expect "a package, with arguments" "args 2 / 7" "$out / $code"
cd $D/app || exit 1
run
expect "the working folder" "args 0 / 7" "$out / $code"
cd - >/dev/null || exit 1
run $D/bug.sndl
expect "a bug" "bug: index out of range: 3 / 101" "$out / $code"
run -e '[1, 2].map(x => x * 2)'
expect "an expression" "[2, 4] / 0" "$out / $code"
run -e 'nope + 1'
expect "a message of the checker" 1 $code
echo "$out" | grep -q 'no name `nope`'; expect "which names it" 0 $?
run -e
expect "-e with no expression" 2 $code
printf 'fn main() =\n  print("a\377b")\n' > $D/bytes.sndl
expect "a file that is not UTF-8" 1 \
  "$("$SNDL" check $D/bytes.sndl 2>&1 \
    | grep -c 'bytes.sndl:2:11: a source file is UTF-8')"
rm -rf $D
exit $bad
