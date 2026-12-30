#!/bin/sh
# std/compress/scripts/make-data.sh
# Makes the files under data/ that the tests of
# compress.zstd read, with the tool zstd, so that the
# tests show that this package reads what it writes.
# Needs zstd and python3. Run from std/compress. The
# files are committed; run it again only to change
# them.
set -e
D=$(pwd)/data
W=$(mktemp -d)
trap 'rm -rf "$W"' EXIT
rm -f "$D"/*
# the texts: `words` and `far` of tests/zstd.sndl make
# the same bytes
python3 - "$W" <<'PY'
import sys
names = ("the of and to in is that for it as was with be by on not he his "
         "but at are this have from or had an they which one").split()

def words(n):
    out, x = [], 12345
    for _ in range(n):
        x = (x * 1103515245 + 12345) & 0x7FFFFFFF
        out.append(names[(x >> 16) & (x >> 21) & 31 if (x >> 16) & (x >> 21) & 31 < 30 else 0])
    return " ".join(out).encode()

# the same text again and again, with a gap of zeros
# between that is longer than a block
def far():
    part = words(600)
    return b"".join(part + bytes(140000 + i) for i in range(4)) + part

w = sys.argv[1]
open(w + "/words", "wb").write(words(6000))
open(w + "/far", "wb").write(far())
PY
# one block, its literals in four streams, with a check
zstd -q -19 --check < "$W/words" > "$D/words.zst"
# blocks of 1 KiB, which use the tables of the block
# before, and neither a size nor a check
zstd -q -19 --zstd=wlog=10 --no-check < "$W/words" \
  > "$D/blocks.zst"
# matches from further back than a block
zstd -q -9 --check < "$W/far" > "$D/far.zst"
# bytes that do not pack are stored. 207 of them take
# every step of the check
head -c 300 "$D/words.zst" | tail -c 207 \
  | zstd -q --check > "$D/stored.zst"
ls -l "$D"
