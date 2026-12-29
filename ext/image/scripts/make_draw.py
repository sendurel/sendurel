#!/usr/bin/env python3
"""ext/image/scripts/make_draw.py

Random drawings, as Skia draws them. Needs skia-python
and numpy. Skia draws each shape at 16 times the size,
and the mean of 16 by 16 pixels is what the shape covers.

  make_draw.py data
      writes data/drawings.txt and data/drawings.bin,
      which the tests read. Run from the root. They are
      committed; run it again only to change them.
  make_draw.py scenes <count> <seed> <folder>
  make_draw.py compare <folder>
      for scripts/check-draw.sh

A drawing is a line of words:
  the side of the canvas; 0 for the rule NonZero, 1 for
  EvenOdd; the width of the pen, or 0 to fill; its join
  (Miter, Round, Bevel), its cap (Butt, Round, Square),
  its miter limit; where the dashes begin, their number
  and their lengths; the six numbers of the transform
  0 for black, 1 for Linear, 2 for Radial; with 1 and 2
  the transform of the paint, its spread (Pad, Reflect,
  Repeat), the number of colors, for each its place,
  red, green, blue and alpha; two points or two circles
  the steps: M, L, Q, C, A and Z, as SVG writes them,
  with angles in radians
The pixels are the alpha alone for black, and red, green,
blue and alpha for a gradient.
"""
import math
import random
import sys

import numpy as np
import skia

SIDE = 48
FINE = 16


def matrix(t):
    return skia.Matrix.MakeAll(
        t[0], t[2], t[4], t[1], t[3], t[5], 0, 0, 1)


def transform(r, size):
    if r.random() < 0.5:
        return [1, 0, 0, 1, 0, 0]
    return ([round(r.uniform(-size, size), 3) for _ in range(4)]
            + [round(r.uniform(0, SIDE), 2) for _ in range(2)])


def shape(r, arcs):
    def place():
        if r.random() < 0.9:
            return round(r.uniform(-8, SIDE + 8), 3)
        return round(r.uniform(-300, 300), 3)
    path, words = skia.Path(), []
    for _ in range(r.randint(1, 3)):
        p = [place(), place()]
        path.moveTo(*p)
        words += ["M"] + p
        for _ in range(r.randint(1, 6)):
            k = r.choice("LLQCA" if arcs else "LLQC")
            v = [place() for _ in
                 range({"L": 2, "Q": 4, "C": 6, "A": 2}[k])]
            if k == "A":
                a = [round(r.uniform(1, 40), 3),
                     round(r.uniform(1, 40), 3),
                     round(r.uniform(-3, 3), 3)]
                large, clock = r.randint(0, 1), r.randint(0, 1)
                size = skia.Path.ArcSize
                way = skia.PathDirection
                path.arcTo(
                    a[0], a[1], math.degrees(a[2]),
                    size.kLarge_ArcSize if large
                    else size.kSmall_ArcSize,
                    way.kCW if clock else way.kCCW, *v)
                words += ["A"] + a + [large, clock] + v
            else:
                {"L": path.lineTo, "Q": path.quadTo,
                 "C": path.cubicTo}[k](*v)
                words += [k] + v
        if r.random() < 0.4:
            path.close()
            words.append("Z")
    return path, words


def black(r):
    kind = r.choice(["fill", "stroke", "dash"])
    path, words = shape(r, kind == "fill")
    rule, width, join, cap = r.randint(0, 1), 0, 0, 0
    path.setFillType([skia.PathFillType.kWinding,
                      skia.PathFillType.kEvenOdd][rule])
    miter, start, dashes = 4.0, 0.0, []
    if kind != "fill":
        width = round(r.choice([0.7, 1.5, 4, 9])
                      * r.uniform(0.8, 1.2), 3)
        join, cap = r.randint(0, 2), r.randint(0, 2)
        miter = round(r.uniform(1, 10), 2)
    if kind == "dash":
        dashes = [round(r.uniform(1, 15), 2)
                  for _ in range(2 * r.randint(1, 2))]
        start = round(r.uniform(-20, 40), 2)
    t = transform(r, 1.5)
    paint = skia.Paint(AntiAlias=True, Color=0xFF000000)
    if width:
        paint.setStyle(skia.Paint.kStroke_Style)
        paint.setStrokeWidth(width)
        paint.setStrokeMiter(miter)
        paint.setStrokeJoin([
            skia.Paint.kMiter_Join, skia.Paint.kRound_Join,
            skia.Paint.kBevel_Join][join])
        paint.setStrokeCap([
            skia.Paint.kButt_Cap, skia.Paint.kRound_Cap,
            skia.Paint.kSquare_Cap][cap])
        if dashes:
            paint.setPathEffect(
                skia.DashPathEffect.Make(dashes, start))
    s = skia.Surface(SIDE * FINE, SIDE * FINE)
    c = s.getCanvas()
    c.clear(0)
    c.scale(FINE, FINE)
    c.concat(matrix(t))
    c.drawPath(path, paint)
    a = s.toarray()[:, :, 3].astype(float)
    a = a.reshape(SIDE, FINE, SIDE, FINE).mean((1, 3))
    head = [SIDE, rule, width, join, cap, miter, start,
            len(dashes)] + dashes + t + [0]
    return head + words, (a + 0.5).astype(np.uint8)


