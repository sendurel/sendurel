#!/bin/bash
# compiler/build/scripts/check-files.sh
# The key `files` of a manifest, on Linux x64:
# 1. An app's files land beside the program: a
#    path, a pair of `from` and `to`, a folder and
#    a pattern; the program finds them by
#    `filesDir()`, from any working folder.
# 2. A second build copies nothing; a changed file
#    is copied again, also when nothing else
#    changed; a file that is newer beside the
#    program stays; a file that left the list is
#    removed, with the folder it leaves empty.
# 3. What stops the build: a file that is not
#    there, two files with one place, the place of
#    the program itself, a file where a folder is.
#    A pattern that finds nothing is a warning.
# 4. A mistake in the key is an error of
#    `sndl check`.
# 5. A library's files: the build names the entry
#    that the app lacks; with `to` they land there
#    and the library finds them by its own name;
#    with `skip` they are left out.
# 6. `sndl test` of a library puts its files under
#    `files/` and its name beside the runner.
# 7. A program for Windows gets its files too.
# 8. `sndl pack` takes a library's files into its
#    archive, and a program that uses the archive
#    gets them.
# 9. What a build must not do: remove or write a
#    source when the program is in the root of the
#    package; remove a file that it did not copy;
#    keep the content of an earlier source; find
#    its own copies by a pattern; follow a link out
#    of the package or write through one; stop at a
#    place that turned from a file into a folder.
#    Two programs in one folder share a file, and
#    may not have two files at one place. A copy
#    that became the source stays, a link on the
#    way to a place stops the build, and so does a
#    tab in a name.
# SNDL=path names the tool (default
# out/p9/sndl). KEEP=dir keeps what was built.
# Run from the root.
S=$(realpath "${SNDL:-out/p9/sndl}")
export SNDL_HOME=${SNDL_HOME:-$(pwd)} SNDL_CONFIG=
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
[ -n "$KEEP" ] && mkdir -p "$KEEP" && tmp=$(realpath "$KEEP") && trap - EXIT
export SNDL_CACHE_DIR=$tmp/cache
bad=0
fail() { echo "FAIL $1"; bad=1; }
ok() { echo "ok   $1"; }
# is <what> <got> <wanted>
is() { if [ "$2" = "$3" ]; then ok "$1"; else fail "$1: '$2', not '$3'"; fi; }

# app <name> <lines of `files`>: a program that
# prints each file its arguments name
app() {
  mkdir -p "$tmp/$1/src/prog"
  printf '[package]\nname = "local/prog"\nversion = "0.1.0"\nkind = "app"\n\n[app]\nfiles = [\n%b]\n' \
    "$2" > "$tmp/$1/package.toml"
  cat > "$tmp/$1/src/prog/main.sndl" <<'X'
// src/prog/main.sndl
import std/fs
import std/fs { Fs }
import std/os
import std/os { Env }

fn main(args: List<Str>) =
  with Fs = fs.hostFs
  let dir = os.filesDir() on io(_) => return
  for a in args
    let text = fs.readText(dir.join(a)) orelse "absent"
    print("{a}: {text.trim}")
X
}
# build <name> [options of the tool]
build() {
  local n=$1
  shift
  (cd "$tmp/$n" && "$S" build "$@" > build.log 2>&1) \
    || { fail "$n: the build"; cat "$tmp/$n/build.log"; }
}
# stops <name> <part of the message>
stops() {
  if (cd "$tmp/$1" && "$S" build > build.log 2>&1); then
    fail "$1: the build did not stop"
  elif grep -q "$2" "$tmp/$1/build.log"; then ok "stops: $2"
  else fail "$1: no message with '$2'"; cat "$tmp/$1/build.log"; fi
}
# the files under a folder, but the program's
under() { (cd "$1" && find . -type f ! -name prog ! -name 'prog.*' | sort | tr '\n' ' '); }
data() {
  mkdir -p "$tmp/$1/assets/levels/deep" "$tmp/$1/assets/sounds" \
    "$tmp/$1/assets/ui/.hidden"
  echo "volume = 3" > "$tmp/$1/settings.toml"
  echo "level one" > "$tmp/$1/assets/levels/1.txt"
  echo "level two" > "$tmp/$1/assets/levels/deep/2.txt"
  echo "beep" > "$tmp/$1/assets/sounds/beep.txt"
  echo "ok" > "$tmp/$1/assets/ui/ok.png"
  echo "no" > "$tmp/$1/assets/ui/no.png"
  echo "note" > "$tmp/$1/assets/ui/note.md"
  echo "secret" > "$tmp/$1/assets/ui/.hidden/x.png"
}
O=out/bin

