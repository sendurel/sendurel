#!/bin/sh
# cli/scripts/check-tests.sh
# `sndl test` on small packages: the kind
# `test`, a helper from [dev-dependencies], blocks
# in src/, approved results, `--accept` and a
# library's own tests. SNDL is the tool. Run from
# the root.
SNDL=$(realpath "${SNDL:-out/p9/fp/gen2}")
export SNDL_HOME=$(pwd)
D=$(mktemp -d)
bad=0
expect() {
  if [ "$2" = "$3" ]; then echo "pass  $1"
  else bad=1; echo "FAIL  $1"; echo "  expected: $2"; echo "  found: $3"; fi
}
mkdir -p $D/help/src/help $D/help/tests $D/app/src/app $D/app/tests
cat > $D/help/package.toml <<'X'
[package]
name    = "ext/help"
version = "0.1.0"
kind    = "test"
exports = ["help"]
X
cat > $D/help/src/help/help.sndl <<'X'
import std/test { verify, Baselines }

pub fn verifyLines(xs: List<Str>)
    needs Baselines =
  verify(xs.join("\n") + "\n")

test "in src" {
  assert 1 + 1 == 2
}
X
cat > $D/help/tests/a.sndl <<'X'
import ext/help

test "lines through a helper" {
  help.verifyLines(["a", "b"])
}
X
cat > $D/app/package.toml <<'X'
[package]
name    = "ext/app"
version = "0.1.0"
kind    = "app"

[dev-dependencies]
"ext/help" = { path = "../help" }
X
cat > $D/app/src/app/main.sndl <<'X'
pub fn greeting(): Str = "Hello"

fn main() =
  print(greeting())

test "greeting in src" {
  assert greeting() == "Hello"
}
X
cat > $D/app/tests/a.sndl <<'X'
import app
import std/test { verify, verifyBytes, skip }
import ext/help { verifyLines }

test "The greeting, one!" {
  verify(app.greeting() + "\n")
}

test "two results" {
  verify("x", name: "one")
  verifyBytes(b"yz", name: "two")
}

fn both(xs: List<Str>) = lines(xs)

fn lines(xs: List<Str>) = verifyLines(xs)

test "a helper" {
  both(["p", "q"])
}

test "no results" {
  assert 1 == 1
}

@skip("not now")
test "skipped" {
  verify("never")
}
X
# the lines of a run that a check looks at
marks() { sed -n 's/^\(== .*\|tests: .*\|approved.*\|removed.*\|unused.*\)$/\1/p' \
  $D/log; echo "exit $code"; }
run() { "$SNDL" "$@" > $D/log 2>&1; code=$?; }

cd $D/help || exit 1
run build
expect "build makes nothing of a test package" 0 $code
grep -q "nothing to build" $D/log; expect "and says so" 0 $?
run run
expect "run refuses it" 2 $code
run test --accept
expect "a test package with a helper in src/" \
"== src/help/help.sndl
== tests/a.sndl
tests: 2 blocks, 2 passed, 0 failed, 0 not built, \
0 skipped, 0 failed as expected
approved: baselines/tests/a/lines-through-a-helper.txt
exit 0" "$(marks)"
expect "the text" "a
b" "$(cat baselines/tests/a/lines-through-a-helper.txt)"

cd $D/app || exit 1
run test
expect "nothing is approved" \
"== src/app/main.sndl
== tests/a.sndl
tests: 6 blocks, 2 passed, 3 failed, 0 not built, \
1 skipped, 0 failed as expected
exit 1" "$(marks)"
expect "a run writes no baselines" 1 "$([ -e baselines ] && echo 0 || echo 1)"
expect "what it received" "a-helper.txt
the-greeting-one.txt
two-results.one.txt" "$(ls out/received/app/tests/a)"
run test --accept
expect "accept" \
"== src/app/main.sndl
== tests/a.sndl
tests: 6 blocks, 5 passed, 0 failed, 0 not built, \
1 skipped, 0 failed as expected
approved: baselines/tests/a/a-helper.txt
approved: baselines/tests/a/the-greeting-one.txt
approved: baselines/tests/a/two-results.one.txt
approved: baselines/tests/a/two-results.two.bin
exit 0" "$(marks)"
run test
expect "the same results pass" 0 $code
expect "none is left" "" "$(find out/received -type f)"

