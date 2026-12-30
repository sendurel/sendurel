#!/bin/bash
# compiler/elf/scripts/check.sh
# Checks sndl.elf on real files. Run from the
# root of the repository. It builds the tool of
# the library with the sndl tool (SNDL,
# out/p9/sndl) and then:
# - reads and writes back the sndl tool, its own,
#   gcc's objects and programs, and some files
#   of the system, and wants the same bytes;
# - lays out gcc's object and a static program
#   afresh, links and runs them;
# - writes a program that prints a line and
#   runs it;
# - writes an object, links it with ld and
#   runs it;
# - writes an object of 132,000 sections, more
#   than the header counts, has readelf name the
#   sections of its symbols, links it with gcc
#   and with the own linker, and runs both; links
#   one of 65,272 sections of code and data for
#   Windows, which allows 65,279, and wants a
#   message for more.
S=${SNDL:-out/p9/sndl}
M=out/elf/main
tmp=$(mktemp -d)
pass=0; fail=0
ok() { pass=$((pass + 1)); }
no() { fail=$((fail + 1)); echo "FAIL $*"; }
mkdir -p out/elf
"$S" build -o "$M" compiler/elf/tools/main.sndl \
  > /dev/null || exit 2
cat > "$tmp/c.c" <<'C'
int x = 3; static int y;
int f(int a) { return a + x + y; }
int main(void) { return f(1); }
C
gcc -c -g -O2 -o "$tmp/c.o" "$tmp/c.c"
gcc -o "$tmp/c" "$tmp/c.c"
files="$S $M $tmp/c.o $tmp/c"
# a static program needs the static C library
static=0
if gcc -static -o "$tmp/cs" "$tmp/c.c" 2> /dev/null; then
  static=1; files="$files $tmp/cs"
else
  echo "no static C library: the static program is skipped"
fi
# other classes, byte orders and machines, when
# their binutils are there
for a in i686 mips s390x aarch64; do
  if command -v $a-linux-gnu-as > /dev/null; then
    printf '.text\n.globl _start\n_start: nop\n.data\nx: .long _start\n' \
      > "$tmp/a.s"
    $a-linux-gnu-as -o "$tmp/a-$a.o" "$tmp/a.s" &&
      $a-linux-gnu-ld -o "$tmp/a-$a" "$tmp/a-$a.o" 2> /dev/null &&
      files="$files $tmp/a-$a.o $tmp/a-$a"
  fi
done
for f in /usr/bin/ls /usr/bin/gcc \
    /lib/x86_64-linux-gnu/libc.so.6 \
    /usr/lib/x86_64-linux-gnu/crt1.o; do
  [ -f "$f" ] && files="$files $f"
done
for f in $files; do
  if "$M" same "$f" > /dev/null; then ok
  else no "same $f"; fi
done
"$M" relayout "$tmp/c.o" "$tmp/c2.o" &&
  gcc -o "$tmp/c2" "$tmp/c2.o" && "$tmp/c2"
[ $? -eq 4 ] && ok || no "relayout of an object"
if [ $static -eq 1 ]; then
  "$M" relayout "$tmp/cs" "$tmp/cs2" &&
    chmod +x "$tmp/cs2" && "$tmp/cs2"
  [ $? -eq 4 ] && ok || no "relayout of a program"
fi
"$M" hello "$tmp/h" && chmod +x "$tmp/h"
[ "$("$tmp/h")" = "hello from sndl.elf" ] && ok ||
  no "hello"
"$M" object "$tmp/o.o" && ld -o "$tmp/o" "$tmp/o.o"
[ "$("$tmp/o")" = "hello from an sndl.elf object" ] &&
  ok || no "object"
"$M" many "$tmp/m.o" && "$M" same "$tmp/m.o" > /dev/null &&
  ok || no "many"
# the number, the name table and three symbols
n=$(readelf -hW "$tmp/m.o" 2> /dev/null |
  sed -n 's/.*Number of section headers: *0 (\(.*\))/\1/p')
[ "$n" = 132008 ] && ok || no "many: $n sections"
[ -z "$(readelf -hSsW "$tmp/m.o" 2>&1 > "$tmp/m.txt")" ] &&
  ok || no "many: readelf warns"
got=$(awk '$8 == "f0" || $8 == "main" || $8 == "cell" \
  { print $7, $8 }' "$tmp/m.txt" | sort -n | tr '\n' ' ')
[ "$got" = "1 f0 66001 main 66002 cell " ] && ok ||
  no "many: $got"
gcc -o "$tmp/m" "$tmp/m.o" && "$tmp/m"
[ $? -eq 7 ] && ok || no "many, linked by gcc"
"$S" build -o "$tmp/link" compiler/link/tools/main.sndl \
  > /dev/null &&
  "$tmp/link" link --target linux-x64 -o "$tmp/m2" "$tmp/m.o" &&
  "$tmp/m2"
[ $? -eq 7 ] && ok || no "many, linked by the own linker"
V=compiler/link/scripts/verify-pe.py
"$M" many "$tmp/w.o" 65270 &&
  "$tmp/link" link --target windows-x64 -e main \
    -o "$tmp/w.exe" "$tmp/w.o" &&
  "$tmp/link" start windows-x64 "$tmp/ws.o" &&
  python3 $V --entry main "$tmp/w.exe" "$tmp/w.o" \
    "$tmp/ws.o" && ok || no "many, for Windows"
"$tmp/link" link --target windows-x64 -e main \
  -o "$tmp/m.exe" "$tmp/m.o" 2>&1 |
  grep -q "66002 sections, too many for Windows" &&
  ok || no "too many for Windows: no message"
rm -rf "$tmp"
echo "elf: $pass passed, $fail failed"
[ $fail -eq 0 ]
