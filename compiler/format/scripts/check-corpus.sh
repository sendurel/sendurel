#!/bin/sh
# compiler/format/scripts/check-corpus.sh
# Formats every source file of the repository that
# parses into a folder of its own, then formats
# the results again. It fails when the formatter
# refuses its own result (CHANGED) or when the
# second time changes something. The files of the
# repository are not touched. Run from the root of
# the repository, after building:
#   out/p9/sndl build -o out/format/main \
#     compiler/format/tools/main.sndl
M=${MAIN:-out/format/main}
D=out/format
rm -rf $D/one $D/two
mkdir -p $D/one $D/two
git ls-files '*.sndl' > $D/files
xargs -P 4 -n 100 "$M" $D/one < $D/files > $D/log1
find $D/one -name '*.sndl' | sort > $D/files2
xargs -P 4 -n 100 "$M" --flat $D/two < $D/files2 > $D/log2
grep -h -E 'CHANGED|UNREADABLE|UNWRITTEN' $D/log1 $D/log2
bad=$(grep -h -c -E 'CHANGED|UNREADABLE|UNWRITTEN' $D/log1)
again=$(diff -rq $D/one $D/two | tee /dev/stderr | wc -l)
same=0
for f in $(cat $D/files); do
  cmp -s "$f" "$D/one/$(echo "$f" | tr / %)" && same=$((same + 1))
done
echo "format: $(wc -l < $D/files2) of $(wc -l < $D/files) files" \
  "formatted, $same already in the layout, $bad changed," \
  "$again not stable"
[ "$bad" = 0 ] && [ "$again" = 0 ]
