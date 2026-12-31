#!/bin/sh
# cli/scripts/check-archives.sh
# `sndl pack`, dependencies by the path of an
# archive, and what a reader of an archive refuses.
# SNDL is the tool. Run from the root, on Linux. It
# needs python3, and no network.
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

# where the archives are, from each package
mkdir "$D/www"
U=../www

# ---- packing ----
B=$D/billing
mkdir -p "$B/src/billing/tax" "$B/tests" "$B/docs" "$B/data" "$B/bench"
manifest() {
  cat > "$B/package.toml" <<X
# a comment
[package]
name = "acme/billing"
version = "$1"
description = "Invoices"
license = "MIT"
exports = ["billing", "billing.tax"]
[dev-dependencies]
"acme/kit" = { path = "../kit" }
[publish]
files = ["data"]
X
}
manifest 1.0.0
echo "# billing" > "$B/README.md"
echo "the license" > "$B/LICENSE"
echo "a notice" > "$B/NOTICE"
echo "a page" > "$B/docs/page.md"
echo "a file" > "$B/data/rates.txt"
echo "of the author" > "$B/data/.hidden"
echo "of the author" > "$B/notes.txt"
cat > "$B/src/billing/billing.sndl" <<'X'
import std/fs { Fs, path }
import billing.tax as tax

let rates: Str = embed("data/rates.txt")

pub fn which(): Str = "billing 1.0.0 with {rates.trim}, {tax.rate()}"

pub fn there(f: Str): Bool needs Fs = exists(path(f))

test "which" {
  assert which().startsWith("billing")
}
X
echo 'pub fn rate(): Int = 27' > "$B/src/billing/tax/tax.sndl"
echo 'test "more" { assert which() != "" }' \
  > "$B/src/billing/billing.test.sndl"
printf 'import billing\n\ntest "one" { assert billing.which() != "" }\n' \
  > "$B/tests/one.sndl"
mkdir -p "$D/kit"
printf '[package]\nname = "acme/kit"\nversion = "0.1.0"\n' \
  > "$D/kit/package.toml"
cd "$B" || exit 1
"$SNDL" pack > "$D/log" 2>&1
expect "pack" 0 $?
A=$B/out/pack/acme.billing-1.0.0.sndlib
has "it names the file" "$(cat "$D/log")" \
  "pack: out/pack/acme.billing-1.0.0.sndlib"
H1=$(sed -n 's/^pack: \(blake3:[0-9a-f]*\)$/\1/p' "$D/log")
expect "a hash of 64 digits" 71 "${#H1}"
if command -v b3sum > /dev/null; then
  expect "the hash is that of b3sum" "$H1" \
    "blake3:$(b3sum "$A" | cut -d' ' -f1)"
fi
has "it says the effects a line needs" "$(cat "$D/log")" \
  "pack: uses the effect Fs"
expect "what is in the archive" \
  "SNDLIB LICENSE NOTICE README.md data/rates.txt docs/page.md package.toml src/billing/billing.sndl src/billing/tax/tax.sndl" \
  "$(python3 -c 'import sys, zipfile
print(*zipfile.ZipFile(sys.argv[1]).namelist())' "$A")"
python3 -c 'import sys, zipfile
sys.stdout.write(zipfile.ZipFile(sys.argv[1]).read("package.toml").decode())' \
  "$A" > "$D/inside"
has "its manifest has the effects" "$(cat "$D/inside")" 'effects = ["Fs"]'
expect "and no line for the tests" "" "$(grep kit "$D/inside")"
cp "$A" "$D/first"
"$SNDL" pack > "$D/log" 2>&1
cmp -s "$A" "$D/first"
expect "packed twice, the same bytes" 0 $?
cp "$A" "$D/www/billing-1.sndlib"

# ---- a program over it ----
app() {
  mkdir -p "$1/src/app"
  printf '[package]\nname = "acme/app"\nversion = "0.1.0"\nkind = "app"\n' \
    > "$1/package.toml"
  printf 'import acme/billing\n\nfn main() =\n  print(billing.which())\n' \
    > "$1/src/app/main.sndl"
}
app "$D/app"
cd "$D/app" || exit 1
W="billing 1.0.0 with a file, 27"
"$SNDL" add --url "$U/billing-1.sndlib" > "$D/log" 2>&1
expect "add by a path" 0 $?
has "it writes the line" "$(cat "$D/log")" \
  "acme/billing = { url = \"$U/billing-1.sndlib\" }"
