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

[ $bad = 0 ] && echo "check-modes: all passed"
exit $bad
