#!/bin/bash
# compiler/link/scripts/check-own.sh [--run]
# Checks the own linker of sndl.link, for Linux
# and for Windows, against gcc's link and
# against lld. Run from the root of the
# repository. musl is the one under vendor/,
# unless SNDL_MUSL names another; lld is the one
# SNDL_LLD names, or the one on the path. The
# objects come from the machine tool (MACHINE,
# out/p6/machine), which the sndl tool (SNDL,
# out/p9/sndl) builds when it is missing. It
# builds the tool of the library and then:
# - links the machine tool from its object, with
#   glibc and with musl, and has each build the
#   tool of the library, with the same bytes as
#   the machine tool linked by gcc;
# - links each program of the native cases
#   (compiler/machine/tests/native.d), with glibc
#   and with musl, runs it
#   and the one gcc linked, and wants the same
#   stdout, stderr and exit code;
# - checks the marks of SEC 1 with readelf in
#   each mode (glibc or musl, fixed or position
#   independent): relro, binding at start, no
#   executable stack, and that a write to relro
#   data after start faults;
# - compares the structure of each such
#   program with the one lld links: the kind of
#   file, the segments a loader acts on with
#   their flags, the libraries needed, and the
#   imported names with their versions;
# - works each relocation out again from the
#   objects and the map of the link
#   (verify-relocations.py), for the tool and
#   the programs of the four modes;
# - links twice and wants the same bytes;
# - for Windows: links each case and the tool,
#   from the ELF object written as COFF,
#   checks each relocation and each import of
#   the program against the objects
#   (verify-pe.py), which lld's program must
#   pass too, and compares with lld's program
#   the marks of SEC 1, the stack and the
#   imported names.
# With --run, in WSL on Windows, it also runs
# each case for Windows, and wants the same
# output as from the one lld linked.
# SHARD=k/n takes only the k-th of n parts of the
# cases (k from 1), so n runs at once share them;
# the rest is in the first part.
run=0
[ "$1" = --run ] && run=1
SNDL=${SNDL:-out/p9/sndl}
S=${MACHINE:-out/p6/machine}
M=out/link/main
C=compiler/machine/tests/native.d
here=$(dirname "$0")
tmp=$(mktemp -d)
pass=0; fail=0
ok() { pass=$((pass + 1)); }
no() { fail=$((fail + 1)); echo "FAIL $*"; }
shard=${SHARD:-1/1}
turn=0
# whether the next case is in this part
mine() {
  turn=$((turn + 1))
  [ $((turn % ${shard#*/})) = $((${shard%/*} % ${shard#*/})) ]
}
first() { [ "${shard%/*}" = 1 ]; }
mkdir -p out/link out/p6
if first || [ ! -x "$M" ]; then
  # check.sh may build it at the same time
  sh compiler/link/scripts/build-into.sh "$SNDL" "$M" \
    compiler/link/tools/main.sndl || exit 2
fi
[ -x "$S" ] || sh compiler/link/scripts/build-into.sh "$SNDL" "$S" \
  compiler/machine/tools/main.sndl || exit 2
# object <file> <out>: the object of a program,
# which the machine tool leaves beside it; the
# Windows one is written as COFF too
object() {
  "$S" build -o "$2" "$1" > /dev/null 2>&1
  [ -f "$2.o" ]
}
wobject() {
  "$S" build --target windows-x64 -o "$2" "$1" > /dev/null 2>&1
  [ -f "$2.o" ] && "$M" coff "$2.o" "$2.obj"
}
SELF=compiler/machine/tools/main.sndl
LTOOL=compiler/link/tools/main.sndl
own() { SNDL_LINKER=own "$M" link --target linux-x64 "$@"; }
wown() {
  SNDL_LINKER=own "$M" link --target windows-x64 \
    -e sndl_winmain --stack 8388608 "$@"
}
wlld() {
  SNDL_LINKER=lld "$M" link --target windows-x64 \
    -e sndl_winmain --stack 8388608 "$@"
}
export WSLENV="SNDL_LIVE${WSLENV:+:$WSLENV}"
lld() { SNDL_LINKER=lld "$M" link --target linux-x64 "$@"; }

# the machine tool itself
if first; then
object $SELF "$tmp/self"
gcc -o "$tmp/self-gcc" "$tmp/self.o" -lm || no "gcc links the tool"
"$tmp/self-gcc" build -o "$tmp/m1" $LTOOL > /dev/null 2>&1
for libc in glibc musl; do
  # std/os declares names of the system
  fl="--c-names"; [ $libc = musl ] && fl="--musl --c-names"
  # shellcheck disable=SC2086
  SNDL_LINK_MAP="$tmp/self-$libc.map" own $fl -o "$tmp/self-$libc" \
    "$tmp/self.o" && ok || no "link the tool with $libc"
  "$tmp/self-$libc" build -o "$tmp/m2" $LTOOL > /dev/null 2>&1
  cmp -s "$tmp/m1" "$tmp/m2" && ok ||
    no "the tool on $libc builds what gcc's builds"
  rm -f "$tmp/m2"
  python3 "$here/verify-relocations.py" "$tmp/self-$libc" \
    "$tmp/self-$libc.map" "$tmp/self.o" && ok ||
    no "the tool on $libc: a relocation is wrong"
done
# shellcheck disable=SC2086
own --c-names -o "$tmp/self-again" "$tmp/self.o" &&
  cmp -s "$tmp/self-glibc" "$tmp/self-again" && ok ||
  no "the same objects give the same bytes"
fi

# runs a program as check-native.sh does, into
# $tmp/<tag>.out, .err and .code
runcase() {
  local exe=$1 tag=$2 f=$3
  local args envs
  args=$(sed -n 's#^// args: \(.*\)$#\1#p' "$f" | head -1)
  envs=$(sed -n 's#^// env: \(.*\)$#\1#p' "$f" | head -1)
  for e in $envs; do
    export WSLENV="${e%%=*}:$WSLENV"
  done
  # shellcheck disable=SC2086
  (cd "$tmp" && env SNDL_LIVE=1 $envs "$exe" $args \
    > "$tmp/$tag.raw" 2> "$tmp/$tag.eraw" < /dev/null)
  echo $? > "$tmp/$tag.code"
  # the mark `// err: any`: the error output is not
  # the same in every run (check-native.sh)
  anyerr=0
  grep -q '^// err: any$' "$f" && anyerr=1
  tr -d '\r' < "$tmp/$tag.raw" > "$tmp/$tag.out"
  tr -d '\r' < "$tmp/$tag.eraw" > "$tmp/$tag.err"
}
same() {
  cmp -s "$tmp/$1.out" "$tmp/$2.out" &&
    { [ "$anyerr" = 1 ] || cmp -s "$tmp/$1.err" "$tmp/$2.err"; } &&
    cmp -s "$tmp/$1.code" "$tmp/$2.code"
}
# what a Windows program promises, in a form
# that two linkers share. The size of the table
# of base relocations depends on where the pages
# fall, so only whether there is one is told;
# verify-pe.py checks each of them
wshape() {
  x86_64-w64-mingw32-objdump -x "$1" | awk '
    /^Characteristics|^DllCharacteristics|^Subsystem/ { print }
    /^SizeOfStack/ { print }
    /^\t\t\t\t\t[A-Z_]+$/ { print "mark", $1 }
    /DLL Name:/ { dll = $3 }
    /^\t[0-9a-f]+\t +[0-9]+ +[A-Za-z_]/ { print "import", dll, $3 }
    /^Entry 5 / { print "base relocations", $4 != "00000000" }' | sort
}
"$M" start windows-x64 "$tmp/start.obj"
wcase() {
  local n=$1 obj=$2
  # shellcheck disable=SC2086
  if wown $decl -o "$tmp/$n.own.exe" "$obj"; then
    python3 "$here/verify-pe.py" "$tmp/$n.own.exe" \
      "$tmp/start.obj" "$obj" && ok ||
      no "$n: the Windows program does not match its objects"
    # shellcheck disable=SC2086
    if wlld $decl -o "$tmp/$n.lld.exe" "$obj" &&
        python3 "$here/verify-pe.py" "$tmp/$n.lld.exe" \
          "$tmp/start.obj" "$obj"; then
      wshape "$tmp/$n.own.exe" > "$tmp/a.shape"
      wshape "$tmp/$n.lld.exe" > "$tmp/b.shape"
      if cmp -s "$tmp/a.shape" "$tmp/b.shape"; then ok
      else
        no "$n: the Windows program differs from lld's"
        diff "$tmp/a.shape" "$tmp/b.shape"
      fi
    else no "$n: lld's Windows link"; fi
  else no "$n: link for Windows"; fi
}
for f in $C/*.sndl $C/windows.d/*.sndl; do
  mine || continue
  grep -q '^// runner$' "$f" && continue
  grep -q '^// build: fails$' "$f" && continue
  n=$(basename "${f%.sndl}")
  # a name of C that the program or std/os declares is not
  # in the linker's table
  decl=""
  grep -qE '^extern "C"|^import std/os' "$f" && [ "$n" != ptr_access ] && decl="--c-names"
  if ! grep -q '^// linux: only$' "$f"; then
    if wobject "$f" "$tmp/w-$n"; then
      wcase "w-$n" "$tmp/w-$n.obj"
      if [ $run -eq 1 ] && [ -f "$tmp/w-$n.own.exe" ]; then
        runcase "$tmp/w-$n.own.exe" wo "$f"
        if [ -f "$tmp/w-$n.lld.exe" ]; then
          runcase "$tmp/w-$n.lld.exe" wg "$f"
          same wg wo && ok ||
            no "$n: the own linker's Windows program differs"
        fi
      fi
    else no "$n: the object for Windows"; fi
    rm -f "$tmp/w-$n" "$tmp/w-$n".*
  fi
  case "$f" in */windows.d/*) continue ;; esac
  object "$f" "$tmp/$n" || { no "$n: no object"; continue; }
  gcc -o "$tmp/$n.gcc" "$tmp/$n.o" -lm || { no "$n: gcc"; continue; }
  runcase "$tmp/$n.gcc" gcc "$f"
  # shellcheck disable=SC2086
  if own $decl -o "$tmp/$n.own" "$tmp/$n.o"; then
    runcase "$tmp/$n.own" own "$f"
    same gcc own && ok || no "$n: the own linker's program differs"
  else no "$n: link"; fi
  # a case that calls a name of glibc alone:
  # the link with musl stops and names it
  if [ "$n" = ptr_access ]; then
    own --musl -o "$tmp/$n.musl" "$tmp/$n.o" 2>&1 |
      grep -q "undefined: pvalloc" && ok ||
      no "$n: musl lacks pvalloc"
  elif own --musl -o "$tmp/$n.musl" "$tmp/$n.o"; then
    runcase "$tmp/$n.musl" musl "$f"
    same gcc musl && ok || no "$n: the program on musl differs"
  else no "$n: link with musl"; fi
  rm -f "$tmp/$n" "$tmp/$n".*
done
decl=""

# the marks of SEC 1 in each mode, with the
# programs of check.sh
if first; then
cat > "$tmp/pie.s" <<'S'
	.text
	.globl main
main:
	mov ptr(%rip), %rsi
	mov $1, %edi
	mov $6, %edx
	call write@PLT
	mov $3, %eax
	ret
	.section .rodata
msg:	.ascii "hello\n"
	.section .data.rel.ro,"aw"
ptr:	.quad msg
	.section .note.GNU-stack,"",@progbits
S
cat > "$tmp/ro.s" <<'S'
	.text
	.globl main
main:
	lea ptr(%rip), %rax
	movq $0, (%rax)
	mov $5, %eax
	ret
	.section .data.rel.ro,"aw"
ptr:	.quad main
	.section .note.GNU-stack,"",@progbits
S
as -o "$tmp/pie.o" "$tmp/pie.s" && as -o "$tmp/ro.o" "$tmp/ro.s"
# what a loader acts on, in a form that two
# linkers share
shape() {
  readelf -hW "$1" | grep "Type:" | sed 's/ *(.*//'
  readelf -lW "$1" | awk '
    $1 == "LOAD" || $1 == "GNU_RELRO" || $1 == "GNU_STACK" ||
    $1 == "INTERP" || $1 == "DYNAMIC" {
      fl = ""
      for (i = 7; i <= NF - 1; i++) fl = fl $i
      print $1, fl }' | sort -u
  readelf -dW "$1" | grep -E "NEEDED|BIND_NOW|Flags:" |
    sed 's/^ *0x[0-9a-f]* *//' | sort
  readelf -W --dyn-syms "$1" | awk '$7 == "UND" && $8 != "" {
    print "import", $8 }' | sort
}
for mode in glibc glibc-pie musl musl-pie; do
  fl=""
  case $mode in *musl*) fl="--musl" ;; esac
  case $mode in *pie) fl="$fl --pie" ;; esac
  # shellcheck disable=SC2086
  if SNDL_LINK_MAP="$tmp/pie-$mode.map" own $fl -o "$tmp/pie-$mode" \
      "$tmp/pie.o" &&
      own $fl -o "$tmp/ro-$mode" "$tmp/ro.o"; then
    out=$("$tmp/pie-$mode"); code=$?
    [ "$out" = hello ] && [ $code = 3 ] && ok ||
      no "$mode: the program runs"
    "$tmp/ro-$mode" 2> /dev/null
    [ $? = 139 ] && ok || no "$mode: relro is read only"
    h=$(readelf -h -l -d "$tmp/pie-$mode")
    echo "$h" | grep -q GNU_RELRO && ok || no "$mode: relro"
    if [ $mode = musl ]; then
      echo "$h" | grep -q "no dynamic section" && ok ||
        no "$mode: nothing to bind"
    else
      echo "$h" | grep -q "Flags: NOW" && ok ||
        no "$mode: bound at start"
    fi
    echo "$h" | grep -A1 GNU_STACK | grep -q " RW " && ok ||
      no "$mode: no executable stack"
    echo "$h" | grep -E "^  LOAD" | grep -q "RWE" &&
      no "$mode: a segment is writable and executable" || ok
    case $mode in
      *pie) echo "$h" | grep -q "DYN (Position-Independent" &&
        ok || no "$mode: position independent" ;;
      *) echo "$h" | grep -q "EXEC (Executable" &&
        ok || no "$mode: a fixed program" ;;
    esac
    case $mode in
      musl*) echo "$h" | grep -q INTERP &&
        no "$mode: static, with no loader" || ok ;;
      *) echo "$h" | grep -q INTERP && ok ||
        no "$mode: glibc's loader" ;;
    esac
    python3 "$here/verify-relocations.py" "$tmp/pie-$mode" \
      "$tmp/pie-$mode.map" "$tmp/pie.o" && ok ||
      no "$mode: a relocation is wrong"
    # shellcheck disable=SC2086
    if lld $fl -o "$tmp/pie-$mode.lld" "$tmp/pie.o"; then
      shape "$tmp/pie-$mode" > "$tmp/a.shape"
      shape "$tmp/pie-$mode.lld" > "$tmp/b.shape"
      if cmp -s "$tmp/a.shape" "$tmp/b.shape"; then ok
      else
        no "$mode: the structure differs from lld's"
        diff "$tmp/a.shape" "$tmp/b.shape"
      fi
    else no "$mode: lld's link"; fi
  else no "$mode: link"; fi
