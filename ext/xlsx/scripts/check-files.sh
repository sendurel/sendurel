#!/bin/sh
# ext/xlsx/scripts/check-files.sh <folder>
# Compares ext/xlsx with other programs, both ways.
# Files that openpyxl, XlsxWriter and LibreOffice
# write are read here and by openpyxl, and must hold
# the same cells. Each is then written again by
# ext/xlsx, and openpyxl and LibreOffice must read
# the copy as they read the first one.
# Needs python3 with openpyxl and XlsxWriter, and
# soffice. The files stay in <folder>. Run from the
# root; SNDL=path is the tool (default out/p9/sndl).
set -e
D=${1:?usage: check-files.sh <folder>}
S=$(realpath "${SNDL:-out/p9/sndl}")
R=$(pwd)
mkdir -p "$D/app/src/app"
D=$(realpath "$D")
cp ext/xlsx/scripts/check_files.sndl "$D/app/src/app/main.sndl"
cat > "$D/app/package.toml" <<'P'
[package]
name    = "local/app"
version = "0.1.0"
kind    = "app"

[dependencies]
"ext/xlsx" = { version = "0.2", allow = ["Fs"] }
P
cd "$D/app"
SNDL_HOME=$R "$S" build > log 2>&1 || { cat log; exit 1; }
cd "$R"
python3 ext/xlsx/scripts/check_files.py "$D" "$D/app/out/bin/app"
