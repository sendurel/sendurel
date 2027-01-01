#!/bin/sh
# cli/scripts/check-packages.sh
# Dependencies by git, `package.lock`,
# `workspace.toml`, `sndl add` and `sndl remove`,
# on small repositories made in a temporary folder
# and read through `file://`. SNDL is the tool. Run
# from the root. It needs git.
SNDL=$(realpath "${SNDL:-out/p9/fp/gen2}")
export SNDL_HOME=$(pwd)
D=$(mktemp -d)
trap 'rm -rf "$D"' EXIT
export SNDL_CONFIG= SNDL_CACHE_DIR=$D/cache
export GIT_CONFIG_GLOBAL=$D/gitconfig GIT_CONFIG_NOSYSTEM=1
git config --global user.name t
git config --global user.email t@example.org
git config --global init.defaultBranch main
# what a machine may set must not reach the files
git config --global core.autocrlf true
git config --global core.safecrlf false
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
# package <folder> <name> <kind> <version>
package() {
  mkdir -p "$1"
  printf '[package]\nname = "%s"\nversion = "%s"\nkind = "%s"\n' \
    "$2" "$4" "$3" > "$1/package.toml"
  # a library exports the module of its name
  [ "$3" != library ] ||
    printf 'exports = ["%s"]\n' "${2#*/}" >> "$1/package.toml"
}
commit() { git -C "$1" add -A; git -C "$1" commit -qm "$2"; }
U=file://$D

# csv: one package at the root, two tags
git init -q "$D/csv"
package "$D/csv" acme/csv library 1.0.0
mkdir -p "$D/csv/src/csv"
echo 'pub fn which(): Str = "csv 1.0"' > "$D/csv/src/csv/csv.sndl"
printf 'a\r\nb\n' > "$D/csv/kept.txt"
ln -s /etc/passwd "$D/csv/link"
# more files than one question to git takes
for i in $(seq 1 200); do echo "$i" > "$D/csv/f$i"; done
commit "$D/csv" one
git -C "$D/csv" tag -a v1.0.0 -m one
V1=$(git -C "$D/csv" rev-parse HEAD)
sed -i 's/1\.0\.0/1.10.0/' "$D/csv/package.toml"
sed -i 's/1\.0/1.10/' "$D/csv/src/csv/csv.sndl"
commit "$D/csv" two
git -C "$D/csv" tag v1.10.0
git -C "$D/csv" tag v1.9.0 "$V1"
git -C "$D/csv" tag not-a-version
V2=$(git -C "$D/csv" rev-parse HEAD)

# bare: a package and no tag
git init -q "$D/bare"
package "$D/bare" acme/bare library 1.0.0
commit "$D/bare" one

# mono: a workspace of two packages, where one uses
# the other by its path, and csv by git
git init -q "$D/mono"
printf 'members = ["libs/*"]\n' > "$D/mono/workspace.toml"
package "$D/mono/libs/table" acme/table library 0.2.0
cat >> "$D/mono/libs/table/package.toml" <<X
[dependencies]
"acme/cell" = { path = "../cell" }
"acme/csv" = { git = "$U/csv", tag = "v1.0.0" }
X
mkdir -p "$D/mono/libs/table/src/table"
cat > "$D/mono/libs/table/src/table/table.sndl" <<'X'
import acme/cell
import acme/csv

pub fn all(): Str = "table, {cell.one()}, {csv.which()}"
X
package "$D/mono/libs/cell" acme/cell library 0.2.0
mkdir -p "$D/mono/libs/cell/src/cell"
echo 'pub fn one(): Str = "cell"' > "$D/mono/libs/cell/src/cell/cell.sndl"
commit "$D/mono" one
git -C "$D/mono" tag v0.2.0

# app: uses table, and what comes with it
package "$D/app" acme/app app 0.1.0
mkdir -p "$D/app/src/app"
cat > "$D/app/src/app/main.sndl" <<'X'
import acme/table

