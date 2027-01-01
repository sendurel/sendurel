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
#    clause of a handler and in a generic function,
#    shows the callers of each with their lines,
#    and steps three lines. After the last line of
#    a function a step stops in the caller.
# 4. lldb does the same. It names a file without
#    its folders, gives no line to the runtime's
#    frame, and after a call it is still on the
#    caller's line.
# A tool that is not installed is said, and its
# points are left out. SNDL=path names the tool
# (default out/p9/sndl). Run from the root.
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

fn main() =
  let t = total(4)
  print("{t}")
P
cd "$tmp/lines" || exit 1
"$S" build -o out/lines > /dev/null 2>&1
expect "the program runs" 13 "$(out/lines 2>&1)"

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
    "lines.main lines.shapes.area lines.shapes.larger lines.total lines.total\$N lines.total\$N lines.work " \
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
expect "the stripped program runs" 13 "$(out/stripped 2>&1)"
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

# 3: a frame is its number, its function and its
# place; an address differs from build to build
if command -v gdb > /dev/null; then
  cat > "$tmp/gdb.txt" <<'P'
break shapes.sndl:12
break lines.shapes.larger
break main.sndl:18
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
P
  got=$(gdb -q -batch -x "$tmp/gdb.txt" out/lines 2>&1 |
    grep '^#' | grep -v ' in main ()\| in lines.main\$' |
    sed -e 's/0x[0-9a-f]* in //' -e 's/ ()//' -e 's/  */ /g')
  same "gdb: the breakpoints, the callers and three steps" \
"#0 lines.shapes.area at src/lines/shapes/shapes.sndl:12
#1 lines.work at src/lines/main.sndl:9
#2 lines.total\$N at src/lines/main.sndl:15
#3 lines.total at src/lines/main.sndl:15
#4 lines.main at src/lines/main.sndl:21
#0 lines.shapes.area at src/lines/shapes/shapes.sndl:13
#0 lines.work at src/lines/main.sndl:10
#0 lines.total\$N at src/lines/main.sndl:18
#1 sndl_perform
#2 lines.work at src/lines/main.sndl:10
#3 lines.total\$N at src/lines/main.sndl:15
#4 lines.total at src/lines/main.sndl:15
#5 lines.main at src/lines/main.sndl:21
#0 lines.shapes.larger at src/lines/shapes/shapes.sndl:5
#1 lines.work at src/lines/main.sndl:11
#2 lines.total\$N at src/lines/main.sndl:15
#3 lines.total at src/lines/main.sndl:15
#4 lines.main at src/lines/main.sndl:21
#0 lines.shapes.larger at src/lines/shapes/shapes.sndl:6" \
    "$(echo "$got" | sed 's/\$[0-9]*/$N/')"
else echo "skip gdb: not installed"
fi

# 4
if command -v lldb > /dev/null; then
  cat > "$tmp/lldb.txt" <<'P'
breakpoint set -f shapes.sndl -l 12
breakpoint set -n lines.shapes.larger
breakpoint set -f main.sndl -l 18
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
P
  got=$(lldb -b -s "$tmp/lldb.txt" out/lines 2>&1 |
    grep '^ *\** *frame #' | grep ' at ' |
    sed -e 's/^ *\** *frame //' -e 's/: 0x[0-9a-f]* [^`]*`/ /' \
      -e 's/:[0-9]*$//' -e 's/\$[0-9]*/$N/' | uniq)
  same "lldb: the breakpoints, the callers and three steps" \
"#0 lines.shapes.area at shapes.sndl:12
#1 lines.work at main.sndl:9
#2 lines.total\$N at main.sndl:15
#3 lines.total at main.sndl:15
#4 lines.main at main.sndl:21
#0 lines.shapes.area at shapes.sndl:13
#0 lines.work at main.sndl:9
#0 lines.total\$N at main.sndl:18
#2 lines.work at main.sndl:10
#3 lines.total\$N at main.sndl:15
#4 lines.total at main.sndl:15
#5 lines.main at main.sndl:21
#0 lines.shapes.larger at shapes.sndl:5
#1 lines.work at main.sndl:11
#2 lines.total\$N at main.sndl:15
#3 lines.total at main.sndl:15
#4 lines.main at main.sndl:21
#0 lines.shapes.larger at shapes.sndl:6" "$got"
else echo "skip lldb: not installed"
fi

[ $bad = 0 ] && echo "check-debug: all passed"
exit $bad
