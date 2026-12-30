#!/bin/bash
# compiler/macho/scripts/check.sh
# Checks sndl.macho on real files. Run from the
# root of the repository with the sndl tool
# (SNDL, out/p9/sndl), clang and LLVM's
# tools (llvm-objdump, llvm-readobj). The
# linker is the ld64.lld that LD64 names, the
# lld that SNDL_LLD names, or the ld64.lld on
# the path.
# It builds the tool of the library and then:
# - makes objects of x86-64 and AArch64 with
#   clang, reads and writes them back and
#   wants the same bytes;
# - links them into a dynamic library with
#   ld64.lld and does the same with it;
# - writes an object whose `_main` calls
#   `_exit(7)` for each machine, checks it with
#   llvm-objdump and llvm-readobj, links it into
#   a program against a stub of libSystem, and
#   reads and writes the program back; and
#   the same with chained fixups, as sndl.link
#   links.
# Nothing runs: there is no Mac here.
S=${SNDL:-out/p9/sndl}
M=out/macho/main
if [ -n "$LD64" ]; then LD=$LD64
elif [ -n "$SNDL_LLD" ]; then
  LD="$SNDL_LLD -flavor darwin"
else LD=ld64.lld; fi
tmp=$(mktemp -d)
pass=0; fail=0
ok() { pass=$((pass + 1)); }
no() { fail=$((fail + 1)); echo "FAIL $*"; }
for t in clang llvm-objdump llvm-readobj ${LD%% *}; do
  command -v "$t" > /dev/null || {
    echo "macho: $t is not there"; exit 2; }
done
mkdir -p out/macho
"$S" build -o "$M" compiler/macho/tools/main.sndl \
  > /dev/null || exit 2
cat > "$tmp/c.c" <<'C'
int x = 3; static int y; extern int g(int);
extern int ext;
const char *s = "a string";
_Thread_local int t;
int f(int a) { y += a; return g(a) + x + ext + t; }
C
# a stub of libSystem, in the text form of TAPI
cat > "$tmp/libSystem.tbd" <<'T'
--- !tapi-tbd
tbd-version:     4
targets:         [ x86_64-macos, arm64-macos ]
install-name:    '/usr/lib/libSystem.B.dylib'
current-version: 1311
compatibility-version: 1
exports:
  - targets:     [ x86_64-macos, arm64-macos ]
    symbols:     [ _exit, dyld_stub_binder ]
...
T
for a in x86_64 arm64; do
  files=""
  for o in "-O2" "-O0 -g"; do
    n="$tmp/c-$a${o// /}.o"
    clang -target $a-apple-macos11 $o -c -o "$n" "$tmp/c.c" &&
      files="$files $n"
  done
  $LD -dylib -arch $a -platform_version macos 11.0 11.0 \
    -undefined dynamic_lookup -o "$tmp/c-$a.dylib" \
    "$tmp/c-$a-O2.o" && files="$files $tmp/c-$a.dylib"
  for f in $files; do
    if "$M" same "$f" > /dev/null; then ok
    else no "same $f"; fi
  done
  h="$tmp/h-$a"
  "$M" hello $a "$h.o" || no "hello $a"
  "$M" same "$h.o" > /dev/null && ok || no "same $h.o"
  d=$(llvm-objdump --macho -d -r -t "$h.o" 2> "$tmp/err")
  [ -s "$tmp/err" ] && no "llvm-objdump $a: $(cat "$tmp/err")"
  kind=BRANCH; [ $a = arm64 ] && kind=BR26
  if echo "$d" | grep -q "g     F __TEXT,__text _main" &&
      echo "$d" | grep -q "\*UND\* _exit" &&
      echo "$d" | grep -q "True  long   True   $kind" &&
      echo "$d" | grep -qE "(jmp|b)[[:space:]]+_exit"; then ok
  else no "llvm-objdump $a"; echo "$d"; fi
  r=$(llvm-readobj --macho-segment --sections --symbols \
    "$h.o" 2>&1)
  if [ $? -eq 0 ] && ! echo "$r" | grep -qiE "warning|error" &&
      echo "$r" | grep -q "Name: _main" &&
      echo "$r" | grep -q "Name: _exit"; then ok
  else no "llvm-readobj $a"; echo "$r"; fi
  if $LD -arch $a -platform_version macos 11.0 11.0 \
      -e _main -o "$h" "$h.o" "$tmp/libSystem.tbd"; then ok
  else no "ld64.lld $a"; fi
  "$M" same "$h" > /dev/null && ok || no "same $h"
  llvm-objdump --macho -d "$h" | grep -q "symbol stub for: _exit" &&
    ok || no "the program of $a calls no stub of _exit"
  if $LD -arch $a -platform_version macos 11.0 11.0 \
      -e _main -fixup_chains -o "$h-c" "$h.o" \
      "$tmp/libSystem.tbd"; then ok
  else no "ld64.lld $a, chained fixups"; fi
  "$M" same "$h-c" > /dev/null && ok || no "same $h-c"
done
rm -rf "$tmp"
echo "macho: $pass passed, $fail failed"
[ $fail -eq 0 ]
