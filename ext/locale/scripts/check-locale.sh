#!/bin/sh
# ext/locale/scripts/check-locale.sh <folder>
# Compares ext/locale with ICU and with Unicode's test
# files, after fetch-cldr.sh and make-tables.sh with
# the same folder. Run from the root; SNDL=path is
# the tool (default out/p9/sndl). It takes a minute on
# four processors. $D/differ.txt has each case that
# ICU writes in another way; the README says which
# are expected.
set -e
D=$(realpath "${1:?usage: check-locale.sh <folder>}")
S=$(realpath "${SNDL:-out/p9/sndl}")
R=$(pwd)
P=$R/ext/locale
T=$(mktemp -d)
trap 'rm -rf "$T"' EXIT

python3 -I - "$D/json" > "$D/tags" <<'P'
import json, sys
levels = json.load(open(sys.argv[1] + "/core/coverageLevels.json"))
for tag, level in sorted(levels["effectiveCoverageLevels"].items()):
    if level in ("modern", "moderate") and tag != "und":
        print(tag)
P
g++ -std=c++17 -O1 -I"$D/inst/include" -o "$D/cases" \
  "$P/scripts/icu_cases.cpp" -L"$D/inst/lib" \
  -licui18n -licuuc -licudata
LD_LIBRARY_PATH=$D/inst/lib "$D/cases" "$D/tags" \
  > "$D/cases.txt"
LD_LIBRARY_PATH=$D/icu/source/lib "$D/export" \
  "$D/icu/source/data/in/coll/ucadata-implicithan.icu" \
  -cases 300 \
  $(ls "$P/data/languages" | sed 's/\.txt$//') \
  fr-CA kk-Arab fa-AF de-AT zh-Hant sr-Latn \
  > "$D/order.txt"

build() {
  mkdir -p "$T/$1/src/app"
  cat > "$T/$1/package.toml" <<'Q'
[package]
name    = "local/app"
version = "0.1.0"
kind    = "app"

[dependencies]
"ext/locale" = "0.1"
"std/fs" = "0.1"
"std/time" = "0.1"
Q
  cp "$P/scripts/$1.sndl" "$T/$1/src/app/main.sndl"
  (cd "$T/$1"
   SNDL_HOME=$R "$S" build > log 2>&1 || { cat log; exit 1; })
}
build check_locale
build check_sorting

# a quarter of the locales in each of four processes
cd "$T"
awk -F'\t' '$2 != l { l = $2; n++ }
  { print > "cases" n % 4 }' "$D/cases.txt"
awk '/^L / && $2 != l { l = $2; n++ }
  { print > "order" n % 4 }' "$D/order.txt"
for i in 0 1 2 3; do
  check_locale/out/bin/app cases$i > locale$i &
done
wait
grep -hv '^=' locale? > "$D/differ.txt" || true
grep -h '^=' locale? | awk '{ n[$2] += $3; d[$2] += $4 }
  END { for (k in n) print k, n[k] " cases,", d[k], "differ" }' \
  | sort
for i in 0 1 2 3; do
  check_sorting/out/bin/app icu order$i &
done
wait
check_sorting/out/bin/app uca "$D/uca/NON_IGNORABLE_SHORT.txt"
check_sorting/out/bin/app uca "$D/uca/SHIFTED_SHORT.txt" signs
