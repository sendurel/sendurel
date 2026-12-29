#!/bin/bash
# vendor/musl/update.sh [--arch <arch>]
#   [<version> <sha256>]
# Builds the pinned musl from its source and
# puts what a static link needs into
# vendor/musl/<arch>: libc.a, crt1.o, rcrt1.o,
# crti.o and crtn.o, for x64 (the default) or
# arm64. With a version
# and the sha256 of its tarball it moves the
# pin first. Run it from anywhere; it needs
# curl, make and a gcc that makes code for
# the processor: gcc for x64, and for arm64
# aarch64-linux-gnu-gcc (CC and CROSS_COMPILE
# name another, as musl's configure takes
# them). MUSL_URL names another place for the
# same tarball; the hash is checked either way.
set -eu
here=$(cd "$(dirname "$0")" && pwd)
arch=x64
if [ "${1:-}" = --arch ]; then
  arch=${2:-}
  shift 2
fi
case $arch in
  x64) cc=gcc cross= machine=X86-64 ;;
  arm64) cc=aarch64-linux-gnu-gcc cross=aarch64-linux-gnu-
    machine=AArch64 ;;
  *) echo "no musl for $arch: x64 or arm64" >&2; exit 2 ;;
esac
if [ $# -eq 2 ]; then
  printf 'version=%s\nsha256=%s\n' "$1" "$2" > "$here/PIN"
elif [ $# -ne 0 ]; then
  echo "usage: update.sh [--arch <arch>] [<version> <sha256>]" >&2
  exit 2
fi
version=$(sed -n 's/^version=//p' "$here/PIN")
sha256=$(sed -n 's/^sha256=//p' "$here/PIN")
url=${MUSL_URL:-https://musl.libc.org/releases/musl-$version.tar.gz}
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
echo "musl $version from $url"
curl -fsSL --retry 4 -o "$tmp/musl.tar.gz" "$url"
echo "$sha256  $tmp/musl.tar.gz" | sha256sum -c - > /dev/null || {
  echo "the tarball's sha256 is not the pinned one" >&2
  exit 1
}
tar xzf "$tmp/musl.tar.gz" -C "$tmp"
src=$tmp/musl-$version
# a patch in vendor/musl/patches is applied in
# the order of its name
for p in "$here"/patches/*.patch; do
  [ -f "$p" ] && patch -d "$src" -p1 < "$p"
done
files="libc.a crt1.o rcrt1.o crti.o crtn.o"
# position independent objects, for a static
# PIE, and no path of this machine in them
(cd "$src" &&
  CC="${CC:-$cc}" CROSS_COMPILE="${CROSS_COMPILE:-$cross}" \
    CFLAGS="-fPIE -ffile-prefix-map=$src=." \
    ./configure --disable-shared --prefix=/usr \
    > "$tmp/configure.log" 2>&1 &&
  make -j"$(nproc)" $(for f in $files; do echo lib/$f; done) \
    > "$tmp/make.log" 2>&1) || {
  tail -n 5 "$tmp/configure.log" >&2
  [ -f "$tmp/make.log" ] && tail -n 20 "$tmp/make.log" | cut -c1-300 >&2
  echo "musl did not build" >&2
  exit 1
}
readelf -h "$src/lib/crt1.o" | grep -q $machine || {
  echo "the compiler is not one for $arch: set CC" >&2
  exit 1
}
# the arithmetic of a long double of 16 bytes,
# which gcc calls and ARM64 has no instruction
# for: compiler-rt's, added to libc.a
if [ $arch = arm64 ]; then
  rt=$here/../compiler-rt/src
  gcc=$(sed -n 's/^CC = //p' "$src/config.mak")
  mkdir "$tmp/rt"
  for f in "$rt"/*.c; do
    $gcc -O2 -fPIE -ffreestanding -fno-stack-protector \
      -ffile-prefix-map="$rt"=. -c "$f" \
      -o "$tmp/rt/$(basename "$f" .c).o"
  done
  ${CROSS_COMPILE:-$cross}ar rcsD "$src/lib/libc.a" "$tmp"/rt/*.o
fi
mkdir -p "$here/$arch"
for f in $files; do
  cp "$src/lib/$f" "$here/$arch/$f"
done
cp "$src/COPYRIGHT" "$here/COPYRIGHT"
cc=$(sed -n 's/^CC = //p' "$src/config.mak")
{
  echo "musl $version, built by vendor/musl/update.sh"
  echo "compiler: $($cc --version | head -1)"
  (cd "$here/$arch" && sha256sum $files)
} > "$here/$arch/BUILT"
echo "vendor/musl/$arch holds musl $version"
