#!/bin/bash
# compiler/x64/scripts/check-encode.sh
# Checks sndl.x64 against llvm-mc. Run from
# the root of the repository. It builds the
# tool of the library with the sndl tool (SNDL,
# out/p9/sndl) and then:
# - encodes a corpus made from every form of
#   the table, and wants llvm-mc to print the
#   same text and the same bytes for each
#   instruction (a field of a relocation is
#   zero in both);
# - wants the disassembler to read the bytes
#   back as llvm-mc --disassemble does, and
#   the form it reads to give the same bytes;
# - reads the text of the corpus again, and wants
#   the same bytes;
# - assembles whole functions with labels,
#   alignment and relocations, and wants the
#   bytes and relocations of llvm-mc's object.
S=${SNDL:-out/p9/sndl}
M=${X64_TOOL:-out/p6/x64}
MC="llvm-mc --x86-asm-syntax=intel -output-asm-variant=1"
# llvm-mc prints the prefix `lock` as a word
# of its own, with two tabs after it, and its
# disassembler on a line of its own
LOCK='s/^lock\t\t\([a-z]*\)\t/lock \1 /'
tmp=$(mktemp -d)
mkdir -p out/p6
if [ -z "$X64_TOOL" ]; then
  "$S" build -o "$M" compiler/x64/tools/main.sndl \
    > /dev/null || exit 2
fi
# llvm-mc writes the number of a comparison into the
# name: `cmpleps a, b` is `cmpps a, b, 2`
i=0
for c in eq lt le unord neq nlt nle ord; do
  echo "s/^cmp$c(ps|pd) ([^\t]*[^ \t])/cmp\\1 \\2, $i/"
  i=$((i + 1))
done > "$tmp/alias"
"$M" corpus > "$tmp/corpus" || exit 2
n=$(wc -l < "$tmp/corpus")
cut -f1 "$tmp/corpus" > "$tmp/in.s"
$MC -show-encoding "$tmp/in.s" 2> "$tmp/mc.err" |
  grep 'encoding:' |
  sed -e 's/^\t//' -e "$LOCK" -e 's/\t/ /' \
    -e 's/ *# encoding: /\t/' -e 's/A/0x00/g' |
  sed -E -f "$tmp/alias" > "$tmp/mc"
# llvm-mc's text and bytes against ours
cut -f1,2 "$tmp/corpus" > "$tmp/ours"
if [ "$(wc -l < "$tmp/mc")" -ne "$n" ]; then
  echo "FAIL llvm-mc read $(wc -l < "$tmp/mc") of $n"
  head -5 "$tmp/mc.err"
fi
paste "$tmp/ours" "$tmp/mc" | awk -F'\t' '
  { if ($2 == $4) bytes++; else { badb++;
      if (badb <= 20) print "BYTES " $1 " ours " $2 " llvm " $4 }
    if ($1 == $3) text++; else { badt++;
      if (badt <= 20) print "TEXT  ours " $1 " llvm " $3 } }
  END { printf "encode: %d same bytes, %d different; " \
    "%d same text, %d different\n", bytes, badb, text, badt
    exit (badb + badt > 0) }'
e1=$?
# the disassembler against llvm-mc's
cut -f2 "$tmp/corpus" | tr -d '[]' | tr ',' ' ' \
  > "$tmp/hex"
$MC --disassemble "$tmp/hex" 2> "$tmp/dis.err" |
  grep -v '^\s*\.text' | sed -e '/^\tlock$/{N;s/\n\t/ /;}' \
  -e 's/^\t//' -e 's/\t/ /' \
  -e 's/ *#.*$//' | sed -E -f "$tmp/alias" > "$tmp/mcdis"
cut -f3,4 "$tmp/corpus" > "$tmp/ourdis"
paste "$tmp/ourdis" "$tmp/mcdis" | awk -F'\t' '
  { if ($2 == "ok") back++; else { badr++;
      if (badr <= 20) print "BACK " $1 " " $2 }
    if ($1 == $3) same++; else { bad++;
      if (bad <= 20) print "DIS   ours " $1 " llvm " $3 } }
  END { printf "disassemble: %d same, %d different; " \
    "read back %d, failed %d\n", same, bad, back, badr
    exit (bad + badr > 0) }'
e2=$?
# the text read again
"$M" parse > "$tmp/parse" || exit 2
tail -1 "$tmp/parse"
[ "$(wc -l < "$tmp/parse")" -eq 1 ] || { head -20 "$tmp/parse"; e2=1; }
# whole functions
e3=0
for f in small rand1 rand2 rand3 rand42; do
  "$M" asm $f > "$tmp/$f.s" &&
    llvm-mc -filetype=obj --x86-asm-syntax=intel \
      -o "$tmp/$f.o" "$tmp/$f.s" || { e3=1; continue; }
  llvm-objcopy -O binary --only-section=.text \
    "$tmp/$f.o" "$tmp/$f.bin"
  want="bytes $(od -An -v -tx1 "$tmp/$f.bin" |
    tr -d ' \n')"
  llvm-readelf -r --wide "$tmp/$f.o" | awk '
    function hex(s,  i, v) { v = 0
      for (i = 1; i <= length(s); i++)
        v = v * 16 + index("0123456789abcdef",
          substr(s, i, 1)) - 1
      return v }
    $3 ~ /^R_X86_64/ {
      a = hex($7); if ($6 == "-") a = -a
      printf "reloc %d %s %s %d\n", hex($1), $3, $5, a }' \
    > "$tmp/$f.want"
  "$M" bytes $f > "$tmp/$f.got"
  if [ "$(head -1 "$tmp/$f.got")" = "$want" ] &&
     diff <(tail -n +2 "$tmp/$f.got") "$tmp/$f.want" \
       > /dev/null; then
    echo "function $f: same bytes ($(( (${#want} - 6) / 2 ))) and" \
      "relocations ($(wc -l < "$tmp/$f.want"))"
  else
    echo "FAIL function $f"
    e3=1
  fi
done
rm -rf "$tmp"
[ $e1 -eq 0 ] && [ $e2 -eq 0 ] && [ $e3 -eq 0 ]