fn main() =
  print(table.all())
X
cd "$D/app" || exit 1
expect "add writes the line" \
  "acme/table = { git = \"$U/mono\", tag = \"v0.2.0\" }" \
  "$("$SNDL" add acme/table --git "$U/mono" 2> log)"
has "add says what it pins" "$(cat log)" "package.lock: acme/table 0.2.0 at"
expect "the program runs" "table, cell, csv 1.0" "$("$SNDL" run 2> log)"
expect "nothing is fetched again" "" "$(grep fetching log)"
expect "the packages of the lockfile" "acme/cell acme/csv acme/table" \
  "$(sed -n 's/^name = "\(.*\)"/\1/p' package.lock | tr '\n' ' ' \
    | sed 's/ $//')"
has "the lockfile has the commit" "$(cat package.lock)" "commit = \"$V1\""
S=$(ls -d "$D"/cache/git/csv-*/"$V1")
expect "the bytes are those of git" "same" \
  "$(git -C "$D/csv" show "$V1:kept.txt" | cmp - "$S/kept.txt" && echo same)"
expect "a link is a text" "/etc/passwd" \
  "$([ -L "$S/link" ] || cat "$S/link")"
if command -v b3sum > /dev/null; then
  H=$(cd "$S" && find . -type f | sed 's/^\.\///' | LC_ALL=C sort \
    | xargs b3sum | b3sum | cut -d' ' -f1)
  has "the hash is that of b3sum" "$(cat package.lock)" "blake3:$H"
fi
expect "no path of the machine in the program" 1 \
  "$(grep -c "$D/cache" out/debug/app > /dev/null; echo $?)"

# the lockfile pins: the tag moves, the build stays
git -C "$D/csv" tag -f v1.0.0 "$V2" > /dev/null
expect "a moved tag changes nothing" "table, cell, csv 1.0" \
  "$("$SNDL" run 2> log)"
mv "$D/cache" "$D/cache1"
expect "nor with an empty cache" "table, cell, csv 1.0" \
  "$("$SNDL" run 2> log)"
rm -rf "$D/cache"
"$SNDL" check --offline > log 2>&1
expect "--offline fetches nothing" 1 $?
has "and says so" "$(cat log)" "is not in the cache, and --offline"
mv "$D/cache1" "$D/cache"
"$SNDL" check --offline > log 2>&1
expect "--offline with the cache" 0 $?
git -C "$D/csv" tag -f v1.0.0 "$V1" > /dev/null
cp package.lock lock
"$SNDL" check --locked > log 2>&1
expect "--locked with a lockfile that fits" 0 $?
rm package.lock
"$SNDL" check --locked > log 2>&1
expect "--locked with none" 1 $?
has "and says why" "$(cat log)" "package.lock does not pin the tag"
expect "it writes none" "" "$(ls package.lock 2> /dev/null)"
grep -v '^dependencies' lock > package.lock
cp package.lock short
"$SNDL" build --locked > log 2>&1
expect "--locked with one that does not fit" 1 $?
has "and says what to do" "$(cat log)" "run the command without --locked"
cmp -s short package.lock
expect "it stays as it was" 0 $?
cp lock package.lock
sed -i 's/^hash = "blake3:..../hash = "blake3:0000/' package.lock
"$SNDL" check > log 2>&1
expect "another hash stops the build" 1 $?
has "and is named" "$(cat log)" "and package.lock says blake3:0000"
cp lock package.lock

# the target's own line wins
expect "add takes the highest version" \
  "acme/csv = { git = \"$U/csv\", tag = \"v1.10.0\" }" \
  "$("$SNDL" add --git "$U/csv" 2> log)"
expect "the own line wins" "table, cell, csv 1.10" "$("$SNDL" run 2> log)"
expect "add changes a line" \
  "acme/csv = { git = \"$U/csv\", rev = \"$V1\" }" \
  "$("$SNDL" add acme/csv --rev "$V1" 2> log)"