has "it says what it pins" "$(cat "$D/log")" \
  "package.lock: acme/billing 1.0.0 $H1"
has "the lockfile has the path" "$(cat package.lock)" \
  "url = \"$U/billing-1.sndlib\""
has "and the hash" "$(cat package.lock)" "hash = \"$H1\""
"$SNDL" run > "$D/log" 2>&1
expect "an effect that is not allowed stops the build" 1 $?
has "and is named" "$(cat "$D/log")" 'write allow = ["Fs"]'
"$SNDL" add acme/billing --allow Fs > "$D/log" 2>&1
expect "add allows it" 0 $?
expect "the program runs" "$W" "$("$SNDL" run 2> "$D/log")"
expect "nothing of the cache in the program" "" \
  "$(strings -a out/debug/app | grep -e "$D" -e cache/packages)"
has "the package is named by its version" \
  "$(strings -a out/debug/app)" "acme.billing-1.0.0/src/billing"
expect "the notice comes with the program" 1 \
  "$(grep -c "a notice" out/debug/app.notices.txt)"
cp out/debug/app "$D/app1"
cp package.lock "$D/lock"
"$SNDL" check --offline --locked > "$D/log" 2>&1
expect "--offline --locked with the cache" 0 $?
rm -rf "$D/cache"
"$SNDL" check --offline --locked > "$D/log" 2>&1
expect "--offline --locked with no cache" 0 $?
rm package.lock
"$SNDL" check --locked > "$D/log" 2>&1
expect "--locked with no lockfile" 1 $?
has "and says why" "$(cat "$D/log")" "package.lock does not pin the archive"
cp "$D/lock" package.lock
export SNDL_CACHE_DIR=$D/another/place
expect "with another cache" "$W" "$("$SNDL" run 2> "$D/log")"
cmp -s out/debug/app "$D/app1"
expect "the program has the same bytes" 0 $?
export SNDL_CACHE_DIR=$D/cache

# ---- other bytes in the file ----
cd "$B" || exit 1
sed -i 's/27/28/' src/billing/tax/tax.sndl
"$SNDL" pack > "$D/log" 2>&1
H2=$(sed -n 's/^pack: \(blake3:[0-9a-f]*\)$/\1/p' "$D/log")
cp "$A" "$D/www/billing-1.sndlib"
cd "$D/app" || exit 1
"$SNDL" check > "$D/log" 2>&1
expect "other bytes stop the build" 1 $?
has "both hashes are named" "$(cat "$D/log")" \
  "has the hash $H2, and package.lock says $H1"
cmp -s package.lock "$D/lock"
expect "the lockfile stays" 0 $?
"$SNDL" add acme/billing --url "$U/billing-1.sndlib" > "$D/log" 2>&1
has "add takes the new one" "$(cat "$D/log")" "$H2"
expect "it is built" "billing 1.0.0 with a file, 28" \
  "$("$SNDL" run 2> "$D/log")"
sed -i 's/^hash = "blake3:/hash = "blake3:..\/..\//' package.lock
"$SNDL" check > "$D/log" 2>&1
expect "a hash that is none" 1 $?
has "is said" "$(cat "$D/log")" "which is not \`blake3:\` and 64 digits"
rm package.lock

# ---- what add refuses ----
cp package.toml before.toml
no() {
  name=$1; part=$2; shift 2
  "$SNDL" add "$@" > "$D/log" 2>&1
  expect "$name: refused" 1 $?
  has "$name: says why" "$(cat "$D/log")" "$part"
  cmp -s package.toml before.toml || { bad=1; echo "FAIL  $name wrote"; }
}
no "http" "is not a path to a file" --url http://localhost/x
no "https" "is not supported yet" --url https://localhost/x.sndlib
no "a path from the root" "is relative to this folder" --url "$D/first"
no "a path that is not there" "cannot be read" --url ../none.sndlib
no "another package" 'no package `acme/other`' \
  acme/other --url "$U/billing-1.sndlib"
