#!/bin/sh
# std/markdown/scripts/check-spec.sh <folder>
# Runs the examples of CommonMark and of GitHub's
# Markdown, from the texts that fetch.sh downloads.
# Run from the root; SNDL=path is the tool (default
# out/p9/sndl), and SHOW=1 prints what differs.
set -e
D=$(realpath "${1:?usage: check-spec.sh <folder>}")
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
"std/markdown" = "0.1"
P
cp std/markdown/scripts/check_spec.sndl "$T/src/app/main.sndl"
cd "$T"
SNDL_HOME=$R "$S" build > log 2>&1 || { cat log; exit 1; }
run() {
  echo "$1 as $2:"
  out/bin/app "$D/$1" "$2" ${SHOW:+show}
}
run commonmark.txt CommonMark
run github.txt CommonMark
run github.txt GitHub
run github-more.txt GitHub