# a result that differs, one nobody asks for, one of
# the skipped test and one for another target
printf 'Bye\r\n' > baselines/tests/a/the-greeting-one.txt
printf 'p\r\nq\r\n' > baselines/tests/a/a-helper.txt
for f in gone skipped win.windows; do
  echo x > baselines/tests/a/$f.txt
done
run test
expect "a result that differs, and an unused one" \
"== src/app/main.sndl
== tests/a.sndl
tests: 6 blocks, 4 passed, 1 failed, 0 not built, \
1 skipped, 0 failed as expected
unused: baselines/tests/a/gone.txt, which no test asks for; \
\`sndl test --accept\` removes it
exit 1" "$(marks)"
grep -q '^ *- Bye$' $D/log && grep -q '^ *+ Hello$' $D/log
expect "the lines that differ" 0 $?
run test tests/a.sndl
expect "one file does not look for unused ones" "" "$(grep unused $D/log)"
run test --accept
expect "accept again" \
"== src/app/main.sndl
== tests/a.sndl
tests: 6 blocks, 5 passed, 0 failed, 0 not built, \
1 skipped, 0 failed as expected
approved again: baselines/tests/a/the-greeting-one.txt
removed: baselines/tests/a/gone.txt, which no test asks for
exit 0" "$(marks)"
run test
expect "and passes" 0 $code

# the reason of a mark, and the counts of the marked
mkdir -p $D/marks
cat > $D/marks/marks.sndl <<'X'
import std/test { cases, skip }

@skip("it needs a printer")
test "a page" {
  assert 1 == 2
}

@failing("the sum is wrong")
test "a sum" {
  assert 1 == 2
}

@failing("the sum was wrong")
test "a sum that is right now" {
  assert 1 == 1
}

test "skips itself" {
  skip("no net here")
}

@failing("one of the two")
@cases(1, 2)
test "cases" (n: Int) {
  assert n == 1
}
X
cd $D/marks || exit 1
run test marks.sndl
expect "the reason of a mark" \
"skip       a page: it needs a printer
xfail      a sum: the sum is wrong
  bug: assert failed: 1 == 2
fail       a sum that is right now: \
this test passes now: remove its mark @failing
skip       skips itself: no net here
fail       cases (1): this test passes now: remove its mark @failing
xfail      cases (2): one of the two
  bug: assert failed: n == 1 (n = 2)
tests: 6 blocks, 0 passed, 2 failed, 0 not built, \
2 skipped, 2 failed as expected
exit 1" "$(cat $D/log; echo "exit $code")"

# what is still alive: two functions that hold each
# other are named, a module value is not
mkdir -p $D/live/src/live $D/live/tests
cat > $D/live/package.toml <<'X'
[package]
name    = "ext/live"
version = "0.1.0"
kind    = "library"
exports = ["live"]
X
cat > $D/live/src/live/live.sndl <<'X'
let small: List<Str> = ["a", "b"]
let names: List<Str> = [small[0], "{small}"]

pub fn sizes(): Int = names.size
X
cat > $D/live/tests/a.sndl <<'X'
import ext/live

test "a module value" {
  assert live.sizes() == 2
}
X
alive() { sed -n '/^alive: /p' $D/log; echo "exit $code"; }
cd $D/live || exit 1
run test
expect "nothing is alive, nothing is said" "exit 0" "$(alive)"
cat > tests/b.sndl <<'X'
fn parity(n: Int): Bool =
  fn even(k: Int): Bool =
    if k == 0 then n >= 0 else odd(k - 1)
  fn odd(k: Int): Bool =
    if k == 0 then n < 0 else even(k - 1)
  even(n)

test "parity" {
  assert parity(4)
}

test "no cycle" {
  assert "{[1, 2]}" == "[1, 2]"
}
X
run test
expect "what a cycle leaves" \
"alive: 2 objects after the test \`parity\` in tests/b.sndl
alive: 2 objects at the end of the run
exit 0" "$(alive)"
cd $D/app || exit 1

# a program cannot depend on a package of tests
sed -i 's/dev-dependencies/dependencies/' package.toml
run build
expect "an app cannot depend on it" 1 $code
grep -q 'list it under \[dev-dependencies\]' $D/log
expect "and the message says where it goes" 0 $?
# a test of a library imports it by its full
# name, with blocks in src/ or without
mkdir -p $D/lib/src/lib $D/lib/tests
cat > $D/lib/package.toml <<'X'
[package]
name    = "ext/lib"
version = "0.1.0"
kind    = "library"
exports = ["lib"]
X
cat > $D/lib/src/lib/lib.sndl <<'X'
pub fn double(n: Int): Int = n * 2

test "double in src" {
  assert double(2) == 4
}
X
cat > $D/lib/tests/a.sndl <<'X'
import ext/lib

test "double from tests" {
  assert lib.double(3) == 6
}
X
# the files of one package that declare the same
# names: an effect and its operation, an
# annotation, a type, a member with a default; and
# each may have a `//!`
mkdir -p $D/names/tests
cat > $D/names/package.toml <<'X'
[package]
name    = "ext/names"
version = "0.1.0"
kind    = "test"
X
cat > $D/names/tests/a.sndl <<'X'
//! The first file.

