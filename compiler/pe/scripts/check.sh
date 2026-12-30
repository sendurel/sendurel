#!/bin/bash
# compiler/pe/scripts/check.sh [--run]
# Checks sndl.pe on real files. Run from the
# root of the repository with the sndl tool
# (SNDL, out/p9/sndl) and MinGW
# (x86_64-w64-mingw32-gcc). It builds the tool
# of the library and then:
# - reads and writes back MinGW's objects and
#   programs, the programs the tool writes, and
#   Wine's DLLs of x64 and i386 when they are
#   there, and wants
#   the same bytes;
# - lays out each program afresh and wants the
#   same bytes, since the layout is GNU ld's;
# - lays out MinGW's object afresh and links it;
# - writes a program that prints a line, and an
#   object that MinGW links into a program.
# With --run, in WSL on Windows, it runs those
# two programs and checks what they print.
run=0
[ "$1" = --run ] && run=1
S=${SNDL:-out/p9/sndl}
M=out/pe/main
CC=${MINGW:-x86_64-w64-mingw32-gcc}
tmp=$(mktemp -d)
pass=0; fail=0
ok() { pass=$((pass + 1)); }
no() { fail=$((fail + 1)); echo "FAIL $*"; }
mkdir -p out/pe
"$S" build -o "$M" compiler/pe/tools/main.sndl \
  > /dev/null || exit 2
cat > "$tmp/c.c" <<'C'
int x = 3; static int y;
int f(int a) { return a + x + y; }
int main(void) { return f(1); }
C
"$CC" -c -g -O2 -o "$tmp/c.obj" "$tmp/c.c"
"$CC" -g -o "$tmp/c.exe" "$tmp/c.c"
"$CC" -s -o "$tmp/cs.exe" "$tmp/c.c"
"$M" hello "$tmp/hello.exe" && chmod +x "$tmp/hello.exe"
"$M" object "$tmp/o.obj"
"$CC" -o "$tmp/o.exe" "$tmp/o.obj"
images="$tmp/c.exe $tmp/cs.exe $tmp/hello.exe $tmp/o.exe"
for d in /usr/lib/x86_64-linux-gnu/wine/x86_64-windows \
    /usr/lib/x86_64-linux-gnu/wine/i386-windows \
    /usr/lib64/wine/x86_64-windows \
    /usr/lib64/wine/i386-windows; do
  for f in kernel32 ntdll user32 ucrtbase zlib1; do
    [ -f "$d/$f.dll" ] && images="$images $d/$f.dll"
  done
done
for f in $images "$tmp/c.obj" "$tmp/o.obj"; do
  if "$M" same "$f" > /dev/null; then ok
  else no "same $f"; fi
done
for f in $images; do
  "$M" relayout "$f" "$tmp/r"
  if cmp -s "$f" "$tmp/r"; then ok
  else no "relayout $f"; fi
done
"$M" relayout "$tmp/c.obj" "$tmp/c2.obj" &&
  "$CC" -o "$tmp/c2.exe" "$tmp/c2.obj" && ok ||
  no "relayout of an object"
if [ $run -eq 1 ]; then
  cd "$tmp" || exit 1
  out=$(./hello.exe | tr -d '\r')
  [ "$out" = "hello from sndl.pe" ] && ok ||
    no "hello: $out"
  out=$(./o.exe | tr -d '\r')
  [ "$out" = "hello from an sndl.pe object" ] && ok ||
    no "object: $out"
  ./o.exe > /dev/null
  [ $? -eq 7 ] && ok || no "object's exit code"
  ./c2.exe
  [ $? -eq 4 ] && ok || no "relayout of an object, run"
  cd - > /dev/null || exit 1
fi
rm -rf "$tmp"
echo "pe: $pass passed, $fail failed"
[ $fail -eq 0 ]
