#!/usr/bin/env python3
"""std/text/scripts/unicode_tables.py <folder>

Writes the Unicode tables from the files of the
Unicode Character Database in <folder>:

  std/text/src/text/tables.sndl
  std/text/tests/grapheme_cases.sndl
  std/text/tests/word_cases.sndl
  std/text/tests/sentence_cases.sndl
  compiler/runtime/src/runtime/unicode.sndl

Run from the root. The folder has these files, as
ICU keeps them in icu4c/source/data/unidata, and
GraphemeBreakTest.txt, WordBreakTest.txt and
SentenceBreakTest.txt from
icu4c/source/test/testdata:

  UnicodeData.txt  CaseFolding.txt  ppucd.txt
  DerivedNormalizationProps.txt

std/text/scripts/fetch-unicode.sh downloads them.
"""
import os
import sys

SIZE = 0x110000
HANGUL = (0xAC00, 0xD7A3)
ROW = 64

CATEGORIES = ("Lu Ll Lt Lm Lo Mn Mc Me Nd Nl No Pc Pd Ps Pe Pi Pf Po "
              "Sm Sc Sk So Zs Zl Zp Cc Cf Cs Co Cn").split()

# the numbers graphemes.sndl gives to the classes
CLASSES = {
    ("XX", False, "None"): 0,
    ("CR", False, "None"): 1,
    ("LF", False, "None"): 2,
    ("CN", False, "None"): 3,
    ("EX", False, "Extend"): 4,
    ("EX", False, "Linker"): 5,
    ("EX", False, "None"): 6,
    ("ZWJ", False, "Extend"): 7,
    ("RI", False, "None"): 8,
    ("PP", False, "None"): 9,
    ("SM", False, "None"): 10,
    ("L", False, "None"): 11,
    ("V", False, "None"): 12,
    ("T", False, "None"): 13,
    # each Hangul syllable; the code tells LV and LVT apart
    ("LV", False, "None"): 14,
    ("LVT", False, "None"): 14,
    ("XX", True, "None"): 15,
    ("XX", False, "Consonant"): 16,
    ("XX", False, "Linker"): 17,
}

# the numbers words.sndl gives to the classes, by
# Word_Break and Extended_Pictographic
WORD_CLASSES = {
    ("XX", False): 0,
    ("CR", False): 1,
    ("LF", False): 2,
    ("NL", False): 3,
    ("Extend", False): 4,
    ("FO", False): 4,
    ("ZWJ", False): 5,
    ("WSegSpace", False): 6,
    ("LE", False): 7,
    ("HL", False): 8,
    ("NU", False): 9,
    ("KA", False): 10,
    ("EX", False): 11,
    ("ML", False): 12,
    ("MN", False): 13,
    ("MB", False): 14,
    ("SQ", False): 15,
    ("DQ", False): 16,
    ("RI", False): 17,
    ("XX", True): 18,
    ("LE", True): 19,
}

# the numbers sentences.sndl gives to the classes, by
# Sentence_Break
SENTENCE_CLASSES = {
    ("XX",): 0,
    ("CR",): 1,
    ("LF",): 2,
    ("SE",): 3,
    ("EX",): 4,
    ("FO",): 4,
    ("SP",): 5,
    ("LO",): 6,
    ("UP",): 7,
    ("LE",): 8,
    ("NU",): 9,
    ("AT",): 10,
    ("ST",): 11,
    ("SC",): 12,
    ("CL",): 13,
}


def lines(folder, name):
    with open(os.path.join(folder, name), encoding="utf-8") as f:
        for line in f:
            line = line.split("#")[0].strip()
            if line:
                yield [x.strip() for x in line.split(";")]


def span(text):
    ends = text.split("..")
    return int(ends[0], 16), int(ends[-1], 16)


def digits(n, width):
    # n in base 64, the digits from `0` to `o`
    assert 0 <= n < 64 ** width, (n, width)
    out = ""
    for _ in range(width):
        out = chr(48 + n % 64) + out
        n //= 64
    return out


