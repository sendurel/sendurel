#!/usr/bin/env python3
"""ext/locale/scripts/case_tables.py <unidata folder>

Writes data/case/ from SpecialCasing.txt,
DerivedCoreProperties.txt and ppucd.txt, which stand in
icu/source/data/unidata of ICU's source. Run from the
root.

  several.txt   letters that become several in upper
                case, as `ß:SS `
  letters.txt   those letters alone
  cased.txt     letters with a case
  ignored.txt   characters that do not end a word for
                the final sigma, such as marks
  dotted.txt    letters with a dot that an accent takes
                away

All but the first are ranges, each a row such as
`00041-0005a ` in base 16. The rows are of one size and
in order, so that a letter is found without reading
them all.
"""
import pathlib
import re
import sys

root = pathlib.Path(sys.argv[1])


def rows(name):
    for line in open(root / name, encoding="utf-8"):
        line = line.split("#")[0].strip()
        if line:
            yield [f.strip() for f in line.split(";")]


def ranges(points):
    out = []
    for c in sorted(points):
        if out and out[-1][1] == c - 1:
            out[-1][1] = c
        else:
            out.append([c, c])
    return "".join(f"{a:05x}-{b:05x} " for a, b in out)


def text(codes):
    return "".join(chr(int(c, 16)) for c in codes.split())


several = {text(f[0]): text(f[3]) for f in rows("SpecialCasing.txt")
           # one more field is a condition
           if len(f) == 5 and " " in f[3]}
found = {"Cased": set(), "Case_Ignorable": set()}
for f in rows("DerivedCoreProperties.txt"):
    if f[1] in found:
        a, _, b = f[0].partition("..")
        found[f[1]].update(range(int(a, 16), int(b or a, 16) + 1))
dotted = set()
for line in open(root / "ppucd.txt", encoding="utf-8"):
    f = line.strip().split(";")
    if f[0] in ("block", "cp") and "SD" in f[2:]:
        assert f[0] == "cp", line
        a, _, b = f[1].partition("..")
        dotted.update(range(int(a, 16), int(b or a, 16) + 1))
files = {
    "several": "".join(f"{a}:{b} " for a, b in several.items()),
    "letters": ranges(map(ord, several)),
    "cased": ranges(found["Cased"]),
    "ignored": ranges(found["Case_Ignorable"]),
    "dotted": ranges(dotted),
}
folder = pathlib.Path("ext/locale/data/case")
folder.mkdir(exist_ok=True)
for name, body in files.items():
    (folder / f"{name}.txt").write_text(body, encoding="utf-8", newline="\n")
print(len(several), "letters,", len(dotted), "with a dot,",
      sum(len(b.encode()) for b in files.values()), "bytes")
