#!/bin/sh
# compiler/link/scripts/build-into.sh
#     <sndl> <out> <source>
# Builds a tool to a place that scripts share.
# Shards and lanes may build the same place at
# once, so each builds in a folder of its own
# beside it and moves the program there in one
# step: none reads a file half written.
mkdir -p "$(dirname "$2")" || exit 1
d=$(mktemp -d "$(dirname "$2")/.build.XXXXXX") || exit 1
trap 'rm -rf "$d"' EXIT
"$1" build -o "$d/$(basename "$2")" "$3" > /dev/null &&
  mv -f "$d/$(basename "$2")" "$2"
