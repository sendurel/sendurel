#!/bin/bash
# compiler/link/scripts/check-macos.sh [name...]
# Checks the own linker of sndl.link for macOS
# on arm64, against ld64.lld where there is one.
# No Mac is needed, and so nothing here shows
# that a program runs on one: the programs run
# in the stand-in loader of
# compiler/machine/scripts/macho-run.c under
# qemu, which checks the code, the chained
# fixups and the shape of the file, and nothing
# of the system's own rules.
# Run from the root. It needs the proper
# compiler's tool (MACHINE, out/p6/machine or
# the `sndl` tool), the `sndl` tool (SNDL,
# out/p9/sndl) for the tool of the library,
# python3, qemu-aarch64 and
# aarch64-linux-gnu-gcc. lld is the one
# SNDL_LLD names, or ld64.lld on the path, or
# /usr/lib/llvm-*/bin/ld64.lld; without one the
# comparisons are left out.
# For each program of the native cases
# (compiler/machine/tests/native.d), or those
# named, it:
# - builds it for macos-arm64, which links it
#   with the own linker;
# - reads the program as dyld and the kernel
#   would (verify-macho.py): segments, tables,
#   every chain of fixups, every stub, every
#   hash of the signature;
# - links the same objects again and wants the
#   same bytes;
# - links them with lld, wants lld's program to
#   pass the same reading, and wants the same
#   structure from both: segments and rights,
#   kinds of commands, libraries, imported
#   names, marks, the flags of the signature
#   but the hardened runtime, which the own
#   one must ask for;
# - runs both programs in the loader and wants
#   the same stdout, stderr and exit code.
# The expected output of each case is checked
# by compiler/machine/scripts/check-native.sh
# with TARGET=macos-arm64.
# With SELF=1 it also links the tool itself for
# macOS both ways, reads both, and has each
# compile a small program in the loader to the
# same bytes.
M=${MACHINE:-out/p6/machine}
SNDL=${SNDL:-out/p9/sndl}
# the tool of the library is built here; LINK
# names another file for it
L=${LINK:-out/link/main}
V=compiler/link/scripts/verify-macho.py
C=compiler/machine/tests/native.d
tmp=$(mktemp -d)
pass=0; fail=0
ok() { pass=$((pass + 1)); }
no() { fail=$((fail + 1)); echo "FAIL $*"; }
sh compiler/link/scripts/build-into.sh "$SNDL" "$L" \
  compiler/link/tools/main.sndl || exit 2
aarch64-linux-gnu-gcc -static -O1 -o "$tmp/macho-run" \
  compiler/machine/scripts/macho-run.c -lm || exit 2
R="qemu-aarch64 $tmp/macho-run"
if [ -z "$SNDL_LLD" ]; then
  if command -v ld64.lld > /dev/null; then SNDL_LLD=$(command -v ld64.lld)
  else SNDL_LLD=$(ls /usr/lib/llvm-*/bin/ld64.lld 2> /dev/null | tail -1)
  fi
fi
export SNDL_LLD
[ -n "$SNDL_LLD" ] && lld=1 || lld=0
[ $lld = 0 ] && echo "no lld for macOS: the comparisons are left out"
own() { SNDL_LINKER=own "$L" link --target macos-arm64 "$@"; }
other() { SNDL_LINKER=lld "$L" link --target macos-arm64 "$@"; }
only="$*"
pick() {
  [ -z "$only" ] && return 0
  for w in $only; do [ "$w" = "$1" ] && return 0; done
  return 1
}
# one program: its name, and the folder that
# holds `prog` and its objects
one() {
  name=$1; d=$2
  objs=$(ls "$d"/prog.m*.o 2> /dev/null; echo "$d/prog.o")
  python3 $V "$d/prog" > "$d/v" 2>&1 && ok || no "$name: $(cat "$d/v")"
  # the same name, since the signature holds it
  mkdir -p "$d/again" "$d/lld"
  # shellcheck disable=SC2086
  own $decl -o "$d/again/prog" $objs && cmp -s "$d/prog" "$d/again/prog" \
    && ok || no "$name: the same objects give other bytes"
  [ $lld = 1 ] || return
  # shellcheck disable=SC2086
  if ! other $decl -o "$d/lld/prog" $objs > "$d/lerr" 2>&1; then
    no "$name: lld does not link it: $(head -2 "$d/lerr")"
    return
  fi
  python3 $V "$d/prog" --like "$d/lld/prog" > "$d/v" 2>&1 \
    && ok || no "$name: $(cat "$d/v")"
}
for f in $C/*.sndl; do
  name=$(basename "$f" .sndl)
  pick "$name" || continue
  grep -q '^// linux: only$' "$f" && continue
  grep -q '^// build: fails$' "$f" && continue
  grep -q '^// runner$' "$f" && continue
  d="$tmp/$name"
  mkdir -p "$d"
  # a name of C that the program or std/os declares is not
  # in the linker's table
  decl=""
  grep -qE '^extern "C"|^import std/os' "$f" && decl="--c-names"
  if ! "$M" build --target macos-arm64 -o "$d/prog" "$f" \
    > "$d/bout" 2> "$d/berr"; then
    no "$name: does not build: $(head -2 "$d/berr")"
    continue
  fi
  one "$name" "$d"
  [ $lld = 1 ] && [ -x "$d/lld/prog" ] || continue
  args=$(sed -n 's#^// args: \(.*\)$#\1#p' "$f" | head -1)
  envs=$(sed -n 's#^// env: \(.*\)$#\1#p' "$f" | head -1)
  input=/dev/null
  [ -f "${f%.sndl}.in" ] && input="${f%.sndl}.in"
  for w in prog lld/prog; do
    # shellcheck disable=SC2086
    (cd "$d" && env $envs timeout 60 $R "$(dirname $w)/prog" $args) \
      < "$input" \
      > "$d/$w.out" 2> "$d/$w.err"
    echo $? > "$d/$w.code"
  done
  # the two were made at other addresses
  if cmp -s "$d/prog.out" "$d/lld/prog.out" &&
    cmp -s "$d/prog.code" "$d/lld/prog.code" &&
    cmp -s "$d/prog.err" "$d/lld/prog.err"
  then ok
  else no "$name: the two programs behave differently"
  fi
  rm -rf "$d"
done
decl=""
if [ -n "$SELF" ]; then
  d="$tmp/self"
  mkdir -p "$d"
  cat > "$d/hello.sndl" << 'EOF'
fn main() needs Console =
  print("hello from a compiler linked for macOS")
EOF
  if "$M" build --target macos-arm64 -o "$d/prog" \
    compiler/machine/tools/main.sndl > "$d/bout" 2> "$d/berr"
  then
    one "the tool" "$d"
    for w in prog lld/prog; do
      [ -x "$d/$w" ] || continue
      # the program it writes is for Linux on x64
      if $R "$d/$w" build -o "$d/$w.hello" "$d/hello.sndl" \
        > "$d/$w.log" 2>&1 && [ "$("$d/$w.hello")" = \
        "hello from a compiler linked for macOS" ]
      then ok
      else no "the tool ($w) does not compile in the loader: $(head -2 "$d/$w.log")"
      fi
    done
    [ -x "$d/lld/prog.hello" ] && { cmp -s "$d/prog.hello" \
      "$d/lld/prog.hello" && ok || no "the two tools write other bytes"; }
  else no "the tool does not build: $(head -2 "$d/berr")"
  fi
fi
rm -rf "$tmp"
echo "check-macos: $pass passed, $fail failed"
[ $fail = 0 ]
