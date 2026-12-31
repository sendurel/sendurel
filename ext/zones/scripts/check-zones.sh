#!/bin/sh
# ext/zones/scripts/check-zones.sh <folder>
# Compares ext/zones with Python's zoneinfo, for
# each zone that fetch-zones.sh compiled in the
# folder, around each change of its clocks. Run from
# the root; SNDL=path is the tool (default
# out/p9/sndl).
set -e
D=$(realpath "${1:?usage: check-zones.sh <folder>}")
S=$(realpath "${SNDL:-out/p9/sndl}")
R=$(pwd)
T=$(mktemp -d)
trap 'rm -rf "$T"' EXIT
python3 ext/zones/scripts/zone_cases.py "$D"
mkdir -p "$T/src/app"
cat > "$T/package.toml" <<'P'
[package]
name    = "local/app"
version = "0.1.0"
kind    = "app"

[dependencies]
"ext/zones" = "0.2"
P
cp ext/zones/scripts/check_zones.sndl "$T/src/app/main.sndl"
cd "$T"
SNDL_HOME=$R "$S" build > log 2>&1 || { cat log; exit 1; }
out/bin/app "$D/cases.tsv"
