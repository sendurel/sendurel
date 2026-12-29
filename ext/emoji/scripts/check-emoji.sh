#!/bin/sh
# ext/emoji/scripts/check-emoji.sh <folder>
# Checks ext/emoji against each line of the
# emoji-test.txt that fetch-emoji.sh downloads:
# the name, the version and the form to write, for
# each way an emoji is written. Run from the root;
# SNDL=path is the tool (default out/p9/sndl).
set -e
D=$(realpath "${1:?usage: check-emoji.sh <folder>}")
S=$(realpath "${SNDL:-out/p9/sndl}")
R=$(pwd)
T=$(mktemp -d)
trap 'rm -rf "$T"' EXIT
mkdir -p "$T/src/app"
cat > "$T/package.toml" <<'P'
[package]
name    = "local/app"
version = "0.1.0"
kind    = "app"

[dependencies]
"ext/emoji" = "0.1"
P
cp ext/emoji/scripts/check_emoji.sndl "$T/src/app/main.sndl"
cd "$T"
SNDL_HOME=$R "$S" build > log 2>&1 || { cat log; exit 1; }
out/bin/app "$D/emoji-test.txt"