def gradient(r):
    kind = r.randint(1, 2)
    t, g = transform(r, 2), transform(r, 2)
    spread, n = r.randint(0, 2), r.randint(2, 5)
    at = sorted(round(r.random(), 2) for _ in range(n))
    colors = [[r.randint(0, 255) for _ in range(3)]
              + [r.choice([255, 255, r.randint(1, 255)])]
              for _ in range(n)]
    q = [round(r.uniform(0, SIDE), 2) for _ in range(2 * kind + 2)]
    if kind == 2:
        q[2] = r.choice([0, 0, round(q[2] / 3, 2)])
        if r.random() < 0.5:
            q[3:5] = q[:2]
    mode = [skia.TileMode.kClamp, skia.TileMode.kMirror,
            skia.TileMode.kRepeat][spread]
    argb = [skia.ColorSetARGB(c[3], *c[:3]) for c in colors]
    if kind == 1:
        shader = skia.GradientShader.MakeLinear(
            [skia.Point(*q[:2]), skia.Point(*q[2:])],
            argb, at, mode, 0, matrix(g))
    else:
        shader = skia.GradientShader.MakeTwoPointConical(
            skia.Point(*q[:2]), q[2], skia.Point(*q[3:5]), q[5],
            argb, at, mode, 0, matrix(g))
    det = [abs(m[0] * m[3] - m[1] * m[2]) for m in (t, g)]
    if shader is None or min(det) < 0.3:
        return gradient(r)
    s = skia.Surface(SIDE, SIDE)
    c = s.getCanvas()
    c.clear(0)
    c.concat(matrix(t))
    c.drawPaint(skia.Paint(Shader=shader, Dither=False))
    # what fills the canvas once it is transformed
    back = np.linalg.inv(np.array(
        [[t[0], t[2], t[4]], [t[1], t[3], t[5]], [0, 0, 1]]))
    words = []
    for k, (x, y) in enumerate(
            [(-9, -9), (99, -9), (99, 99), (-9, 99)]):
        p = back @ np.array([x, y, 1])
        words += ["L" if k else "M", float(p[0]), float(p[1])]
    head = [SIDE, 0, 0, 0, 0, 4, 0, 0] + t + [kind] + g \
        + [spread, n]
    for a, color in zip(at, colors):
        head += [a] + color
    rgba = s.toarray(
        colorType=skia.ColorType.kRGBA_8888_ColorType)
    return head + q + words, rgba.astype(np.uint8)


def write(folder, scenes):
    with open(folder + "/drawings.txt", "w") as f:
        for words, _ in scenes:
            f.write(" ".join(map(str, words)) + "\n")
    with open(folder + "/drawings.bin", "wb") as f:
        for _, pixels in scenes:
            f.write(pixels.tobytes())


def make(count, seed):
    r = random.Random(seed)
    return [gradient(r) if i % 4 == 3 else black(r)
            for i in range(count)]


# In a bend that is narrower than the line, and at a corner
# near the miter limit, two programs may well differ.
def compare(folder):
    lines = open(folder + "/drawings.txt").read().splitlines()
    want = np.fromfile(folder + "/drawings.bin", np.uint8)
    ours = np.fromfile(folder + "/ours.bin", np.uint8)
    ours = ours.reshape(-1, SIDE, SIDE, 4)
    at, far = 0, []
    for line, o in zip(lines, ours):
        o = o.astype(float)
        plain = line.split()[14 + int(line.split()[7])] == "0"
        size = SIDE * SIDE * (1 if plain else 4)
        w = want[at:at + size].astype(float)
        at += size
        if plain:
            d = abs(o[:, :, 3] - w.reshape(SIDE, SIDE))
        else:
            w = w.reshape(SIDE, SIDE, 4)
            for p in (o, w):
                p[:, :, :3] *= p[:, :, 3:] / 255
            d = abs(o - w).max(2)
        far.append((int((d > 24).sum()), line))
    print(len(far), "drawings, in", sum(n == 0 for n, _ in far),
          "no pixel is off by more than 24")
    for n, line in sorted(far, reverse=True)[:5]:
        if n:
            print(n, "pixels:", line)


def main():
    if sys.argv[1] == "scenes":
        write(sys.argv[4], make(int(sys.argv[2]),
                                int(sys.argv[3])))
    elif sys.argv[1] == "compare":
        compare(sys.argv[2])
    else:
        write("ext/image/data", make(32, 5))


main()