expect "a rev is built" "table, cell, csv 1.0" "$("$SNDL" run 2> log)"
cp package.toml kept.toml
expect "add keeps the source of a line" \
  "acme/csv = { allow = [\"Fs\"], git = \"$U/csv\", rev = \"$V1\" }" \
  "$("$SNDL" add acme/csv --allow Fs 2> log)"
has "the lockfile has what is allowed" "$(cat package.lock)" \
  'effects = ["Fs"]'

# what add refuses changes nothing
cp package.toml before.toml
no() {
  name=$1; part=$2; shift 2
  "$SNDL" add "$@" > log 2>&1
  expect "$name: refused" 1 $?
  has "$name: says why" "$(cat log)" "$part"
  cmp -s package.toml before.toml || { bad=1; echo "FAIL  $name wrote"; }
}
no "a tag that is not there" 'the tag `v9`' acme/csv --git "$U/csv" --tag v9
no "a short commit" "the whole name of a commit" acme/csv --rev "${V1%????}"
no "a name that is not there" 'no package `acme/x`' acme/x --git "$U/mono"
no "two packages and no name" "name one" --git "$U/mono"
no "an address with http" "is not https://" --git http://example.org/x
no "an address that runs a command" "is not https://" \
  --git "ext::sh"
no "a folder that is no repository" "cannot be read" --git "$U/app"
no "a repository with no version" "no tag of" --git "$U/bare"
no "a grant that is none" "is not a grant" acme/csv --grant all

# what a manifest may say wrong
line() {
  printf '[package]\nname = "acme/app"\nversion = "0.1.0"\nkind = "app"\n' \
    > package.toml
  printf '[dependencies]\n%s\n' "$1" >> package.toml
  "$SNDL" check > log 2>&1
  has "$2" "$(cat log)" "$2"
}
line '"acme/x" = "1.0"' "and this tool has none yet"
line '"acme/x" = { path = "../csv" }' 'is `acme/csv`'
line '"sndl/runtime" = { path = "../csv" }' "no package depends on it"
line "\"acme/csv\" = { git = \"$U/csv\", tag = \"v1.0.0\", version = \"2.0\" }" \
  "it takes the versions of 2.0, and the one found is 1.0.0"
line "\"acme/csv\" = { git = \"$U/csv\", tag = \"v1.0.0\", alow = [] }" \
  "unknown key alow"

# a line of its own, and a grant
printf 'import acme/csv\nimport acme/table\n\nfn main() =
  print(csv.which() + table.all())\n' > src/app/main.sndl
line "\"acme/table\" = { git = \"$U/mono\", tag = \"v0.2.0\" }" \
  '`acme/csv` is not in the [dependencies] of this package'
"$SNDL" build > log 2>&1
expect "an unlisted package stops a build" 1 $?
printf 'import acme/raw\n\nfn main() = print("{raw.pid() > 0}")\n' \
  > src/app/main.sndl
package "$D/raw" acme/raw library 0.1.0
mkdir -p "$D/raw/src/raw"
printf 'extern "C"\n  fn getpid(): I32\n\npub fn pid(): I32 = unsafe getpid()\n' \
  > "$D/raw/src/raw/raw.sndl"
line '"acme/raw" = { path = "../raw" }' 'write grant = ["native", "unsafe"]'
"$SNDL" build > log 2>&1
expect "a missing grant stops a build" 1 $?
"$SNDL" add acme/raw --grant native,unsafe > log 2>&1
expect "a granted one runs" "true" "$("$SNDL" run 2> log)"

# two packages that ask for different ones
package "$D/other" acme/other library 0.1.0
printf '[dependencies]\n"acme/csv" = { git = "%s", tag = "v1.10.0" }\n' \
  "$U/csv" >> "$D/other/package.toml"
line "\"acme/other\" = { path = \"../other\" }
\"acme/table\" = { git = \"$U/mono\", tag = \"v0.2.0\" }" \
  'two different packages `acme/csv` are asked for'

