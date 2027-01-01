#!/bin/sh
# cli/scripts/check-include.sh
# `include comptime { .. }` with the tool: expand,
# check, eval, run, the cache of the texts, what a
# block may not do, [include-dependencies], and the
# text that an archive keeps. SNDL is the tool. Run
# from the root, on Linux. It needs git, python3, and
# no network.
SNDL=$(realpath "${SNDL:-out/ci/sndl}")
export SNDL_HOME=$(pwd)
D=$(realpath "$(mktemp -d)")
trap 'rm -rf "$D"' EXIT
export SNDL_CONFIG= SNDL_CACHE_DIR=$D/cache
bad=0
expect() {
  if [ "$2" = "$3" ]; then echo "pass  $1"
  else bad=1; echo "FAIL  $1"; echo "  expected: $2"; echo "  found: $3"; fi
}
# has <name> <text> <part>
has() {
  case "$2" in
    *"$3"*) echo "pass  $1" ;;
    *) bad=1; echo "FAIL  $1"; echo "  expected: ... $3 ..."
      echo "  found: $2" ;;
  esac
}
hasnot() {
  case "$2" in
    *"$3"*) bad=1; echo "FAIL  $1"; echo "  found: $2" ;;
    *) echo "pass  $1" ;;
  esac
}
texts() { find "$D/cache/include" -type f | wc -l | tr -d ' '; }

# ---- the packages ----
mkdir -p "$D/gen/src/gen" "$D/lib/src/lib" "$D/lib/data" "$D/app/src/app"
cat > "$D/gen/package.toml" <<'X'
[package]
name = "acme/gen"
version = "1.0.0"
exports = ["gen"]
X
cat > "$D/gen/src/gen/gen.sndl" <<'X'
// src/gen/gen.sndl

/// A data type for each line `Name field`.
pub fn types(schema: Str): Str =
  var out = ""
  for l in schema.split("\n")
    let at = l.indexOf(" ") orelse continue
    out = out + "pub data {l[0..at]} = ({l[at + 1..]}: Int)\n"
  out

/// The system of the build.
pub fn system(): Str =
  if build.target.os == Windows then "" else "// not Windows"
X
cat > "$D/lib/package.toml" <<'X'
[package]
name = "acme/lib"
version = "1.0.0"
description = "Shapes"
license = "MIT"
exports = ["lib"]

[include-dependencies]
"acme/gen" = { path = "../gen" }
X
echo "Point x" > "$D/lib/data/shapes.txt"
block() {
  cat > "$D/lib/src/lib/lib.sndl" <<X
// src/lib/lib.sndl
import acme/gen

include comptime {
  $1
}

pub fn origin(): Point = Point(0)
X
}
GOOD='gen.types(embed<Str>("data/shapes.txt"))'
block "$GOOD"
cat > "$D/app/package.toml" <<'X'
[package]
name = "acme/app"
version = "1.0.0"
kind = "app"

[dependencies]
"acme/lib" = { path = "../lib" }
X
cat > "$D/app/src/app/main.sndl" <<'X'
// src/app/main.sndl
import acme/lib


fn main() = print(lib.origin().x == 0)
X

# ---- a package with a block ----
cd "$D/lib" || exit 1
expect "expand prints the text" "pub data Point = (x: Int)" \
  "$("$SNDL" expand 2>&1)"
expect "expand of a file" "pub data Point = (x: Int)" \
  "$("$SNDL" expand src/lib/lib.sndl 2>&1)"
expect "check" "check: 0 errors, 0 warnings" "$("$SNDL" check 2>&1)"
expect "fmt changes nothing" "" "$("$SNDL" fmt 2>&1)"
cd "$D/app" || exit 1
expect "a program runs on the interpreter" true "$("$SNDL" eval 2>&1)"
expect "a program runs" true "$("$SNDL" run 2>&1)"
sed -i 's/: Int)/: Int, more: Int = 7)/' ../gen/src/gen/gen.sndl
sed -i 's/origin().x == 0/origin().more/' src/app/main.sndl
expect "a change of the package of the block" 7 "$("$SNDL" run 2>&1)"
sed -i 's/, more: Int = 7)/)/' ../gen/src/gen/gen.sndl
sed -i 's/origin().more/origin().x == 0/' src/app/main.sndl
expect "and back" true "$("$SNDL" run 2>&1)"
cd "$D/lib" || exit 1
"$SNDL" check > /dev/null 2>&1
N=$(texts)
echo "// a comment" >> src/lib/lib.sndl
"$SNDL" check > /dev/null 2>&1
expect "another line of the file runs no block" "$N" "$(texts)"
echo "Size w" >> data/shapes.txt
has "a changed file is read" "$("$SNDL" expand 2>&1)" "pub data Size"
sed -i 's/: Int)/: Float)/' ../gen/src/gen/gen.sndl
has "a changed package is used" "$("$SNDL" expand 2>&1)" "(x: Float)"
sed -i 's/: Float)/: Int)/' ../gen/src/gen/gen.sndl

