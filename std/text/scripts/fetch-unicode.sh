#!/bin/sh
# std/text/scripts/fetch-unicode.sh <folder> [tag]
# Downloads the files of the Unicode Character
# Database that unicode_tables.py and
# check-unicode.sh read. They come from ICU's
# repository, which the Unicode Consortium keeps.
# The tag of ICU says the version of Unicode:
# release-79.1 has Unicode 18.0.
set -e
D=${1:?usage: fetch-unicode.sh <folder> [tag]}
TAG=${2:-release-79.1}
URL=https://raw.githubusercontent.com/unicode-org/icu/$TAG
mkdir -p "$D"
for f in UnicodeData CaseFolding ppucd NormalizationTest \
         DerivedNormalizationProps; do
  curl -sSf -o "$D/$f.txt" "$URL/icu4c/source/data/unidata/$f.txt"
done
for f in Grapheme Word Sentence; do
  curl -sSf -o "$D/${f}BreakTest.txt" \
    "$URL/icu4c/source/test/testdata/${f}BreakTest.txt"
done
curl -sSf -o "$D/LICENSE" "$URL/LICENSE"