# 1
app one '  "settings.toml",\n  { from = "assets/levels", to = "levels" },\n  { from = "assets/sounds/beep.txt", to = "data/snd/b.txt" },\n  { from = "assets/**/*.png", to = "img" },\n  "assets/ui/*.md",\n'
data one
build one
is "the files land beside the program" "$(under "$tmp/one/$O")" \
  "./assets/ui/note.md ./data/snd/b.txt ./img/ui/no.png ./img/ui/ok.png ./levels/1.txt ./levels/deep/2.txt ./settings.toml "
grep -q '7 files beside the program.*7 copied, 0 removed' "$tmp/one/build.log" \
  && ok "the build says what it copied" || fail "the build's line"
is "the program finds them from another folder" \
  "$(cd / && "$tmp/one/$O/prog" settings.toml levels/deep/2.txt none | tr '\n' ';')" \
  "settings.toml: volume = 3;levels/deep/2.txt: level two;none: absent;"

# 2
build one
grep -q 'files beside' "$tmp/one/build.log" && fail "a second build copies" \
  || ok "a second build copies nothing"
sleep 1.1
echo "volume = 9" > "$tmp/one/settings.toml"
build one --verbose
grep -q 'linked as the last build' "$tmp/one/build.log" \
  && ok "a changed file alone checks no code" || fail "a changed file checks code"
is "a changed file is copied again" "$(cat "$tmp/one/$O/settings.toml")" "volume = 9"
sleep 1.1
echo "mine" > "$tmp/one/$O/levels/1.txt"
build one
is "a newer file beside the program stays" "$(cat "$tmp/one/$O/levels/1.txt")" "mine"
app one '  "settings.toml",\n  { from = "assets/levels/1.txt", to = "levels/1.txt" },\n'
echo "kept" > "$tmp/one/$O/data/own.txt"
build one
is "a file that left the list is removed" "$(under "$tmp/one/$O")" \
  "./data/own.txt ./levels/1.txt ./settings.toml "
[ -d "$tmp/one/$O/img" ] || [ -d "$tmp/one/$O/levels/deep" ] || [ -d "$tmp/one/$O/data/snd" ] \
  && fail "an empty folder is left" || ok "the folders left empty are removed"
grep -q '2 files beside the program.*0 copied, 5 removed' "$tmp/one/build.log" \
  && ok "the build says what it removed" || fail "the build's line of removals"

# 3
app gone '  "none.txt",\n'
stops gone '`none.txt` of `files` is not there'
app twice '  { from = "a/*.txt", to = "x" },\n  { from = "b/*.txt", to = "x" },\n'
mkdir -p "$tmp/twice/a" "$tmp/twice/b"
echo 1 > "$tmp/twice/a/t.txt"
echo 2 > "$tmp/twice/b/t.txt"
stops twice 'would both land at `x/t.txt`'
app self '  { from = "a.txt", to = "prog" },\n'
echo 1 > "$tmp/self/a.txt"
stops self 'a file that the build writes beside the program'
app inside '  { from = "a.txt", to = "x" },\n  { from = "b.txt", to = "x/b.txt" },\n'
echo 1 > "$tmp/inside/a.txt"
echo 2 > "$tmp/inside/b.txt"
stops inside 'which is a folder for `x/b.txt`'
app empty '  "assets/*.png",\n'
mkdir -p "$tmp/empty/assets"
build empty
grep -q 'the pattern `assets/\*.png` of `files` finds no file' "$tmp/empty/build.log" \
  && ok "a pattern that finds nothing is a warning" || fail "no warning for an empty pattern"

