#!/bin/bash
# cli/scripts/check-debug.sh
# The lines, names and frames of a program for a
# debugger, on Linux:
# 1. A program has the sections of DWARF, and
#    `llvm-dwarfdump --verify` finds no fault in
#    them. Two builds give the same bytes, and no
#    section holds the path of the build.
# 2. `build --strip` and `symbols = false` leave
#    them out, with the table of names.
# 3. gdb stops at a line of a second module, in a
#    clause of a handler, in a generic function
#    and in a generator, shows the callers of each
#    with their lines, and steps three lines.
#    After the last line of a function a step
#    stops in the caller. Where the callers go on
#    on another stack, gdb shows the frame as one
#    of a signal.
# 4. lldb does the same. It names a file without
#    its folders, gives no line to the runtime's
#    frame, and after a call it is still on the
#    caller's line.
# 5. The program built for Linux on ARM64 shows
#    gdb the same, run by qemu.
# 6. The program built for Windows on x64 shows
#    gdb the same, run by Wine.
# 7. The program built for macOS has the same
#    sections in a segment that is not loaded;
#    lldb finds a line in it. It is not run.
# A tool that is not installed is said, and its
# points are left out. SNDL=path names the tool
# (default out/p9/sndl). Run from the root.
root=$(pwd)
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
# same <name> <kept text> <text>: the two texts,
# with the lines that differ
same() {
  if [ "$2" = "$3" ]; then echo "ok   $1"
  else
    echo "FAIL $1"
    diff <(echo "$2") <(echo "$3") | sed 's/^/    /'
    bad=1
  fi
}
mkdir -p "$tmp/lines/src/lines/shapes"
printf '[package]\nname = "local/lines"\nversion = "0.1.0"\nkind = "app"\n' \
  > "$tmp/lines/package.toml"
cat > "$tmp/lines/src/lines/shapes/shapes.sndl" <<'P'
// src/lines/shapes/shapes.sndl

/// The larger of two values.
@noinline
pub fn larger<T>(a: T, b: T): T needs Ord<T> =
  let first = a < b
  if first then b else a

/// The area of a rectangle.
@noinline
pub fn area(w: Int, h: Int): Int =
  let a = w * h
  let b = a + 0
  b
P
cat > "$tmp/lines/src/lines/main.sndl" <<'P'
// src/lines/main.sndl
import lines.shapes as shapes

effect Tell =
  .tell(n: Int): Int

@noinline
fn work(n: Int): Int needs Tell =
  let a = shapes.area(n, 3)
  let b = tell(a)
  shapes.larger(a, b)

@noinline
fn total(n: Int): Int =
  handle work(n)
    .tell(x) =>
      let y = x + 1
      resume(y)

@noinline
fn items() needs Yield<Int> =
  let q = 7
  yield(q)

fn main() =
  let t = total(4)
  var p = pull<Int> { items() }
  let one = p.next().get orelse 0
  print("{t} {one}")
P
cd "$tmp/lines" || exit 1
"$S" build -o out/lines > /dev/null 2>&1
expect "the program runs" "13 7" "$(out/lines 2>&1)"

# 1
if command -v readelf > /dev/null; then
  secs=$(readelf -S -W out/lines 2> /dev/null | grep -o '\.debug_[a-z]*' |
    sort | tr '\n' ' ')
  expect "the sections of DWARF" ".debug_abbrev .debug_aranges \
.debug_frame .debug_info .debug_line .debug_ranges " "$secs"
else echo "skip the sections: no readelf"
fi
if command -v llvm-dwarfdump > /dev/null; then
  expect "llvm-dwarfdump --verify" "No errors." \
    "$(llvm-dwarfdump --verify out/lines 2>&1 | tail -1)"
  expect "a function of each kind is named" \
    "lines.items lines.main lines.main\$N lines.main\$N lines.shapes.area lines.shapes.larger lines.total lines.total\$N lines.total\$N lines.work " \
    "$(llvm-dwarfdump --debug-info out/lines | grep -o '"lines\.[^"]*"' |
      tr -d '"' | sed 's/\$[0-9]*$/$N/' | sort |
      tr '\n' ' ')"
else echo "skip the reading of DWARF: no llvm-dwarfdump"
fi
cp -r "$tmp/lines" "$tmp/again"
(cd "$tmp/again" && SNDL_CACHE_DIR=$tmp/cache2 "$S" build -o out/lines \
  > /dev/null 2>&1)
expect "the same bytes from another folder" same \
  "$(cmp -s out/lines "$tmp/again/out/lines" && echo same || echo other)"
expect "no path of the build in the program" 0 \
  "$(grep -c -a -F "$tmp" out/lines)"