import std/test { cases }

annotation route(path: Str) on fn

data Mark = | Mark(n: Int) derives Show, Eq

effect Log =
  .log(text: Str)

fn kept<T>(body: {T needs Log}): Int =
  handle body()
    .log(s) => s.byteSize + resume()
    done(_) => 0

@route("/a")
fn first(): Int = 1

let all = comptime {
  package.functions(annotated: route)
}

let marks: List<Mark> = comptime { [Mark(1)] }

@cases(1, 2)
test "log" (n: Int) {
  assert kept { log("abc"); log("d") } == 4
  assert all.map(f => f.name) == ["first"]
  assert marks == [Mark(1)]
  assert n < 2
}

codata Shape =
  .size: Int
  .text: Str = "a{self.size}"

fn shape(): Shape = .size => 1

test "a default" { assert shape().text == "a1" }
X
cat > $D/names/tests/b.sndl <<'X'
//! The second file.

annotation route(name: Str, n: Int) on fn

data Mark = | Mark(a: Str, b: Str) derives Show, Eq

effect Log =
  .log(n: Int)

fn total<T>(body: {T needs Log}): Int =
  handle body()
    .log(n) => n + resume()
    done(_) => 0

@route("b", 2)
fn second(): Int = 2

let all = comptime {
  package.functions(annotated: route)
}

let marks: List<Mark> = comptime { [Mark("p", "q")] }

test "log" {
  assert total { log(2); log(3) } == 5
  assert all.map(f => f.name) == ["second"]
  assert marks == [Mark("p", "q")]
}

codata Shape =
  .size: Int
  .text: Str = "b{self.size}"

fn shape(): Shape = .size => 2

test "a default" { assert shape().text == "b2" }
X
cd $D/names || exit 1
run test
expect "two test files with the same names, and a case that fails" \
"== tests/a.sndl
== tests/b.sndl
tests: 5 blocks, 4 passed, 1 failed, 0 not built, \
0 skipped, 0 failed as expected
exit 1" "$(marks)"
expect "where it failed" "  at tests/a.sndl:31:3" \
"$(grep '^  at tests/a' $D/log | head -1 | sed 's/ in .*//')"

cd $D/lib || exit 1
run test
expect "a library with blocks in src/" \
"== src/lib/lib.sndl
== tests/a.sndl
tests: 2 blocks, 2 passed, 0 failed, 0 not built, \
0 skipped, 0 failed as expected
exit 0" "$(marks)"
sed -i 's|^import ext/lib$|import lib|' tests/a.sndl
run test
expect "the short name is refused" 1 $code
grep -q 'no module `lib` is found in this package' $D/log
expect "and the message says so" 0 $?
# a runner that ends before its totals is said
# to have done so, and the run fails
cat > $D/end.sndl <<'X'
import std/os
import std/os { Process }