done
# the tool itself against lld's
for libc in glibc musl; do
  # std/os declares names of the system
  fl="--c-names"; [ $libc = musl ] && fl="--musl --c-names"
  # shellcheck disable=SC2086
  lld $fl -o "$tmp/self-$libc.lld" "$tmp/self.o"
  shape "$tmp/self-$libc" > "$tmp/a.shape"
  shape "$tmp/self-$libc.lld" > "$tmp/b.shape"
  if cmp -s "$tmp/a.shape" "$tmp/b.shape"; then ok
  else
    no "the tool on $libc: the structure differs from lld's"
    diff "$tmp/a.shape" "$tmp/b.shape"
  fi
done
# the tool itself, for Windows
if wobject $SELF "$tmp/tw"; then
  decl="--c-names"
  wcase tw "$tmp/tw.obj"
  wown $decl -o "$tmp/tw.again.exe" "$tmp/tw.obj" &&
    cmp -s "$tmp/tw.own.exe" "$tmp/tw.again.exe" && ok ||
    no "Windows: the same objects give the same bytes"
  if [ $run -eq 1 ]; then
    # the tool on Windows builds the same program
    f=$C/basics.sndl
    "$tmp/tw.own.exe" build --target windows-x64 \
      -o "$tmp/bw.exe" $f > /dev/null 2>&1
    "$S" build --target windows-x64 -o "$tmp/bl.exe" $f \
      > /dev/null 2>&1
    cmp -s "$tmp/bw.exe" "$tmp/bl.exe" && ok ||
      no "the tool for Windows, linked by the own linker, builds"
  fi
else no "the tool: the object for Windows"; fi
fi
rm -rf "$tmp"
echo "own linker: $pass passed, $fail failed"
[ $fail = 0 ]
