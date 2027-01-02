#!/bin/bash
# cli/scripts/check-modes.sh
# The two modes of a build, debug and release:
# 1. `build` takes release and writes to
#    out/bin/; `run` and `test` take debug, and a
#    debug program is in out/debug/. `--debug`
#    and `--release` name the other on each.
# 2. `build.debug` says the mode: as a value, in
#    `@when`, and in a `comptime` block.
# 3. A program that does not read it has the
#    same bytes in both modes, and its modules
#    are not made again for the second.
# 4. Both flags together are refused.
# 5. `debugPrint`: a debug build prints its lines,
#    a release build none; a line of its own is
#    left out there with its argument, and a value
#    is still given back. Each use is a warning,
#    which `warn.debugPrint = false` turns off. A
#    dependency that uses it needs its `allow`.
# 6. `build` writes a program anew while the one of
#    the last build still runs.
# 7. A package of ext/ that is not there is told of
#    the one in std/, and one that is of its line.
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
mkdir -p "$tmp/m/src/m" "$tmp/plain/src/plain"
printf '[package]\nname = "local/m"\nversion = "0.1.0"\nkind = "app"\n' \
  > "$tmp/m/package.toml"
cat > "$tmp/m/src/m/main.sndl" <<'P'
// src/m/main.sndl
@when(build.debug)
fn byWhen(): Str = "debug"

@when(not build.debug)
fn byWhen(): Str = "release"

let known: Str = comptime {
  if build.debug then "debug" else "release"
}

fn main() =
  let now = if build.debug then "debug" else "release"
  print("{now} {byWhen()} {known}")

test "the mode" {
  let now = if build.debug then "debug" else "release"
  print("test {now} {byWhen()} {known}")
}
P
printf '[package]\nname = "local/plain"\nversion = "0.1.0"\nkind = "app"\n' \
  > "$tmp/plain/package.toml"
printf '// src/plain/main.sndl\nfn main() = print("hello")\n' \
  > "$tmp/plain/src/plain/main.sndl"
cd "$tmp/m" || exit 1
R="release release release" D="debug debug debug"

# 1 and 2
"$S" build > /dev/null 2>&1
expect "build is release, in out/bin" "$R" "$(out/bin/m 2>&1)"
[ -e out/debug/m ] && { echo "FAIL build wrote out/debug"; bad=1; }
"$S" build --debug > /dev/null 2>&1
expect "build --debug, in out/debug" "$D" "$(out/debug/m 2>&1)"
expect "out/bin is still release" "$R" "$(out/bin/m 2>&1)"
expect "run is debug" "$D" "$("$S" run 2> /dev/null)"
expect "run --release" "$R" "$("$S" run --release 2> /dev/null)"
expect "run --release wrote out/bin" "$R" "$(out/bin/m 2>&1)"
expect "test is debug" "test $D" "$("$S" test 2>&1 | grep '^test ')"
expect "test --release" "test $R" "$("$S" test --release 2>&1 | grep '^test ')"
expect "build -o with --debug" "$D" \
  "$("$S" build --debug -o out/named > /dev/null 2>&1; out/named 2>&1)"
expect "eval is debug" "$D" "$("$S" eval 2> /dev/null)"

# 3
cd "$tmp/plain" || exit 1
"$S" build > /dev/null 2>&1
made=$("$S" build --debug --verbose 2>&1 | grep -o '[0-9]* made' | head -1)
expect "the same bytes in both modes" same \
  "$(cmp -s out/bin/plain out/debug/plain && echo same || echo other)"
expect "no module made again for the second mode" "0 made" "$made"

# 4
expect "both flags are refused" 2 \
  "$("$S" build --release --debug > /dev/null 2>&1; echo $?)"

# 5
mkdir -p "$tmp/d/src/d" "$tmp/lib/src/lib"
printf '[package]\nname = "local/lib"\nversion = "0.1.0"\nkind = "library"\nexports = ["lib"]\n' \
  > "$tmp/lib/package.toml"
cat > "$tmp/lib/src/lib/lib.sndl" <<'P'
// src/lib/lib.sndl
pub fn twice(n: Int): Int =
  debugPrint(n)
  debugPrint(n * 2)
P
{
  printf '[package]\nname = "local/d"\nversion = "0.1.0"\nkind = "app"\n'
  printf '[dependencies]\n"local/lib" = { path = "../lib", allow = ["Console"] }\n'
} > "$tmp/d/package.toml"
cat > "$tmp/d/src/d/main.sndl" <<'P'
// src/d/main.sndl
import local/lib

fn main() =
  let xs = [1, 2]
  debugPrint(xs[5])
  let n = debugPrint(xs.size + 1)
  print(lib.twice(n))
P
cd "$tmp/d" || exit 1
cp package.toml ../d.toml
sed -i 's/, allow = .*]//' package.toml
expect "debugPrint: in a dependency it needs an allow" 1 \
  "$("$S" build 2>&1 | grep -c 'X17')"
cp ../d.toml package.toml
"$S" build > "$tmp/d.out" 2>&1
expect "debugPrint: with the allow it is built" 0 "$?"
expect "debugPrint: each use is a warning" 2 \
  "$(grep -c 'main.sndl.*\[W05\]' "$tmp/d.out")"
