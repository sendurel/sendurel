#!/usr/bin/env python3
"""ext/image/scripts/make_formats.py

Writes data/formats.bin, the GIF, BMP, ICO and WebP
files that the tests of ext/image read, each with the
pixels it stands for. Pillow, cwebp and ImageMagick
write the files, and Pillow, which uses libwebp, says
what their pixels are. Needs all three. Run from the
root. The result is committed; run it again only to
change it.

The file is a row of cases:
  1 byte, the size of the name; the name
  4 bytes, the size of the file; the file
  1 byte, the number of pictures in it; for each
    2 bytes, the width; 2 bytes, the height
    2 bytes, the time it is shown in ms
    the pixels, 4 bytes each: red, green, blue, alpha
"""
import io
import os
import random
import struct
import subprocess
import tempfile

from PIL import Image, ImageDraw, ImageSequence

OUT = "ext/image/data/formats.bin"
rnd = random.Random(3)


def picture(w, h):
    """Soft spots of color with some noise."""
    few = Image.frombytes("RGB", (4, 4), rnd.randbytes(48))
    noise = Image.frombytes("RGB", (w, h),
                            rnd.randbytes(w * h * 3))
    return Image.blend(few.resize((w, h), Image.BICUBIC),
                       noise, 0.15)


def drawn(w, h, clear=True):
    """Plain spots on a clear ground."""
    i = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(i)
    for _ in range(5):
        x, y = rnd.randrange(w), rnd.randrange(h)
        c = tuple(rnd.randbytes(3))
        a = rnd.randrange(60, 256) if clear else 255
        d.ellipse([x, y, x + rnd.randrange(12),
                   y + rnd.randrange(12)], fill=c + (a,))
    return i


def save(i, kind, **options):
    b = io.BytesIO()
    i.save(b, kind, **options)
    return b.getvalue()


def tool(i, *command):
    """What a program writes: `in` and `out` in the
    command are the files."""
    with tempfile.TemporaryDirectory() as t:
        i.save(t + "/in.png")
        subprocess.run(
            [c.replace("in.png", t + "/in.png")
             .replace("out.", t + "/out.")
             for c in command], check=True)
        name = [f for f in os.listdir(t) if "out" in f][0]
        with open(os.path.join(t, name), "rb") as f:
            return f.read()


def bmp(i, bits):
    return tool(i, "convert", "in.png", "-define",
                "bmp:subtype=" + bits, "out.bmp")


def cwebp(i, *options):
    return tool(i, "cwebp", "-quiet", *options, "in.png",
                "-o", "out.webp")


def pictures(file):
    i = Image.open(io.BytesIO(file))
    if i.format == "ICO":
        # Pillow sorts them by size, the largest first
        all = [(i.ico.entry[k].offset, i.ico.frame(k))
               for k in range(len(i.ico.entry))]
        return [(p.convert("RGBA"), 0) for _, p in
                sorted(all, key=lambda e: e[0])]
    out = []
    for f in ImageSequence.Iterator(i):
        p = f.convert("RGBA").copy()
        out.append((p, int(f.info.get("duration", 0) or 0)))
    return out


def main():
    i = picture(17, 13)
    clear = i.copy()
    clear.putalpha(picture(17, 13).convert("L"))
    cases = []
    for n in (2, 7, 200):
        cases.append(("GIF, %d colors" % n, save(
            i.quantize(n), "GIF", interlace=n == 7)))
    for how, name in [(1, "kept"), (2, "made clear"),
                      (3, "put back")]:
        f = [drawn(19, 15, False) for _ in range(4)]
        cases.append(("GIF, moving, " + name, save(
            f[0], "GIF", save_all=True,
            append_images=f[1:], disposal=how,
            duration=[0, 50, 120, 1000])))
    cases += [
        ("BMP, 1 bit", save(i.convert("1"), "BMP")),
        ("BMP, 8 bits", save(i.quantize(99), "BMP")),
        ("BMP, 24 bits", save(i, "BMP")),
        ("BMP, 32 bits", save(clear, "BMP")),
        ("BMP, 4 bits", tool(i.quantize(16), "convert",
                             "in.png", "BMP3:out.bmp")),
        ("BMP, old", tool(i.quantize(16), "convert",
                          "in.png", "BMP2:out.bmp")),
        ("BMP, runs", tool(i.quantize(9), "convert",
                           "in.png", "-compress", "RLE",
                           "out.bmp")),
        ("BMP, 8 bits each", bmp(clear, "ARGB8888")),
    ]
    for bits in (1, 4, 8, 24):
        cases.append(("ICO, %d bits" % bits, tool(
            i.quantize(1 << min(bits, 7)).convert("RGB")
            if bits < 24 else i,
            "convert", "in.png", "out.ico")))
    square = clear.resize((32, 32))
    cases += [
        ("ICO, several", save(square, "ICO", sizes=[
            (32, 32), (16, 16), (24, 24)])),
        ("ICO, several, no PNG", save(
            square, "ICO", bitmap_format="bmp",
            sizes=[(32, 32), (16, 16)])),
    ]
    for n in (2, 4, 16, 60):
        cases.append(("WebP, %d colors" % n, save(
            i.quantize(n).convert("RGB"), "WEBP",
            lossless=True)))
    for m in (0, 6):
        cases.append(("WebP, no loss %d" % m, save(
            clear, "WEBP", lossless=True, method=m,
            exact=True)))
    cases.append(("WebP, no loss, larger", save(
        drawn(70, 40), "WEBP", lossless=True, method=6)))
    large = picture(41, 36)
    for q in (1, 40, 80, 100):
        cases.append(("WebP, quality %d" % q, save(
            large, "WEBP", quality=q)))
    cases += [
        ("WebP, simple smoothing", cwebp(
            large, "-nostrong", "-f", "80", "-q", "30")),
        ("WebP, sharp", cwebp(
            large, "-sharpness", "6", "-f", "60",
            "-segments", "4", "-sns", "100", "-m", "6")),
        ("WebP, soft", save(clear, "WEBP", quality=70)),
        ("WebP, plain alpha", cwebp(
            clear, "-alpha_method", "0", "-alpha_filter",
            "best")),
        ("WebP, small", save(picture(1, 1), "WEBP")),
    ]
    for lossless in (True, False):
        f = [drawn(23, 18) for _ in range(4)]
        cases.append((
            "WebP, moving%s" % (", no loss" if lossless
                                else ""),
            save(f[0], "WEBP", save_all=True,
                 append_images=f[1:], lossless=lossless,
                 duration=[10, 300, 41, 80])))
    with open(OUT, "wb") as f:
        for name, file in cases:
            all = pictures(file)
            f.write(bytes([len(name)]) + name.encode()
                    + struct.pack(">I", len(file)) + file
                    + bytes([len(all)]))
            for p, time in all:
                f.write(struct.pack(">HHH", *p.size, time)
                        + p.tobytes())
    print("%d cases" % len(cases))


main()
