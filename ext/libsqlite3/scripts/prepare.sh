#!/bin/sh
# ext/libsqlite3/scripts/prepare.sh <folder>
# Fetches SQLite's "amalgamation" of the version in
# package.toml from sqlite.org and puts its one
# file, sqlite3.c, into the folder. The file must
# have SQLITE3_SHA256 of build.sh: another file is
# removed, and the script fails. build.sh takes the
# folder as S.
set -eu
TO=${1:?prepare: name a folder}
HERE=$(cd "$(dirname "$0")" && pwd)
ZIP=sqlite-amalgamation-3550000.zip
WANT=$(sed -n 's/^SQLITE3_SHA256=//p' "$HERE/build.sh")
mkdir -p "$TO"
W=$(mktemp -d)
trap 'rm -rf "$W"' EXIT
curl -fsSL --retry 5 -o "$W/$ZIP" \
  "https://sqlite.org/2026/$ZIP"
unzip -p "$W/$ZIP" '*/sqlite3.c' > "$W/sqlite3.c"
if command -v sha256sum > /dev/null; then
  GOT=$(sha256sum "$W/sqlite3.c" | cut -d' ' -f1)
else
  GOT=$(shasum -a 256 "$W/sqlite3.c" | cut -d' ' -f1)
fi
if [ -z "$WANT" ] || [ "$GOT" != "$WANT" ]; then
  echo "prepare: sqlite3.c of $ZIP has the" \
    "sha256 $GOT, not $WANT" >&2
  exit 1
fi
mv "$W/sqlite3.c" "$TO/sqlite3.c"
echo "prepare: $TO/sqlite3.c"