# a workspace has one lockfile, beside its file
mkdir "$D/ws"
printf 'members = ["*"]\nexclude = ["skipped"]\n' > "$D/ws/workspace.toml"
package "$D/ws/skipped" acme/skipped library 0.1.0
package "$D/ws/lib" acme/lib library 0.1.0
printf '[dependencies]\n"acme/csv" = { git = "%s", tag = "v1.0.0" }\n' \
  "$U/csv" >> "$D/ws/lib/package.toml"
mkdir -p "$D/ws/lib/src/lib" "$D/ws/lib/tests" "$D/ws/tool/src/tool"
cat > "$D/ws/lib/src/lib/lib.sndl" <<'X'
import acme/csv

pub fn name(): Str = "lib over {csv.which()}"
X
cat > "$D/ws/lib/tests/lib.sndl" <<'X'
import acme/lib

test "name" {
  assert lib.name() == "lib over csv 1.0"
}
X
package "$D/ws/tool" acme/tool app 0.1.0
printf '[dependencies]\n"acme/lib" = { path = "../lib" }\n' \
  >> "$D/ws/tool/package.toml"
cat > "$D/ws/tool/src/tool/main.sndl" <<'X'
import acme/lib

fn main() =
  print(lib.name())
X
cd "$D/ws/tool" || exit 1
expect "a member runs" "lib over csv 1.0" "$("$SNDL" run 2> "$D/log")"
expect "one lockfile, beside workspace.toml" "$D/ws/package.lock" \
  "$(find "$D/ws" -name package.lock)"
has "a member another names is in it" "$(cat "$D/ws/package.lock")" \
  'path = "lib"'
cd "$D/ws" || exit 1
cp package.lock lock
"$SNDL" check > "$D/log" 2>&1
expect "check of a workspace" 0 $?
expect "it takes each member" "== lib == tool" \
  "$(grep '^==' "$D/log" | tr '\n' ' ' | sed 's/ $//')"
expect "test of a workspace" 0 "$("$SNDL" test > "$D/log" 2>&1; echo $?)"
has "it runs the members' tests" "$(cat "$D/log")" "pass       name"
expect "build of a workspace" 0 "$("$SNDL" build > "$D/log" 2>&1; echo $?)"
expect "the program of a member" "lib over csv 1.0" "$(tool/out/bin/tool)"
expect "run wants a member" 2 "$("$SNDL" run > "$D/log" 2>&1; echo $?)"
cmp -s lock package.lock
expect "the lockfile stays the same" 0 $?

# a repository that names its objects with SHA-256:
# a commit of it has 64 digits
git init -q --object-format=sha256 "$D/long"
package "$D/long" acme/long library 2.0.0
mkdir -p "$D/long/src/long"
echo 'pub fn which(): Str = "long 2.0"' > "$D/long/src/long/long.sndl"
commit "$D/long" one
git -C "$D/long" tag v2.0.0
L1=$(git -C "$D/long" rev-parse HEAD)
expect "its commit has 64 digits" 64 "${#L1}"
package "$D/uses" acme/uses app 0.1.0
mkdir -p "$D/uses/src/uses"
cat > "$D/uses/src/uses/main.sndl" <<X
import acme/long

fn main() needs Console =
  print(long.which())
X
echo '// a second commit' >> "$D/long/src/long/long.sndl"
commit "$D/long" two
L2=$(git -C "$D/long" rev-parse HEAD)
git -C "$D/long" tag v2.0.1
cd "$D/uses" || exit 1
expect "add by a commit of 64 digits" \
  "acme/long = { git = \"$U/long\", rev = \"$L2\" }" \
  "$("$SNDL" add acme/long --git "$U/long" --rev "$L2" 2> log)"
expect "it is built" "long 2.0" "$("$SNDL" run 2> log)"
has "the lockfile has the whole commit" "$(cat package.lock)" \
  "commit = \"$L2\""