mkdir tests
cat > tests/shapes.sndl <<'X'
// tests/shapes.sndl
import lib

include comptime { "fn two(): Int = 2\n" }

test "a name of the text" {
  assert lib.Point(two()).x == 2
}
X
T=$("$SNDL" test 2>&1)
has "the tests of a package" "$T" "1 passed"
rm -r tests

# ---- mistakes ----
out() { "$SNDL" check 2>&1; }
block '"pub data Point = (x: Intt)\n"'
T=$(out)
has "a message in the text" "$T" \
  "src/lib/lib.sndl#included:1:22: no type \`Intt\`"
has "it names the include" "$T" "  included here  src/lib/lib.sndl:4:1"
has "expand shows a text with a mistake" "$("$SNDL" expand 2>&1)" "Intt"
block 'gen.system()'
has "a block that reads the build" "$(out)" \
  "lib.sndl:4:1: the block of this \`include\` reads the build"
block 'origin().show'
T=$(out)
has "a name of its own package" "$T" "nothing of its own package"
hasnot "the names it would have given are not told" "$T" "no type \`Point\`"
block '3'
has "another type" "$(out)" "lib.sndl:5:3: expected \`Str\`"
block 'bug("no schema")'
has "a bug" "$(out)" "a bug leaves this comptime block: no schema"
block '"include comptime \{\n  \"\"\n}\n"'
has "an include in the text" "$(out)" "has no \`include\` of its own"
block "$GOOD"
printf '\ninclude comptime { "" }\n' >> src/lib/lib.sndl
has "two in a file" "$(out)" "lib.sndl:10:1: a file has one \`include\`"
block "$GOOD"
echo 'pub fn more(): Str = gen.types("A b")' >> src/lib/lib.sndl
has "the code beside the block" "$(out)" "lib.sndl:9:22:"
block "$GOOD"
printf 'import acme/gen\n\npub fn f(): Int = 1\n' > src/lib/other.sndl
has "an import in another file" "$(out)" "under [include-dependencies]"
rm src/lib/other.sndl
echo "" > src/lib/stray.included.sndl
has "a kept text of no file" "$(out)" "stray.included.sndl"
rm src/lib/stray.included.sndl
echo "pub data Point = (y: Int)" > src/lib/lib.included.sndl
has "a kept text that is old" "$(out)" "holds another text"
rm src/lib/lib.included.sndl
expect "right again" "check: 0 errors, 0 warnings" "$(out)"

# ---- other systems ----
cat > src/lib/windows.sndl <<'X'
@file:when(build.target.os == Windows)

include comptime { "pub fn win(): Int = 1\n" }
X
expect "a block in a file for Windows" "check: 0 errors, 0 warnings" "$(out)"
has "expand shows it" "$("$SNDL" expand 2>&1)" "pub fn win()"
expect "check for Windows" "check: 0 errors, 0 warnings" \
  "$("$SNDL" check --target windows-x64 2>&1)"

# ---- the archive ----
printf 'include comptime { "let t: Str = comptime %s\\n" }\n' \
  '\{ embed(\"note.txt\") }' > src/lib/note.sndl
