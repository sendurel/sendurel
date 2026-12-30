#!/bin/bash
# compiler/build/scripts/check-options.sh
# The keys of `[build]` in a program's manifest,
# on Linux x64:
# 1. `symbols = false`: the file has no .symtab
#    and is smaller, the program writes the same,
#    and the trace of a bug is the same text.
# 2. `maxStack`: a recursion of four million
#    calls ends with "the stack is full" under
#    "16 MB" and runs under the default; the
#    variable SNDL_STACK_MB wins both ways.
# 3. `shadowStack = false`: the program does not
#    ask the kernel (strace, when it is there),
#    and a program for Windows has no mark.
# 4. `[build]` covers every target, and a
#    target's section wins.
# 5. A key in a dependency's manifest does
#    nothing, and a changed key builds again
#    with the same cache.
# 6. A key under a target where it does nothing
#    is an error of `sndl check`.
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

# pkg <name> <lines of the manifest after [package]>
pkg() {
  mkdir -p "$tmp/$1/src/prog"
  printf '[package]\nname = "local/prog"\nversion = "0.1.0"\nkind = "app"\n%b' \
    "$2" > "$tmp/$1/package.toml"
  cat > "$tmp/$1/src/prog/main.sndl" <<'X'
// src/prog/main.sndl
fn deep(n: Int): Int =
  if n == 0 then 0 else 1 + deep(n - 1)

fn third(xs: List<Int>): Int = xs[7]

fn main(args: List<Str>) =
  print("hello")
  if args.has("deep") then print(deep(4000000))
  if args.has("bug") then print(third([1, 2, 3]))
X
}
# build <name> [options of the tool]
build() {
  local n=$1
  shift
  (cd "$tmp/$n" && "$S" build "$@" > build.log 2>&1) \
    || { fail "$n: the build"; cat "$tmp/$n/build.log"; }
}
size() { wc -c < "$1" | tr -d ' '; }
P=out/bin/prog

pkg base ''
pkg nosym '\n[build]\nsymbols = false\n'
pkg stack '\n[build]\nmaxStack = "16 MB"\n'
pkg noshadow '\n[build.linux]\nshadowStack = false\n'
pkg both '\n[build]\nsymbols = false\n\n[build.linux]\nsymbols = true\n'
for n in base nosym stack noshadow both; do build $n; done

# 1
if readelf -S "$tmp/base/$P" 2> /dev/null | grep -q '\.symtab' \
    && ! readelf -S "$tmp/nosym/$P" 2> /dev/null | grep -q '\.symtab\|\.strtab'
then ok "symbols: no table of names"; else fail "symbols: the table of names"; fi
a=$(size "$tmp/base/$P") b=$(size "$tmp/nosym/$P")
if [ "$b" -lt "$a" ]; then ok "symbols: $a bytes with, $b without"
else fail "symbols: $a bytes with, $b without"; fi
for arg in "" bug deep; do
  x=$("$tmp/base/$P" $arg 2>&1; echo "exit $?")
  y=$("$tmp/nosym/$P" $arg 2>&1; echo "exit $?")
  if [ "$x" = "$y" ]; then ok "symbols: the same output with '$arg'"
  else fail "symbols: the output with '$arg' differs"; fi
done
"$tmp/nosym/$P" bug 2>&1 | grep -q 'at src/prog/main.sndl:.* in ' \
  && ok "symbols: a trace names its functions" \
  || fail "symbols: a trace without names"

# 2
full() { "$@" 2>&1 | grep -c 'the stack is full'; }
[ "$(full "$tmp/base/$P" deep)" = 0 ] && ok "maxStack: the default holds it" \
  || fail "maxStack: the default"
[ "$(full "$tmp/stack/$P" deep)" = 1 ] && ok "maxStack: 16 MB is full" \
  || fail "maxStack: 16 MB is not full"
[ "$(SNDL_STACK_MB=256 full "$tmp/stack/$P" deep)" = 0 ] \
  && ok "maxStack: the variable raises it" || fail "maxStack: the variable, up"
[ "$(SNDL_STACK_MB=16 full "$tmp/base/$P" deep)" = 1 ] \
  && ok "maxStack: the variable lowers it" || fail "maxStack: the variable, down"

# 3
if command -v strace > /dev/null; then
  asks() { strace -e trace=arch_prctl "$1" 2>&1 | grep -c 'SHSTK_ENABLE\|0x5001'; }
  [ "$(asks "$tmp/base/$P")" = 1 ] && ok "shadowStack: asked by default" \
    || fail "shadowStack: not asked by default"
  [ "$(asks "$tmp/noshadow/$P")" = 0 ] && ok "shadowStack: not asked when false" \
    || fail "shadowStack: asked when false"
