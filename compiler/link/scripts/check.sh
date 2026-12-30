#!/bin/bash
# compiler/link/scripts/check.sh [--run]
# Checks sndl.link with lld. Run from the root
# of the repository. The objects come from the
# machine tool (MACHINE, out/p6/machine), which
# the sndl tool (SNDL, out/p9/sndl) builds when
# it is missing. lld is the one SNDL_LLD names, or the
# one on the path; musl is the one the
# repository carries under vendor/, unless
# SNDL_MUSL names another. It builds the tool
# of the library and then:
# - links the machine tool from its object, and
#   has it build the tool of the library, with
#   the same bytes as the machine tool linked by
#   gcc;
# - links each program of the native cases
#   (compiler/machine/tests/native.d) for Linux,
#   runs it and the one gcc
#   linked, and wants the same stdout, stderr
#   and exit code;
# - links each case and the tool for Windows,
#   from the ELF object written as COFF, but
#   one marked `// linux: only` or
#   `// unix: only`;
# - with musl: links the tool and each case
#   statically, and wants what gcc's gives, as
#   above;
# - checks the marks of SEC 1 with readelf in
#   each Linux mode (glibc or musl, fixed or
#   position independent): relro, binding at
#   start, no executable stack, and that a
#   write to relro data after start faults;
# - links an object of arm64 for macOS and
#   checks the program and the marks of SEC 1
#   with llvm-objdump: position independent,
#   names bound at start by chained fixups in
#   a segment made read only, no lazy
#   pointers, no page both writable and
#   executable, no executable stack, a
#   signature. Nothing runs on a Mac.
# With --run, in WSL on Windows, it also runs
# each case for Windows, and wants the output
# that the one of the own linker gives.
# SHARD=k/n takes only the k-th of n parts of the
# cases (k from 1), so n runs at once share them;
# the rest is in the first part.
# No library of a C toolchain is read: lld
# gets only the objects and what sndl.link
# makes.
run=0
[ "$1" = --run ] && run=1
# this script checks the links that lld does;
# check-own.sh checks the own linker's
export SNDL_LINKER=lld
SNDL=${SNDL:-out/p9/sndl}
S=${MACHINE:-out/p6/machine}
M=out/link/main
C=compiler/machine/tests/native.d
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
  # check-own.sh may build it at the same time
  SNDL_LINKER=own sh compiler/link/scripts/build-into.sh "$SNDL" "$M" \
    compiler/link/tools/main.sndl || exit 2
fi
[ -x "$S" ] || SNDL_LINKER=own sh compiler/link/scripts/build-into.sh \
  "$SNDL" "$S" compiler/machine/tools/main.sndl || exit 2
# object <file> <out>: the object of a program,
# which the machine tool leaves beside it; the
# Windows one is written as COFF too
object() {
  SNDL_LINKER=own "$S" build -o "$2" "$1" > /dev/null 2>&1
  [ -f "$2.o" ]
}
wobject() {
  SNDL_LINKER=own "$S" build --target windows-x64 -o "$2.exe" \
    "$1" > /dev/null 2>&1
  [ -f "$2.exe.o" ] && "$M" coff "$2.exe.o" "$2.obj"
}
SELF=compiler/machine/tools/main.sndl
LTOOL=compiler/link/tools/main.sndl
export WSLENV="SNDL_LIVE${WSLENV:+:$WSLENV}"
# the tools at hand: carried, named or on the path
musl=0
if [ -n "$SNDL_MUSL" ] || [ -f vendor/musl/x64/libc.a ]; then
  musl=1
else echo "no musl: its checks are skipped"; fi
mac=0
if [ -n "$SNDL_LLD" ] || command -v ld64.lld > /dev/null; then
  mac=1
fi

# the machine tool itself, for Linux
if first; then
object $SELF "$tmp/self"
gcc -o "$tmp/self-gcc" "$tmp/self.o" -lm || no "gcc links the tool"
# std/os declares names of the system
"$M" link --target linux-x64 --c-names -o "$tmp/self-lld" "$tmp/self.o" &&
  ok || no "link the tool"
"$tmp/self-gcc" build -o "$tmp/m1" $LTOOL > /dev/null 2>&1
"$tmp/self-lld" build -o "$tmp/m2" $LTOOL > /dev/null 2>&1
cmp -s "$tmp/m1" "$tmp/m2" && ok ||
  no "the tool linked by lld builds what gcc's builds"
