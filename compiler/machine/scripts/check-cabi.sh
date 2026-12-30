#!/bin/bash
# compiler/machine/scripts/check-cabi.sh [target...]
# The calling conventions of C, each against the
# C compiler of its target: c-probe.c holds
# functions with many arguments, narrow ones,
# mixed floats and words, variable arguments, and
# one that uses 600 KB of stack, and
# compiler/machine/tests/cabi.d/probe.sndl calls
# them, on the main stack and in tasks. Its output
# must be probe.out beside it.
# Targets, all of them without a name:
# - linux-x64: a shared library of gcc;
# - linux-arm64: one of aarch64-linux-gnu-gcc,
#   run with qemu-aarch64;
# - macos-arm64: the code that clang writes for
#   macOS, inside macho-run.c, run with
#   qemu-aarch64;
# - windows-x64: a DLL of clang and lld-link, run
#   with $WINE (default `wine`). In WSL, WINE=env
#   starts the program itself.
# MACHINE is the `sndl` tool. Run from the root.
M=$(realpath "${MACHINE:-out/p9/sndl}")
export SNDL_HOME=${SNDL_HOME:-$(pwd)}
P=compiler/machine/scripts/c-probe.c
X=compiler/machine/tests/cabi.d
D=$(mktemp -d)
bad=0
mkdir -p "$D/c" "$D/app/src/app"
cp $X/probe.sndl "$D/app/src/app/app.sndl"
cat > "$D/c/package.toml" <<'T'
[package]
name    = "demo/cprobe"
version = "0.1.0"
kind    = "native"

[native]
lib      = "cprobe"
link     = "shared"
provider = "system"

[native.linux]
system = "libcprobe.so"

[native.windows]
system = "cprobe.dll"

[native.macos]
system = "/usr/lib/libcprobe.dylib"
T
cat > "$D/app/package.toml" <<'T'
[package]
name    = "demo/app"
version = "0.1.0"
kind    = "app"

[dependencies]
"demo/cprobe" = { path = "../c" }

[build.linux]
link = "system"
T
build() { "$M" build --target "$1" -o "$2" "$D/app" > "$D/log" 2>&1; }
check() {
  if [ -s "$D/log" ] && [ ! -f "$2" ]; then
    echo "FAIL  $1: does not build"; sed 's/^/  /' "$D/log"; bad=1; return
  fi
  t=$1; f=$2; shift 2
  (cd "$D" && "$@" "$f") > "$D/out" 2> "$D/err"
  got=$?
  tr -d '\r' < "$D/out" > "$D/out1"
  if [ $got = 0 ] && cmp -s "$D/out1" $X/probe.out; then echo "pass  $t"
  else
    echo "FAIL  $t: exit $got"; bad=1
    diff $X/probe.out "$D/out1" | sed 's/^/  /'; head -5 "$D/err"
  fi
}
# shellcheck disable=SC2048  # targets have no spaces
for t in ${*:-linux-x64 linux-arm64 macos-arm64 windows-x64}; do
  case $t in
  linux-x64)
    gcc -O2 -shared -fPIC -o "$D/libcprobe.so" $P
    build linux-x64-glibc "$D/x64"
    check $t "$D/x64" env LD_LIBRARY_PATH="$D" ;;
  linux-arm64)
    mkdir -p "$D/arm"
    aarch64-linux-gnu-gcc -O2 -shared -fPIC -o "$D/arm/libcprobe.so" $P
    build linux-arm64-glibc "$D/arm64"
    check $t "$D/arm64" qemu-aarch64 -L /usr/aarch64-linux-gnu \
      -E LD_LIBRARY_PATH="$D/arm" ;;
  macos-arm64)
    clang -target arm64-apple-macos11 -O2 -fno-stack-protector \
      -S -o "$D/mac.s" $P
    # gas reads it without the comments and the
    # directives of Mach-O
    sed -e 's/;.*//' -e 's/^[[:space:]]*\.section.*/.text/' \
      -e '/^[[:space:]]*\.\(build_version\|subsections\|cfi\|loh\)/d' \
      "$D/mac.s" > "$D/probe.s"
    aarch64-linux-gnu-gcc -static -O1 -w -DPROBE -o "$D/macho-run" \
      compiler/machine/scripts/macho-run.c "$D/probe.s" -lm
    build $t "$D/mac"
    check $t "$D/mac" qemu-aarch64 "$D/macho-run" ;;
  windows-x64)
    clang -target x86_64-pc-windows-msvc -O2 -c -o "$D/p.obj" $P
    "${LLD_LINK:-lld-link}" /dll /noentry /nodefaultlib \
      /out:"$D/cprobe.dll" "$D/p.obj" > "$D/llog" 2>&1 || cat "$D/llog"
    build $t "$D/win.exe"
    check $t "$D/win.exe" ${WINE:-wine} ;;
  *) echo "no target $t"; bad=1 ;;
  esac
done
rm -r "$D"
exit $bad