def runs(values):
    # (first, value) of each stretch of one value
    out = []
    for c, v in enumerate(values):
        if not out or out[-1][1] != v:
            out.append((c, v))
    return out


def read_characters(folder):
    category = ["Cn"] * SIZE
    combining = [0] * SIZE
    canonical, compatible, upper, lower = {}, {}, {}, {}
    first = None
    for f in lines(folder, "UnicodeData.txt"):
        c = int(f[0], 16)
        start = c
        if f[1].endswith(", First>"):
            first = c
            continue
        if f[1].endswith(", Last>"):
            start = first
        for x in range(start, c + 1):
            category[x] = f[2]
            combining[x] = int(f[3])
        if f[5]:
            parts = f[5].split()
            if parts[0].startswith("<"):
                compatible[c] = [int(x, 16) for x in parts[1:]]
            else:
                canonical[c] = [int(x, 16) for x in parts]
        if f[12]:
            upper[c] = int(f[12], 16)
        if f[13]:
            lower[c] = int(f[13], 16)
    return category, combining, canonical, compatible, upper, lower


def read_folding(folder):
    simple, full = {}, {}
    for f in lines(folder, "CaseFolding.txt"):
        c = int(f[0], 16)
        if f[1] == "C":
            simple[c] = int(f[2], 16)
        elif f[1] == "F":
            full[c] = [int(x, 16) for x in f[2].split()]
    return simple, full


def read_classes(folder, names, numbers):
    # The number of each character in `numbers`, by its
    # properties `names`.
    # ppucd.txt: a line of a character takes what it does
    # not say from its block, and a block from `defaults`
    out = []
    version = ""
    defaults, block, inside = {}, {}, (0, -1)
    for f in lines(folder, "ppucd.txt"):
        if f[0] == "ucd":
            version = f[1]
        if f[0] not in ("defaults", "block", "cp", "unassigned"):
            continue
        said = {}
        for x in f[2:]:
            k, _, v = x.partition("=")
            if v and k in names:
                said[k] = v
            elif x.lstrip("-") in names:
                said[x.lstrip("-")] = x[0] != "-"
        a, b = span(f[1])
        if f[0] == "defaults":
            defaults = {"ExtPict": False, **said}
            out = [tuple(defaults[x] for x in names)] * SIZE
            continue
        if f[0] == "block":
            block, inside = {**defaults, **said}, (a, b)
        if f[0] == "cp" and inside[0] <= a <= inside[1]:
            have = {**block, **said}
        else:
            have = {**defaults, **said}
        k = tuple(have[x] for x in names)
        for c in range(a, b + 1):
            out[c] = k
    return version, [numbers[k] for k in out]


def read_exclusions(folder):
    out = set()
    for f in lines(folder, "DerivedNormalizationProps.txt"):
        if f[1] == "Full_Composition_Exclusion":
            a, b = span(f[0])
            out.update(range(a, b + 1))
    return out


def mapping_runs(mapping):
    # (first, last, step, delta): characters one or two
    # apart that move by the same distance
    out = []
    for c in sorted(mapping):
        delta = mapping[c] - c
        if out:
            first, last, step, d = out[-1]
            gap = c - last
            if d == delta and gap in (1, 2) and step in (0, gap):
                out[-1] = (first, c, gap, d)
                continue
        out.append((c, c, 0, delta))
    return [(a, b, s or 1, d) for a, b, s, d in out]


def literal(name, comment, text):
    rows = [text[i:i + ROW] for i in range(0, len(text), ROW)]
    body = "\n".join("  " + r for r in rows)
    return '%s\nlet %s: Str = r"""\n%s\n  """\n' % (comment, name, body)


