#!/bin/bash
# ext/sndltls/scripts/build.sh <target>...
# Builds the archive of the package for each
# target named, as `linux-x64-musl`, into
# native/<target>/libsndltls.a. It needs Rust with
# the Rust target of each, zig (python3 -m ziglang
# or ZIG), cargo-zigbuild, and llvm-ar and
# llvm-dlltool. Any machine builds every target.
# The archive has the crate under source/ with all
# it names, and what a program of Sendurel lacks:
# an unwinder, and for Windows the start files of
# MinGW, two names of C (source/windows/shim.c)
# and the import records of three functions.
# README.md says which versions were used.
set -euo pipefail
cd "$(dirname "$0")/.."
ROOT=$(pwd)
ZIG=${ZIG:-python3 -m ziglang}
WORK=${SNDLTLS_WORK:-$ROOT/source/target/sndltls}
mkdir -p "$WORK"
for T in "$@"; do
  case "$T" in
    linux-x64-musl) R=x86_64-unknown-linux-musl Z=x86_64-linux-musl ;;
    linux-arm64-musl) R=aarch64-unknown-linux-musl Z=aarch64-linux-musl ;;
    linux-x64-glibc) R=x86_64-unknown-linux-gnu Z=x86_64-linux-gnu ;;
    linux-arm64-glibc) R=aarch64-unknown-linux-gnu Z=aarch64-linux-gnu ;;
    windows-x64) R=x86_64-pc-windows-gnullvm Z=x86_64-windows-gnu ;;
    windows-arm64) R=aarch64-pc-windows-gnullvm Z=aarch64-windows-gnu ;;
    macos-arm64) R=aarch64-apple-darwin Z= ;;
    *) echo "build: no target $T" >&2; exit 1 ;;
  esac
  echo "build: $T"
  (cd source && cargo zigbuild --locked --release --target $R)
  A=$ROOT/source/target/$R/release/libsndltls.a
  OUT=$ROOT/native/$T
  mkdir -p "$OUT"
  rm -f "$OUT/libsndltls.a"
  W=$WORK/$T
  rm -rf "$W"
  mkdir -p "$W/cache"
  {
    echo "create $OUT/libsndltls.a"
    echo "addlib $A"
    if [ -n "$Z" ]; then
      # zig builds the unwinder of LLVM, and the
      # start files of MinGW, for a program of C++
      printf 'int main() { try { throw 1; } catch (int) {} }\n' > "$W/u.cpp"
      ZIG_LOCAL_CACHE_DIR=$W/cache ZIG_GLOBAL_CACHE_DIR=$W/cache \
        $ZIG c++ -target $Z "$W/u.cpp" -o "$W/u.out"
      U=$(find "$W/cache" -name 'libunwind.a' -o -name 'unwind.lib' | head -1)
      echo "addlib $U"
    fi
    case "$T" in windows-*)
      M=$(find "$W/cache" -name 'libmingw32.lib' | head -1)
      echo "addlib $M"
      ZIG_LOCAL_CACHE_DIR=$W/cache ZIG_GLOBAL_CACHE_DIR=$W/cache \
        $ZIG cc -target $Z -O2 -fno-stack-protector -c \
        source/windows/shim.c -o "$W/sndlshim.o"
      echo "addmod $W/sndlshim.o"
      case "$T" in *-x64) D=i386:x86-64 ;; *) D=arm64 ;; esac
      llvm-dlltool -m $D -d source/windows/synch.def -l "$W/synch.lib"
      echo "addlib $W/synch.lib"
    esac
    echo save
    echo end
  } > "$W/join.mri"
  llvm-ar -M < "$W/join.mri"
  echo "build: native/$T/libsndltls.a, $(wc -c < "$OUT/libsndltls.a") bytes"
done
