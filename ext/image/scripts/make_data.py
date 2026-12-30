#!/usr/bin/env python3
"""ext/image/scripts/make_data.py

Writes data/png.bin, the PNG files that the tests of
ext/image read, each with the pixels it stands for.
The files are written here byte by byte, or by Pillow,
and never by ext/image, so the tests show that it
reads what others write. Needs Pillow and ImageMagick,
which check it. Run from the root. The result is
committed; run it again only to change it.

The file is a row of cases:
  1 byte, the size of the name; the name
  4 bytes, the size of the PNG file; the PNG file
  the pixels, 4 bytes each: red, green, blue, alpha
"""
import io
import random
import struct
import subprocess
import zlib

from PIL import Image

OUT = "ext/image/data/png.bin"
W, H = 11, 9
PASSES = [(0, 0, 8, 8), (4, 0, 8, 8), (0, 4, 4, 8),
          (2, 0, 4, 4), (0, 2, 2, 4), (1, 0, 2, 2),
          (0, 1, 1, 2)]
PARTS = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}
rnd = random.Random(1)


def chunk(name, data):
    body = name + data
    return (struct.pack(">I", len(data)) + body
            + struct.pack(">I", zlib.crc32(body)))


def paeth(a, b, c):
    p = a + b - c
    return min((abs(p - a), 0, a), (abs(p - b), 1, b),
               (abs(p - c), 2, c))[2]


def rows(px, w, h, depth, kind):
    """The rows of px[y][x][part], with each filter."""
    bpp = max(1, depth * PARTS[kind] // 8)
    above = None
    out = b""
    for y in range(h):
        bits = "".join(format(v, "0%db" % depth)
                       for p in px[y] for v in p)
        bits += "0" * (-len(bits) % 8)
        row = int(bits, 2).to_bytes(len(bits) // 8, "big")
        above = above or bytes(len(row))
        f = (y + depth) % 5
        line = bytearray()
        for i, v in enumerate(row):
            a = row[i - bpp] if i >= bpp else 0
            b = above[i]
            c = above[i - bpp] if i >= bpp else 0
            g = [0, a, b, (a + b) // 2, paeth(a, b, c)][f]
            line.append((v - g) & 255)
        out += bytes([f]) + bytes(line)
        above = row
    return out


def eight(v, depth):
    m = (1 << depth) - 1
    return (v * 255 * 2 + m) // (2 * m)


def make(w, h, depth, kind, laced, clear=False, pieces=1):
    m = (1 << depth) - 1
    n = min(m + 1, 40) if kind == 3 else m + 1
    # a slope with some noise, so filters matter
    px = [[[min(n - 1, max(0, (x * 3 + y * 5 + k * 7) * n // 90
                           + rnd.randrange(-1, 2)))
            for k in range(PARTS[kind])]
           for x in range(w)] for y in range(h)]
    table = [[rnd.randrange(256) for _ in range(3)] + [255]
             for _ in range(n)] if kind == 3 else []
    out = b"\x89PNG\r\n\x1a\n" + chunk(
        b"IHDR", struct.pack(">IIBBBBB", w, h, depth, kind,
                             0, 0, laced))
    out += chunk(b"tEXt", b"Comment\0passed over")
    key = None
    if kind == 3:
        out += chunk(b"PLTE", b"".join(
            bytes(c[:3]) for c in table))
        if clear:
            some = [rnd.randrange(256)
                    for _ in range(max(1, n - 2))]
            for c, a in zip(table, some):
                c[3] = a
            out += chunk(b"tRNS", bytes(some))
    elif clear:
        key = px[h // 2][w // 2]
        out += chunk(b"tRNS", b"".join(
            struct.pack(">H", v) for v in key))
    raw = b""
    for (x0, y0, dx, dy) in PASSES if laced else [(0, 0, 1, 1)]:
        sub = [r[x0::dx] for r in px[y0::dy]]
        if sub and sub[0]:
            raw += rows(sub, len(sub[0]), len(sub), depth, kind)
    data = zlib.compress(raw, 9)
    cut = -(-len(data) // pieces)
    for i in range(0, len(data), cut):
        out += chunk(b"IDAT", data[i:i + cut])
    out += chunk(b"IEND", b"")
    want = b""
    for r in px:
        for p in r:
            if kind == 3:
                want += bytes(table[p[0]])
                continue
            e = [eight(v, depth) for v in p]
            rgb = e[:3] if kind in (2, 6) else [e[0]] * 3
            a = e[-1] if kind in (4, 6) else 255
            if key is not None and p == key:
                a = 0
            want += bytes(rgb + [a])
    return out, want


def batches(data):
    return [data[i:i + 4] for i in range(0, len(data), 4)]


def main():
    cases = []
    for kind, depths in [(0, [1, 2, 4, 8, 16]), (2, [8, 16]),
                         (3, [1, 2, 4, 8]), (4, [8, 16]),
                         (6, [8, 16])]:
        for depth in depths:
            for laced in (0, 1):
                for clear in ([False, True] if kind in (0, 2, 3)
                              else [False]):
                    name = "kind %d, %d bits%s%s" % (
                        kind, depth,
                        ", interlaced" if laced else "",
                        ", clear" if clear else "")
                    cases.append((name, *make(
                        W, H, depth, kind, laced, clear)))
    for w, h in [(1, 1), (1, 9), (3, 2), (4, 5), (5, 1), (8, 8)]:
        cases.append(("interlaced, %d by %d" % (w, h), *make(
            w, h, 8, 2, 1)))
    cases.append(("many pieces", *make(
        W, H, 8, 6, 0, pieces=40)))
    noise = Image.frombytes("RGB", (24, 20), rnd.randbytes(1440))
    soft = noise.resize((40, 30))
    for name, i in [("Pillow, RGB", soft),
                    ("Pillow, table", soft.quantize(20)),
                    ("Pillow, gray", soft.convert("L")),
                    ("Pillow, two colors", soft.convert("1"))]:
        b = io.BytesIO()
        i.save(b, "PNG", optimize=True)
        cases.append((name, b.getvalue(),
                      i.convert("RGBA").tobytes()))
    with open(OUT, "wb") as f:
        for name, png, want in cases:
            # Pillow is wrong for gray with a clear color
            # and for 16 bits, so ImageMagick is asked too
            got = subprocess.run(
                ["convert", "png:-", "-endian", "MSB",
                 "-depth", "16", "rgba:-"],
                input=png, stdout=subprocess.PIPE,
                check=True).stdout
            got = bytes(eight(v, 16) for (v,) in
                        struct.iter_unpack(">H", got))
            for a, b in zip(batches(got), batches(want)):
                # the color of a clear pixel is anything
                assert a == b or a[3] == b[3] == 0, name
            assert len(got) == len(want), name
            if "16" not in name and "clear" not in name:
                got = Image.open(io.BytesIO(png)).convert("RGBA")
                assert got.tobytes() == want, name
            f.write(bytes([len(name)]) + name.encode()
                    + struct.pack(">I", len(png)) + png + want)
    print("%d cases" % len(cases))


main()
