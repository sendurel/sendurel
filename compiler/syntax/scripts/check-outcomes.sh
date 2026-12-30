#!/bin/sh
# compiler/syntax/scripts/check-outcomes.sh
#   [--accept]
# Dumps the typed tree of each of the samples of tests/
# with sndl.syntax (MAIN, out/p1/syntax), and
# compares the dumps with the kept ones, under
# compiler/syntax/tests/outcomes/. The samples hold
# every construct. --accept writes the dumps as the
# kept ones. Exits with 1 on a difference. Run from
# the root, after
#   out/p9/sndl build -o out/p1/syntax \
#     compiler/syntax/tools/main.sndl
M=${MAIN:-out/p1/syntax}
K=compiler/syntax/tests/outcomes
accept=0; [ "$1" = --accept ] && accept=1
[ -x "$M" ] || { echo "check-outcomes: no $M"; exit 2; }
new=$(mktemp -d)
bad=0; n=0
for f in $(find tests -path '*/samples/*' -name '*.sndl' | sort); do
  name=$(echo "${f#*/samples/}" | sed 's#/#_#g; s#sndl$#ast#')
  "$M" ast "$f" > "$new/$name" 2> "$new/err"
  code=$?
  n=$((n + 1))
  if [ $code != 0 ]; then
    echo "EXIT $code $f"; head -3 "$new/err"; bad=$((bad + 1))
  fi
done
rm -f "$new/err"
if [ $accept = 1 ]; then
  rm -rf "$K"; mkdir -p "$K"; cp "$new"/* "$K"/
  echo "written: $K"
elif ! diff -r "$K" "$new" > "$new.diff"; then
  grep -c '^diff\|^Only' "$new.diff" | sed 's/$/ dumps differ:/'
  head -20 "$new.diff"
  bad=$((bad + 1))
fi
rm -rf "$new" "$new.diff"
echo "syntax outcomes: $n files, $bad problems"
[ $bad = 0 ]
