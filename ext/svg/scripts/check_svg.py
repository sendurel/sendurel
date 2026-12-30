# ext/svg/scripts/check_svg.py
# Called by check-svg.sh with its folder, the folder of
# the drawings, and how many to take (0 for all).
import glob
import io
import random
import subprocess
import sys
from multiprocessing import Pool

import numpy as np
import resvg_py
from PIL import Image

WIDE = 128
JOBS = 4


def pixels(im):
    a = np.asarray(im.convert("RGBA")).astype(np.float32)
    a[..., :3] *= a[..., 3:] / 255
    return a


def compare(job):
    file, ours, line = job
    if len(line) < 3:
        return 100, 255, file, " ".join(line) or "nothing"
    a = pixels(Image.open(ours))
    try:
        b = pixels(Image.open(io.BytesIO(
            resvg_py.svg_to_bytes(
                svg_path=file, width=WIDE * 4, dpi=96,
                skip_system_fonts=True))))
    except Exception as e:
        return 100, 255, file, f"resvg: {e}"[:80]
    high = min(a.shape[0], b.shape[0] // 4)
    if high == 0:
        return 0, 0, file, ""
    b = b[:high * 4, :WIDE * 4]
    b = b.reshape(high, 4, WIDE, 4, 4).mean((1, 3))
    d = abs(a[:high] - b).max(2)
    return (d > 24).mean() * 100, d.max(), file, line[2]


def main():
    work, folder, count = sys.argv[1:]
    files = sorted(glob.glob(
        f"{glob.escape(folder)}/**/*.svg",
        recursive=True))
    if int(count) > 0:
        random.shuffle(files)
        files = files[:int(count)]
    names = [f"{work}/{i}.png" for i in range(len(files))]
    runs = []
    for k in range(JOBS):
        list_ = f"{work}/jobs{k}"
        with open(list_, "w") as f:
            f.write("\n".join(
                f"{a}\t{b}\t{WIDE}" for a, b in
                list(zip(files, names))[k::JOBS]))
        runs.append(subprocess.Popen(
            [f"{work}/app", list_],
            stdout=subprocess.PIPE, text=True))
    said = {}
    for r in runs:
        for line in r.communicate()[0].splitlines():
            name, *rest = line.split("\t")
            said[name] = rest
        if r.returncode != 0:
            print("the program failed")
    with Pool(JOBS) as p:
        out = p.map(compare, [
            (a, b, said.get(a, []))
            for a, b in zip(files, names)], 8)
    out.sort(reverse=True)
    far = [r for r in out if r[0] > 2
           or r[1] > 95 and r[0] > 0.05]
    for share, most, name, left in far:
        print(f"{share:6.2f} % off, most {most:3.0f}: "
              f"{name} {left}")
    print(f"{len(files)} drawings, {len(far)} differ")


main()
