#!/bin/sh
# cli/scripts/check-examples.sh
# `sndl test` runs the examples of doc comments:
# those of compiler/check/data/docs, then one that
# fails, one that takes an exit, one that does not
# compile and one in a package with tests/. SNDL is
# the tool. Run from the root.
SNDL=$(realpath "${SNDL:-out/p9/fp/gen2}")
export SNDL_HOME=$(pwd)
D=$(mktemp -d)
bad=0
expect() {
  if [ "$2" = "$3" ]; then echo "pass  $1"
  else bad=1; echo "FAIL  $1"; echo "  expected: $2"; echo "  found: $3"; fi
}
has() {
  if grep -qF -- "$2" $D/log; then echo "pass  $1"
  else bad=1; echo "FAIL  $1"; echo "  not found: $2"; cat $D/log; fi
}
run() { "$SNDL" "$@" > $D/log 2>&1; code=$?; }

cp -r compiler/check/data/docs compiler/check/data/docs_private $D
run test $D/docs
expect "the examples of a package" 0 $code
has "the heading" "src/billing/billing.sndl, examples"
has "the example of the module" "billing, example 1"
has "one with a provider" "withTax, example 1"
has "one with imports" "withTax, example 2"
has "one of a private function" "hidden, example 1"
has "one that is only compiled" "skip       hidden, example 2"
cat > $D/one.sndl <<'X'
/// Twice a number.
///
/// @example
///   assert twice(4) == 8
pub fn twice(n: Int): Int = n * 2
X
run test $D/one.sndl
expect "the examples of a file" 0 $code
has "its example" "twice, example 1"
run test $D/docs_private
expect "a private name in a public example" 1 $code
has "and its line" "src/shop/shop.sndl:6:14"

# a package with tests of its own: its examples run
# beside them
mkdir -p $D/docs/tests
cat > $D/docs/tests/a.sndl <<'X'
import ext/billing

test "a rate" {
  assert billing.percent(10, 50) == 5
}
X
run test $D/docs
expect "beside the tests of a package" 0 $code
has "the test" "a rate"
has "the examples too" "tests: 7 blocks, 6 passed, 0 failed, 0 not built, 1 skipped"

# a false one is named, with its reason
sed -i 's|== 127|== 128|' $D/docs/src/billing/billing.sndl
run test $D/docs
expect "a false example" 1 $code
has "its name" "fail       withTax, example 1: bug: assert failed"

# `check` compiles no example
run check $D/docs_private
expect "check leaves the examples" 0 $code
rm -rf $D
exit $bad