if [ $musl -eq 1 ]; then
  "$M" link --target linux-x64 --musl --c-names \
    -o "$tmp/self-musl" "$tmp/self.o" &&
    ok || no "link the tool with musl"
  "$tmp/self-musl" build -o "$tmp/m3" $LTOOL > /dev/null 2>&1
  cmp -s "$tmp/m1" "$tmp/m3" && ok ||
    no "the tool on musl builds what gcc's builds"
fi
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
    > "$tmp/$tag.out" 2> "$tmp/$tag.err" < /dev/null)
  echo $? > "$tmp/$tag.code"
  # the mark `// err: any`: the error output is not
  # the same in every run (check-native.sh)
  anyerr=0
  grep -q '^// err: any$' "$f" && anyerr=1
  tr -d '\r' < "$tmp/$tag.out" > "$tmp/$tag.o2"
  tr -d '\r' < "$tmp/$tag.err" > "$tmp/$tag.e2"
}

same() {
  cmp -s "$tmp/$1.o2" "$tmp/$2.o2" &&
    { [ "$anyerr" = 1 ] || cmp -s "$tmp/$1.e2" "$tmp/$2.e2"; } &&
    cmp -s "$tmp/$1.code" "$tmp/$2.code"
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
  # shellcheck disable=SC2086
  case "$f" in
    */windows.d/*) ;;
    *)
      if object "$f" "$tmp/$n" &&
          gcc -o "$tmp/$n.gcc" "$tmp/$n.o" -lm &&
          "$M" link --target linux-x64 $decl -o "$tmp/$n.lld" \
            "$tmp/$n.o"; then
        runcase "$tmp/$n.gcc" gcc "$f"
        runcase "$tmp/$n.lld" lld "$f"
        same gcc lld && ok || no "$n: lld's program differs"
      else no "$n: link for Linux"; fi
      # a case that calls a name of glibc alone:
      # the link with musl stops and names it
      lacks=""
      [ "$n" = ptr_access ] && lacks=pvalloc
      if [ $musl -eq 1 ] && [ -n "$lacks" ]; then
        "$M" link --target linux-x64 --musl -o "$tmp/$n.musl" \
          "$tmp/$n.o" 2>&1 | grep -q "undefined: $lacks" &&
          ok || no "$n: musl lacks $lacks"
      elif [ $musl -eq 1 ]; then
        if "$M" link --target linux-x64 --musl $decl \
            -o "$tmp/$n.musl" "$tmp/$n.o"; then
          runcase "$tmp/$n.musl" musl "$f"
          same gcc musl && ok ||
            no "$n: the program on musl differs"
        else no "$n: link with musl"; fi
      fi ;;
  esac
  grep -qE '^// (linux|unix): only$' "$f" && continue
  # shellcheck disable=SC2086
  if wobject "$f" "$tmp/w-$n" &&
      "$M" link --target windows-x64 -e sndl_winmain \
        --stack 8388608 $decl -o "$tmp/w-$n.lld.exe" \
        "$tmp/w-$n.obj"; then
    ok
    if [ $run -eq 1 ]; then
      runcase "$tmp/w-$n.lld.exe" wl "$f"
      if [ -f "$tmp/w-$n.exe" ]; then
        runcase "$tmp/w-$n.exe" wg "$f"
        same wg wl && ok || no "$n: lld's Windows program differs"
      fi
    fi
  else no "$n: link for Windows"; fi
  rm -f "$tmp/$n" "$tmp/$n".* "$tmp/w-$n".*
done

if first; then
# the tool itself, for Windows
wobject $SELF "$tmp/tw" &&
  "$M" link --target windows-x64 -e sndl_winmain \
    --stack 8388608 --c-names -o "$tmp/tw.lld.exe" "$tmp/tw.obj" &&
  ok || no "link the tool for Windows"
if [ $run -eq 1 ]; then
  # the tool on Windows builds the same program
  f=$C/basics.sndl
  SNDL_LINKER=own "$tmp/tw.lld.exe" build --target windows-x64 \
    -o "$tmp/bw.exe" $f > /dev/null 2>&1
  SNDL_LINKER=own "$S" build --target windows-x64 \
    -o "$tmp/bl.exe" $f > /dev/null 2>&1
  cmp -s "$tmp/bw.exe" "$tmp/bl.exe" && ok ||
    no "the tool for Windows, linked by lld, builds"
fi
# the marks of SEC 1 in each Linux mode. A
# program of position independent code reads
# a pointer in relro data and writes it; a
# second one writes to relro data, which
# faults once the pages are read only.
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
modes="glibc glibc-pie"
[ $musl -eq 1 ] && modes="$modes musl musl-pie"
for mode in $modes; do
  fl=""
  case $mode in *musl*) fl="--musl" ;; esac
  case $mode in *pie) fl="$fl --pie" ;; esac
  # shellcheck disable=SC2086
  if "$M" link --target linux-x64 $fl -o "$tmp/pie-$mode" \
      "$tmp/pie.o" &&
      "$M" link --target linux-x64 $fl -o "$tmp/ro-$mode" \
        "$tmp/ro.o"; then
    out=$("$tmp/pie-$mode"); code=$?
    [ "$out" = hello ] && [ $code = 3 ] && ok ||
      no "$mode: the program runs"
    "$tmp/ro-$mode" 2> /dev/null
    [ $? = 139 ] && ok || no "$mode: relro is read only"
    h=$(readelf -h -l -d "$tmp/pie-$mode")
    echo "$h" | grep -q GNU_RELRO && ok || no "$mode: relro"
    # a static fixed program has no names to
    # bind and no dynamic section
    if [ $mode = musl ]; then
      echo "$h" | grep -q "no dynamic section" && ok ||
        no "$mode: nothing to bind"
    else
      echo "$h" | grep -q "Flags: NOW" && ok ||
        no "$mode: bound at start"
    fi
    echo "$h" | grep -A1 GNU_STACK | grep -q " RW " && ok ||
      no "$mode: no executable stack"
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
  else no "$mode: link"; fi
done

# macOS on arm64, linked and looked at
[ $mac -eq 1 ] &&
  SNDL_LINKER=own sh compiler/link/scripts/build-into.sh "$SNDL" out/macho/main \
    compiler/macho/tools/main.sndl 2> /dev/null
if [ $mac -eq 1 ] && [ -x out/macho/main ]; then
  out/macho/main hello arm64 "$tmp/mac.o"
  mkdir -p "$tmp/mac1" "$tmp/mac2"
  for d in mac1 mac2; do
    "$M" link --target macos-arm64 \
      -o "$tmp/$d/hello" "$tmp/mac.o" || no "link for macOS"
  done
  cmp -s "$tmp/mac1/hello" "$tmp/mac2/hello" && ok ||
    no "macOS: the same objects give the same bytes"
  h=$(llvm-objdump --macho --private-headers "$tmp/mac1/hello")
  for want in "ARM64" "EXECUTE" "PIE" "cmd LC_MAIN" \
      "/usr/lib/libSystem.B.dylib" "cmd LC_CODE_SIGNATURE" \
      "cmd LC_DYLD_CHAINED_FIXUPS" "segname __PAGEZERO"; do
    echo "$h" | grep -q -- "$want" && ok || no "macOS: $want"
  done
  # the marks of SEC 1: the pointers to
  # imported names are in a segment made read
  # only once bound, none is bound lazily, and
  # no page is both writable and executable
  echo "$h" | grep -A8 "segname __DATA_CONST" |
    grep -q SG_READ_ONLY && ok ||
    no "macOS: __DATA_CONST is made read only"
  echo "$h" | grep -B3 -A9 "sectname __got" |
    grep -q "segname __DATA_CONST" && ok ||
    no "macOS: the pointers to names are in __DATA_CONST"
  for bad in "__la_symbol_ptr" "__stub_helper" \
      "cmd LC_DYLD_INFO" "ALLOW_STACK_EXECUTION" \
      "prot rwx" "prot -wx"; do
    echo "$h" | grep -q -- "$bad" && no "macOS: has $bad" || ok
  done
  llvm-objdump --macho --chained-fixups "$tmp/mac1/hello" |
    grep -q "(_exit)" && ok || no "macOS: _exit is bound at start"
else
  echo "no lld for macOS: it is skipped"
fi
fi
rm -rf "$tmp"
echo "link: $pass passed, $fail failed"
[ $fail = 0 ]
