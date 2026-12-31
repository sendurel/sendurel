#!/bin/sh
# ext/image/scripts/check-filters.sh [picture]
# Resizes, blurs, turns and adjusts a picture with
# ext/image, one with alpha made from it, and one of
# noise. Pillow resizes the same ones, and for the rest
# check_filters.py works out each pixel by its formula.
# Prints what is off by more than 3 of 255. Without a
# picture, one is drawn.
# Needs python3, numpy and Pillow. Run from the root;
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
cp ext/image/scripts/check_filters.sndl \
  "$T/src/app/main.sndl"
if [ -n "$1" ]; then P=$(realpath "$1"); fi
(cd "$T" && SNDL_HOME=$R "$S" build > log 2>&1) \
  || { cat "$T/log"; exit 1; }
python3 ext/image/scripts/check_filters.py "$T" $P
