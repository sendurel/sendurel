#!/usr/bin/env python3
"""ext/image/scripts/make_jpeg.py

Writes data/jpeg.bin, the JPEG files that the tests of
ext/image read, each with the pixels it stands for.
Pillow and cjpeg write the files, and Pillow, which
uses libjpeg-turbo, says what their pixels are. Needs
Pillow and cjpeg. Run from the root. The result is
committed; run it again only to change it.

The file is a row of cases:
  1 byte, the size of the name; the name
  2 bytes, the width; 2 bytes, the height
  4 bytes, the size of the JPEG file; the JPEG file
  the pixels, 4 bytes each: red, green, blue, alpha
"""
import io
import random
import struct
import subprocess

from PIL import Image, ImageOps

OUT = "ext/image/data/jpeg.bin"
rnd = random.Random(2)


def picture(w, h):
    """Soft spots of color with some noise."""
    few = Image.frombytes("RGB", (4, 4), rnd.randbytes(48))
    noise = Image.frombytes("RGB", (w, h),
                            rnd.randbytes(w * h * 3))
    return Image.blend(few.resize((w, h), Image.BICUBIC),
                       noise, 0.15)


def pillow(i, **options):
    b = io.BytesIO()
    i.save(b, "JPEG", **options)
    return b.getvalue()


def cjpeg(i, *options):
    b = io.BytesIO()
    i.save(b, "PPM")
    return subprocess.run(["cjpeg", *options],
                          input=b.getvalue(), check=True,
                          stdout=subprocess.PIPE).stdout


def held(i, n):
    e = Image.Exif()
    e[0x112] = n
    return pillow(i, exif=e, subsampling=0)


def pixels(file):
    i = Image.open(io.BytesIO(file))
    i = ImageOps.exif_transpose(i)
    if i.mode != "CMYK":
        return i.size, i.convert("RGBA").tobytes()
    # Pillow rounds in another way here
    d = i.tobytes()
    out = bytearray()
    for at in range(0, len(d), 4):
        k = 255 - d[at + 3]
        out += bytes(((255 - v) * k + 127) // 255
                     for v in d[at:at + 3]) + b"\xff"
    return i.size, bytes(out)


def main():
    i = picture(21, 18)
    cases = []
    for s in ["1x1", "2x1", "1x2", "2x2", "4x1", "4x2",
              "2x2,2x1,1x2"]:
        for name, more in [
                ("", []),
                (", progressive", ["-progressive"])]:
            cases.append((s + name, cjpeg(
                i, "-quality", "80", "-sample", s, *more)))
    cases += [
        ("marks", cjpeg(i, "-restart", "1B")),
        ("marks, progressive", cjpeg(
            i, "-restart", "2B", "-progressive")),
        ("gray", pillow(i.convert("L"))),
        ("gray, progressive", pillow(
            i.convert("L"), progressive=True)),
        ("coarse", cjpeg(i, "-quality", "3")),
        ("fine", cjpeg(i, "-quality", "100")),
        ("inks", pillow(i.convert("CMYK"))),
        ("inks, progressive", pillow(
            i.convert("CMYK"), progressive=True)),
        ("kept colors", pillow(i, keep_rgb=True)),
    ]
    for n in range(1, 9):
        cases.append(("held %d" % n, held(picture(10, 7), n)))
    for w, h in [(1, 1), (2, 3), (3, 2), (8, 8), (16, 16),
                 (17, 1), (1, 17)]:
        cases.append(("%d by %d" % (w, h),
                      cjpeg(picture(w, h))))
    with open(OUT, "wb") as f:
        for name, file in cases:
            (w, h), want = pixels(file)
            assert len(want) == w * h * 4, name
            f.write(bytes([len(name)]) + name.encode()
                    + struct.pack(">HHI", w, h, len(file))
                    + file + want)
    print("%d cases" % len(cases))


main()