# a line written by hand
app "$D/web"
cd "$D/web" || exit 1
cat >> package.toml <<'X'
[dependencies]
"acme/web" = { url = "https://localhost/web.sndlib" }
X
for c in check "check --offline" "check --locked"; do
  # shellcheck disable=SC2086
  "$SNDL" $c > "$D/log" 2>&1
  expect "$c with a line of the web" 1 $?
  has "$c says why" "$(cat "$D/log")" "is not supported yet"
done

# ---- a file that changes or goes ----
app "$D/near"
cd "$D/near" || exit 1
mkdir "$D/dist"
cp "$D/first" "$D/dist/b.sndlib"
"$SNDL" add --url ../dist/b.sndlib --allow Fs > "$D/log" 2>&1
expect "add another file" 0 $?
has "its path is locked" "$(cat package.lock)" \
  'url = "../dist/b.sndlib"'
expect "it runs" "$W" "$("$SNDL" run 2> "$D/log")"
cp "$A" "$D/dist/b.sndlib"
"$SNDL" check > "$D/log" 2>&1
expect "a changed file is seen" 1 $?
rm "$D/dist/b.sndlib"
expect "the cache has a file that is gone" "$W" \
  "$("$SNDL" run 2> "$D/log")"

# ---- an archive that uses another ----
T=$D/tools
mkdir -p "$T/src/tools"
cat > "$T/package.toml" <<X
[package]
name = "acme/tools"
version = "0.2.0"
description = "Tools"
license = "MIT"
exports = ["tools"]
[dependencies]
"acme/billing" = { path = "../billing", version = "1.0", allow = ["Fs"] }
X
printf 'import acme/billing\n\npub fn all(): Str = "tools, " + billing.which()\n' \
  > "$T/src/tools/tools.sndl"
cd "$T" || exit 1
"$SNDL" pack > "$D/log" 2>&1
expect "pack over a package" 0 $?
has "what it uses counts" "$(cat "$D/log")" "pack: uses the effect Fs"
cp out/pack/acme.tools-0.2.0.sndlib "$D/www/tools.sndlib"
app "$D/both"
cd "$D/both" || exit 1
printf 'import acme/tools\n\nfn main() = print(tools.all())\n' \
  > src/app/main.sndl
cat >> package.toml <<X
[dependencies]
"acme/tools" = { url = "$U/tools.sndlib", allow = ["Fs"] }
X
"$SNDL" check > "$D/log" 2>&1
expect "a version alone in an archive" 1 $?
has "is said" "$(cat "$D/log")" "names a package of a registry"
cp "$D/first" "$D/www/old.sndlib"
cat >> package.toml <<X
"acme/billing" = { url = "$U/old.sndlib", allow = ["Fs"] }
X
expect "a line of one's own settles it" "tools, $W" \
  "$("$SNDL" run 2> "$D/log")"
expect "both are locked" 2 "$(grep -c '^hash' package.lock)"

# two packages that ask for different ones
mkdir -p "$D/other/src/other"
line() { sed -i "s|path = \"../billing\"|url = \"$U/$2.sndlib\"|" "$1"; }
sed 's/tools/other/' "$T/package.toml" > "$D/other/package.toml"
line "$D/other/package.toml" old
line "$T/package.toml" billing-1
app "$D/two"
cd "$D/two" || exit 1
cat >> package.toml <<'X'
[dependencies]
"acme/tools" = { path = "../tools", allow = ["Fs"] }
"acme/other" = { path = "../other", allow = ["Fs"] }
X
"$SNDL" check > "$D/log" 2>&1
has "two archives of one name" "$(cat "$D/log")" \
  'two different packages `acme/billing` are asked for'

