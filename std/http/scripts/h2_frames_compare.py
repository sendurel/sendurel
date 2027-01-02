#!/usr/bin/env python3
# std/http/scripts/h2_frames_compare.py [rounds]
# Compares the frames of this package with the
# `hyperframe` package of Python (pip install h2):
#   1. frames that Python writes are read here and
#      written back as the same bytes,
#   2. damaged frames: whether each of the two reads or
#      refuses them.
# hyperframe does not look at the values of settings, at
# filling that is not zero or at a stream that depends on
# itself, so those differences are counted apart. Ends
# with 1 when a frame came back changed. Run from the
# root; SNDL names the tool.
import os
import random
import subprocess
import sys
import tempfile

from hyperframe import frame as hf

HERE = os.path.dirname(os.path.abspath(__file__))


def ours(cases):
    sndl = os.environ.get("SNDL", "out/ci/sndl")
    with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False) as f:
        f.write("\n".join(c.hex() for c in cases) + "\n")
    try:
        out = subprocess.run([sndl, "run", os.path.join(HERE, "h2_lines.sndl"), "--", f.name],
                             capture_output=True, text=True, check=True).stdout
    finally:
        os.unlink(f.name)
    return out.split("\n")[:len(cases)]


def a_frame(rng):
    s = rng.randrange(1, 1000)
    data = bytes(rng.randrange(256) for _ in range(rng.randrange(40)))
    k = rng.randrange(10)
    if k == 0:
        f = hf.DataFrame(s, data)
        if rng.randrange(2):
            f.flags.add("END_STREAM")
    elif k == 1:
        f = hf.HeadersFrame(s, data)
        for flag in ("END_STREAM", "END_HEADERS"):
            if rng.randrange(2):
                f.flags.add(flag)
        if rng.randrange(2):
            f.flags.add("PRIORITY")
            f.depends_on, f.stream_weight, f.exclusive = s + 1, rng.randrange(256), bool(rng.randrange(2))
    elif k == 2:
        f = hf.PriorityFrame(s, depends_on=s + 1, stream_weight=rng.randrange(256), exclusive=bool(rng.randrange(2)))
    elif k == 3:
        f = hf.RstStreamFrame(s, error_code=rng.randrange(20))
    elif k == 4:
        f = hf.SettingsFrame(0, settings={rng.choice([1, 3, 4, 6, 9]): rng.randrange(2)})
    elif k == 5:
        f = hf.PushPromiseFrame(s, promised_stream_id=2 * s, data=data)
        if rng.randrange(2):
            f.flags.add("END_HEADERS")
    elif k == 6:
        f = hf.PingFrame(0, opaque_data=data[:8].ljust(8, b"\0"))
        if rng.randrange(2):
            f.flags.add("ACK")
    elif k == 7:
        f = hf.GoAwayFrame(0, last_stream_id=s, error_code=rng.randrange(20), additional_data=data[:10])
    elif k == 8:
        f = hf.WindowUpdateFrame(rng.choice([0, s]), window_increment=rng.randrange(1, 1 << 31))
    else:
        f = hf.ContinuationFrame(s, data)
        if rng.randrange(2):
            f.flags.add("END_HEADERS")
    return f.serialize()


def theirs(b):
    try:
        f, length = hf.Frame.parse_frame_header(memoryview(b[:9]), strict=False)
        if len(b) != 9 + length:
            return "short" if len(b) < 9 + length else "long"
        f.parse_body(memoryview(b[9:]))
        return "ok"
    except Exception:
        return "bad"


def main():
    rounds = int(sys.argv[1]) if len(sys.argv) > 1 else 2000
    rng = random.Random(9113)
    frames = [a_frame(rng) for _ in range(rounds)]
    wrong = 0
    for b, g in zip(frames, ours(frames)):
        if g != "ok " + b.hex():
            wrong += 1
            print("changed:", b.hex(), g)
    cases = []
    for _ in range(rounds):
        b = bytearray(a_frame(rng))
        at = rng.randrange(len(b))
        kind = rng.randrange(3)
        if kind == 0:
            b[at] = rng.randrange(256)
        elif kind == 1 and len(b) > 9:
            at = rng.randrange(9, len(b))
            del b[at]
            b[0:3] = (len(b) - 9).to_bytes(3, "big")
        else:
            b.insert(rng.randrange(9, len(b) + 1), rng.randrange(256))
            b[0:3] = (len(b) - 9).to_bytes(3, "big")
        cases.append(bytes(b))
    here_only, there_only, same = 0, 0, 0
    for c, g in zip(cases, ours(cases)):
        t = theirs(c)
        mine = g.split(" ")[0]
        mine = "ok" if mine == "ok" else "short" if mine == "short" else "bad"
        if t == "long":
            continue
        if mine == t:
            same += 1
        elif mine == "bad" and t == "ok":
            here_only += 1
            print("refused here only:", c.hex(), g)
        else:
            there_only += 1
            print("refused there only:", c.hex(), g, t)
    print("%d frames, %d came back changed; %d damaged frames judged alike, %d refused here only, "
          "%d refused by hyperframe only" % (rounds, wrong, same, here_only, there_only))
    sys.exit(1 if wrong else 0)


main()
