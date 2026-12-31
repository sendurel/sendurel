#!/bin/sh
# cli/scripts/check-usage.sh
# Wrong use of the tool: a path that is not there, a
# word too many, an option with no value, a command
# it does not have; `help` and `clean`; and the ways
# to start the tool. SNDL is the tool. Run from the
# root.
SNDL=$(realpath "${SNDL:-out/p9/fp/gen2}")
export SNDL_HOME=$(pwd)
unset SNDL_OUT
D=$(mktemp -d)
bad=0
# expect <what> <exit code> <text in the output> <args...>
expect() {
  what=$1; code=$2; text=$3; shift 3
  out=$("$SNDL" "$@" 2>&1); c=$?
  case "$out" in *"$text"*) has=yes ;; *) has=no ;; esac
  if [ "$c" = "$code" ] && [ $has = yes ]; then echo "pass  $what"
  else bad=1; echo "FAIL  $what: exit $c, expected $code"
    echo "  expected: $text"; echo "  found: $out"; fi
}
there() {
  if [ -e "$2" ]; then echo "pass  $1"
  else bad=1; echo "FAIL  $1: $2 is gone"; fi
}
gone() {
  if [ -e "$2" ]; then bad=1; echo "FAIL  $1: $2 is there"
  else echo "pass  $1"; fi
}
cd "$D" || exit 1
printf 'fn main() =\n  print("hi")\n' > hi.sndl
printf 'fn main() =\n  print(nope)\n' > bad.sndl
"$SNDL" new local/one > /dev/null 2>&1
"$SNDL" new local/two > /dev/null 2>&1
mkdir ws
mv one two ws/
printf 'members = ["one", "two"]\n' > ws/workspace.toml

for c in check build run eval test clean; do
  expect "$c of a path that is not there" 1 "nosuch is not there" $c nosuch
done
expect "one of two is not there" 1 "nosuch is not there" test hi.sndl nosuch
expect "no such package of std" 1 "is not there" check std/nosuch
gone "a wrong path makes no folder" nosuch

expect "check takes one input" 2 "\`bad.sndl\` is one more" \
  check hi.sndl bad.sndl
expect "build takes one input" 2 "\`bad.sndl\` is one more" \
  build hi.sndl bad.sndl
expect "clean takes one input" 2 "one more" clean hi.sndl bad.sndl
expect "new takes one name" 2 "one more" new a/b c
expect "run names the \`--\`" 2 "go after \`--\`" run hi.sndl a b
expect "arguments after \`--\`" 0 "hi" run hi.sndl -- a b
expect "-o with no value" 2 "-o needs the file" build hi.sndl -o
expect "-o before an option" 2 "-o needs the file" \
  build -o --release hi.sndl
expect "an option it does not have" 2 "no option \`--fast\`" \
  build --fast hi.sndl
expect "--values of a word" 2 "a whole number" test --values x hi.sndl
expect "both modes" 2 "name one" test --release --debug hi.sndl
expect "a target it does not have" 2 "linux-x64-musl" \
  build --target sparc hi.sndl
expect "a workspace has no program to run" 2 "is a workspace" run ws
expect "nor one to evaluate" 2 "is a workspace" eval ws

expect "no command" 2 "usage: sndl"
expect "a command it does not have" 2 "no command \`frob\`" frob
for h in help --help -h; do
  expect "$h" 0 "usage: sndl" $h
done
expect "help of a command" 0 "usage: sndl" build --help

# a module is a folder, and the message says so
mkdir -p geo/src geo/tests
printf '[package]\nname = "a/geo"\nversion = "0.1.0"\nkind = "library"\nexports = ["geo"]\n' > geo/package.toml
echo 'pub fn two(): Int = 2' > geo/src/geo.sndl
printf 'import a/geo\ntest "t" {\n  assert geo.two() == 2\n}\n' > geo/tests/geo.sndl
expect "a module in one file" 1 "belongs in \`src/geo/\`" check geo

# the name after the last dot is no prefix
mkdir -p geo/src/geo/area
mv geo/src/geo.sndl geo/src/geo/
echo 'pub fn three(): Int = 3' > geo/src/geo/area/a.sndl
printf 'import geo.area\nfn f(): Int = area.three()\n' > geo/src/geo/use.sndl
expect "the prefix of a submodule" 1 "add \`as area\`" check geo

# `[imports]` adds an import to every file
"$SNDL" new local/im > /dev/null 2>&1
mkdir im/src/extra
echo 'pub fn who(): Str = "extra"' > im/src/extra/e.sndl
printf '[imports]\nall = ["extra { who }"]\n' >> im/package.toml
printf 'fn main() =\n  print(who())\n' > im/src/im/main.sndl
printf 'test "t" {\n  assert who() == "extra"\n}\n' > im/tests/im.sndl
expect "an import of the manifest" 0 "extra" run im
expect "one in the tests" 0 "1 passed" test im

# `check` of a package reads its tests too
printf 'test "bad" {\n  assert nope\n}\n' > ws/one/tests/bad.sndl
expect "check reads tests/" 1 "tests/bad.sndl:2" check ws/one
rm ws/one/tests/bad.sndl

expect "check as JSON" 0 '"ok":true' check --json hi.sndl
expect "a message as JSON" 1 '"rule":"B02"' check --json bad.sndl
expect "a build as JSON" 1 '"ok":false' build --json bad.sndl
expect "the version as JSON" 0 '"version":"' version --json
expect "a setting as JSON" 0 '"term.color":{' config --json
expect "no JSON of run" 2 "no option \`--json\`" run --json hi.sndl

# a folder that SNDL_OUT names holds other files too
mkdir mine
echo keep > mine/mine.txt
export SNDL_OUT=$D/mine
expect "build into SNDL_OUT" 0 "build:" build hi.sndl
there "the program" mine/bin/hi
expect "clean of SNDL_OUT" 0 "" clean hi.sndl
gone "what the tool made is gone" mine/bin
there "the other file stays" mine/mine.txt
rm mine/mine.txt
"$SNDL" build hi.sndl > /dev/null 2>&1
"$SNDL" clean hi.sndl
gone "a folder left empty goes" mine
unset SNDL_OUT

# the tool finds std/ two folders above its own file,
# however it is started
mkdir -p tc/bin links work
cp "$SNDL" tc/bin/sndl
ln -s "$SNDL_HOME/std" tc/std
ln -s "$SNDL_HOME/compiler/runtime" tc/runtime
ln -s "$SNDL_HOME/vendor" tc/vendor
ln -s ../tc/bin/sndl links/sndl
ln -s "$D/tc/bin/sndl" links/other
mv hi.sndl work
# started <what> <command...>: it runs a program
started() {
  what=$1; shift
  out=$(cd work && unset SNDL_HOME && "$@" 2>&1); c=$?
  if [ "$c" = 0 ] && [ "$out" = hi ]; then echo "pass  $what"
  else bad=1; echo "FAIL  $what: exit $c"; echo "  found: $out"; fi
}
started "by its full path" "$D/tc/bin/sndl" run hi.sndl
started "by a relative path" ../tc/bin/sndl run hi.sndl
started "along PATH" env PATH="$D/tc/bin:$PATH" sndl run hi.sndl
started "by a link" ../links/sndl run hi.sndl
started "by a link of another name" "$D/links/other" run hi.sndl
started "by a link along PATH" \
  env PATH="$D/links:$PATH" sndl run hi.sndl
started "under a name that is no file" bash -c \
  'exec -a /no/such/sndl "$0" run hi.sndl' "$D/tc/bin/sndl"

cd /
rm -rf "$D"
exit $bad