def text_tables(folder, version):
    category, combining, canonical, compatible, _, _ = \
        read_characters(folder)
    simple, full = read_folding(folder)
    _, classes = read_classes(
        folder, ("GCB", "ExtPict", "InCB"), CLASSES)
    _, word_classes = read_classes(
        folder, ("WB", "ExtPict"), WORD_CLASSES)
    _, sentence_classes = read_classes(
        folder, ("SB",), SENTENCE_CLASSES)
    excluded = read_exclusions(folder)

    def spread(c, every):
        # the whole decomposition
        parts = canonical.get(c) or (every and compatible.get(c))
        if not parts:
            return [c]
        return [y for x in parts for y in spread(x, every)]

    out = []
    out.append(literal(
        "categoryTable",
        "// Where each stretch of one category starts, 4\n"
        "// digits, and the category, 1.",
        "".join(digits(c, 4) + digits(CATEGORIES.index(v), 1)
                for c, v in runs(category))))
    out.append(literal(
        "classTable",
        "// Where each stretch of one grapheme class\n"
        "// starts, 4 digits, and the class, 1.",
        "".join(digits(c, 4) + digits(v, 1) for c, v in runs(classes))))
    out.append(literal(
        "wordTable",
        "// The same for the classes of words.",
        "".join(digits(c, 4) + digits(v, 1)
                for c, v in runs(word_classes))))
    out.append(literal(
        "sentenceTable",
        "// The same for the classes of sentences.",
        "".join(digits(c, 4) + digits(v, 1)
                for c, v in runs(sentence_classes))))
    out.append(literal(
        "foldTable",
        "// Folding to one character: the first and the\n"
        "// last of a run, 3 digits each, the step, 1, and\n"
        "// 131072 with the distance added, 3.",
        "".join(digits(a, 3) + digits(b, 3) + digits(s, 1)
                + digits(d + 0x20000, 3)
                for a, b, s, d in mapping_runs(
                    {c: v for c, v in simple.items() if c not in full}))))
    out.append(literal(
        "longFoldTable",
        "// Folding to more: the character and the three\n"
        "// it gives, 3 digits each, with 0 for none.",
        "".join("".join(digits(x, 3) for x in
                        ([c] + full[c] + [0, 0])[:4])
                for c in sorted(full))))
    out.append(literal(
        "combiningTable",
        "// Where each stretch of one combining class\n"
        "// starts, 3 digits, and the class, 2.",
        "".join(digits(c, 3) + digits(v, 2) for c, v in runs(combining))))
    pairs = sorted(canonical)
    out.append(literal(
        "canonicalTable",
        "// A character and the one or two it is made of,\n"
        "// 3 digits each, with 0 for no second.",
        "".join("".join(digits(x, 3) for x in ([c] + canonical[c] + [0])[:3])
                for c in pairs)))
    # which rows of canonicalTable to put together again, in
    # the order of what they are made of
    back = sorted((canonical[c], i) for i, c in enumerate(pairs)
                  if len(canonical[c]) == 2 and c not in excluded)
    out.append(literal(
        "composeTable",
        "// The rows of canonicalTable that are put\n"
        "// together again, 2 digits each, in the order\n"
        "// of their two parts.",
        "".join(digits(i, 2) for _, i in back)))
    index, parts = "", []
    seen = {}
    for c in range(SIZE):
        if c not in canonical and c not in compatible:
            continue
        whole = spread(c, True)
        if whole == spread(c, False):
            continue
        key = tuple(whole)
        if key not in seen:
            seen[key] = len(parts)
            parts.extend(whole)
        index += digits(c, 3) + digits(seen[key], 3) + digits(len(whole), 1)
    out.append(literal(
        "compatibleTable",
        "// A character that Nfkd and Nfkc change, 3\n"
        "// digits, where its parts start in partTable, 3,\n"
        "// and how many there are, 1.",
        index))
    out.append(literal(
        "partTable",
        "// The parts, 3 digits each.",
        "".join(digits(x, 3) for x in parts)))

    head = """// std/text/src/text/tables.sndl
// SPDX-License-Identifier: Unicode-3.0
// SPDX-FileCopyrightText: 1991-2026 Unicode, Inc.
// Written by std/text/scripts/unicode_tables.py
// from the data of Unicode %s. Do not edit.
//
// Each table is rows of digits in base 64, from `0`
// to `o`, sorted by the first number of a row. The
// text has a line break after each 64 digits, which
// `digits` in lookup.sndl steps over.

let tableVersion: Str = "%s"

""" % (version, version)
    return head + "\n".join(out)