# 4
wrong() {
  app w "$2"
  if (cd "$tmp/w" && "$S" check 2>&1) | grep -q "$1"; then ok "refused: $1"
  else fail "not refused: $1"; fi
}
wrong 'app.files\[0\]' '  "../other/a.txt",\n'
wrong 'app.files\[0\].to' '  { from = "a.txt", to = "../a.txt" },\n'
wrong 'app.files\[1\]' '  "a.txt",\n  { from = "b.txt", to = "a.txt" },\n'

# 5
lib() {
  mkdir -p "$tmp/lib/src/lib" "$tmp/lib/data/img" "$tmp/lib/tests"
  printf '[package]\nname = "local/lib"\nversion = "0.1.0"\nexports = ["lib"]\n\n[library]\nfiles = [\n  "data/names.txt",\n  { from = "data/img/*.txt", to = "img" },\n]\n' \
    > "$tmp/lib/package.toml"
  echo "ada" > "$tmp/lib/data/names.txt"
  echo "dot" > "$tmp/lib/data/img/dot.txt"
  cat > "$tmp/lib/src/lib/lib.sndl" <<'X'
// src/lib/lib.sndl
import std/fs
import std/fs { Fs }
import std/os
import std/os { Env }

/// A file of the library's own, or why it is not
/// read.
pub fn own(file: Str): Str needs Fs, Env =
  let dir = os.filesDir("local/lib") on io(_) => return "no folder"
  (fs.readText(dir.join(file)) orelse "absent").trim
X
  cat > "$tmp/lib/tests/lib.sndl" <<'X'
// tests/lib.sndl
import std/fs
import std/fs { Fs }
import local/lib

test "the library reads its own files" {
  with Fs = fs.hostFs
  assert lib.own("data/names.txt") == "ada"
  assert lib.own("img/dot.txt") == "dot"
}
X
}
# user <name> <lines of `files`>
user() {
  mkdir -p "$tmp/$1/src/prog"
  printf '[package]\nname = "local/prog"\nversion = "0.1.0"\nkind = "app"\n\n[dependencies]\n"local/lib" = { path = "../lib", allow = ["Fs", "Env"] }\n\n[app]\nfiles = [\n%b]\n' \
    "$2" > "$tmp/$1/package.toml"
  cat > "$tmp/$1/src/prog/main.sndl" <<'X'
// src/prog/main.sndl
import std/fs
import std/fs { Fs }
import local/lib

fn main() =
  with Fs = fs.hostFs
  print(lib.own("data/names.txt"))
  print(lib.own("img/dot.txt"))
X
}
lib
user unsaid ''
stops unsaid '{ package = "local/lib", to = "files/local/lib" }'
user said '  { package = "local/lib", to = "share/lib" },\n'
build said
is "a library's files land where the app says" "$(under "$tmp/said/$O")" \
  "./share/lib/data/names.txt ./share/lib/img/dot.txt "
is "the library finds them" "$(cd / && "$tmp/said/$O/prog" | tr '\n' ';')" "ada;dot;"
user root '  { package = "local/lib", to = "." },\n'
build root
is "a library's files beside the program itself" "$(under "$tmp/root/$O")" \
  "./data/names.txt ./img/dot.txt "
is "the library finds them there" "$("$tmp/root/$O/prog" | tr '\n' ';')" "ada;dot;"
user skipped '  { package = "local/lib", skip = true },\n'
build skipped
is "a library's files left out" "$(under "$tmp/skipped/$O")" ""
is "the library hears that it has none" "$("$tmp/skipped/$O/prog" | tr '\n' ';')" \
  "no folder;no folder;"
