#!/bin/sh
# cli/scripts/check-foreign-sample.sh
# The sample binding of a C library, tests/foreign/:
# zlib as a shared library of the system, its tests
# and the app that uses it, the builds for the other
# systems, what is refused, and the same binding over
# a static libz.a, for glibc and for musl. A part
# whose tool or library this machine lacks is
# skipped, with a line that says so. The source of
# zlib is fetched; ZLIB_SOURCE names a folder that
# has it already.
# SNDL is the tool. Run from the root.
SNDL=$(realpath "${SNDL:-out/p9/sndl}")
export SNDL_HOME=$(pwd)
T=tests/foreign
D=$(mktemp -d)
trap 'rm -rf "$D"' EXIT
bad=0
pass() { echo "pass  $1"; }
fail() { bad=1; echo "FAIL  $1"; sed 's/^/  /' $D/log; }
skip() { echo "skip $1: $2"; }
have() { command -v "$1" >/dev/null; }
build() { "$SNDL" build --target $1 -o $2 $3 >$D/log 2>&1; }
# the program prints what is expected, and at its end
# no object is live: what_ran <name> <command>...
what_ran() {
  name=$1; shift
  SNDL_LIVE=1 "$@" >$D/seen 2>$D/log
  if ! diff $T/app/expected.txt $D/seen >>$D/log; then fail "$name"
  elif [ "$(grep '^live' $D/log)" != "live objects: 0" ]; then
    fail "$name: live objects"
  else pass "$name"; fi
}
# every test of the binding passes, and none leaves a
# live object: tested <name> <target> <folder>
tested() {
  # `sndl test` puts its runner under the package's
  # out/ without this
  if SNDL_OUT=$D/out "$SNDL" test --target $2 $3 >$D/log 2>&1 &&
      grep -q ' [1-9][0-9]* passed, 0 failed, 0 not built, ' $D/log &&
      ! grep -q '^alive: ' $D/log; then
    pass "$1: $(sed -n 's/^tests: //p' $D/log)"
  else fail "$1"; fi
}
# refuses <name> <target> <app> <text>
refuses() {
  if build $2 $D/x $3; then fail "$1: it builds"
  elif grep -qF -- "$4" $D/log; then pass "$1"
  else echo "expected: $4" >>$D/log; fail "$1"; fi
}
# copied <folder>: the three packages, to change
copied() {
  mkdir -p $1
  for p in zlib-system zlib app; do
    cp -r $T/$p $1/$p
    rm -rf $1/$p/out
  done
}

glibc=linux-x64-glibc
x64=; [ "$(uname -sm)" = "Linux x86_64" ] && x64=1

# ---- the shared library of the system ----

"$SNDL" fmt --check $T/zlib $T/app >$D/log 2>&1 &&
  pass "the sources are formatted" || fail "the sources are formatted"
if [ -z "$x64" ]; then
  skip "the shared library" "this is no Linux on x86-64"
elif ! ldconfig -p 2>/dev/null | grep -q 'libz\.so\.1 .*x86-64'; then
  skip "the shared library" "there is no libz.so.1"
else
  tested "the tests, $glibc" $glibc $T/zlib
  if build $glibc $D/app $T/app; then what_ran "the app, $glibc" $D/app
  else fail "the app, $glibc"; fi
fi

# ---- the other systems ----

# names <target> <file>
names() {
  if ! build $1 $D/$1 $T/app; then fail "the app, $1"
  elif grep -qaF -- "$2" $D/$1; then pass "$1 names $2"
  else fail "$1 names $2"; fi
}
arm=linux-arm64-glibc
if ! build $arm $D/$arm $T/app; then fail "the app, $arm"
elif ! have readelf; then skip "the entry in $arm" "there is no readelf"
elif readelf -d $D/$arm | grep -q 'NEEDED.*\[libz\.so\.1\]'; then
  pass "$arm needs libz.so.1"
else fail "$arm needs libz.so.1"; fi
names windows-x64 zlib1.dll
names windows-arm64 zlib1.dll
names macos-arm64 /usr/lib/libz.1.dylib

# ---- what is refused ----

refuses "a build on the system with musl" linux-x64-musl $T/app \
  "loads its libraries from the machine's musl, which is not built"
copied $D/r
sed -i '/^\[build\]/,+1d' $D/r/app/package.toml
refuses "a self-contained program" linux-x64-musl $D/r/app \
  "a self-contained program cannot load one"
refuses "a library to install, self-contained" $glibc $D/r/app \
  "a self-contained build takes no such library"