expect "the cache has a folder of its name" 1 \
  "$(ls -d "$D"/cache/git/*/"$L2" 2> /dev/null | wc -l | tr -d ' ')"
expect "offline, from the cache" "long 2.0" \
  "$("$SNDL" run --offline 2> log)"
"$SNDL" add acme/long --rev "${L2%????}" > log 2>&1
expect "a commit of 60 digits: refused" 1 $?
has "a commit of 60 digits: said" "$(cat log)" "40 or 64 digits"
# by a tag, with no commit locked: the tool finds
# out how the repository names its objects
rm -rf "$D/cache/git" package.lock
expect "add by a tag" \
  "acme/long = { git = \"$U/long\", tag = \"v2.0.1\" }" \
  "$("$SNDL" add acme/long --tag v2.0.1 2> log)"
expect "a tag is built" "long 2.0" "$("$SNDL" run 2> log)"
has "the tag is pinned at the commit" "$(cat package.lock)" \
  "commit = \"$L2\""
# versions by Semantic Versioning: two pre-releases
# and a build in the tags, and a package that has the
# version of its workspace
git init -q "$D/sem"
printf 'members = ["libs/*"]\n[package]\nversion = "1.0.0"\n' \
  > "$D/sem/workspace.toml"
package "$D/sem/libs/sem" acme/sem library workspace
mkdir -p "$D/sem/libs/sem/src/sem"
echo 'pub let name: Str = "sem"' > "$D/sem/libs/sem/src/sem/sem.sndl"
for v in 2.0.0-rc.2 2.0.0-rc.10+build.5 1.0.0; do
  sed -i "s/^version = .*/version = \"$v\"/" "$D/sem/workspace.toml"
  commit "$D/sem" "$v"
  git -C "$D/sem" tag "v$v"
done
package "$D/sems" acme/sems app 0.1.0-dev+local
mkdir -p "$D/sems/src/sems"
printf 'import acme/sem\n\nfn main() = print(sem.name)\n' \
  > "$D/sems/src/sems/main.sndl"
cd "$D/sems" || exit 1
expect "add takes a release before a higher pre-release" \
  "acme/sem = { git = \"$U/sem\", tag = \"v1.0.0\" }" \
  "$("$SNDL" add --git "$U/sem" 2> log)"
has "the version is the workspace's" "$(cat package.lock)" 'version = "1.0.0"'
"$SNDL" add acme/sem --tag v2.0.0-rc.10+build.5 --version 2.0 > log 2>&1
expect "a line of 2.0 and a pre-release: refused" 1 $?
has "and says why" "$(cat log)" "names one, as \`2.0.0-rc.10\`"
expect "a line that names a pre-release takes a later one" \
  "acme/sem = { git = \"$U/sem\", tag = \"v2.0.0-rc.10+build.5\", version = \"2.0.0-rc.2\" }" \
  "$("$SNDL" add acme/sem --tag v2.0.0-rc.10+build.5 \
    --version 2.0.0-rc.2 2> log)"
has "the lockfile has the whole version" "$(cat package.lock)" \
  'version = "2.0.0-rc.10+build.5"'
expect "it is built" "sem" "$("$SNDL" run 2> log)"
"$SNDL" check --locked --offline > log 2>&1
expect "and the lockfile is read again" 0 $?
git -C "$D/sem" tag -d v1.0.0 > /dev/null
expect "with no release, add takes the highest pre-release" \
  "acme/sem = { git = \"$U/sem\", tag = \"v2.0.0-rc.10+build.5\" }" \
  "$(rm package.lock; package . acme/sems app 0.1.0
    "$SNDL" add --git "$U/sem" 2> log)"
package "$D/alone" acme/alone app workspace
mkdir -p "$D/alone/src/alone"
echo 'fn main() = ()' > "$D/alone/src/alone/main.sndl"
cd "$D/alone" || exit 1
"$SNDL" check > "$D/log" 2>&1
expect "the version of no workspace: refused" 1 $?
has "and says so" "$(cat "$D/log")" 'gives a `version` under [package]'

