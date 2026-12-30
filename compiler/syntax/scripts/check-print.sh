#!/bin/sh
# compiler/syntax/scripts/check-print.sh
# Prints every file of the corpus back from the
# lossless tree of sndl.syntax and compares it with
# the file, byte for byte; then the same with
# --fragment over the samples of tests/. Run from
# the root of the repository, after building:
#   out/p9/sndl build -o out/p1/syntax \
#     compiler/syntax/tools/main.sndl
M=${MAIN:-out/p1/syntax}
same=0; diff=0; crash=0; fsame=0
tmp=$(mktemp)
check() {
  "$M" print $1 "$2" > "$tmp" 2>/dev/null
  code=$?
  if [ $code -gt 1 ]; then
    crash=$((crash + 1)); echo "CRASH $code $1 $2"
  elif cmp -s "$tmp" "$2"; then
    same=$((same + 1))
  else
    diff=$((diff + 1)); echo "DIFFERENT $1 $2"
  fi
}
for f in $(find tests std compiler cli design \
    -name '*.sndl' | sort); do
  check "" "$f"
done
files=$((same + diff + crash)); fsame=$same
for f in $(find tests -path '*/samples/*' -name '*.sndl' | sort); do
  check --fragment "$f"
done
rm -f "$tmp"
echo "print: $same same ($fsame of $files files," \
  "$((same - fsame)) fragments), $diff different, $crash crashed"
[ $diff = 0 ] && [ $crash = 0 ]
