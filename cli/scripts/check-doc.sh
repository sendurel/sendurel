#!/bin/sh
# cli/scripts/check-doc.sh [--accept]
# `sndl doc` on the package compiler/doc/data/shop,
# which has each kind of declaration, a broken link
# and a failing example: the model and the pages are
# compared with the kept texts of
# compiler/doc/data/kept, `--check` finds the link
# and the example, a dependency gets its pages, and
# the script of the search ranks an index. SNDL is the
# tool. `--accept` writes the kept texts anew. Run
# from the root.
SNDL=$(realpath "${SNDL:-out/ci/sndl}")
export SNDL_HOME=$(pwd)
KEPT=$(pwd)/compiler/doc/data/kept
SEARCH=$(pwd)/cli/scripts/check-doc-search.js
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
there() {
  if [ -e "$2" ]; then echo "pass  $1"
  else bad=1; echo "FAIL  $1: $2 is not there"; fi
}
gone() {
  if [ -e "$2" ]; then bad=1; echo "FAIL  $1: $2 is there"
  else echo "pass  $1"; fi
}
run() { "$SNDL" "$@" > $D/log 2>&1; code=$?; }

cp -r compiler/doc/data/shop $D/shop
cd $D || exit 1

# the model
"$SNDL" doc --json shop > $D/shop.json 2> $D/log
expect "the model of a package" 0 $?
"$SNDL" doc --json shop > $D/again.json 2>> $D/log
if cmp -s $D/shop.json $D/again.json; then echo "pass  the same bytes twice"
else bad=1; echo "FAIL  the same bytes twice"; fi

# the pages
run doc shop
expect "the pages of a package" 0 $code
has "the page it names" "doc: shop/out/doc/acme/shop/index.html"
P=$D/shop/out/doc
for f in style.css search.js acme/shop/index.html acme/shop/shop.html \
    acme/shop/shop.rates.html acme/shop/docs/guide.html \
    acme/shop/search-index.js; do
  if [ -s $P/$f ]; then echo "pass  $f is written"
  else bad=1; echo "FAIL  $f is written"; fi
done
if [ "$1" = "--accept" ]; then
  rm -rf "$KEPT"
  mkdir -p "$KEPT"
  cp -r $P/acme "$KEPT/acme"
  cp $D/shop.json "$KEPT/shop.json"
  echo "kept texts written: $KEPT"
fi
if diff -r $P/acme "$KEPT/acme" > $D/log 2>&1 \
    && diff $D/shop.json "$KEPT/shop.json" >> $D/log 2>&1; then
  echo "pass  the model and the pages are the kept ones"
else
  bad=1; echo "FAIL  the model and the pages are the kept ones"
  head -40 $D/log
fi

# what a text of a comment may not bring into a page
grep -q "&lt;b&gt;HTML in a text" $P/acme/shop/index.html
expect "HTML of a text is shown as text" 0 $?
expect "no script but the two of the search" 2 \
  "$(grep -c "<script" $P/acme/shop/index.html)"
grep -q 'href="shop.rates.html#Rates"' $P/acme/shop/shop.html
expect "a link into another module" 0 $?
grep -q 'href="../../std/core/core.html#Str"' $P/acme/shop/shop.html
expect "a link into a dependency" 0 $?
grep -q 'href="../shop.html#Order.lines"' $P/acme/shop/docs/guide.html
expect "a link of a page of docs/" 0 $?

# --check: the link, then the example
run doc --check shop
expect "a broken link" 1 $code
has "its place" "src/shop/shop.sndl:73:6: \`[nowhere]\` links to a name"
has "the rule" "[R31]"
has "one of a page" "docs/guide.md: \`[shop.nothing]\` links to a name"
sed -i 's/\[nowhere\]/`nowhere`/' shop/src/shop/shop.sndl
sed -i 's/ \[shop.nothing\] is not there.//' shop/docs/guide.md
run doc --check shop
expect "a failing example" 1 $code
has "its name" "fail       withTax, example 1: bug: assert failed"
has "its place" "src/shop/shop.sndl#examples"
has "the others ran" "pass       total, example 1"
sed -i 's/== 128/== 127/' shop/src/shop/shop.sndl
run doc --check shop
expect "a package with nothing wrong" 0 $code

