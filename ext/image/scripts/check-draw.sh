#!/bin/sh
# ext/image/scripts/check-draw.sh [count] [seed]
# Draws random shapes, lines and gradients with ext/image
# and compares them with what Skia draws, by default 200
# from seed 1. A few that differ are no fault: Skia draws
# a line wrong in a bend that is narrower than the line,
# and at a corner near the miter limit both are right.
# Needs python3, numpy and skia-python. Run from the root;
# SNDL=path is the tool (default out/p9/sndl).
set -e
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
"ext/image" = "0.2"
P
cp ext/image/scripts/check_draw.sndl "$T/src/app/main.sndl"
python3 ext/image/scripts/make_draw.py scenes \
  "${1:-200}" "${2:-1}" "$T"
cd "$T"
SNDL_HOME=$R "$S" build > log 2>&1 || { cat log; exit 1; }
out/bin/app drawings.txt ours.bin
cd "$R"
python3 ext/image/scripts/make_draw.py compare "$T"