# ---- what pack refuses ----
cd "$B" || exit 1
cp package.toml "$D/good.toml"
# refuses <name> <part>, with the package as it is
refuses() {
  rm -rf out
  "$SNDL" pack > "$D/log" 2>&1
  expect "$1: not packed" 1 $?
  has "$1: says why" "$(cat "$D/log")" "$2"
  expect "$1: no file" "" "$(ls out/pack 2> /dev/null)"
  cp "$D/good.toml" package.toml
}
sed -i '/^description/d' package.toml
refuses "no description" "has no \`description\`"
sed -i '/^license/d' package.toml
refuses "no license" "has no \`license\`"
sed -i 's/^exports.*/kind = "app"/' package.toml
refuses "an app" "an app is not published"
sed -i 's/^\[dev-dep/[dep/' package.toml
refuses "a path and no version" "has a \`path\` and no \`version\`"
printf '[dependencies]\n"acme/x" = { url = "x.sndlib" }\n' >> package.toml
refuses "an archive of the machine" "names a file of this machine"
printf '[dependencies]\n"acme/x" = { url = "https://a.b/x" }\n' \
  >> package.toml
refuses "an archive of the web" "is not supported yet"
sed -i '/^files/d' package.toml
refuses "a file that the code embeds" 'embeds `data/rates.txt`'
sed -i 's/^files.*/files = ["data", "tests"]/' package.toml
refuses "tests" "which is never in an archive"
sed -i 's/^files.*/files = ["data", "..\/kit"]/' package.toml
refuses "a path out of the package" "is not a path in the package"
sed -i 's/^files/source = false\nfiles/' package.toml
refuses "no source" "packs no package without its source"
ln -s /etc/passwd data/link
refuses "a link" '`data/link` is a link'
rm data/link
printf '// SPDX-License-Identifier: BSD-2-Clause\npub fn one(): Int = 1\n' \
  > src/billing/one.sndl
refuses "a license that is not named" 'is under `bsd-2-clause`'
sed -i 's/"MIT"/"MIT AND BSD-2-Clause"/' package.toml
"$SNDL" pack > "$D/log" 2>&1
expect "a license that is named" 0 $?
cp "$D/good.toml" package.toml
echo 'pub fn one(): Int = "text"' > src/billing/one.sndl
refuses "a mistake in the code" "B"
printf 'import acme/kit\n\npub fn one(): Int = 1\n' > src/billing/one.sndl
refuses "a package of the tests alone" "kit"
rm src/billing/one.sndl

# a member with the version and the license of its
# workspace, and a line with a version and a path
mkdir -p "$D/ws/lib/src/lib" "$D/ws/base/src/base"
cat > "$D/ws/workspace.toml" <<'X'
members = ["lib", "base"]
[package]
version = "1.2.0-rc.1+b.5"
license = "MIT"
license-files = ["LICENSE"]
X
echo "of the workspace" > "$D/ws/LICENSE"
for n in lib base; do
  printf '[package]\nname = "acme/%s"\nversion = "workspace"\n' "$n" \
    > "$D/ws/$n/package.toml"
  printf 'description = "x"\nlicense = "workspace"\nexports = ["%s"]\n' "$n" \
    >> "$D/ws/$n/package.toml"
done
printf '[dependencies]\n"acme/base" = { path = "../base", version = "1.2.0-rc.1" }\n' \
  >> "$D/ws/lib/package.toml"
echo 'pub fn one(): Int = 1' > "$D/ws/base/src/base/base.sndl"
printf 'import acme/base\n\npub fn two(): Int = base.one() + 1\n' \
  > "$D/ws/lib/src/lib/lib.sndl"
cd "$D/ws/lib" || exit 1
"$SNDL" pack > "$D/log" 2>&1
expect "pack a member" 0 $?
python3 -c 'import sys, zipfile
z = zipfile.ZipFile(sys.argv[1])
print(z.read("package.toml").decode() + z.read("LICENSE").decode())' \
  out/pack/acme.lib-1.2.0-rc.1+b.5.sndlib > "$D/inside"
has "the version is written out" "$(cat "$D/inside")" \
  'version = "1.2.0-rc.1+b.5"'
has "the license is written out" "$(cat "$D/inside")" 'license = "MIT"'
has "its file comes along" "$(cat "$D/inside")" "of the workspace"
has "the line keeps the version" "$(cat "$D/inside")" \
  '"acme/base" = "1.2.0-rc.1"'
