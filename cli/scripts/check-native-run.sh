#!/bin/sh
# cli/scripts/check-native-run.sh
# Programs with a C library that a package of kind
# `native` carries, built and run on Windows or
# macOS: a static library with what it needs of the
# system, and a shared library that the build copies
# beside the program. check-foreign.sh builds these
# from Linux and cannot run them. It takes clang,
# and on Windows lld and llvm-ar of the same, which
# GitHub's machines have. On another system it says
# so and checks nothing. SNDL is the tool. Run from
# the root. TARGET=windows-arm64 says so where
# the shell does not.
SNDL=$(realpath "${SNDL:-out/ci/sndl}")
SNDL_HOME=$(pwd)
export SNDL_HOME SNDL_CONFIG=
case "$(uname -s)-$(uname -m)" in
  Darwin-arm64) T=macos-arm64 ;;
  MINGW*-x86_64 | MSYS*-x86_64)
    T=windows-x64 triple=x86_64-w64-mingw32 machine=i386pep ;;
  MINGW*-ARM64 | MINGW*-aarch64 | MSYS*-aarch64)
    T=windows-arm64 triple=aarch64-w64-mingw32 machine=arm64pe ;;
  *)
    echo "check-native-run: $(uname -s) $(uname -m) has nothing to run here"
    exit 0 ;;
esac
# The shell of Git may run emulated on ARM64 and
# say x86_64. CI names the tool's target in TARGET.
case "${TARGET:-}" in
  windows-arm64) T=$TARGET triple=aarch64-w64-mingw32 machine=arm64pe ;;
esac
unset TARGET
# a folder under the root, by a name that the
# programs of Windows take too
mkdir -p out
D=$(mktemp -d out/native-run.XXXXXX)
trap 'rm -rf "$D"' EXIT
bad=0
pass() { echo "pass  $1"; }
fail() {
  bad=1
  echo "FAIL  $1"
  sed 's/^/  /' "$D/log"
}

P=$D/tlib
N=$P/native/$T
mkdir -p "$N" "$D/app/src/app"
echo "The license of t." > "$P/LICENSE"
cat > "$D/app/package.toml" <<'X'
[package]
name    = "demo/app"
version = "0.1.0"
kind    = "app"

[dependencies]
"ext/t" = { path = "../tlib", grant = ["native", "unsafe"] }
X
cat > "$D/app/src/app/app.sndl" <<'X'
extern "C" lib "t"
  fn t_none(): Int
  fn t_pid(): Int

fn main() = print(unsafe t_none() + unsafe t_pid())
X
# manifest <link> <line>...
manifest() {
  cat > "$P/package.toml" <<X
[package]
name    = "ext/t"
version = "1.0.0"
kind    = "native"

[native]
lib      = "t"
link     = "$1"
provider = "bundled"
X
  shift
  for l in "$@"; do echo "$l" >> "$P/package.toml"; done
}
# the functions call one of the C library, and one of
# the system, which `needs` names
if [ "$T" = macos-arm64 ]; then
  cat > "$D/t.c" <<'X'
double CFAbsoluteTimeGetCurrent(void);
unsigned long strlen(const char *);
long t_none(void) { return 7 + (long)strlen(""); }
long t_pid(void) { return CFAbsoluteTimeGetCurrent() > 0; }
X
else
  cat > "$D/t.c" <<'X'
unsigned long GetCurrentProcessId(void);
unsigned long long strlen(const char *);
long long t_none(void) { return 7 + (long long)strlen(""); }
long long t_pid(void) { return GetCurrentProcessId() != 0; }
X
fi
printf 'long long t_none(void) { return 7; }\nlong long t_pid(void) { return 1; }\n' \
  > "$D/s.c"

# runs <name> <file beside it, or "">: built, and
# run from another folder
runs() {
  rm -rf "${D:?}/bin" "${D:?}/far"
  mkdir -p "$D/bin" "$D/far"
  exe=""
  [ "$T" = macos-arm64 ] || exe=.exe
  if ! "$SNDL" build --target "$T" -o "$D/bin/app$exe" "$D/app" > "$D/log" 2>&1; then
    fail "$1: it does not build"
    return
  fi
  if [ -n "$2" ] && [ ! -f "$D/bin/$2" ]; then
    fail "$1: no $2 beside the program"
    return
  fi
  got=$(cd "$D/far" && "../bin/app$exe" 2> ../log | tr -d '\r')
  if [ "$got" = 8 ]; then pass "$1"
  else
    echo "expected 8, found: $got" >> "$D/log"
    fail "$1"
  fi
}

case "$T" in
  macos-arm64)
    if clang -O2 -c "$D/t.c" -o "$D/t.o" > "$D/log" 2>&1 &&
        ar rcs "$N/libt.a" "$D/t.o" >> "$D/log" 2>&1; then
      manifest static '[native.macos]' 'needs = ["CoreFoundation.framework"]'
      runs "a static library, $T" ""
      rm "$N/libt.a"
    else fail "libt.a"; fi
    if clang -O2 -dynamiclib -install_name @rpath/libt.dylib \
        "$D/s.c" -o "$N/libt.dylib" > "$D/log" 2>&1; then
      manifest shared
      runs "a carried shared library, $T" libt.dylib
    else fail "libt.dylib"; fi ;;
  *)
    printf 'int DllMain(void *h, unsigned r, void *p) { return 1; }\n' \
      >> "$D/s.c"
    if clang --target=$triple -O2 -c "$D/t.c" -o "$D/t.o" > "$D/log" 2>&1 &&
        llvm-ar rcs "$N/t.lib" "$D/t.o" >> "$D/log" 2>&1; then
      manifest static '[native.windows]' 'needs = ["kernel32"]'
      runs "a static library, $T" ""
      rm "$N/t.lib"
    else fail "t.lib"; fi
    if clang --target=$triple -O2 -c "$D/s.c" -o "$D/s.o" > "$D/log" 2>&1 &&
        ld.lld -m $machine --shared --export-all-symbols -e DllMain \
          -o "$N/t.dll" "$D/s.o" >> "$D/log" 2>&1; then
      manifest shared
      runs "a carried DLL, $T" t.dll
    else fail "t.dll"; fi ;;
esac
[ $bad = 0 ] && echo "all passed"
exit $bad
