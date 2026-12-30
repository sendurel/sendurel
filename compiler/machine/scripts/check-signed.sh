#!/bin/bash
# compiler/machine/scripts/check-signed.sh
# The signed return addresses of ARM64,
# on Linux: on such
# a machine, or anywhere with qemu.
# 1. In a program's code, each store of x30 on
#    the stack comes after `pacibsp`, and each
#    return or jump out after a load of it comes
#    after `autibsp`.
# 2. tests/signed/deep.sndl runs with
#    sign-probe.c, which writes over a return
#    address on its stack: the program must stop
#    there, but for one time in 128. When the address is only looked at it
#    goes on, and all of its own are signed.
# 3. With qemu: the same program on a processor
#    with no signatures runs to its end.
# 4. A package whose manifest has
#    `signReturns = false` signs nothing, the
#    runtime and std in it included, built after
#    a signed one with the same cache. Signed
#    again it has its first bytes again. The key
#    in a dependency's manifest does nothing.
# SNDL=path names the tool (default
# out/p9/sndl), CC the compiler of C for ARM64,
# CC=none for one with no compiler: then PROGS
# names a folder with deep and sign-probe.so.
# RUNNER runs the programs: qemu when this is no
# ARM64 machine. OBJDUMP is LLVM's. KEEP=dir
# keeps what was built. Run from the root.
S=${SNDL:-out/p9/sndl}
CC=${CC:-aarch64-linux-gnu-gcc}
OBJDUMP=${OBJDUMP:-llvm-objdump}
R=compiler/machine
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
bad=0
fail() { echo "FAIL $1"; bad=1; }

if [ -n "$PROGS" ]; then cp "$PROGS/deep" "$PROGS/sign-probe.so" "$tmp/"
else
  "$S" build --target linux-arm64-glibc -o "$tmp/deep" \
    $R/tests/signed/deep.sndl > /dev/null || exit 2
  $CC -O1 -fno-omit-frame-pointer -shared -fPIC -o "$tmp/sign-probe.so" \
    $R/scripts/sign-probe.c || exit 2
fi
if [ -n "$KEEP" ]; then
  mkdir -p "$KEEP"
  cp "$tmp/deep" "$tmp/sign-probe.so" "$KEEP/"
fi

