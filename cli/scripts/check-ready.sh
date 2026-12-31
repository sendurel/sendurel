#!/bin/sh
# cli/scripts/check-ready.sh
# Checks what a toolchain carries ready-built.
# It makes a toolchain in a folder of its own
# and has it make its ready-built files of the
# runtime and core. Then it builds a hello world
# with an empty cache:
#   - as made, and after the folder has moved;
#   - for each other target;
#   - after a source of the runtime or of core
#     changed, a file was damaged or is gone, or
#     another compiler took the tool's place.
# Each time the program must have the same bytes
# as one built with no cache, and the build must
# say how much it took ready-built. SNDL=path
# names the tool (out/p9/sndl). ALL=1 carries
# the whole library, as a release does. Run from
# the root; it takes two minutes on 4 cores.
set -e
ROOT=$(pwd)
SNDL=${SNDL:-$ROOT/out/p9/sndl}
case "$SNDL" in /*) ;; *) SNDL=$ROOT/$SNDL ;; esac
W=$(mktemp -d)
trap 'rm -rf "$W"' EXIT
unset SNDL_HOME SNDL_MUSL SNDL_CACHE_MAX_SIZE SNDL_OUT
export SNDL_CONFIG=
mkdir -p "$W/first/bin" "$W/first/vendor/musl" "$W/log"
cp "$SNDL" "$W/first/bin/sndl"
cp -r std "$W/first/std"
cp -r compiler/runtime "$W/first/runtime"
cp -r vendor/musl/x64 vendor/musl/arm64 "$W/first/vendor/musl/"
cat > "$W/hello.sndl" <<'X'
pub fn main(): () needs Console =
  print("Hello, world")
X
PK=std/csv
[ "$ALL" = 1 ] && PK=
# it writes for each processor and system; the
# C library makes no difference to an object
cd "$W/first"
for t in linux-x64 windows-x64 linux-arm64 windows-arm64 macos-arm64; do
  SNDL_HOME=. ./bin/sndl ready-built $PK --target $t > "$W/log/make-$t" 2>&1 &
done
wait
cat "$W"/log/make-*
cd "$W"
# the paths of the machine are in none of it
if grep -rqF "$W" first/ready-built; then
  echo "a path of this machine is in the files"; exit 1
fi
mv first home

# one <name> <home> <what it must say> [target]
# ALL in what it must say is the number of the
# modules but the program's own
one() {
  o="$W/$1"
  mkdir -p "$o"
  # an unpacked toolchain needs no variable
  export SNDL_KEEP_OBJECTS=1
  SNDL_CACHE_DIR="$o/cache" "$2/bin/sndl" build --verbose \
    "$W/hello.sndl" -o "$o/ready" $4 > "$o/log" 2>&1 || true
  "$2/bin/sndl" build --no-cache \
    "$W/hello.sndl" -o "$o/fresh" $4 > "$o/log0" 2>&1 || true
  m=$(sed -n 's/^\([0-9]*\) modules:.*/\1/p' "$o/log")
  says=$(echo "$3" | sed "s/ALL/$((${m:-1} - 1))/")
  r=ok
  # the signature of a program for macOS holds the
  # name of its file: there the program's own
  # object is compared, which the build keeps
  p=""
  case "$4" in *macos*) p=.o ;; esac
  cmp -s "$o/ready$p" "$o/fresh$p" || r="FAILED: other bytes"
  case "$p" in
    "") grep -q "$says" "$o/log" || r="FAILED: it does not say \"$says\"" ;;
  esac
  case "$4" in
    "") [ "$("$o/ready" 2>&1)" = "Hello, world" ] || r="FAILED: its output" ;;
  esac
  echo "$1: $r"
}
# other <name>: a copy of the toolchain to change
other() { cp -r "$W/home" "$W/h-$1"; echo "$W/h-$1"; }

whole="^ALL of them ready-built; the runtime's forms ready-built"

one moved "$W/home" "$whole" > log/r1 &
one glibc "$W/home" "$whole" "--target linux-x64-glibc" > log/r2 &
one windows "$W/home" "$whole" "--target windows-x64" > log/r3 &
one arm64 "$W/home" "$whole" "--target linux-arm64" > log/r4 &
wait
one windows-arm64 "$W/home" "$whole" "--target windows-arm64" > log/r5 &
one macos-arm64 "$W/home" "$whole" "--target macos-arm64" > log/r6 &