echo note > note.txt
T=$("$SNDL" pack 2>&1)
expect "a text that embeds a file the archive lacks" 1 $?
has "says why" "$T" "the text of the \`include\` in \`src/lib/note.sndl\` embeds"
rm src/lib/note.sndl note.txt
"$SNDL" pack > "$D/log" 2>&1
expect "pack" 0 $?
A=out/pack/acme.lib-1.0.0.sndlib
L=$(python3 -m zipfile -l "$A")
has "the text is in the archive" "$L" "src/lib/lib.included.sndl"
has "that for Windows too" "$L" "src/lib/windows.included.sndl"
hasnot "a file the block read is not" "$L" "shapes.txt"
T=$(python3 -c 'import sys, zipfile
print(zipfile.ZipFile(sys.argv[1]).read("package.toml").decode())' "$A")
hasnot "nor the package of the block" "$T" "acme/gen"
[ -e src/lib/lib.included.sndl ]
expect "the source stays as it is" 1 $?
cp "$A" "$D/lib.sndlib"
mv "$D/gen" "$D/gone"
cd "$D/app" || exit 1
sed -i 's/{ path.*/{ url = "..\/lib.sndlib" }/' package.toml
expect "a program of the archive" true "$("$SNDL" eval 2>/dev/null)"
expect "and built" true "$("$SNDL" run 2>/dev/null)"
hasnot "the lockfile has no package of the block" "$(cat package.lock)" \
  "acme/gen"
mkdir "$D/open"
python3 -m zipfile -e "$D/lib.sndlib" "$D/open"
cd "$D/open" || exit 1
expect "the unpacked archive checks alone" "check: 0 errors, 0 warnings" \
  "$("$SNDL" check 2>&1)"
cd "$D/app" || exit 1
cp package.toml "$D/url.toml"
sed -i 's/{ url.*/{ path = "..\/open" }/' package.toml
has "a folder with its files is no archive" "$("$SNDL" check 2>&1)" \
  "depend on the archive, with \`url\`"
mv "$D/gone" "$D/gen"
echo 'pub fn kept(): Int = 1' > "$D/lib/src/lib/lib.included.sndl"
sed -i 's/{ path.*/{ path = "..\/lib" }/' package.toml
has "a kept text in a folder is not read" "$("$SNDL" eval 2>&1)" \
  "holds another text than this block gives"
has "nor in a build" "$("$SNDL" build 2>&1)" \
  "holds another text than this block gives"
rm "$D/lib/src/lib/lib.included.sndl"
cp "$D/url.toml" package.toml

# ---- a repository ----
mkdir "$D/repo"
cp -r "$D/gen" "$D/lib" "$D/repo"
rm -rf "$D/repo/lib/out" "$D/repo/lib/package.lock"
printf 'members = ["gen", "lib"]\n' > "$D/repo/workspace.toml"
(cd "$D/repo" && git init -q && git add . \
  && git -c user.name=a -c user.email=a@b commit -qm a && git tag v1.0.0)
cd "$D/app" || exit 1
sed -i "s|{ url.*|{ git = \"file://$D/repo\", tag = \"v1.0.0\" }|" package.toml
expect "a package from a repository runs its block" true \
  "$("$SNDL" eval 2>/dev/null)"

# ---- add, remove and program files ----
mkdir -p "$D/new/src/new"
printf '[package]\nname = "acme/new"\nversion = "1.0.0"\n' \
  > "$D/new/package.toml"
cd "$D/new" || exit 1
"$SNDL" add --include --path ../gen > /dev/null 2>&1
has "add --include" "$(cat package.toml)" "[include-dependencies]
\"acme/gen\" = { path = \"../gen\" }"
"$SNDL" add --include acme/gen --allow Fs > /dev/null 2>&1
expect "a line allows nothing" 2 $?
"$SNDL" remove acme/gen > /dev/null 2>&1
hasnot "remove" "$(cat package.toml)" "acme/gen"
cat > "$D/one.sndl" <<'X'
//: [include-dependencies]
//: "acme/gen" = { path = "gen" }
import acme/gen

include comptime { gen.types("Point x") }

fn main() = print(Point(1).x)
X
cd "$D" || exit 1
expect "a program file" 1 "$("$SNDL" eval one.sndl 2>/dev/null)"
expect "and built" 1 "$("$SNDL" run one.sndl 2>/dev/null)"
"$SNDL" new acme/one --from one.sndl > /dev/null 2>&1
expect "a package of it" 1 "$(cd one && "$SNDL" eval 2>/dev/null)"

# ---- ext/schema, which the toolchain has ----
mkdir -p "$D/shop/src/shop" "$D/shop/data"
cat > "$D/shop/package.toml" <<'X'
[package]
name = "acme/shop"
version = "1.0.0"
kind = "app"
X
cd "$D/shop" || exit 1
"$SNDL" add --include ext/schema > /dev/null 2>&1
expect "add of an extended package" 0 $?
cat > data/shop.schema <<'X'
# Who buys.
record Customer
  id: Int
  email: Str?
  orders: [Order]

record Order
  state: State

choice State
  Open
  Sent
X
cat > src/shop/main.sndl <<'X'
// src/shop/main.sndl
import ext/schema
import std/json

include comptime {
  schema.types(embed<Str>("data/shop.schema"))
}

fn main() = print(json.encode(Customer(1, None, [Order(Sent)])))
X
R='{"id":1,"orders":[{"state":"Sent"}]}'
expect "types from a schema" "$R" "$("$SNDL" eval 2>&1)"
expect "and built" "$R" "$("$SNDL" run 2>&1)"
sed -i 's/id: Int/id/' data/shop.schema
has "a mistake in the schema" "$("$SNDL" check 2>&1)" \
  "line 3 of the schema: a field is written \`name: type\`"

[ $bad = 0 ] && echo "check-include: all pass"
exit $bad