# a dependency
mkdir -p app/src
cat > app/package.toml <<'X'
[package]
name    = "acme/app"
version = "0.1.0"
kind    = "app"

[dependencies]
"acme/shop" = { path = "../shop" }
X
cat > app/src/main.sndl <<'X'
import acme/shop

fn main() =
  print(shop.total(shop.Order([])).units)
X
cd app || exit 1
run doc acme/shop
expect "the pages of a dependency" 0 $code
has "stand with the package's own" "doc: out/doc/acme/shop/index.html"
run doc acme/other
expect "a name that is no dependency" 2 $code
has "is said" "has no dependency of that name"
run doc
expect "the pages of the app" 0 $code
grep -q 'href="../../acme/shop/index.html"' out/doc/acme/app/index.html
expect "which link to the dependency" 0 $?
run doc std/json
expect "a package of the standard library, from a package" 0 $code
there "its pages" out/doc/std/json/index.html
# only what a run wrote is removed by the next
echo mine > out/doc/acme/app/mine.txt
echo old > out/doc/acme/app/old.html
echo old.html >> out/doc/acme/app/.written
run doc
there "a file of another stays" out/doc/acme/app/mine.txt
gone "a page of an earlier run goes" out/doc/acme/app/old.html
cd $D || exit 1

# a folder that is no package is refused, and
# nothing beside the pages is removed
mkdir -p w/sub w/out/bin w/out/doc/other
cd w || exit 1
echo 'fn main() = print(1)' > a.sndl
echo b > out/bin/app; echo o > out/doc/other/o
run doc .
expect "a folder with no manifest" 2 $code
has "is said" "has no package.toml"
cd sub || exit 1
run doc ..
expect "the folder above with no manifest" 2 $code
cd .. || exit 1
there "a program in out/ stays" out/bin/app
there "the pages of another stay" out/doc/other/o
run doc a.sndl
expect "a file alone" 0 $code
there "its pages" out/doc/a/index.html
there "the pages of another still stay" out/doc/other/o
cp a.sndl ..sndl
run doc ..sndl
expect "a file whose name is no folder" 1 $code
has "is said" "cannot name the folder of the pages"
there "a program in out/ still stays" out/bin/app
cd $D || exit 1

# a module named index, and a folder of docs/ that
# links to itself
mkdir -p ix/src/p ix/src/index ix/docs
cat > ix/package.toml <<'X'
[package]
name    = "acme/ix"
version = "0.1.0"
kind    = "library"
exports = ["p", "index"]
X
echo 'pub fn one(): Int = 1' > ix/src/p/p.sndl
echo 'pub fn two(): Int = 2' > ix/src/index/index.sndl
printf '# Notes\n\nSee [the end](#the-end).\n\n## The end\n' > ix/docs/notes.md
ln -s . ix/docs/a
timeout 60 "$SNDL" doc ix > $D/log 2>&1
expect "a package with a module named index" 0 $?
grep -q "Modules" ix/out/doc/acme/ix/index.html
expect "keeps the page of the package" 0 $?
there "and the module has its own page" ix/out/doc/acme/ix/_index.html
grep -q 'id="the-end"' ix/out/doc/acme/ix/docs/notes.html
expect "a heading of a page has an id" 0 $?

# the search
if command -v node > /dev/null 2>&1; then
  node "$SEARCH" $P/search.js $P/acme/shop/search-index.js > $D/log 2>&1
  expect "the script of the search" 0 $?
  [ -s $D/log ] && cat $D/log
else echo "skip  the script of the search: no node here"
fi

rm -rf $D
exit $bad
