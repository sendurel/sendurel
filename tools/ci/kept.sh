#!/bin/bash
# tools/ci/kept.sh <target>
# Puts the kept compiler for a target in
# out/ci/kept/: downloads the archive that
# dist/release/KEPT names, checks its sha256 and
# unpacks it. KEPT_ARCHIVE=<file> takes a file on
# this machine instead, unchecked. REPO names
# another repository than KEPT does. From a private
# one the archive comes with `gh`, signed in. Prints
# the folder of the toolchain. Run from the root.
set -euo pipefail
T=$1
D=out/ci
mkdir -p $D
rm -rf $D/kept
mkdir $D/kept
PY=$(command -v python3 || command -v python)
if [ -n "${KEPT_ARCHIVE:-}" ]; then
  F=$KEPT_ARCHIVE
else
  field() { awk -v k="$1" '$1 == k { print $2 }' dist/release/KEPT | tr -d '\r'; }
  NAME=$(field name) TAG=$(field tag) VERSION=$(field version) SUM=$(field "$T")
  if [ -z "$NAME" ] || [ -z "$TAG" ] || [ -z "$VERSION" ] || [ -z "$SUM" ]; then
    echo "kept: dist/release/KEPT names no archive for $T" >&2
    exit 1
  fi
  case "$T" in windows-*) EXT=zip ;; *) EXT=tar.gz ;; esac
  F=$D/$NAME-$VERSION-$T.$EXT
  REPO=${REPO:-$(field repo)}
  if ! curl -fsSL --retry 5 -o "$F" \
      "https://github.com/$REPO/releases/download/$TAG/${F##*/}" 2> /dev/null; then
    ID=$(gh api "repos/$REPO/releases/tags/$TAG" \
      --jq ".assets[] | select(.name == \"${F##*/}\") | .id")
    gh api -H "Accept: application/octet-stream" \
      "repos/$REPO/releases/assets/$ID" > "$F"
  fi
  "$PY" - "$F" "$SUM" <<'X'
import hashlib, sys
h = hashlib.sha256(open(sys.argv[1], "rb").read()).hexdigest()
if h != sys.argv[2]:
    sys.exit("kept: %s has the sha256 %s, not %s" % (sys.argv[1], h, sys.argv[2]))
X
fi
"$PY" dist/release/unpack.py "$F" $D/kept
# the one folder in it, named as the archive is
ls -d $D/kept/*-*