test "ends the runner" {
  with Process = os.hostProcess
  quit(3)
}
X
run test $D/end.sndl
expect "a runner that ends early fails" 1 $code
grep -q 'ended with exit code 3 before the last test' $D/log
expect "and it is said" 0 $?
# one file of the tests sees what the package has
# for them in a `.test.sndl` file
mkdir -p $D/one/src/one $D/one/tests
cat > $D/one/package.toml <<'X'
[package]
name    = "ext/one"
version = "0.1.0"
kind    = "library"
exports = ["one"]
X
cat > $D/one/src/one/one.sndl <<'X'
pub opaque data Even = (half: Int) derives Eq

pub fn number(e: Even): Int = e.half * 2
X
cat > $D/one/src/one/one.test.sndl <<'X'
import std/test { Arbitrary, Draws }

given Arbitrary<Even> =
  .arbitrary() => Even(draw(20))
X
cat > $D/one/tests/a.sndl <<'X'
import ext/one { Even }
import std/test { Arbitrary }

test "a made value" {
  let e = arbitrary<Even>()
  assert e.number % 2 == 0
}
X
expect "one file sees the givens for the tests" \
  "tests: 1 blocks, 1 passed, 0 failed, 0 not built, \
0 skipped, 0 failed as expected" \
  "$("$SNDL" test $D/one/tests/a.sndl 2>&1 | tail -1)"
# a path that begins with a drive, as `C:/` on
# Windows: here a folder of that name
cd $D || exit 1
for d in C D; do
  mkdir -p $d:/x
  cat > $d:/x/one.sndl <<'X'
fn main() = print("runs")

test "one" {
  assert 1 + 1 == 2
}
X
  expect "a file on $d:/ runs" runs "$("$SNDL" run $d:/x/one.sndl 2>&1)"
  expect "and its tests" \
    "tests: 1 blocks, 1 passed, 0 failed, 0 not built, \
0 skipped, 0 failed as expected" \
    "$("$SNDL" test $d:/x/one.sndl 2>&1 | tail -1)"
done
# a block that is not built did not run: the run
# fails
cat > $D/notbuilt.sndl <<'X'
test "built" {
  assert 1 + 1 == 2
}