def runtime_tables(folder, version):
    category, _, _, _, upper, lower = read_characters(folder)
    letters = []
    for c, v in enumerate(category):
        if v[0] != "L":
            continue
        if letters and letters[-1][1] == c - 1:
            letters[-1][1] = c
        else:
            letters.append([c, c])

    def cased(mapping):
        return "".join("%06x%06x%x%06x" % (a, b, s, d + 0x800000)
                       for a, b, s, d in mapping_runs(mapping))
    return """// compiler/runtime/src/runtime/unicode.sndl
// SPDX-License-Identifier: Unicode-3.0
// SPDX-FileCopyrightText: 1991-2026 Unicode, Inc.
// Written by std/text/scripts/unicode_tables.py
// from the data of Unicode %s. Do not edit.

// The ranges of the letters (category L), each
// 12 hex digits: the first and the last.
fn letterTable(): Int =
  rtLit("%s")

// The simple lower case mapping, each 19 hex
// digits: first, last, step, 0x800000 + delta.
fn lowerTable(): Int =
  rtLit("%s")

// The simple upper case mapping, as lowerTable.
fn upperTable(): Int =
  rtLit("%s")
""" % (version, "".join("%06x%06x" % (a, b) for a, b in letters),
       cased(lower), cased(upper))


def break_cases(folder, version, what, source, view):
    rows = []
    for f in lines(folder, source):
        groups = [g.split() for g in f[0].split("\u00f7")]
        rows.append("/".join(
            " ".join(x for x in g if x != "\u00d7").lower()
            for g in groups if g))
    return """// std/text/tests/%s_cases.sndl
// SPDX-License-Identifier: Unicode-3.0
// SPDX-FileCopyrightText: 1991-2026 Unicode, Inc.
// Written by std/text/scripts/unicode_tables.py
// from %s of Unicode %s.
// Do not edit.

import std/text {
  %s,
}

// The code points of a text in hex, with a slash
// where one %s ends and the next begins.
let cases: Str = r\"\"\"
%s
  \"\"\"

fn textOf(codes: Str): Str =
  var out = ""
  for code in codes.split(" ")
    var n = 0
    for b in code.bytes
      let d = b.toInt
      n = n * 16 + (if d >= 97 then d - 87 else d - 48)
    let c = n.toU32.char orelse bug("no character: {code}")
    out = out + "{c}"
  out

test "the tables have the version of the cases" {
  assert unicodeVersion() == "%s"
}

test "%s of each case of Unicode's own test" {
  var n = 0
  for line in cases.lines
    let want = line.split("/").map(textOf)
    let got = want.join("").%s.toList
    if got != want then bug("wrong: {line}")
    n += 1
  assert n == %d
}
""" % (what, source, version,
       ", ".join(sorted((view, "unicodeVersion"))), what,
       "\n".join("  " + r for r in rows), version, view, view,
       len(rows))


def main(folder):
    version = read_classes(folder, ("WB", "ExtPict"), WORD_CLASSES)[0]
    if version.endswith(".0.0"):
        version = version[:-2]
    for path, text in (
            ("std/text/src/text/tables.sndl",
             text_tables(folder, version)),
            ("std/text/tests/grapheme_cases.sndl",
             break_cases(folder, version, "grapheme",
                         "GraphemeBreakTest.txt", "graphemes")),
            ("std/text/tests/word_cases.sndl",
             break_cases(folder, version, "word",
                         "WordBreakTest.txt", "wordPieces")),
            ("std/text/tests/sentence_cases.sndl",
             break_cases(folder, version, "sentence",
                         "SentenceBreakTest.txt", "sentences")),
            ("compiler/runtime/src/runtime/unicode.sndl",
             runtime_tables(folder, version))):
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
        print("%s: %d bytes" % (path, len(text)))


main(sys.argv[1])