# a body of the runtime changed: its forms are
# not used, nor the object of the module
h=$(other runtime)
sed -i '1a // a comment that moves every line' "$h/runtime/src/runtime/list.sndl"
one runtime-changed "$h" "the runtime's forms not" > log/r7 &
# a line more in core moves its positions
h=$(other core)
sed -i '1a // a comment that moves every line' "$h/std/core/src/core/list/list.sndl"
one core-changed "$h" "the runtime's forms not" > log/r8 &
wait
# a new file in the runtime
h=$(other file)
printf '// src/runtime/spare.sndl\nfn spare(): I64 = 5\n' \
  > "$h/runtime/src/runtime/spare.sndl"
one runtime-file "$h" "the runtime's forms not" > log/r9 &
# another build of the compiler, which has another
# build id
h=$(other compiler)
python3 - "$h/bin/sndl" <<'X'
import sys
p = sys.argv[1]
b = bytearray(open(p, "rb").read())
at = b.index(b"\3\0\0\0GNU\0") + 8
b[at] ^= 1
open(p, "wb").write(b)
X
one other-compiler "$h" "another compiler made them" > log/ra &
# damage: one byte of the front, of each object,
# of each meta file, of the index
flip() {
  python3 - "$@" <<'X'
import sys
for p in sys.argv[1:]:
    b = bytearray(open(p, "rb").read())
    b[len(b) // 2] ^= 1
    open(p, "wb").write(b)
X
}
h=$(other front)
flip "$h/ready-built/linux-x64/front"
one front-damaged "$h" "^ALL of them ready-built; the runtime's forms not" > log/rb &
h=$(other objects)
flip "$h"/ready-built/linux-x64/obj/*.o
one objects-damaged "$h" "^0 of them ready-built; the runtime's forms ready-built" > log/rc &
wait
h=$(other metas)
flip "$h"/ready-built/linux-x64/obj/*.meta
one metas-damaged "$h" "^0 of them ready-built; the runtime's forms ready-built" > log/rd &
h=$(other index)
flip "$h/ready-built/linux-x64/index"
one index-damaged "$h" "the index is damaged" > log/re &
h=$(other noindex)
rm "$h/ready-built/linux-x64/index"
one no-index "$h" "there are none" > log/rf &
h=$(other gone)
rm "$h"/ready-built/linux-x64/obj/*.o
one objects-gone "$h" "^0 of them ready-built; the runtime's forms ready-built" > log/rg &
wait
# the tool run in its own folder
cd "$W/home"
rm -rf "$W/inside"; mkdir "$W/inside"
SNDL_CACHE_DIR="$W/inside/cache" ./bin/sndl build --verbose \
  "$W/hello.sndl" -o "$W/inside/ready" > "$W/inside/log" 2>&1 || true
r=ok
cmp -s "$W/inside/ready" "$W/moved/ready" || r="FAILED: other bytes"
m=$(sed -n 's/^\([0-9]*\) modules:.*/\1/p' "$W/inside/log")
says=$(echo "$whole" | sed "s/ALL/$((${m:-1} - 1))/")
grep -q "$says" "$W/inside/log" || r="FAILED: not ready-built"
cd "$W"
echo "inside: $r" > log/rh
# a program with a manifest takes them too, on
# each target
mkdir -p "$W/pack/src/hello"
printf '[package]\nname = "acme/hello"\nversion = "0.1.0"\nkind = "app"\n' \
  > "$W/pack/package.toml"
cp "$W/hello.sndl" "$W/pack/src/hello/main.sndl"
r=ok
for t in linux-x64 linux-arm64 windows-x64 windows-arm64 macos-arm64; do
  SNDL_CACHE_DIR="$W/pack/cache-$t" "$W/home/bin/sndl" build --verbose \
    "$W/pack" -o "$W/pack/$t" --target $t > "$W/pack/log" 2>&1 || true
  m=$(sed -n 's/^\([0-9]*\) modules:.*/\1/p' "$W/pack/log")
  says=$(echo "$whole" | sed "s/ALL/$((${m:-1} - 1))/")
  grep -q "$says" "$W/pack/log" || r="FAILED: not ready-built for $t"
done
echo "with-manifest: $r" > log/ri
cat log/r?
bad=$(cat log/r? | grep -vc ': ok$' || true)
n=$(cat log/r? | wc -l)
echo "ready-built: $n builds, $bad failures"
[ "$bad" -eq 0 ] && [ "$n" -eq 18 ]