user clash '  { package = "local/lib", to = "." },\n  { from = "mine.txt", to = "data/names.txt" },\n'
echo "mine" > "$tmp/clash/mine.txt"
stops clash 'would both land at `data/names.txt`'
user other '  { package = "local/lib", to = "x" },\n  { package = "local/none", skip = true },\n'
build other
grep -q 'an entry for `local/none`' "$tmp/other/build.log" \
  && ok "an entry for no library is a warning" || fail "no warning for an entry of no library"
sed -i 's|  "data/names.txt",|  { from = "data/names.txt", to = "n.txt" },|' "$tmp/lib/package.toml"
build said
is "a library's changed list is seen" "$(under "$tmp/said/$O")" \
  "./share/lib/img/dot.txt ./share/lib/n.txt "
lib

# 6
if (cd "$tmp/lib" && "$S" test > test.log 2>&1) \
    && grep -q '1 passed, 0 failed' "$tmp/lib/test.log"; then
  ok "a library's test reads its files"
else fail "a library's test"; cat "$tmp/lib/test.log"; fi
is "they are under files/ and its name" "$(cd "$tmp/lib/out/test" && find files -type f | sort | tr '\n' ' ')" \
  "files/local/lib/data/names.txt files/local/lib/img/dot.txt "

# 7
build said
build said --target windows-x64
is "a program for Windows gets its files" \
  "$(cd "$tmp/said/$O" && find share -type f | sort | tr '\n' ' '; ls "$tmp/said/$O/prog.exe" > /dev/null 2>&1 && echo exe)" \
  "share/lib/data/names.txt share/lib/img/dot.txt exe"

# 8
sed -i 's|^exports = \["lib"\]$|exports = ["lib"]\ndescription = "A library with files"\nlicense = "MIT"|' \
  "$tmp/lib/package.toml"
if (cd "$tmp/lib" && "$S" pack > pack.log 2>&1); then
  A=$tmp/lib/out/pack/local.lib-0.1.0.sndlib
  is "the archive holds the files" \
    "$(python3 -c 'import sys, zipfile; print(" ".join(n for n in zipfile.ZipFile(sys.argv[1]).namelist() if n.startswith("data/")))' "$A")" \
    "data/img/dot.txt data/names.txt"
  user packed '  { package = "local/lib", to = "lib" },\n'
  sed -i 's|{ path = "../lib", |{ url = "../lib/out/pack/local.lib-0.1.0.sndlib", |' \
    "$tmp/packed/package.toml"
  build packed
  is "a library from an archive brings its files" "$(under "$tmp/packed/$O")" \
    "./lib/data/names.txt ./lib/img/dot.txt "
  is "and finds them" "$("$tmp/packed/$O/prog" | tr '\n' ';')" "ada;dot;"
else fail "sndl pack"; cat "$tmp/lib/pack.log"; fi

# 9
app root '  "settings.toml",\n  "k.txt",\n  { from = "*.txt", to = "t" },\n'
echo "volume = 3" > "$tmp/root/settings.toml"; echo k > "$tmp/root/k.txt"
build root -o prog; build root -o prog
app root '  "k.txt",\n'
build root -o prog
is "a source in the program's folder stays" \
  "$(cd "$tmp/root" && ls settings.toml k.txt t 2> /dev/null | tr '\n' ' ')" \
  "k.txt settings.toml "
app root '  { from = "k.txt", to = "settings.toml" },\n  "settings.toml",\n'
if (cd "$tmp/root" && "$S" build -o prog > build.log 2>&1); then
  fail "an entry writes over a source"