test "a type error" {
  assert 1 + "a" == 2
}
X
run test $D/notbuilt.sndl
expect "a block that is not built fails the run" \
  "tests: 2 blocks, 1 passed, 0 failed, 1 not built, \
0 skipped, 0 failed as expected
exit 1" "$(marks)"
# a copy of a package of `std` is tested itself, not
# the toolchain's: from its folder, by a path, and
# as `std/csv` in a folder of its own
mkdir -p $D/copy/std
cp -R $SNDL_HOME/std/csv $D/copy/std/csv
chmod -R u+w $D/copy
rm -rf $D/copy/std/csv/tests/*
# with no workspace above it, the copy cannot take
# its license from one
grep -v '^license *= *"workspace"' \
  $SNDL_HOME/std/csv/package.toml \
  > $D/copy/std/csv/package.toml
echo 'pub fn onlyHere(): Int = 7' > $D/copy/std/csv/src/csv/here.sndl
cat > $D/copy/std/csv/tests/a.sndl <<'X'
import std/csv

test "the code of the copy" {
  assert csv.onlyHere() == 7
}
X
one="tests: 1 blocks, 1 passed, 0 failed, 0 not built, \
0 skipped, 0 failed as expected"
cd $D/copy/std/csv || exit 1
expect "a copy of a std package, from its folder" "$one" \
  "$("$SNDL" test . 2>&1 | tail -1)"
sed -i.old 's/ = 7/ = 8/' src/csv/here.sndl
run test .
expect "and a change of it is seen" 1 $code
mv src/csv/here.sndl.old src/csv/here.sndl
cd $D/copy || exit 1
expect "and as std/csv" "$one" \
  "$("$SNDL" test std/csv 2>&1 | tail -1)"
expect "and one file of it" "$one" \
  "$("$SNDL" test std/csv/tests/a.sndl 2>&1 | tail -1)"
# an error in the package's own source stops its
# tests, though those only import it
echo 'pub fn wrong(): Int = "a".isNone' \
  >> std/csv/src/csv/here.sndl
run test std/csv
expect "an error in the source of a std package" 1 $code
# the tests that --tag and --name choose, and the
# limit of --timeout
mkdir -p $D/pick/src/pick $D/pick/tests
cat > $D/pick/package.toml <<'X'
[package]
name    = "ext/pick"
version = "0.1.0"
kind    = "library"
exports = ["pick"]
X
echo 'pub fn one(): Int = 1' > $D/pick/src/pick/pick.sndl
cat > $D/pick/tests/a.sndl <<'X'
import ext/pick
import std/test { cases, tags, verify, Tag }

let slow = Tag("slow")

test "quick one" {
  assert pick.one() == 1
}

@tags(slow)
test "slow one" {
  verify("kept\n")
}

@tags(slow)
@cases(1, 2)
test "slow cases" (n: Int) {
  assert n > 0
}
X
ran() { sed -n '/^\(pass\|fail\|tests:\) /p' $D/log; echo "exit $code"; }
cd $D/pick || exit 1
run test --accept
expect "every test runs when nothing is asked" 0 $code
run test --tag slow
expect "the tests with a tag" \
"pass       slow one
pass       slow cases (1)
pass       slow cases (2)
tests: 3 blocks, 3 passed, 0 failed, 0 not built, \
0 skipped, 0 failed as expected
exit 0" "$(ran)"
# what a test that is left out has approved is not
# unused
run test --tag -slow
expect "the tests without it" \
"pass       quick one
tests: 1 blocks, 1 passed, 0 failed, 0 not built, \
0 skipped, 0 failed as expected
exit 0" "$(ran)"
run test --accept --tag -slow
expect "and --accept keeps what the others approved" \
"slow-one.txt" "$(ls baselines/tests/a)"
run test --tag slow --name cases tests/a.sndl
expect "a tag and a part of the name" \
"pass       slow cases (1)
pass       slow cases (2)
tests: 2 blocks, 2 passed, 0 failed, 0 not built, \
0 skipped, 0 failed as expected
exit 0" "$(ran)"
run test
expect "then all again" 0 $code
run test --tag slwo
expect "a tag that no test has" 1 $code
grep -q 'no test block has what --tag and --name ask for' $D/log
expect "and it is said" 0 $?
run test --tag
expect "--tag with no name" 2 $code
run test --timeout soon
expect "--timeout with no number" 2 $code
run test --timeout 60
expect "a limit that no test passes" 0 $code
expect "and what keeps it is not taken for a leak" "exit 0" "$(alive)"
cat > tests/b.sndl <<'X'
test "before" { assert true }

test "never ends" {
  var n = 0
  while true
    n = if n > 5 then 0 else n + 1
}

test "after" { assert true }
X
run test --timeout 1 tests/b.sndl
expect "a test that never ends" \
"pass       before
fail       never ends: it ran longer than 1 s
pass       after
tests: 3 blocks, 2 passed, 1 failed, 0 not built, \
0 skipped, 0 failed as expected
exit 1" "$(ran)"
sed -i -e 's/^    n = if.*/    sleep(1.hours)/' -e '/^  var n/d' \
  -e '1i import std/time { sleep }' tests/b.sndl
run test --timeout 1 tests/b.sndl
expect "and one that sleeps" \
"pass       before
fail       never ends: it ran longer than 1 s
pass       after
tests: 3 blocks, 2 passed, 1 failed, 0 not built, \
0 skipped, 0 failed as expected
exit 1" "$(ran)"
cat > tests/b.sndl <<'X'
import std/test { cases }

data Why = (code: Int, text: Str) derives Show

fn half(n: Int): Int | odd: Int | none | why: Why =
  if n == 0 then exit none
  if n == 9 then exit why(Why(9, "x"))
  if n % 2 == 1 then exit odd(n)
  n / 2

test "a number" { let _ = half(3) }

test "no value" { let _ = half(0) }

test "a record" { let _ = half(9) }

