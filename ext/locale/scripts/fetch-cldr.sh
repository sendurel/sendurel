#!/bin/sh
# ext/locale/scripts/fetch-cldr.sh <folder> [cldr] [icu]
# Downloads into the folder what the tables are made
# from and what they are checked with, then builds ICU
# there, which takes some minutes:
#   json/   CLDR as JSON, from the npm registry
#   uca/    Unicode's test files for sorting
#   icu/    the source of ICU, built into inst/
# Needs curl, a C++ compiler and make. The releases
# are 49.1.0 of CLDR and 79.1 of ICU, whose data must
# be of the same CLDR but for its last number.
set -e
D=${1:?usage: fetch-cldr.sh <folder> [cldr] [icu]}
C=${2:-49.1.0}
I=${3:-79.1}
mkdir -p "$D/json" "$D/uca"
D=$(cd "$D" && pwd)
for p in core bcp47 dates-full localenames-full \
    misc-full numbers-full; do
  rm -rf "$D/json/$p"
  mkdir "$D/json/$p"
  curl -sSf "https://registry.npmjs.org/cldr-$p/-/cldr-$p-$C.tgz" \
    | tar xz -C "$D/json/$p" --strip-components=1
done
T=release-$(echo "${C%.0}" | tr . -)
RAW=https://raw.githubusercontent.com/unicode-org/cldr/$T
for f in NON_IGNORABLE_SHORT SHIFTED_SHORT; do
  curl -sSf -o "$D/uca/$f.txt" \
    "$RAW/common/uca/CollationTest_CLDR_$f.txt"
done
rm -rf "$D/icu" "$D/inst"
curl -sSfL "https://github.com/unicode-org/icu/releases/download/release-$I/icu4c-$I-sources.tgz" \
  | tar xz -C "$D"
cd "$D/icu/source"
./configure --disable-samples --disable-tests \
  --prefix="$D/inst" CXXFLAGS=-O2 > "$D/icu.log"
make -j4 >> "$D/icu.log" 2>&1
make install >> "$D/icu.log" 2>&1