# 2
"$S" build --strip -o out/stripped > /dev/null 2>&1
expect "the stripped program runs" "13 7" "$(out/stripped 2>&1)"
if command -v readelf > /dev/null; then
  expect "build --strip has no debug section and no names" 0 \
    "$(readelf -S -W out/stripped 2> /dev/null |
      grep -c '\.debug_\|\.symtab')"
fi
expect "the stripped program is smaller" yes \
  "$([ "$(wc -c < out/stripped)" -lt "$(wc -c < out/lines)" ] &&
    echo yes || echo no)"
printf '\n[build]\nsymbols = false\n' >> "$tmp/again/package.toml"
(cd "$tmp/again" && "$S" build -o out/lines > /dev/null 2>&1)
expect "symbols = false gives the same as --strip" same \
  "$(cmp -s out/stripped "$tmp/again/out/lines" && echo same || echo other)"

# 3 and 4: a frame is its number, its function and
# its place; an address differs from build to
# build, and so does a line of the library
kept_gdb="#0 lines.shapes.area at src/lines/shapes/shapes.sndl:12
#1 lines.work at src/lines/main.sndl:9
#2 lines.total\$N at src/lines/main.sndl:15
#3 lines.total at src/lines/main.sndl:15
#4 lines.main at src/lines/main.sndl:26
#5 lines.main\$N
#0 lines.shapes.area at src/lines/shapes/shapes.sndl:13
#0 lines.work at src/lines/main.sndl:10
#0 lines.total\$N at src/lines/main.sndl:18
#1 sndl_perform
#2 lines.work at src/lines/main.sndl:10
#3 lines.total\$N at src/lines/main.sndl:15
#4 lines.total at src/lines/main.sndl:15
#5 lines.main at src/lines/main.sndl:26
#6 lines.main\$N
#0 lines.shapes.larger at src/lines/shapes/shapes.sndl:5
#1 lines.work at src/lines/main.sndl:11
#2 lines.total\$N at src/lines/main.sndl:15
#3 lines.total at src/lines/main.sndl:15
#4 lines.main at src/lines/main.sndl:26
#5 lines.main\$N
#0 lines.shapes.larger at src/lines/shapes/shapes.sndl:6
#0 lines.items at src/lines/main.sndl:22
#1 lines.main\$N at src/lines/main.sndl:27
#2 <signal handler called>
#3 sndl_co_first
#4 core.seq.next
#5 lines.main at src/lines/main.sndl:28
#6 lines.main\$N"
cat > "$tmp/gdb.txt" <<'P'
break shapes.sndl:12
break lines.shapes.larger
break main.sndl:18
break main.sndl:22
run
bt
next
bt 1
next
bt 1
continue
bt
continue
bt
next
bt 1
continue
bt
continue
P
# gdb_frames: the frames in what gdb printed
gdb_frames() {
  grep '^#' | grep -v ' in main ()' |
    sed -e 's/0x[0-9a-f]* \(\[PAC\] \)\?in //' -e 's/ from .*//' \
      -e 's/ ()//' -e 's/  */ /g' \
      -e 's/ at std\/.*//' -e 's/\$[0-9]*/$N/'
}
if command -v gdb > /dev/null; then
  same "gdb: the breakpoints, the callers and three steps" "$kept_gdb" \
    "$(timeout 120 gdb -q -batch -x "$tmp/gdb.txt" out/lines 2>&1 | gdb_frames)"
else echo "skip gdb: not installed"
fi

if command -v lldb > /dev/null; then
  cat > "$tmp/lldb.txt" <<'P'
breakpoint set -f shapes.sndl -l 12
breakpoint set -n lines.shapes.larger
breakpoint set -f main.sndl -l 18
breakpoint set -f main.sndl -l 22
run
bt
next
bt 1
next
bt 1
continue
bt
continue
bt
next
bt 1
continue
bt
continue
P
  got=$(timeout 120 lldb -b -s "$tmp/lldb.txt" out/lines 2>&1 |
    grep '^ *\** *frame #' | grep ' at ' | grep -v ' at pull.sndl' |
    sed -e 's/^ *\** *frame //' -e 's/: 0x[0-9a-f]* [^`]*`/ /' \
      -e 's/:[0-9]*$//' -e 's/\$[0-9]*/$N/' | uniq)
  same "lldb: the breakpoints, the callers and three steps" \
"#0 lines.shapes.area at shapes.sndl:12
#1 lines.work at main.sndl:9
#2 lines.total\$N at main.sndl:15
#3 lines.total at main.sndl:15
#4 lines.main at main.sndl:26
#0 lines.shapes.area at shapes.sndl:13
#0 lines.work at main.sndl:9
#0 lines.total\$N at main.sndl:18
#2 lines.work at main.sndl:10
#3 lines.total\$N at main.sndl:15
#4 lines.total at main.sndl:15
#5 lines.main at main.sndl:26
#0 lines.shapes.larger at shapes.sndl:5
#1 lines.work at main.sndl:11
#2 lines.total\$N at main.sndl:15
#3 lines.total at main.sndl:15
#4 lines.main at main.sndl:26
#0 lines.shapes.larger at shapes.sndl:6
#0 lines.items at main.sndl:22
#1 lines.main\$N at main.sndl:27
#5 lines.main at main.sndl:28" "$got"
else echo "skip lldb: not installed"
fi