cp $T/app/package.toml $D/r/app/package.toml
for g in native unsafe; do
  other=unsafe; [ $g = unsafe ] && other=native
  sed "s/grant = .*]/grant = [\"$other\"]/" $T/app/package.toml \
    > $D/r/app/package.toml
  refuses "no grant \`$g\`" $glibc $D/r/app "needs the grant \`$g\`"
  grep -qF '[X22]' $D/log || fail "no grant \`$g\` is X22"
done

# ---- a static library ----

# static <folder> <target> <libz.a>: the binding over
# a package that holds the library
static() {
  copied $1
  mkdir -p $1/zlib-system/native/$2
  cp $3 $1/zlib-system/native/$2/libz.a
  echo "zlib (C) Jean-loup Gailly and Mark Adler" > $1/zlib-system/LICENSE
  mv $1/zlib-system $1/zlib-static
  cat > $1/zlib-static/package.toml <<'Y'
[package]
name    = "ext/zlib"
version = "1.3.1"
kind    = "native"
license = "Zlib"

[native]
lib      = "z"
link     = "static"
provider = "bundled"
Y
  sed -i 's#\.\./zlib-system#../zlib-static#' $1/zlib/package.toml
  # a static library needs no build on the system
  sed -i '/^\[build\]/,+1d' $1/zlib/package.toml $1/app/package.toml
}
# static_runs <target> <libz.a>
static_runs() {
  static $D/$1.d $1 $2
  tested "the tests over libz.a, $1" $1 $D/$1.d/zlib
  if ! build $1 $D/s $D/$1.d/app; then fail "the app over libz.a, $1"
  else
    what_ran "the app over libz.a, $1" $D/s
    if grep -q "Jean-loup Gailly" $D/s.notices.txt; then
      pass "the license of zlib is in the notices, $1"
    else fail "the license of zlib is in the notices, $1"; fi
  fi
}
a=/usr/lib/x86_64-linux-gnu/libz.a
if [ -z "$x64" ]; then skip "a static library" "this is no Linux on x86-64"
elif [ ! -f $a ]; then skip "a static library, $glibc" "there is no $a"
else static_runs $glibc $a; fi

# the C files of zlib, for a library built here
if [ -z "$ZLIB_SOURCE" ]; then
  mkdir $D/src
  if have curl && curl -fsSL --max-time 60 -o $D/z.tar.gz \
      https://github.com/madler/zlib/archive/refs/tags/v1.3.1.tar.gz &&
      tar xzf $D/z.tar.gz -C $D/src --strip-components=1 2>/dev/null; then
    ZLIB_SOURCE=$D/src
  fi 2>/dev/null
fi
# objects <folder> <compiler>...: the library's own C
# files; those that begin with gz read and write files
objects() {
  mkdir -p $1; out=$1; shift
  for c in adler32 compress crc32 deflate infback inffast inflate \
      inftrees trees uncompr zutil; do
    "$@" -fPIC -O2 -w -I$ZLIB_SOURCE -c -o $out/$c.o $ZLIB_SOURCE/$c.c \
      2>>$D/log || return 1
  done
}
musl=linux-x64-musl
if [ -z "$x64" ]; then :
elif ! have musl-gcc; then
  skip "a static library, $musl" "there is no musl-gcc"
elif [ ! -f "$ZLIB_SOURCE/zlib.h" ]; then
  skip "a static library, $musl" "the source of zlib was not fetched"
elif ! { : >$D/log; objects $D/m musl-gcc && ar rcs $D/m/libz.a $D/m/*.o; }
then fail "libz.a with musl-gcc"
else static_runs $musl $D/m/libz.a; fi

# the arm64 program, with a libz made for it
if [ ! -f $D/$arm ]; then :
elif ! have qemu-aarch64 || [ ! -d /usr/aarch64-linux-gnu/lib ]; then
  skip "running $arm" "there is no qemu-aarch64 with a glibc for it"
elif ! have aarch64-linux-gnu-gcc || [ ! -f "$ZLIB_SOURCE/zlib.h" ]; then
  skip "running $arm" "there is no libz.so.1 for it, and none can be built"
elif ! { : >$D/log; objects $D/z64 aarch64-linux-gnu-gcc &&
    aarch64-linux-gnu-gcc -shared -Wl,-soname,libz.so.1 \
      -o $D/z64/libz.so.1 $D/z64/*.o 2>>$D/log; }
then fail "libz.so.1 for arm64"
else
  what_ran "the app, $arm" qemu-aarch64 -L /usr/aarch64-linux-gnu \
    -E LD_LIBRARY_PATH=$D/z64 $D/$arm
fi
[ $bad = 0 ] && echo "all passed"
exit $bad