else ok "an entry may not write over a source"; fi
app user '  "s.txt",\n'
echo src > "$tmp/user/s.txt"; touch -d 2020-01-01 "$tmp/user/s.txt"
mkdir -p "$tmp/user/$O"; echo USER > "$tmp/user/$O/s.txt"
build user
app user ''
build user
is "a file the build did not copy is not removed" "$(cat "$tmp/user/$O/s.txt")" "USER"
app swap '  { from = "new.txt", to = "x" },\n'
echo new > "$tmp/swap/new.txt"; echo old > "$tmp/swap/old.txt"
touch -d 2020-01-01 "$tmp/swap/old.txt"
build swap
app swap '  { from = "old.txt", to = "x" },\n'
build swap
is "another source with an older date is copied" "$(cat "$tmp/swap/$O/x")" "old"
app own '  "**/*.txt",\n  { from = "*.txt", to = "top" },\n'
mkdir -p "$tmp/own/as"; echo 1 > "$tmp/own/as/1.txt"; echo 2 > "$tmp/own/2.txt"
build own; build own
(cd "$tmp" && "$S" build own > /dev/null 2>&1; "$S" build own > /dev/null 2>&1)
is "a pattern with no fixed start finds no copy" "$(under "$tmp/own/$O")" \
  "./2.txt ./as/1.txt ./top/2.txt "
mkdir -p "$tmp/outside"; echo secret > "$tmp/outside/id"
app link '  "data/id",\n'
ln -s ../outside "$tmp/link/data"
stops link 'goes through `data`, a link'
app link '  { from = "data/*", to = "p" },\n'
stops link 'goes through `data`, a link'
app thru '  "s.txt",\n'
echo src > "$tmp/thru/s.txt"; echo victim > "$tmp/victim"
touch -d 2020-01-01 "$tmp/victim"
mkdir -p "$tmp/thru/$O"; ln -s "$tmp/victim" "$tmp/thru/$O/s.txt"
stops thru 'a link is where the file'
is "a build writes through no link" "$(cat "$tmp/victim")" "victim"
app turn '  { from = "a.txt", to = "x" },\n'
echo 1 > "$tmp/turn/a.txt"
build turn
app turn '  { from = "a.txt", to = "x/b.txt" },\n'
build turn
is "a file's place becomes a folder" "$(under "$tmp/turn/$O")" "./x/b.txt "
app turn '  { from = "a.txt", to = "x" },\n'
build turn
is "and a file again" "$(under "$tmp/turn/$O")" "./x "
app h '  "s.txt",\n'; echo h > "$tmp/h/s.txt"
app i '  "s.txt",\n'; echo i > "$tmp/i/s.txt"
mkdir -p "$tmp/both"
build h -o "$tmp/both/h"
if (cd "$tmp/i" && "$S" build -o "$tmp/both/i" > build.log 2>&1); then
  fail "two programs have two files at one place"
elif grep -q 'the program `h` in this folder has the file' "$tmp/i/build.log"; then
  ok "two programs may not have two files at one place"
else fail "two programs: the message"; cat "$tmp/i/build.log"; fi
app h ''
build h -o "$tmp/both/h"
[ -e "$tmp/both/s.txt" ] && fail "a file that no program lists stays" \
  || ok "a program that drops a file alone removes it"

app moved '  { from = "data/a.txt", to = "a.txt" },\n'
mkdir -p "$tmp/moved/data"; echo only > "$tmp/moved/data/a.txt"
build moved -o prog
mv "$tmp/moved/data/a.txt" "$tmp/moved/a.txt"
app moved '  "a.txt",\n'
build moved -o prog; build moved -o prog
is "a copy that became the source stays" "$(cat "$tmp/moved/a.txt" 2>&1)" "only"
app way '  { from = "s.txt", to = "d/s.txt" },\n'
echo src > "$tmp/way/s.txt"; mkdir -p "$tmp/way/$O" "$tmp/far"
echo far > "$tmp/far/s.txt"; touch -d 2020-01-01 "$tmp/far/s.txt"
ln -s "$tmp/far" "$tmp/way/$O/d"
stops way 'on the way is a link'
is "a build writes through no link on the way" "$(cat "$tmp/far/s.txt")" "far"
app tab '  "t",\n'
mkdir -p "$tmp/tab/t"; echo 1 > "$tmp/tab/t/a"; echo 2 > "$tmp/tab/t/a"$'\t'"b"
stops tab 'has a tab or a line break in its name'

[ $bad = 0 ] && echo "check-files: all passed"
exit $bad
