#!/bin/sh
# ext/cbor/scripts/check-vectors.sh <folder>
# Checks ext/cbor against published examples:
# the examples of Appendix A of the RFC, from the
# repository cbor/test-vectors. That repository
# names no license, so the file is not kept here.
# The file is downloaded to <folder> when it is not
# there, and its sha256 is checked. The program that
# compares is built in <folder>/cbor-app, which stays.
# Run from the root; SNDL=path is the tool (default
# out/p9/sndl).
set -e
D=${1:?usage: check-vectors.sh <folder>}
S=$(realpath "${SNDL:-out/p9/sndl}")
R=$(pwd)
FILE=appendix_a.json
SUM=80e78dc2f53cfdc9836094791d09e84c6818edf380f7cdd4be26a5c2dc4e9f3a
FROM=https://raw.githubusercontent.com/cbor/test-vectors/aba89b653e484bc8573c22f3ff35641d79dfd8c1/appendix_a.json
mkdir -p "$D/cbor-app/src/app"
D=$(realpath "$D")
[ -f "$D/$FILE" ] || curl -sSf -o "$D/$FILE" "$FROM"
echo "$SUM  $D/$FILE" | sha256sum -c --quiet -
cp ext/cbor/scripts/check_vectors.sndl "$D/cbor-app/src/app/main.sndl"
cd "$D/cbor-app"
cat > package.toml <<'P'
[package]
name    = "local/app"
version = "0.1.0"
kind    = "app"

[dependencies]
"ext/cbor" = "0.2"
P
SNDL_HOME=$R "$S" build > log 2>&1 || { cat log; exit 1; }
out/bin/app "$D/$FILE"
