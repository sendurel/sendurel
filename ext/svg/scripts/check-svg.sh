#!/bin/sh
# ext/svg/scripts/check-svg.sh folder [count]
# Draws the SVG files of a folder with ext/svg, 128
# pixels wide, and compares them with resvg, which draws
# them four times as large. Prints the files where more
# than 2 of 100 pixels differ by more than 24 of 255,
# or one by more than 95, and what ext/svg says it
# leaves out. With a count, that many files are taken by
# chance.
# Needs python3, numpy, Pillow and resvg_py. Run from
# the root; SNDL=path is the tool (default out/p9/sndl).
set -e
S=$(realpath "${SNDL:-out/p9/sndl}")
R=$(pwd)
F=$(realpath "$1")
T=$(mktemp -d)
trap 'rm -rf "$T"' EXIT
mkdir -p "$T/src/app"
cat > "$T/package.toml" <<'P'
[package]
name    = "local/app"
version = "0.1.0"
kind    = "app"

[dependencies]
"ext/image" = "0.1"
"ext/svg" = "0.1"
P
cp ext/svg/scripts/check_svg.sndl \
  "$T/src/app/main.sndl"
(cd "$T" && SNDL_HOME=$R "$S" build -o "$T/app" \
  > log 2>&1) || { cat "$T/log"; exit 1; }
python3 ext/svg/scripts/check_svg.py "$T" "$F" \
  "${2:-0}"
