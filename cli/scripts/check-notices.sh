#!/bin/sh
# cli/scripts/check-notices.sh
# The notices `sndl build` writes beside a program:
# musl's, the runtime's and those of the packages
# in it, on each kind of target; again when the
# build comes from the cache; and after a package
# gains or loses its NOTICE. SNDL is the tool. Run
# from the root.
SNDL=$(realpath "${SNDL:-out/p9/fp/gen2}")
SNDL_HOME=$(pwd)
D=$(mktemp -d)
SNDL_CONFIG=""
SNDL_CACHE_DIR=$D/cache
export SNDL_HOME SNDL_CONFIG SNDL_CACHE_DIR
unset SNDL_MUSL SNDL_OUT SNDL_NOT_BUILT
bad=0
expect() {
  if [ "$2" = "$3" ]; then echo "pass  $1"
  else bad=1; echo "FAIL  $1"; echo "  expected: $2"; echo "  found: $3"; fi
}
# the titles of a file of notices, in order
titles() {
  if [ -f "$1" ]; then
    awk '/^====/ { n++; next } n % 2 == 1 { print }' "$1" | paste -sd, -
  else echo none; fi
}
build() { "$SNDL" build "$@" > "$D/log" 2>&1 || cat "$D/log"; }
mkdir -p "$D/dep/src/dep" "$D/app/src/app" "$D/app/tests"
printf '[package]\nname = "ext/dep"\nversion = "2.3.4"\nkind = "library"\nexports = ["dep"]\n' \
  > "$D/dep/package.toml"
printf 'pub fn two(): Int = 2\n' > "$D/dep/src/dep/dep.sndl"
printf '[package]\nname = "ext/app"\nversion = "0.1.0"\nkind = "app"\n\n[dependencies]\n"ext/dep" = { path = "../dep" }\n' \
  > "$D/app/package.toml"
cat > "$D/app/src/app/main.sndl" <<'X'
import ext/dep

fn main() =
  print("{dep.two()}")
X
printf 'test "one" {\n  assert 1 == 1\n}\n' > "$D/app/tests/a.sndl"
cat > "$D/trig.sndl" <<'X'
import std/math

fn main(args: List<Str>) =
  print("{math.exp(args.size.toFloat)}")
X
cd "$D/app" || exit 1
N=out/bin/app.notices.txt
R="sndl/runtime 0.1.0"
M="musl $(sed -n 's/^version=//p' "$SNDL_HOME/vendor/musl/PIN")"
build --target linux-x64-musl
expect "musl and the runtime" "$M,$R" "$(titles $N)"
expect "the build names the file" "build: $N" "$(tail -1 "$D/log")"
rm $N
build --target linux-x64-musl --verbose
expect "from the cache too" "$M,$R" "$(titles $N)"
grep -q "linked as the last build" "$D/log"
expect "that was the cache" 0 $?
build --target linux-arm64-musl
expect "ARM64" "$M,$R" "$(titles $N)"
build --target linux-x64-glibc
expect "glibc adds nothing" "$R" "$(titles $N)"
build --target windows-x64
expect "Windows" "$R" "$(titles out/bin/app.exe.notices.txt)"
printf 'The notice of dep.\n\n\n' > "$D/dep/NOTICE.txt"
build --target linux-x64-glibc
expect "a package that gains a NOTICE" "ext/dep 2.3.4,$R" "$(titles $N)"
grep -q "^The notice of dep.$" $N
expect "has its text" 0 $?
printf 'Another text.\n' > "$D/dep/NOTICE.txt"
build --target linux-x64-glibc
grep -q "^Another text.$" $N
expect "a changed NOTICE" 0 $?
rm "$D/dep/NOTICE.txt"
build --target linux-x64-glibc
expect "and that loses it" "$R" "$(titles $N)"
"$SNDL" test > "$D/log" 2>&1
expect "the tests run" 0 $?
# shellcheck disable=SC2010  # the names are the tool's
expect "a runner of tests has none" "" "$(ls out/test | grep notices)"
build --target linux-x64-glibc -o "$D/trig" "$D/trig.sndl"
expect "std/math" "$R,std/math 0.1.0" "$(titles "$D/trig.notices.txt")"
expect "with both of its licenses" "2" \
  "$(sed -n '/^std\/math /,$p' "$D/trig.notices.txt" \
    | grep -c '^SPDX-License-Identifier: \(SunPro\|BSD-2-Clause\)$')"
cp -r "$SNDL_HOME/vendor/musl/x64" "$D/musl"
SNDL_MUSL=$D/musl build --no-cache --target linux-x64-musl
expect "a musl with no notice is a warning" \
  "the notice of musl, whose code is in the program, is not found" \
  "$(grep "notice of musl" "$D/log")"
rm -r "$D"
exit $bad