cd "$D/ws/base" || exit 1
"$SNDL" pack > "$D/log" 2>&1
expect "pack a pre-release" 0 $?
cp out/pack/acme.base-1.2.0-rc.1+b.5.sndlib "$D/www/base.sndlib"
app "$D/pre"
cd "$D/pre" || exit 1
printf 'import acme/base\n\nfn main() = print("{base.one()}")\n' \
  > src/app/main.sndl
"$SNDL" add --url "$U/base.sndlib" > "$D/log" 2>&1
has "a pre-release is pinned whole" "$(cat "$D/log")" \
  "package.lock: acme/base 1.2.0-rc.1+b.5 blake3:"
has "and locked" "$(cat package.lock)" 'version = "1.2.0-rc.1+b.5"'
rm "$D/www/base.sndlib"
expect "the cache has it by its version" 1 "$("$SNDL" run 2> "$D/log")"

# ---- hostile archives ----
python3 - "$D/first" "$D/www" <<'X'
import sys, zipfile, warnings
warnings.simplefilter("ignore")
src, out = sys.argv[1:3]
z = zipfile.ZipFile(src)
good = [(n, z.read(n)) for n in z.namelist()]
def make(name, files, tail=b"", link=None):
    with zipfile.ZipFile(out + "/" + name, "w") as w:
        for n, b in files:
            i = zipfile.ZipInfo(n)
            if n == link:
                i.create_system = 3
                i.external_attr = 0o120777 << 16
            w.writestr(i, b)
    with open(out + "/" + name, "ab") as f:
        f.write(tail)
make("same", good)
make("climbs", good + [("../../out", b"x")])
make("root", good + [("/etc/x", b"x")])
make("back", good + [("a\\..\\..\\x", b"x")])
make("drive", good + [("C:x", b"x")])
make("twice", good + [("src/billing/billing.sndl", b"x")])
make("case", good + [("readme.md", b"x")])
make("link", good + [("l", b"/etc")], link="l")
make("tail", good, b"more")
make("nomark", good[1:])
make("format", [("SNDLIB", b"sndlib 2\n")] + good[1:])
make("nospace", [(n, b.replace(b'"1.0.0"', b'"workspace"')
                 if n == "package.toml" else b) for n, b in good])
make("notoml", [g for g in good if g[0] != "package.toml"])
open(out + "/junk", "wb").write(b"junk")
open(out + "/empty", "wb").write(b"")
X
cd "$B" || exit 1
SNDL_OUT=$D/named "$SNDL" pack > "$D/log" 2>&1
has "SNDL_OUT holds the archive" "$(find "$D/named")" ".sndlib"
SNDL_OUT=$D/named "$SNDL" clean > "$D/log" 2>&1
expect "clean removes it" "" "$(ls -d "$D/named" 2> /dev/null)"
app "$D/hostile"
cd "$D/hostile" || exit 1
cp package.toml before.toml
has "an archive another program wrote" \
  "$("$SNDL" add --url "$U/same" 2>&1)" "url = "
cp before.toml package.toml
rm -f package.lock
no "a path that climbs" "it has the path" --url "$U/climbs"
no "a path from the root" "it has the path" --url "$U/root"
no "a path with backslashes" "" --url "$U/back"
no "a path with a drive" "it has the path" --url "$U/drive"
no "one name twice" "it has two files" --url "$U/twice"
no "names that differ in case" "it has two files" --url "$U/case"
no "a link" "is not a file" --url "$U/link"
no "the version of a workspace" "is in no workspace" --url "$U/nospace"
no "bytes after the end" "does not end where" --url "$U/tail"
no "no first entry" "its first entry is not" --url "$U/nomark"
no "another format" 'its format is `sndlib 2' --url "$U/format"
no "no manifest" "it has no package.toml" --url "$U/notoml"
no "no archive" "it is not the archive of a package" --url "$U/junk"
no "an empty file" "it is not the archive of a package" --url "$U/empty"
expect "nothing is left of them" "" \
  "$(find "$D/cache" -name '*.tmp' -o -name out)"
exit $bad
