#!/usr/bin/env python3
"""ext/color/scripts/check_color.py <driver> [tests]
Compares ext/color with coloraide and colour-science,
and reads the public tests of CSS parsing.

  sndl build -o /tmp/color ext/color/tools/main.sndl
  pip install coloraide colour-science
  python3 -I check_color.py /tmp/color <folder>

<folder> has the color_*.json files of
css-parsing-tests (CC0), which are in the source
archive of tinycss2 on PyPI. Without it only the two
libraries are compared.
"""
import json
import math
import pathlib
import random
import subprocess
import sys
import tempfile

import colour
import numpy
from coloraide import Color
from coloraide.css.color_names import name2val_map

UNIT = (0, 1)
SPACES = {
    "srgb": ("srgb", UNIT, UNIT, UNIT),
    "srgb-linear": ("srgb-linear", UNIT, UNIT, UNIT),
    "display-p3": ("display-p3", UNIT, UNIT, UNIT),
    "a98-rgb": ("a98-rgb", UNIT, UNIT, UNIT),
    "prophoto-rgb": ("prophoto-rgb", UNIT, UNIT, UNIT),
    "xyz-d50": ("xyz-d50", UNIT, UNIT, UNIT),
    "xyz-d65": ("xyz-d65", UNIT, UNIT, UNIT),
    "lab": ("lab", (0, 100), (-125, 125), (-125, 125)),
    "lch": ("lch", (0, 100), (1, 150), (0, 360)),
    "oklab": ("oklab", UNIT, (-0.4, 0.4), (-0.4, 0.4)),
    "oklch": ("oklch", UNIT, (0.01, 0.4), (0, 360)),
}

failures = 0


def run(driver, lines):
    with tempfile.TemporaryDirectory() as folder:
        file = pathlib.Path(folder) / "cases"
        file.write_text("\n".join("\t".join(x) for x in lines) + "\n")
        out = subprocess.run([driver, str(file)], check=True, capture_output=True, text=True).stdout
    out = out.rstrip("\n").split("\n")
    assert len(out) == len(lines), (len(out), len(lines))
    return out


def numbers(text):
    return [math.nan if x == "none" else float(x) for x in text.split(" ")]


def near(got, want, slack, hue=None):
    if len(got) != len(want):
        return False
    for i, (x, y) in enumerate(zip(got, want)):
        d = abs(x - y)
        if i == hue:
            d = min(d, abs(360 - d))
        if math.isnan(x) and math.isnan(y):
            continue
        if not d <= slack * max(1, abs(y)):
            return False
    return True


def report(name, lines, out, ok):
    global failures
    wrong = [i for i in range(len(lines)) if not ok(i)]
    for i in wrong[:6]:
        print("  ", " | ".join(lines[i]), "->", out[i])
    failures += len(wrong)
    print(f"{name}: {len(lines)} cases, {len(wrong)} differ")


def made(name):
    return [random.uniform(*r) for r in SPACES[name][1:]]


def said(name, parts, alpha=1.0):
    return " ".join([name, *(repr(float(x)) for x in parts), repr(float(alpha))])


def conversions(driver):
    lines, want = [], []
    for _ in range(6000):
        a, b = random.choice(list(SPACES)), random.choice(list(SPACES))
        p = made(a)
        lines.append(("convert", said(a, p), b))
        want.append(Color(SPACES[a][0], p).convert(SPACES[b][0]).coords())
    out = run(driver, lines)

    def ok(i):
        # coloraide has four digits of the corners of
        # ProPhoto RGB, and CSS has six
        slack = 1e-3 if "prophoto" in " ".join(lines[i]) else 2e-5
        hue = 2 if lines[i][2] in ("lch", "oklch") else None
        return near(numbers(out[i])[:3], want[i], slack, hue)
    report("coloraide, conversions", lines, out, ok)


def differences(driver):
    labs = numpy.array([made("lab") for _ in range(6000)])
    others = numpy.array([[made("lab"), [x + random.gauss(0, 3) for x in lab]][i % 2]
                          for i, lab in enumerate(labs)])
    for code, method in (("2000", "CIE 2000"), ("76", "CIE 1976")):
        lines = [("difference", said("lab", a), said("lab", b), code) for a, b in zip(labs, others)]
        want = colour.delta_E(labs, others, method=method)
        out = run(driver, lines)
        report(f"colour-science, {method}", lines, out,
               lambda i: near([float(out[i])], [want[i]], 1e-9))


def names(driver):
    known = {n: v for n, v in name2val_map.items() if n != "transparent"}
    lines = [("parse", n) for n in known]
    out = run(driver, lines)

    def ok(i):
        got = numbers(out[i].split(" ", 1)[1])
        return [round(x * 255) for x in got[:3]] == [round(x) for x in known[lines[i][1]][:3]]
    report("coloraide, names", lines, out, ok)


# What the files say, against what is read. Both are
# read by the driver: the answer is a color too.
def css(driver, folder):
    for file in sorted(pathlib.Path(folder).glob("color_*_[345].json")):
        if file.name == "color_functions_5.json":
            continue  # CSS Color 5
        items = json.loads(file.read_text())
        pairs = list(zip(items[::2], items[1::2]))
        pairs = [(a, b) for a, b in pairs if isinstance(a, str) and "\t" not in a and "\n" not in a]
        lines = [("parse", a) for a, _ in pairs]
        out = run(driver, lines)
        right = run(driver, [("parse", b if isinstance(b, str) else "bad") for _, b in pairs])

        def ok(i):
            if out[i] == "bad" or right[i] == "bad":
                return out[i] == right[i]
            (s, a), (t, b) = out[i].split(" ", 1), right[i].split(" ", 1)
            a, b = numbers(a), numbers(b)
            if pairs[i][1].startswith("rgb"):
                if s != "Srgb":
                    c = numbers(run(driver, [("convert", said(s.lower(), a[:3], a[3]).replace("nan", "none"), "srgb")])[0])
                    a = c
                a = [0 if math.isnan(x) else min(1, max(0, x)) for x in a]
                # written in whole bytes
                return all(abs(x - y) <= 0.501 / 255 for x, y in zip(a, b))
            return s == t and near(a, b, 1e-4)
        report(file.name, lines, out, ok)


def main():
    random.seed(7)
    driver = str(pathlib.Path(sys.argv[1]).resolve())
    conversions(driver)
    differences(driver)
    names(driver)
    if len(sys.argv) > 2:
        css(driver, sys.argv[2])
    sys.exit(1 if failures else 0)


main()