else echo "skip shadowStack on Linux: no strace"; fi
# the mark of a Windows program: an entry of kind
# 20 in the debug directory, with the bit 1
marked() {
  python3 - "$1" <<'X'
import struct, sys
b = open(sys.argv[1], "rb").read()
pe = struct.unpack_from("<I", b, 0x3c)[0]
nsec = struct.unpack_from("<H", b, pe + 6)[0]
opt = pe + 24
size = struct.unpack_from("<H", b, pe + 20)[0]
rva, n = struct.unpack_from("<II", b, opt + 112 + 6 * 8)
secs = [struct.unpack_from("<IIII", b, opt + size + 40 * i + 8) for i in range(nsec)]
def off(r):
    for vs, va, rs, ro in secs:
        if va <= r < va + max(vs, rs):
            return r - va + ro
    return -1
at = off(rva)
found = 0
for i in range(n // 28 if at >= 0 else 0):
    kind, sz, _, raw = struct.unpack_from("<IIII", b, at + 28 * i + 12)
    if kind == 20 and struct.unpack_from("<I", b, raw)[0] & 1:
        found = 1
print(found)
X
}
pkg win '\n[build.windows]\nshadowStack = false\n'
pkg wall '\n[build]\nshadowStack = false\n'
build base --target windows-x64 -o out/prog.exe
build win --target windows-x64 -o out/prog.exe
build wall --target windows-x64 -o out/prog.exe
build noshadow --target windows-x64 -o out/prog.exe
[ "$(marked "$tmp/base/out/prog.exe")" = 1 ] && ok "shadowStack: Windows marked by default" \
  || fail "shadowStack: Windows not marked by default"
[ "$(marked "$tmp/win/out/prog.exe")" = 0 ] && ok "shadowStack: Windows not marked when false" \
  || fail "shadowStack: Windows marked when false"
[ "$(marked "$tmp/wall/out/prog.exe")" = 0 ] && ok "shadowStack: [build] covers Windows" \
  || fail "shadowStack: [build] does not cover Windows"
[ "$(marked "$tmp/noshadow/out/prog.exe")" = 1 ] && ok "shadowStack: [build.linux] leaves Windows" \
  || fail "shadowStack: [build.linux] changed Windows"

# 4
cmp -s "$tmp/both/$P" "$tmp/base/$P" && ok "a target's section wins over [build]" \
  || fail "a target's section does not win"
build nosym --target linux-arm64 -o out/arm
build base --target linux-arm64 -o out/arm
a=$(size "$tmp/base/out/arm") b=$(size "$tmp/nosym/out/arm")
[ "$b" -lt "$a" ] && ok "[build] covers linux-arm64: $a bytes with names, $b without" \
  || fail "[build] on linux-arm64: $a and $b"
build nosym --target macos-arm64 -o out/mac
build base --target macos-arm64 -o out/mac
a=$(size "$tmp/base/out/mac") b=$(size "$tmp/nosym/out/mac")
[ "$b" -lt "$a" ] && ok "[build] covers macos-arm64: $a bytes with names, $b without" \
  || fail "[build] on macos-arm64: $a and $b"

# 5
mkdir -p "$tmp/dep/src/dep" "$tmp/user/src/prog"
printf '[package]\nname = "local/dep"\nversion = "0.1.0"\nexports = ["dep"]\n\n[build]\nsymbols = false\nmaxStack = "16 MB"\nshadowStack = false\n' \
  > "$tmp/dep/package.toml"
printf '// src/dep/dep.sndl\npub fn word(): Str = "hello"\n' > "$tmp/dep/src/dep/dep.sndl"
printf '[package]\nname = "local/prog"\nversion = "0.1.0"\nkind = "app"\n\n[dependencies]\n"local/dep" = { path = "../dep" }\n' \
  > "$tmp/user/package.toml"
sed 's|^fn deep|import local/dep\n\nfn deep|; s|print("hello")|print(dep.word())|' \
  "$tmp/base/src/prog/main.sndl" > "$tmp/user/src/prog/main.sndl"
build user
if readelf -S "$tmp/user/$P" 2> /dev/null | grep -q '\.symtab' \
    && [ "$(full "$tmp/user/$P" deep)" = 0 ]
then ok "a dependency's keys do nothing"; else fail "a dependency's keys count"; fi
cp "$tmp/base/$P" "$tmp/first"
printf '\n[build]\nsymbols = false\n' >> "$tmp/base/package.toml"
build base
cmp -s "$tmp/base/$P" "$tmp/nosym/$P" && ok "a changed key builds again" \
  || fail "a changed key: not the bytes of a first build"
sed -i '/^\[build\]$/,$d' "$tmp/base/package.toml"
build base
cmp -s "$tmp/base/$P" "$tmp/first" && ok "the key taken off: the first bytes again" \
  || fail "the key taken off: other bytes"

# 6
wrong() {
  pkg w "$2"
  if (cd "$tmp/w" && "$S" check 2>&1) | grep -q "$1"; then ok "refused: $1"
  else fail "not refused: $1"; fi
}
wrong 'build.linux-arm64.shadowStack' '\n[build.linux-arm64]\nshadowStack = false\n'
wrong 'build.macos.shadowStack' '\n[build.macos]\nshadowStack = false\n'
wrong 'build.windows.symbols' '\n[build.windows]\nsymbols = false\n'
wrong 'build.maxStack' '\n[build]\nmaxStack = "64 KB"\n'
wrong 'build.maxStack' '\n[build]\nmaxStack = 64\n'

[ $bad = 0 ] && echo "check-options: all passed"
exit $bad
