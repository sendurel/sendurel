#!/bin/sh
# std/text/scripts/check-unicode.sh <folder>
# Checks std/text against the files that
# fetch-unicode.sh downloads: each line of
# NormalizationTest.txt in the four forms, that
# each other character stays as it is, and the
# category and the folding of each character. The
# cases of graphemes, words and sentences are in
# std/text/tests. Run from the root; MACHINE=path
# is the native compiler (out/p6/machine). It takes
# about a minute.
set -e
D=${1:?usage: check-unicode.sh <folder>}
O=out/unicode
mkdir -p $O
"${MACHINE:-out/p6/machine}" build -o $O/check \
  std/text/scripts/check_unicode.sndl
$O/check --print > $O/characters.txt &
$O/check "$D/NormalizationTest.txt"
wait $!
python3 std/text/scripts/check_characters.py "$D" $O/characters.txt