expect "debugPrint: a release build prints no line of it" 6 \
  "$(out/bin/d 2>&1)"
"$S" build --debug > /dev/null 2>&1
expect "debugPrint: a debug build runs a line of its own" 1 \
  "$(out/debug/d 2>&1 | grep -c 'IndexOutOfRange\|out of range')"
sed -i '/xs\[5\]/d' src/d/main.sndl
expect "debugPrint: a debug build prints the place and the value" \
  "src/d/main.sndl:6: 3|../lib/src/lib/lib.sndl:3: 3|../lib/src/lib/lib.sndl:4: 6|6|" \
  "$("$S" run 2>&1 | grep -v 'W05' | tr '\n' '|')"
printf '[warn]\ndebugPrint = false\n' > "$tmp/quiet.toml"
expect "debugPrint: the setting turns the warning off" 0 \
  "$(SNDL_CONFIG=$tmp/quiet.toml "$S" build 2>&1 | grep -c W05)"
expect "debugPrint: so does its variable" 0 \
  "$(SNDL_WARN_DEBUGPRINT=false "$S" check 2>&1 | grep -c W05)"
expect "debugPrint: the warning is there again" 1 \
  "$("$S" check 2>&1 | grep -c W05)"

# 6
mkdir -p "$tmp/r/src/r"
printf '[package]\nname = "local/r"\nversion = "0.1.0"\nkind = "app"\n' \
  > "$tmp/r/package.toml"
cat > "$tmp/r/src/r/main.sndl" <<'P'
// src/r/main.sndl
import std/time { sleep }

fn main() =
  sleep(60000.ms)
  print("one")
P
cd "$tmp/r" || exit 1
"$S" build > /dev/null 2>&1
out/bin/r > /dev/null 2>&1 &
running=$!
sleep 1
sed -i 's/sleep(60000.ms)/sleep(1.ms)/; s/"one"/"two"/' src/r/main.sndl
"$S" build > "$tmp/r.out" 2>&1
expect "build: a program that still runs is built anew" 0 "$?"
expect "build: the old one ran on meanwhile" 0 \
  "$(kill -0 $running 2>/dev/null; echo $?)"
expect "build: the new one is in its place" two "$(out/bin/r 2>&1)"
expect "build: nothing is left beside it" 0 \
  "$(find out/bin -name '*.sndl-*' | wc -l | tr -d ' ')"
# files of the user's beside the program stay, and
# a link given as the output stays a link
echo mine > out/bin/r.old
echo mine > out/bin/r.new
mkdir -p "$tmp/real"
ln -s "$tmp/real/r" "$tmp/r/lnk"
"$S" build -o lnk > /dev/null 2>&1
"$S" build > /dev/null 2>&1
expect "build: a file named .old and one named .new stay" minemine \
  "$(cat out/bin/r.old out/bin/r.new 2>&1 | tr -d '\n')"
expect "build: a link as the output stays a link" two \
  "$(test -L lnk && "$tmp/real/r" 2>&1)"
# a place that is no plain file is written into
mkfifo "$tmp/r/pipe"
cat "$tmp/r/pipe" > "$tmp/r/piped" &
"$S" build -o pipe > /dev/null 2>&1
wait $!
expect "build: a pipe as the output stays a pipe" 0 \
  "$(test -p pipe && cmp -s piped out/bin/r; echo $?)"
kill $running 2>/dev/null

# 7
mkdir -p "$tmp/mv/src/mv"
printf '[package]\nname = "local/mv"\nversion = "0.1.0"\nkind = "app"\n' \
  > "$tmp/mv/package.toml"
printf '// src/mv/main.sndl\nimport ext/markdown\n\nfn main() =\n  ()\n' \
  > "$tmp/mv/src/mv/main.sndl"
cd "$tmp/mv" || exit 1
expect "moved: an import is told of the package in std" 1 \
  "$("$S" check 2>&1 | grep -c 'and `std/` has `std/markdown`')"
expect "moved: so is sndl add" 1 \
  "$("$S" add ext/markdown 2>&1 | grep -c 'and `std/` has `std/markdown`')"
# ext/math is there, beside std/math: its line is
# missing
sed -i 's#ext/markdown#ext/math#' src/mv/main.sndl
expect "moved: a package of ext with no line is told of the line" 1 \
  "$("$S" check 2>&1 | grep -c 'sndl add ext/math')"
expect "moved: and not of std" 0 \
  "$("$S" check 2>&1 | grep -c 'std/math')"
printf '\n[dependencies]\n"ext/markdown" = "0.1"\n' >> package.toml
expect "moved: so is a line of the manifest" 1 \
  "$("$S" check 2>&1 | grep -c 'and `std/` has `std/markdown`')"
sed -i 's#ext/markdown#ext/nothere#' package.toml
expect "moved: a package that never was gets the list" 1 \
  "$("$S" check 2>&1 | grep -c 'it has `ext/')"

[ $bad = 0 ] && echo "check-modes: all passed"
exit $bad
