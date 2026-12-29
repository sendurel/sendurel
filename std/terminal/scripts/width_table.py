#!/usr/bin/env python3
"""std/terminal/scripts/width_table.py <folder>

Writes std/terminal/src/terminal/widths.sndl from
ppucd.txt in <folder>, which
std/text/scripts/fetch-unicode.sh downloads. Run
from the root.

A row is where a stretch of one width starts, 4
digits in base 64 from `0` to `o`, and the width,
1 digit: 0, 1 or 2 columns.
"""
import os
import sys

SIZE = 0x110000


def span(text):
    ends = text.split("..")
    return int(ends[0], 16), int(ends[-1], 16)


def widths(path):
    ea, gc = ["N"] * SIZE, ["Cn"] * SIZE
    hst, gcb = ["NA"] * SIZE, ["XX"] * SIZE
    version, block, inside = "", {}, (0, -1)
    with open(path, encoding="utf-8") as f:
        for line in f:
            f = line.strip().split(";")
            if f[0] == "ucd":
                version = f[1]
            if f[0] not in ("block", "cp", "unassigned"):
                continue
            said = dict(x.split("=", 1) for x in f[2:] if "=" in x)
            a, b = span(f[1])
            if f[0] == "block":
                block, inside = said, (a, b)
            elif inside[0] <= a <= inside[1] and f[0] == "cp":
                said = {**block, **said}
            elif inside[0] <= a <= inside[1]:
                # a code point with no character keeps
                # the width of its block, not its kind
                said = {"ea": block.get("ea", "N"), **said}
            for c in range(a, b + 1):
                ea[c] = said.get("ea", "N")
                gc[c] = said.get("gc", "Cn")
                hst[c] = said.get("hst", "NA")
                gcb[c] = said.get("GCB", "XX")
    out = []
    for c in range(SIZE):
        if c == 0xAD or (gc[c] == "Cf" and gcb[c] == "PP"):
            # the soft hyphen, and signs that stand
            # before a number and are drawn
            w = 1
        elif gc[c] in ("Mn", "Me", "Cf", "Cc", "Zl", "Zp"):
            w = 0
        elif hst[c] in ("V", "T"):
            # the later parts of a Hangul syllable
            w = 0
        elif ea[c] in ("W", "F"):
            w = 2
        else:
            w = 1
        out.append(w)
    return version, out


def main():
    version, ws = widths(os.path.join(sys.argv[1], "ppucd.txt"))
    digits = ""
    last = None
    for c, w in enumerate(ws):
        if w != last:
            n, d = c, ""
            for _ in range(4):
                d = chr(48 + n % 64) + d
                n //= 64
            digits += d + str(w)
            last = w
    rows = [digits[i:i + 65] for i in range(0, len(digits), 65)]
    with open("std/terminal/src/terminal/widths.sndl", "w") as f:
        f.write(f"""// std/terminal/src/terminal/widths.sndl
// SPDX-License-Identifier: Unicode-3.0
// SPDX-FileCopyrightText: 1991-2026 Unicode, Inc.
// Written by std/terminal/scripts/width_table.py
// from the data of Unicode {version}. Do not edit.
//
// Rows of digits in base 64, from `0` to `o`: where
// a stretch of one width starts, 4 digits, and the
// width in columns, 1. A line holds 13 rows and a
// line break.

let widthTable: Str = r\"\"\"
""")
        for r in rows:
            f.write("  " + r + "\n")
        f.write('  """\n')
    print(version, len(digits) // 5, "rows")


main()