# 5: the same program for ARM64, run by qemu with
# gdb at its side
if command -v qemu-aarch64 > /dev/null &&
  command -v gdb-multiarch > /dev/null; then
  "$S" build --target linux-arm64-musl -o out/lines-arm > /dev/null 2>&1
  if command -v llvm-dwarfdump > /dev/null; then
    expect "ARM64: llvm-dwarfdump --verify" "No errors." \
      "$(llvm-dwarfdump --verify out/lines-arm 2>&1 | tail -1)"
  fi
  port=$((20000 + $$ % 20000))
  qemu-aarch64 -g $port out/lines-arm > /dev/null 2>&1 &
  q=$!
  sleep 1
  { echo "target remote :$port"; sed 's/^run$/continue/' "$tmp/gdb.txt"; } \
    > "$tmp/gdb-arm.txt"
  same "ARM64, gdb: the breakpoints, the callers and three steps" \
    "$kept_gdb" "$(timeout 120 gdb-multiarch -q -batch -x "$tmp/gdb-arm.txt" \
      out/lines-arm 2>&1 | gdb_frames)"
  kill $q 2> /dev/null
else echo "skip ARM64: no qemu-aarch64 with gdb-multiarch"
fi

# 6: the same program for Windows on x64, run by
# Wine, whose debugger serves gdb
if command -v wine > /dev/null && command -v winedbg > /dev/null &&
  command -v gdb > /dev/null; then
  "$S" build --target windows-x64 -o out/lines.exe > /dev/null 2>&1
  if command -v llvm-dwarfdump > /dev/null; then
    expect "Windows: llvm-dwarfdump --verify" "No errors." \
      "$(llvm-dwarfdump --verify out/lines.exe 2>&1 | tail -1)"
  fi
  "$S" build --target windows-x64 --strip -o out/stripped.exe > /dev/null 2>&1
  expect "Windows: build --strip has no debug section" 0 \
    "$(grep -c -a '\.debug_info' out/stripped.exe)"
  port=$((20000 + ($$ + 7) % 20000))
  # Wine stops in some containers with the whole
  # environment
  env -i HOME="$HOME" PATH="$PATH" LANG=C.UTF-8 timeout 300 \
    winedbg --gdb --no-start --port $port out/lines.exe > /dev/null 2>&1 &
  q=$!
  { echo "target remote localhost:$port"
    sed 's/^run$/continue/' "$tmp/gdb.txt"; } > "$tmp/gdb-win.txt"
  # gdb asks until Wine's debugger listens
  got=""
  n=0
  while [ -z "$got" ] && [ $n -lt 45 ] && kill -0 $q 2> /dev/null; do
    sleep 2; n=$((n + 1))
    got=$(timeout 200 gdb -q -batch -x "$tmp/gdb-win.txt" out/lines.exe 2>&1 |
      gdb_frames)
  done
  same "Windows, gdb: the breakpoints, the callers and three steps" \
    "$kept_gdb" "$got"
  kill $q 2> /dev/null
else echo "skip Windows: no wine with winedbg and gdb"
fi

# 7: the same program for macOS, read and not run
if command -v llvm-dwarfdump > /dev/null && command -v lldb > /dev/null; then
  "$S" build --target macos-arm64 -o out/lines-mac > /dev/null 2>&1
  expect "macOS: llvm-dwarfdump --verify" "No errors." \
    "$(llvm-dwarfdump --verify out/lines-mac 2>&1 | tail -1)"
  expect "macOS: the verifier of the linker" ok \
    "$(python3 "$root/compiler/link/scripts/verify-macho.py" out/lines-mac |
      sed 's/^[^:]*: \([a-z]*\).*/\1/')"
  expect "macOS, lldb: a line is found" \
    "lines.shapes.area at shapes.sndl:12" \
    "$(timeout 60 lldb -b -o 'breakpoint set -f shapes.sndl -l 12' out/lines-mac 2>&1 |
      sed -n 's/.*`\(lines.shapes.area\) + [0-9]* at \(shapes.sndl:12\).*/\1 at \2/p')"
  "$S" build --target macos-arm64 --strip -o out/stripped-mac > /dev/null 2>&1
  expect "macOS: build --strip has no debug segment" 0 \
    "$(grep -c -a '__DWARF' out/stripped-mac)"
else echo "skip macOS: no llvm-dwarfdump with lldb"
fi

[ $bad = 0 ] && echo "check-debug: all passed"
exit $bad