if command -v "$OBJDUMP" > /dev/null; then
  # the glibc program has no code of C in it
  "$OBJDUMP" -d --no-show-raw-insn --mattr=+pauth "$tmp/deep" | awk '
    /^[0-9a-f]+ </ { fn = $2; signed = 0; loaded = 0; next }
    $1 !~ /:$/ { next }
    { op = $2; line = $0 }
    op == "pacibsp" { signed = 1; pac++; next }
    op == "autibsp" { loaded = 0; aut++; next }
    (op == "stp" || op == "str") && line ~ /[ \t]x30,/ && line ~ /\[sp/ {
      stores++
      if (!signed) { print "  not signed: " fn " " line; wrong++ }
      signed = 0; next }
    (op == "ldp" || op == "ldr") && line ~ /[ \t]x30,/ && line ~ /\[sp/ {
      loaded = 1; next }
    op == "ret" || op == "b" || op == "br" {
      if (loaded) { print "  not checked: " fn " " line; wrong++ }
      loaded = 0; signed = 0; next }
    END { printf "code: %d stores of x30, %d signed, %d checks, %d wrong\n",
            stores, pac, aut, wrong
          exit (wrong > 0 || stores == 0) }' || fail "the code"
else echo "code: not looked at, no $OBJDUMP"; fi

# run <what> <processor>: the exit code, and
# what the program wrote in $tmp/out, $tmp/err
run() {
  if [ "$(uname -m)" = aarch64 ] && [ -z "$RUNNER" ]; then
    SIGN_PROBE=$1 LD_PRELOAD="$tmp/sign-probe.so" "$tmp/deep" \
      < /dev/null > "$tmp/out" 2> "$tmp/err"
  else
    ${RUNNER:-qemu-aarch64 -L /usr/aarch64-linux-gnu} -cpu "$2" \
      -E SIGN_PROBE="$1" -E LD_PRELOAD="$tmp/sign-probe.so" "$tmp/deep" \
      < /dev/null > "$tmp/out" 2> "$tmp/err"
  fi
}
frames() { grep '^frames' "$tmp/err"; }

# Linux leaves 7 bits for a signature, so one
# in 128 is all zeros, and one wrong address in
# 128 passes. Each thing is tried 20 times.
most=0
for _ in $(seq 20); do
  run look max; got=$?
  [ $got = 0 ] && [ "$(cat "$tmp/out")" = 6 ] || fail "look: exit $got"
  n=$(frames | sed 's/frames \([0-9]*\).*/\1/')
  m=$(frames | sed 's/.*signed //')
  [ "$m" -gt $most ] && most=$m
done
# the last is of the C library, which called
# `main`
[ "$most" = $((n - 1)) ] || fail "look: $most of $n are signed"
echo "look: $n frames, $most signed, exit $got"
for w in strip swap; do
  stopped=0
  for _ in $(seq 20); do
    # the shell's word on the signal is not wanted
    { run $w max; got=$?; } 2> /dev/null
    case $got in 132 | 139) stopped=$((stopped + 1)); last=$got ;; esac
  done
  echo "$w: stopped $stopped of 20 times, exit $last"
  [ $stopped -ge 16 ] || fail "$w: goes on too often"
done
if [ "$(uname -m)" != aarch64 ] || [ -n "$RUNNER" ]; then
  run look cortex-a53; got=$?
  [ $got = 0 ] && [ "$(cat "$tmp/out")" = 6 ] || fail "with none: exit $got"
  echo "a processor with no signatures: $(frames), exit $got"
fi
# signs <what> <yes or no> <file>
signs() {
  n=$("$OBJDUMP" -d --mattr=+pauth "$3" | grep -c -w -e pacibsp -e autibsp)
  if [ "$n" -gt 0 ]; then is=yes; else is=no; fi
  echo "$1: $n signing instructions"
  [ "$is" = "$2" ] || fail "$1: signed: $is"
}
if [ -z "$PROGS" ] && command -v "$OBJDUMP" > /dev/null; then
  S=$(realpath "$S")
  export SNDL_HOME=${SNDL_HOME:-$PWD} SNDL_CACHE_DIR="$tmp/cache"
  P=$tmp/pk
  mkdir -p "$P/app/src/app" "$P/lib/src/lib"
  cat > "$P/lib/src/lib/lib.sndl" <<'X'
pub fn twice(n: Int): Str = "{n * 2}"
X
  cat > "$P/lib/package.toml" <<'X'
[package]
name = "acme/lib"
version = "0.1.0"
exports = ["lib"]
X
  cat > "$P/app/src/app/main.sndl" <<'X'
import acme/lib { twice }

fn main() = print(twice(21))
X
  cat > "$P/app/package.toml" <<'X'
[package]
name = "acme/app"
version = "0.1.0"
kind = "app"

[dependencies]
"acme/lib" = { path = "../lib" }
X
  cp "$P/app/package.toml" "$P/plain.toml"
  make() { # <file> <target>
    "$S" build --target "$2" -o "$tmp/prog" "$P/app" > /dev/null 2> "$tmp/log" ||
      { fail "the package does not build"; cat "$tmp/log"; }
    mv "$tmp/prog" "$1"
  }
  off='[build.linux]
signReturns = false'
  make "$P/a" linux-arm64
  signs "a package" yes "$P/a"
  echo "$off" >> "$P/app/package.toml"
  make "$P/b" linux-arm64
  signs "with signReturns = false" no "$P/b"
  make "$P/w" windows-arm64
  signs "the same for Windows, where no line says so" yes "$P/w"
  cp "$P/plain.toml" "$P/app/package.toml"
  echo "$off" >> "$P/lib/package.toml"
  make "$P/c" linux-arm64
  cmp "$P/a" "$P/c" || fail "a dependency's manifest changes the program"
  if [ "$(uname -m)" = aarch64 ]; then out=$("$P/b")
  else out=$(${RUNNER:-qemu-aarch64} "$P/b"); fi
  [ "$out" = 42 ] || fail "the program with no signing says $out"
fi
[ $bad = 0 ] && echo "signed return addresses: as expected"
exit $bad
