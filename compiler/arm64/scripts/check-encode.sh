#!/bin/bash
# compiler/arm64/scripts/check-encode.sh
# Checks sndl.arm64 against llvm-mc. Run from
# the root of the repository. It builds the
# tool of the library with the sndl tool (SNDL,
# out/p9/sndl) and then:
# - writes the text of a corpus made from every
#   form of the table, and wants llvm-mc to
#   assemble each line to the same word;
# - reads the text of the corpus again, and wants
#   the same words;
# - assembles a function with labels, branches
#   and alignment, and wants llvm-mc's words.
S=${SNDL:-out/p9/sndl}
M=${ARM64_TOOL:-out/p10/arm64}
MC="llvm-mc -triple=aarch64-linux-gnu -filetype=obj
  -mattr=+crc,+aes,+sha2,+sha3,+pauth"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
mkdir -p out/p10
if [ -z "$ARM64_TOOL" ]; then
  "$S" build -o "$M" compiler/arm64/tools/main.sndl \
    > /dev/null || exit 2
fi
words() {
  $MC -o "$tmp/o" "$1" 2> "$tmp/err" || {
    grep error "$tmp/err" | sort | uniq -c | head -20
    grep -A1 error "$tmp/err" | head -40
    echo "FAIL llvm-mc does not read the text"; return 1; }
  llvm-objcopy -O binary --only-section=.text "$tmp/o" "$tmp/bin"
  od -An -v -tx4 -w4 "$tmp/bin" | tr -d ' '
}
"$M" corpus > "$tmp/corpus" || exit 2
cut -f1 "$tmp/corpus" > "$tmp/in.s"
words "$tmp/in.s" > "$tmp/want" || { cat "$tmp/want"; exit 1; }
paste "$tmp/corpus" "$tmp/want" | awk -F'\t' '
  { if ($2 == $3) same++; else { bad++;
      if (bad <= 20) print "WORD " $1 " ours " $2 " llvm " $3 } }
  END { printf "encode: %d same words, %d different\n", same, bad
    exit (bad > 0) }' || exit 1
"$M" parse > "$tmp/parse" || exit 2
tail -1 "$tmp/parse"
[ "$(wc -l < "$tmp/parse")" -eq 1 ] || { head -20 "$tmp/parse"; exit 1; }
"$M" asm > "$tmp/f.s" && "$M" words > "$tmp/ours" || exit 1
words "$tmp/f.s" > "$tmp/want" || { cat "$tmp/want"; exit 1; }
cmp -s "$tmp/ours" "$tmp/want" || {
  diff "$tmp/ours" "$tmp/want" | head; echo "FAIL the function"; exit 1; }
echo "function: same words ($(wc -l < "$tmp/ours"))"