# ---- sndl remove ----
# uses: an app with two packages by a path, one by
# git, and one for the tests
package "$D/one" acme/one library 0.1.0
mkdir -p "$D/one/src/one"
echo 'pub fn one(): Str = "one"' > "$D/one/src/one/one.sndl"
package "$D/two" acme/two library 0.1.0
mkdir -p "$D/two/src/two"
echo 'pub fn two(): Str = "two"' > "$D/two/src/two/two.sndl"
uses() {
  rm -rf "$D/uses"
  package "$D/uses" acme/uses app 0.1.0
  cat >> "$D/uses/package.toml" <<X
description = "kept"   # a note

# what it is made of
[dependencies]
"acme/one" = { path = "../one" }
# the others

# the second
"acme/two" = { path = "../two" }   # beside
"acme/table" = { git = "$U/mono", tag = "v0.2.0" }

[dev-dependencies]
# for the tests
"acme/csv" = { git = "$U/csv", tag = "v1.10.0" }
X
  mkdir -p "$D/uses/src/uses" "$D/uses/tests"
  printf 'import acme/one\n\nfn main() =\n  print(one.one())\n' \
    > "$D/uses/src/uses/main.sndl"
  cd "$D/uses" || exit 1
  "$SNDL" check > log 2>&1
}
locked() { sed -n 's/^name = "\(.*\)"/\1/p' package.lock | tr '\n' ' '; }
uses
expect "the lockfile before" \
  "acme/cell acme/csv acme/one acme/table acme/two " "$(locked)"
expect "remove says what went" "removed acme/two" \
  "$("$SNDL" remove acme/two 2> log)"
expect "remove takes the line and the comment above it, and keeps the rest" \
  'description = "kept"   # a note

# what it is made of
[dependencies]
"acme/one" = { path = "../one" }
# the others

"acme/table" = { git = "'"$U"'/mono", tag = "v0.2.0" }

[dev-dependencies]
# for the tests
"acme/csv" = { git = "'"$U"'/csv", tag = "v1.10.0" }' \
  "$(sed 1,4d package.toml)"
expect "the lockfile has it no more" \
  "acme/cell acme/csv acme/one acme/table " "$(locked)"
has "and the command says so" "$(cat log)" \
  "package.lock: acme/two is no longer in it"
expect "the program still runs" "one" "$("$SNDL" run 2> log)"
"$SNDL" check --locked --offline > log 2>&1
expect "and the lockfile fits" 0 $?

expect "several names, of both tables" "removed acme/table
removed acme/csv" "$("$SNDL" remove acme/table acme/csv acme/table 2> log)"
expect "what came with one goes with it" "acme/one " "$(locked)"
has "the table of the tests stays, empty" "$(cat package.toml)" \
  "[dev-dependencies]"
expect "no line is left of them" "" "$(grep -e csv -e table package.toml)"

# what remove refuses changes nothing
uses
cp package.toml before.toml
cp package.lock before.lock
nor() {
  name=$1; code=$2; part=$3; shift 3
  "$SNDL" remove "$@" > log 2>&1
  expect "$name: refused" "$code" $?
  has "$name: says why" "$(cat log)" "$part"
  cmp -s package.toml before.toml || { bad=1; echo "FAIL  $name wrote"; }
  cmp -s package.lock before.lock ||
    { bad=1; echo "FAIL  $name wrote the lockfile"; }
}
nor "no name" 2 "usage: sndl remove"
nor "a name with no line" 1 \
  '`acme/x` has no line under [dependencies], [dev-dependencies] or [include-dependencies]' acme/x
nor "it names the lines there are" 1 \
  'it names `acme/csv`, `acme/one`, `acme/table`, `acme/two`' acme/x
