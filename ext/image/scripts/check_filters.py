# ext/image/scripts/check_filters.py
# Used by check-filters.sh: writes the pictures, runs
# the program and compares.
import math
import subprocess
import sys

import numpy as np
from PIL import Image

T = sys.argv[1] + "/"
W, H = 321, 241
R = np.random.default_rng(3)


def drawn():
    y, x = np.mgrid[0:H, 0:W]
    a = np.zeros((H, W, 4))
    a[..., 0] = 128 + 127 * np.sin(x / 9) * np.cos(y / 14)
    a[..., 1] = 60 + 130 * ((x // 20 + y // 20) % 2)
    a[..., 2] = x * 255 / W
    a[..., 3] = 255
    return a.astype(np.uint8)


if len(sys.argv) > 2:
    photo = np.array(Image.open(sys.argv[2])
                     .convert("RGB").convert("RGBA")
                     .crop((100, 100, 100 + W, 100 + H)))
else:
    photo = drawn()
y, x = np.mgrid[0:H, 0:W]
clear = photo.copy()
clear[..., 3] = np.clip(
    255 * (1.2 - np.hypot(x - 160, y - 120) / 130), 0, 255)
noise = R.integers(0, 256, (37, 53, 4), dtype=np.uint8)
noise[..., 3] = 255
pictures = {"photo": photo, "clear": clear, "noise": noise}
for name, a in pictures.items():
    Image.fromarray(a).save(T + name + ".png")


# colors multiplied by their alpha, as numbers
def field(im):
    f = np.array(im).astype(float)
    f[..., :3] *= f[..., 3:] / 255
    return f


def pillow(a, size, kind):
    im = Image.fromarray(a)
    if kind:
        im = im.convert("RGBa")
    return field(im.resize(size, kind).convert("RGBA"))


# Pillow cuts what is too bright after the rows and again
# after the columns. These two filters go beyond the
# brightest, so they are worked out here, with one cut.
def sharp(a, size, reach, strength):
    f = field(a)
    for ax, n in ((1, size[0]), (0, size[1])):
        o = f.shape[ax]
        step = o / n
        wide = max(1, step)
        far = (np.arange(o) + 0.5
               - (np.arange(n)[:, None] + 0.5) * step) / wide
        k = np.where(abs(far) < reach, strength(abs(far)), 0)
        k /= k.sum(1)[:, None]
        f = np.moveaxis(np.tensordot(k, f, (1, ax)), 0, ax)
    return cut(f)


def cubic(t):
    return np.where(
        t < 1, (1.5 * t - 2.5) * t * t + 1,
        np.where(t < 2, ((2.5 - 0.5 * t) * t - 4) * t + 2, 0))


def lanczos(t):
    return np.sinc(t) * np.sinc(t / 3)


# colors from 0 to the alpha, and alphas to 255
def cut(f):
    over = np.maximum(f[..., 3:], 1e-9)
    alpha = np.clip(f[..., 3:], 0, 255)
    color = np.clip(f[..., :3] / over, 0, 1) * alpha
    return np.concatenate([color, alpha], 2)


# how much of each old pixel lies in a new one
def box(a, size):
    f = field(a)
    for ax, n in ((1, size[0]), (0, size[1])):
        f = np.moveaxis(f, ax, 0)
        o = f.shape[0]
        sums = np.concatenate(
            [np.zeros((1,) + f.shape[1:]), np.cumsum(f, 0)])
        at = np.arange(n + 1) * o / n
        k = np.minimum(np.floor(at).astype(int), o - 1)
        s = sums[k] + (at - k)[:, None, None] * f[k]
        f = np.moveaxis((s[1:] - s[:-1]) * n / o, 0, ax)
    return f


def bell(a, sigma):
    f = field(a)
    r = int(math.ceil(6 * sigma))
    k = np.exp(-0.5 * (np.arange(-r, r + 1) / sigma) ** 2)
    k /= k.sum()
    for ax in (0, 1):
        p = [(0, 0)] * 3
        p[ax] = (r, r)
        g = np.moveaxis(np.pad(f, p, "edge"), ax, 0)
        n = f.shape[ax]
        out = sum(w * g[i:i + n] for i, w in enumerate(k))
        f = np.moveaxis(out, 0, ax)
    return f


def turned(a, angle, smooth):
    f = field(a)
    h, w = f.shape[:2]
    c, s = math.cos(angle), math.sin(angle)
    wide = math.ceil(w * abs(c) + h * abs(s) - 1e-6)
    high = math.ceil(w * abs(s) + h * abs(c) - 1e-6)
    y, x = np.mgrid[0:high, 0:wide]
    dx, dy = x + 0.5 - wide / 2, y + 0.5 - high / 2
    u = dx * c + dy * s + w / 2 - 0.5
    v = dy * c - dx * s + h / 2 - 0.5

    def strength(t):
        t = abs(t)
        return cubic(t) if smooth else np.maximum(0, 1 - t)
    out = np.zeros((high, wide, 4))
    near = range(-1, 3) if smooth else range(2)
    for j in near:
        for i in near:
            p = np.floor(u).astype(int) + i
            q = np.floor(v).astype(int) + j
            ok = (p >= 0) & (p < w) & (q >= 0) & (q < h)
            old = f[np.clip(q, 0, h - 1), np.clip(p, 0, w - 1)]
            out += (old * ok[..., None]
                    * (strength(u - p) * strength(v - q))[..., None])
    return cut(out)


def colors(a, change):
    f = a.astype(float)
    f[..., :3] = np.clip(change(f[..., :3]), 0, 255)
    f[..., :3] *= f[..., 3:] / 255
    return f


def light(c):
    return (c @ [0.2126, 0.7152, 0.0722])[..., None]


jobs = []
kinds = {"nearest": 0, "bilinear": 2}
for name, a in pictures.items():
    def job(what, right):
        jobs.append((name, what, right))
    for w, h in ((64, 48), (100, 300), (500, 361), (7, 3),
                 (1, 1)):
        for kind, n in kinds.items():
            job(f"resize {w} {h} {kind}",
                pillow(a, (w, h), n))
        job(f"resize {w} {h} bicubic",
            sharp(a, (w, h), 2, cubic))
        job(f"resize {w} {h} lanczos",
            sharp(a, (w, h), 3, lanczos))
        job(f"resize {w} {h} box", box(a, (w, h)))
    for sigma in (0.3, 1.0, 2.5, 7, 9.9, 10.1, 20, 60, 300):
        job(f"blur {sigma}", bell(a, sigma))
    for angle in (0.3, 1.2, -2.0, 4.0):
        job(f"turn {angle} bilinear", turned(a, angle, False))
        job(f"turn {angle} bicubic", turned(a, angle, True))
    job("gray", colors(a, lambda c: light(c) + 0 * c))
    job("invert", colors(a, lambda c: 255 - c))
    job("brightness 1.3", colors(a, lambda c: c * 1.3))
    job("contrast 1.5",
        colors(a, lambda c: (c - 127.5) * 1.5 + 127.5))
    job("saturation 2.5", colors(
        a, lambda c: light(c) + (c - light(c)) * 2.5))
with open(T + "jobs", "w") as f:
    f.write("\n".join(
        f"{T}{name}.png {T}out{i}.png {what}"
        for i, (name, what, _) in enumerate(jobs)))
subprocess.run([T + "out/bin/app", T + "jobs"], check=True,
               stdout=subprocess.DEVNULL)
wrong = 0
for i, (name, what, right) in enumerate(jobs):
    ours = field(Image.open(f"{T}out{i}.png").convert("RGBA"))
    off = (999 if ours.shape != right.shape
           else abs(ours - right).max())
    if off > 3.01:
        wrong += 1
        print(f"{name}: {what}: off by {off:.1f}")
print(f"check-filters: {len(jobs)} pictures, {wrong} wrong")
sys.exit(wrong > 0)
