#!/bin/sh
# ext/msgpack/scripts/check-vectors.sh <folder>
# Checks ext/msgpack against published examples:
# the ones of kawanet/msgpack-test-suite, each value
# in every form it may be written in.
# The file is downloaded to <folder> when it is not
# there, and its sha256 is checked. The program that
# compares is built in <folder>/msgpack-app, which stays.
# Run from the root; SNDL=path is the tool (default
# out/p9/sndl).
set -e
D=${1:?usage: check-vectors.sh <folder>}
S=$(realpath "${SNDL:-out/p9/sndl}")
R=$(pwd)
FILE=msgpack-test-suite.json
SUM=8ea4d7aea19f7cf447ffe1031a4818bf5fd8b99dc28baf2b4a33fe9d8e5a5874
FROM=https://raw.githubusercontent.com/kawanet/msgpack-test-suite/e04f6edeaae589c768d6b70fcce80aa786b7800e/dist/msgpack-test-suite.json
mkdir -p "$D/msgpack-app/src/app"
D=$(realpath "$D")
[ -f "$D/$FILE" ] || curl -sSf -o "$D/$FILE" "$FROM"
echo "$SUM  $D/$FILE" | sha256sum -c --quiet -
cp ext/msgpack/scripts/check_vectors.sndl "$D/msgpack-app/src/app/main.sndl"
cd "$D/msgpack-app"
cat > package.toml <<'P'
[package]
name    = "local/app"
version = "0.1.0"
kind    = "app"

[dependencies]
"ext/msgpack" = "0.1"
P
SNDL_HOME=$R "$S" build > log 2>&1 || { cat log; exit 1; }
out/bin/app "$D/$FILE"