@cases((4, 2), (5, 2))
test "a case" (n: Int, m: Int) { assert half(n) == m }
X
run test tests/b.sndl
expect "an exit that leaves a test, with its value" \
"fail       a number: exit odd(3)
fail       no value: exit none
fail       a record: exit why(Why(code: 9, text: \"x\"))
pass       a case (4, 2)
fail       a case (5, 2): exit odd(5)
tests: 5 blocks, 1 passed, 4 failed, 0 not built, \
0 skipped, 0 failed as expected
exit 1" "$(ran)"

# a mistake in a declaration of a dependency is the
# message, not what follows from it
mkdir -p $D/geo/src/geo $D/user/tests
cat > $D/geo/package.toml <<'X'
[package]
name    = "acme/geo"
version = "0.1.0"
license = "Apache-2.0"
kind    = "library"
exports = ["geo"]
X
cat > $D/geo/src/geo/geo.sndl <<'X'
pub data P = (n: Strin)

pub fn make(): P = P(1)
X
cat > $D/user/package.toml <<'X'
[package]
name    = "acme/user"
version = "0.1.0"
license = "Apache-2.0"
kind    = "library"

[dependencies]
"acme/geo" = { path = "../geo" }
X
cat > $D/user/tests/a.sndl <<'X'
import acme/geo

test "the field" {
  assert geo.make().n == 1
}
X
cd $D/user || exit 1
run test
expect "the message of a dependency" \
"../geo/src/geo/geo.sndl:1:18: in the package \`acme/geo\`: no type \
\`Strin\` is known here: it is not declared in the module, imported, or \
in core [R02]
exit 1" "$(grep 'R02' $D/log; echo "exit $code")"
# a law that fails on made values says where they
# come from
mkdir -p $D/law
cat > $D/law/law.sndl <<'X'
pub data P = (n: Int)

given Eq<P> =
  .eq(a, b) => a.n < b.n
X
cd $D/law || exit 1
run test law.sndl
grep -q 'these values are made from the fields of `P`' $D/log
expect "a broken law names opaque" 0 $?
# the report names the part of a test that failed
mkdir -p $D/parts
cat > $D/parts/parts.sndl <<'X'
import std/test { step, fixture, uses }

effect Db =
  .get(): Int

@fixture
fn broken(): Db =
  if 1 > 0 then bug("no database")
  .get() => 1

test "steps" {
  step("add") { assert 1 == 1 }
  step("pay {1 + 1}") {
    step("card") { assert 1 == 1 }
    assert 1 == 2
  }
}

test "after a step" {
  step("add") { assert 1 == 1 }
  assert 1 == 2
}

@uses(broken)
test "setup" { assert get() == 1 }
X
cd $D/parts || exit 1
run test parts.sndl
expect "the part that failed" \
'  in the step "pay 2"
  in the setup of its fixtures' "$(grep '^  in ' $D/log)"
# a test with a limit of its own
mkdir -p $D/own
cat > $D/own/own.sndl <<'X'
import std/test { timeLimit }

@timeLimit(seconds: 1)
test "loops" {
  var n = 0
  while true
    n = if n > 5 then 0 else n + 1
}

test "after" { assert true }
X
cd $D/own || exit 1
run test own.sndl
expect "a limit that a test sets itself" \
"fail       loops: it ran longer than 1 s
pass       after
tests: 2 blocks, 1 passed, 1 failed, 0 not built, \
0 skipped, 0 failed as expected
exit 1" "$(cat $D/log; echo "exit $code")"
sed -i 's/seconds: 1/1/' own.sndl
run test own.sndl
grep -q 'is written `@timeLimit(seconds: 5)`' $D/log
expect "a bare number is refused" "0 1" "$? $code"
# a seed whose values failed is tried again
mkdir -p $D/seed
cat > $D/seed/seed.sndl <<'X'
import std/test { Arbitrary }

test "all small" {
  let n = arbitrary<Int>()
  assert n < 5 and n > -5
}
X
cd $D/seed || exit 1
run test --seed 7 seed.sndl
run test seed.sndl
grep -q 'trying the seed 7 again' $D/log && grep -q ', seed 7: ' $D/log
expect "the failing seed is kept" 0 $?
printf 'test "all small" { assert true }\n' > seed.sndl
run test seed.sndl
run test seed.sndl
grep -q 'trying the seed' $D/log
expect "and forgotten once the run passes" 1 $?
# an error in a module of the package that only a
# test file imports stops the run, as a build does
mkdir -p $D/seen/src/seen/part $D/seen/tests
cd $D/seen || exit 1
printf '[package]\nname = "me/seen"\nversion = "0.1.0"\nkind = "app"\n' > package.toml
printf 'fn main() = print(1)\n' > src/seen/main.sndl
printf 'pub fn first(): Int = 1\npub fn wrong(): Int = "text"\n' \
  > src/seen/part/part.sndl
printf 'import seen.part as part\n\ntest "first" { assert part.first() == 1 }\n' \
  > tests/part.sndl
run test
grep -q 'part.sndl:2:23: expected `Int`, found `Str`' $D/log
expect "an error beside the tests is shown" "0 1" "$? $code"
expect "and no block runs" 0 "$(grep -c '^tests: ' $D/log)"
# the line by which a runner asks to be started
# again is not one a test can print, and what one
# run hands on does not reach a run inside it
mkdir -p $D/mark
cat > $D/mark/mark.sndl <<'X'
test "one" { assert 1 == 2 }
test "prints a mark" {
  print("sndl-resume: 0 0 0 0 0 0 0")
}
X
cd $D/mark || exit 1
SNDL_TEST_RESUME="1 0 0 0 0 0 0" run test mark.sndl
grep -q '^tests: 2 blocks, 1 passed, 1 failed' $D/log
expect "a printed mark restarts nothing" "0 1" "$? $code"
# the text of a failed assert ends with its
# condition, also when a `"""` text is in it
mkdir -p $D/long
cat > $D/long/long.sndl <<'X'
test "a long text" {
  let s = "x"
  assert s.startsWith("""
    one (
    """)
  print("after")
}
X
cd $D/long || exit 1
run test long.sndl
grep -c 'print\|after' $D/log > $D/n
expect "a failed assert ends where its condition does" 0 "$(cat $D/n)"
grep -q 'assert failed: s.startsWith(""" one ( """)' $D/log
expect "and has the lines of its text" 0 $?
# a target with a slash at its end is the same
# target: its tests find the files they embed
mkdir -p $D/slash/src/slash $D/slash/tests $D/slash/data
cat > $D/slash/package.toml <<'X'
[package]
name    = "ext/slash"
version = "0.1.0"
kind    = "library"
exports = ["slash"]
X
cat > $D/slash/src/slash/slash.sndl <<'X'
pub fn twice(n: Int): Int = n + n
X
echo "four" > $D/slash/data/word.txt
cat > $D/slash/tests/slash.sndl <<'X'
import ext/slash

let word: Str = embed("data/word.txt")

test "the file of the package" {
  assert word.trim == "four" and slash.twice(2) == 4
}
X
cd $D || exit 1
run test slash/
expect "a target with a slash at its end" 0 $code
grep -q "1 passed" $D/log; expect "and its test passes" 0 $?
# the examples of a doc comment are a text that the
# checker makes: the second run asks for no file of
# that name, and takes the result from the cache
mkdir -p $D/ex/src/ex
cat > $D/ex/package.toml <<'X'
[package]
name    = "app/ex"
version = "0.1.0"
kind    = "library"
exports = ["ex"]
X
cat > $D/ex/src/ex/ex.sndl <<'X'
//! Numbers.

/// Twice a number.
///
/// @param(x) The number.
/// @returns Twice `x`.
/// @example
///   assert twice(2) == 4
pub fn twice(x: Int): Int = x * 2
X
(cd $D/ex && $SNDL test --times . > $D/log 2>&1)
expect "a package with an example is built" "0 1" \
  "$? $(grep -c '^link ' $D/log)"
(cd $D/ex && $SNDL test --times . > $D/log 2>&1)
expect "and its second run builds nothing" "0 0 1" \
  "$? $(grep -c '^link ' $D/log) $(grep -c '^pass ' $D/log)"
cd /
rm -rf $D
exit $bad
