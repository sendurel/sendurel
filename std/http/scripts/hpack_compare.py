#!/usr/bin/env python3
# std/http/scripts/hpack_compare.py [rounds]
# Compares the header coding of this package with the
# `hpack` package of Python (pip install hpack):
#   1. lists that Python writes are read here,
#   2. lists written here are read by Python,
#   3. random and damaged blocks: whether each of the
#      two reads or refuses them.
# Prints what differs, and ends with 1 when a list came
# back changed. Run from the root; SNDL names the tool.
import os
import random
import subprocess
import sys
import tempfile

import hpack

HERE = os.path.dirname(os.path.abspath(__file__))
NAMES = [b":method", b":path", b"accept", b"cookie", b"x-trace", b"content-type", b"x" * 40]


def word(b):
    return b.hex() if b else "-"


def unword(w):
    return b"" if w == "-" else bytes.fromhex(w)


def ours(lines):
    sndl = os.environ.get("SNDL", "out/ci/sndl")
    with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False) as f:
        f.write("\n".join(lines) + "\n")
    try:
        out = subprocess.run([sndl, "run", os.path.join(HERE, "hpack_lines.sndl"), "--", f.name],
                             capture_output=True, text=True, check=True).stdout
    finally:
        os.unlink(f.name)
    return out.split("\n")[:len(lines)]


def a_list(rng):
    out = []
    for _ in range(rng.randrange(8)):
        name = rng.choice(NAMES) if rng.randrange(6) else bytes(rng.randrange(97, 123) for _ in range(rng.randrange(1, 9)))
        if rng.randrange(3) == 0:
            value = rng.choice([b"", b"GET", b"/", b"text/html", b"same"])
        else:
            value = bytes(rng.randrange(256) for _ in range(rng.randrange(60)))
        out.append((name, value))
    return out


def pairs(answer):
    w = answer.split(" ")
    if w[0] != "ok":
        return None
    return [(unword(w[k]), unword(w[k + 1])) for k in range(1, len(w) - 1, 2)]


def main():
    rounds = int(sys.argv[1]) if len(sys.argv) > 1 else 500
    rng = random.Random(9113)
    wrong = 0

    # 1. Python writes, this package reads
    enc = hpack.Encoder()
    lists = [a_list(rng) for _ in range(rounds)]
    blocks = [enc.encode(l, huffman=bool(rng.randrange(2))) for l in lists]
    got = ours(["d " + word(b) for b in blocks])
    for l, g in zip(lists, got):
        if pairs(g) != l:
            wrong += 1
            print("read differently:", l, g)

    # 2. this package writes, Python reads
    lists = [a_list(rng) for _ in range(rounds)]
    got = ours(["e " + " ".join(word(n) + " " + word(v) for n, v in l) if l else "e" for l in lists])
    dec = hpack.Decoder(max_header_list_size=1 << 20)
    for l, g in zip(lists, got):
        back = [(bytes(n), bytes(v)) for n, v in dec.decode(unword(g), raw=True)]
        if back != l:
            wrong += 1
            print("written differently:", l, g)

    # 3. damaged blocks, each with a new decoder
    cases = []
    for _ in range(rounds):
        b = bytearray(hpack.Encoder().encode(a_list(rng) + [(b"k", b"v")], huffman=bool(rng.randrange(2))))
        for _ in range(rng.randrange(1, 4)):
            kind = rng.randrange(3)
            at = rng.randrange(len(b) + 1)
            if at == len(b):
                b.append(rng.randrange(256))
                continue
            if kind == 0:
                b[at] = rng.randrange(256)
            elif kind == 1:
                del b[at:]
            else:
                b[at:at] = bytes([rng.randrange(256)])
        cases.append(bytes(b))
    got = ours(["n " + word(c) for c in cases])
    differ = 0
    for c, g in zip(cases, got):
        try:
            theirs = [(bytes(n), bytes(v)) for n, v in
                      hpack.Decoder(max_header_list_size=1 << 20).decode(c, raw=True)]
        except Exception:
            theirs = None
        mine = pairs(g)
        if mine != theirs:
            differ += 1
            print("damaged %s: here %s, python %s" % (c.hex(), "refused" if mine is None else "read",
                                                       "refused" if theirs is None else "read"
                                                       if mine is None else "read as something else"))
    print("hpack %s: %d lists each way, %d came back changed; %d damaged blocks, %d judged differently"
          % (hpack.__version__, rounds, wrong, rounds, differ))
    sys.exit(1 if wrong else 0)


main()
