#!/usr/bin/env python3
# std/http/scripts/compare.py [--seed n] [--count n]
# Compares how this package reads requests with three
# other readers: h11 (Python), net/http (Go) and llhttp
# (Node). It writes requests by a seed, some right and
# most damaged, gives the same bytes to each reader,
# and counts where they differ.
#
# What must not happen: two readers take one request
# and find different bodies, or a different number of
# bytes after it. That is how a request is smuggled.
# A request that this package takes and another
# refuses is printed too, to be looked at.
#
# Needs SNDL (the tool), and whichever of python3 with
# h11, go and node are there. Run from the root.
import argparse
import os
import random
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))

GOOD = [
    b"GET / HTTP/1.1\r\nHost: x\r\n\r\n",
    b"GET /a/b?c=d HTTP/1.1\r\nHost: x.test:8080\r\nAccept: */*\r\n\r\n",
    b"POST /p HTTP/1.1\r\nHost: x\r\nContent-Length: 5\r\n\r\nhello",
    b"POST /p HTTP/1.1\r\nHost: x\r\nContent-Length: 0\r\n\r\n",
    b"PUT /p HTTP/1.1\r\nHost: x\r\nTransfer-Encoding: chunked\r\n\r\n"
    b"5\r\nhello\r\n6\r\n world\r\n0\r\n\r\n",
    b"POST /p HTTP/1.1\r\nHost: x\r\nTransfer-Encoding: chunked\r\n\r\n"
    b"3;a=b\r\nabc\r\n0\r\nT: 1\r\n\r\n",
    b"POST /p HTTP/1.1\r\nHost: x\r\nContent-Length: 3\r\n\r\nabc"
    b"GET /next HTTP/1.1\r\nHost: x\r\n\r\n",
    b"GET / HTTP/1.0\r\n\r\n",
    b"DELETE /x HTTP/1.1\r\nHost: x\r\nConnection: close\r\n\r\n",
    b"OPTIONS * HTTP/1.1\r\nHost: x\r\n\r\n",
]

# pieces that the known attacks are made of
SPICE = [
    b"\r", b"\n", b"\r\n", b" ", b"\t", b"\x00", b"\x0b", b"\x0c", b"\x7f",
    b"\xa0", b"\xff", b":", b";", b",", b"0", b"1", b"5", b"f", b"F", b"+",
    b"-", b"0x", b"Content-Length: 3\r\n", b"Content-Length: 0\r\n",
    b"Content-Length: 5\r\n", b"Transfer-Encoding: chunked\r\n",
    b"Transfer-Encoding: identity\r\n", b"Transfer-Encoding: gzip, chunked\r\n",
    b"Transfer-Encoding: chunked, identity\r\n", b" chunked", b"chunked",
    b"Transfer-Encoding:\tchunked\r\n", b"Transfer-Encoding : chunked\r\n",
    b"Transfer_Encoding: chunked\r\n", b"Content-Length : 5\r\n",
    b" Content-Length: 5\r\n", b"Host: y\r\n", b"\r\n\r\n", b"0\r\n\r\n",
    b"HTTP/1.0", b"HTTP/1.1", b"HTTP/2.0", b"X: y\r\n z\r\n", b"x",
]


def damaged(rng):
    b = bytearray(rng.choice(GOOD))
    for _ in range(rng.randint(0, 3)):
        at = rng.randint(0, len(b))
        kind = rng.randint(0, 4)
        piece = rng.choice(SPICE)
        if kind == 0:
            b[at:at] = piece
        elif kind == 1:
            del b[at:at + rng.randint(1, 3)]
        elif kind == 2:
            b[at:at + len(piece)] = piece
        elif kind == 3:
            del b[at:]
        else:
            # after a line break, where a header starts
            breaks = [i + 2 for i in range(len(b) - 1) if b[i:i + 2] == b"\r\n"]
            if breaks:
                at = rng.choice(breaks)
                b[at:at] = piece
    return bytes(b)


def ours(cases, sndl):
    with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False) as f:
        f.write("\n".join(c.hex() for c in cases) + "\n")
    try:
        out = subprocess.run([sndl, "run", os.path.join(HERE, "verdict.sndl"), "--", f.name],
                             capture_output=True, text=True, check=True).stdout
    finally:
        os.unlink(f.name)
    return out.split("\n")[:len(cases)]


def h11_says(cases):
    try:
        import h11
    except ImportError:
        return None
    out = []
    for c in cases:
        conn = h11.Connection(h11.SERVER, max_incomplete_event_size=16384)
        head = None
        body = b""
        try:
            conn.receive_data(c)
            conn.receive_data(b"")
            while True:
                e = conn.next_event()
                if isinstance(e, h11.Request):
                    head = e
                elif isinstance(e, h11.Data):
                    body += bytes(e.data)
                elif isinstance(e, h11.EndOfMessage):
                    rest = len(conn.trailing_data[0])
                    out.append("200 %s %s %s %d" % (head.method.decode(),
                               bytes(head.target).hex(), body.hex(), rest))
                    break
                else:
                    out.append("400")
                    break
        except h11.ProtocolError:
            out.append("400")
    return out


def tool_says(cases, command, cwd=None):
    try:
        out = subprocess.run(command, input="\n".join(c.hex() for c in cases) + "\n",
                             capture_output=True, text=True, cwd=cwd)
    except FileNotFoundError:
        return None
    if out.returncode != 0:
        sys.stderr.write(out.stderr[-2000:])
        return None
    return out.stdout.split("\n")[:len(cases)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--count", type=int, default=20000)
    ap.add_argument("--show", type=int, default=8)
    a = ap.parse_args()
    rng = random.Random(a.seed)
    cases = list(GOOD) + [damaged(rng) for _ in range(a.count)]
    sndl = os.environ.get("SNDL", "out/ci/sndl")
    mine = ours(cases, sndl)
    took = sum(1 for m in mine if m.startswith("200"))
    print("compare: %d requests, seed %d; this package takes %d" % (len(cases), a.seed, took))
    for k in range(len(GOOD)):
        if not mine[k].startswith("200"):
            print("compare: a right request is refused: %r -> %s" % (cases[k], mine[k]))
            return 1
    others = [("h11", h11_says(cases)),
              ("go", tool_says(cases, ["go", "run", os.path.join(HERE, "verdict.go")])),
              ("node", tool_says(cases, ["node", os.path.join(HERE, "verdict.js")]))]
    bad = 0
    for name, theirs in others:
        if theirs is None:
            print("compare: %s is not here" % name)
            continue
        two_ends, we_take, they_take, both = [], [], 0, 0
        for c, m, t in zip(cases, mine, theirs):
            mo, to = m.startswith("200"), t.startswith("200")
            if mo and to:
                both += 1
                x, y = m.split(" "), t.split(" ")
                same = x[3] == y[3] and (y[4] == "-" or x[4] == y[4])
                if not same:
                    two_ends.append((c, m, t))
            elif mo:
                we_take.append((c, m, t))
            elif to:
                they_take += 1
        print("compare: %s: both take %d, only it takes %d, only this package takes %d, "
              "two ends %d" % (name, both, they_take, len(we_take), len(two_ends)))
        for c, m, t in two_ends[:a.show]:
            print("  TWO ENDS %r\n    here: %s\n    %s: %s" % (c, m, name, t))
        for c, m, t in we_take[:a.show]:
            print("  only here %r" % c)
        bad += len(two_ends)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