nor "one name of two with no line" 1 '`acme/x` has no line' acme/two acme/x
nor "two names with no line" 1 '`acme/x`, `acme/y` have no line' \
  acme/x acme/two acme/y
nor "an option it does not have" 2 'no option `--dev`' acme/two --dev
nor "--file with no file" 2 "usage: sndl remove" acme/two --file
nor "a file that is no program file" 1 "is no program file" acme/two \
  --file src/uses/main.sndl
cat >> package.toml <<'X'
[dependencies."acme/own"]
path = "../one"
X
cp package.toml before.toml
nor "a line written as a table of its own" 1 \
  'is written in a form this command does not change' acme/own

# a package the code still imports
uses
printf 'import acme/two.more { x }\n' > tests/t.sndl
expect "a package that is imported goes all the same" "removed acme/one" \
  "$("$SNDL" remove acme/one 2> log)"
has "and the file is named" "$(cat log)" \
  'remove: src/uses/main.sndl:1: `acme/one` is still imported'
expect "only that one" 1 "$(grep -c "still imported" log)"
"$SNDL" check > log 2>&1
expect "the check then fails" 1 $?
has "and names the import" "$(cat log)" \
  'src/uses/main.sndl:1:8: no module `acme/one` is found'
printf '[imports]\nall = ["acme/table { all }"]\n' >> package.toml
expect "--json names the file, the packages and the imports" \
  '{"file":"package.toml","imported":[{"file":"package.toml","package":"acme/table"},{"file":"tests/t.sndl","line":1,"package":"acme/two"}],"removed":["acme/two","acme/table"]}' \
  "$("$SNDL" remove --json acme/two acme/table 2> log)"
expect "and the lockfile's lines are apart from it" \
  "package.lock: acme/cell is no longer in it
package.lock: acme/table is no longer in it
package.lock: acme/two is no longer in it" "$(cat log)"

# a program file
mkdir "$D/script"
cd "$D/script" || exit 1
printf '#!/usr/bin/env sndl\n//: [dependencies]\n' > p.sndl
printf '//: # the first\n//: "acme/one" = { path = "../one" }\n' >> p.sndl
printf '//: "acme/two" = { path = "../two" }\n\nimport acme/two\n' >> p.sndl
printf '\nprint(two.two())\n' >> p.sndl
expect "remove --file" "removed acme/one" \
  "$("$SNDL" remove acme/one --file p.sndl 2> log)"
expect "the lines of the file" '#!/usr/bin/env sndl
//: [dependencies]
//: "acme/two" = { path = "../two" }

import acme/two

print(two.two())' "$(cat p.sndl)"
expect "the file runs" "two" "$("$SNDL" run p.sndl 2> log)"
"$SNDL" remove acme/two --file p.sndl > log 2>&1
has "a program file that imports it is named" "$(cat log)" \
  'remove: p.sndl:4: `acme/two` is still imported'

# a workspace: the lockfile keeps what a member uses
mkdir -p "$D/space"
printf 'members = ["a", "b"]\n' > "$D/space/workspace.toml"
for n in a b; do
  package "$D/space/$n" acme/$n library 0.1.0
  printf '[dependencies]\n"acme/csv" = { git = "%s", tag = "v1.0.0" }\n' \
    "$U/csv" >> "$D/space/$n/package.toml"
  printf '"acme/one" = { path = "../../one" }\n' >> "$D/space/$n/package.toml"
done
cd "$D/space/a" || exit 1
"$SNDL" check > log 2>&1
"$SNDL" remove acme/csv acme/one > log 2>&1
expect "remove in a member" 0 $?
has "the lockfile of the workspace keeps what the other uses" \
  "$(sed -n 's/^name = "\(.*\)"/\1/p' ../package.lock | tr '\n' ' ')" \
  "acme/csv acme/one"
cd ../b || exit 1
"$SNDL" remove acme/csv > log 2>&1
has "and lets it go with the last line" "$(cat log)" \
  "package.lock: acme/csv is no longer in it"

exit $bad
