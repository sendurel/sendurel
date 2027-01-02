#!/bin/bash
# dist/release/make-archive.sh [options]
# Makes the release archive of one target under
# out/release/, and its line of sha256:
#   sendurel-<version>-<target>.tar.gz   (.zip for Windows)
#   sendurel-<version>-<target>.sha256
# Options:
#   --target <name>  the target; the machine's own
#                    when it is left out
#   --tool <file>    the tool built for the target;
#                    built here when it is left out
#   --draft          go on without a LICENSE
#   --kept           the kept compiler: the same with
#                    no ready-built files, under
#                    out/release/kept/. KEPT names it
# SNDL is a tool that runs on this machine, built
# from this tree (out/p9/fp/gen2). It makes every
# target's archive, so all seven can come from one
# machine.
#
# In the archive, under sendurel-<version>/:
#   bin/sndl      the tool, with the linker in it
#   std/          the library, with no tests
#   ext/          the extended packages, when the tree has any
#   runtime/      what each program links
#   vendor/musl/  musl for both processors
#   vendor/windows/  the names of the DLLs
#   ready-built/  objects of the library and the
#                 runtime, for this target
#   LICENSE, LICENSE-docs, THIRD-PARTY-NOTICES,
#   README.md
#   COMMIT        the commit it was made from
#
# The ready-built files name the tool by its hash,
# so they are made last, after the tool is stripped.
# The same tree and tool give the same bytes.
# Needs bash and python3. Run from the root.
set -euo pipefail
ROOT=$(pwd)
SNDL=${SNDL:-out/p9/fp/gen2}
TARGET="" TOOL="" DRAFT="" KEPT=""
while [ $# -gt 0 ]; do
  case "$1" in
    --target) TARGET=$2; shift 2 ;;
    --tool) TOOL=$2; shift 2 ;;
    --draft) DRAFT=1; shift ;;
    --kept) KEPT=1; shift ;;
    *) echo "make-archive: no option $1" >&2; exit 2 ;;
  esac
done
PY=$(command -v python3 || command -v python)
case "$SNDL" in /*|?:*) ;; *) SNDL=$ROOT/$SNDL ;; esac

HOST=$("$PY" tools/ci/host.py)
TARGET=${TARGET:-$HOST}
case "$TARGET" in
  linux-x64-musl|linux-x64-glibc|linux-arm64-musl|linux-arm64-glibc) EXE="" ;;
  macos-arm64) EXE="" ;;
  windows-x64|windows-arm64) EXE=.exe ;;
  *) echo "make-archive: no target $TARGET" >&2; exit 2 ;;
esac
if [ ! -f LICENSE ] && [ -z "$DRAFT" ]; then
  echo "make-archive: LICENSE is missing; --draft goes on without it" >&2
  exit 1
fi

# The version is that of `sndl --version`: the one of
# cli/package.toml, with -dev after it until its release
VERSION=$(sed -n 's/^let toolVersion: Str = "\(.*\)"$/\1/p' cli/src/cli/main.sndl)
NAME=sendurel-$VERSION
grep -q "^version *= *\"${VERSION%-dev}\"\$" cli/package.toml || {
  echo "make-archive: cli/src/cli/main.sndl has another toolVersion," \
    "$VERSION, than cli/package.toml" >&2
  exit 1
}
OUT=$ROOT/out/release${KEPT:+/kept}
W=$OUT/work/$TARGET
D=$W/$NAME
rm -rf "$W"
mkdir -p "$D/bin" "$D/vendor/musl"
# neither the settings nor the folders of the user
export SNDL_CONFIG="" SNDL_CACHE_DIR=$W/cache
unset SNDL_MUSL SNDL_OUT SNDL_NOT_BUILT

echo "== the tool for $TARGET"
if [ -n "$TOOL" ]; then
  cp "$TOOL" "$D/bin/sndl$EXE"
else
  SNDL_HOME=$ROOT "$SNDL" build --target "$TARGET" -o "$W/sndl$EXE" cli
  cp "$W/sndl$EXE" "$D/bin/sndl$EXE"
fi
chmod 755 "$D/bin/sndl$EXE"
# an ELF file loses its table of symbols, which no
# trace reads. A Windows tool has none, and
# stripping a macOS one would break its signature
case "$TARGET" in
  linux-*) "$PY" dist/release/strip_elf.py "$D/bin/sndl" ;;
esac

# the built libraries of the native packages, each
# checked against dist/release/LIBRARIES. An archive
# carries the published ones of its own target, and
# lacks the ones that are not published yet or were
# built here: the job of a release refuses a tree
# with a library that is not published (libraries.py
# check)
echo "== the built libraries"
"$PY" tools/ci/libraries.py fetch "$TARGET"

echo "== the library, the runtime and musl"
"$PY" dist/release/stage.py "$D"
"$PY" tools/ci/libraries.py strip "$D" "$TARGET"
# the commit, which `sndl --version` prints
git rev-parse HEAD > "$D/COMMIT"
cat > "$D/README.md" <<X
# Sendurel $VERSION for $TARGET

Put this folder where you like, and \`bin/\` on your path.
\`sndl\` finds the library from its own place.

    sndl new acme/hello
    cd hello
    sndl run

- Documents: https://github.com/sendurel/sendurel
- \`LICENSE\` is the license of Sendurel, and \`LICENSE-docs\` that of its
  documents.
- \`THIRD-PARTY-NOTICES\` has the notices of the code of others
  in this archive. \`sndl build\` writes those that a program
  owes beside it, as \`<program>.notices.txt\`.
X

if [ -z "$KEPT" ]; then
echo "== ready-built files, last"
case "$TARGET" in
  "$HOST"|"${HOST%-*}-glibc") SELF=1 ;;
  *) SELF="" ;;
esac
cd "$D"
if [ -n "$SELF" ]; then
  SNDL_HOME=. "./bin/sndl$EXE" ready-built --target "$TARGET"
else
  SNDL_HOME=. "$SNDL" ready-built --target "$TARGET" --as "bin/sndl$EXE"
fi
cd "$ROOT"
fi

echo "== the archive"
case "$TARGET" in windows-*) FILE=$NAME-$TARGET.zip ;; *) FILE=$NAME-$TARGET.tar.gz ;; esac
"$PY" dist/release/pack.py "$D" "$OUT/$FILE"
rm -rf "$W"
