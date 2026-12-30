#!/usr/bin/env python3
"""ext/emoji/scripts/emoji_tables.py <folder>

Writes the tables of ext/emoji from the files that
fetch-emoji.sh downloads to <folder>:

  ext/emoji/data/emoji.tsv    a line for each emoji
  ext/emoji/data/names.tsv    from a name to its key
  ext/emoji/data/codes.tsv    from a code to its key
  ext/emoji/data/groups.tsv   the groups in order
  ext/emoji/src/emoji/version.sndl

A key is the emoji without U+FE0F. The first three
are sorted by the bytes of their first field. Run
from the root.

An emoji with one skin tone has no line when it
follows from the plain one: the tone stands after
the first character, and in the name after the
first colon, or after a new one at the end. This
script checks each of them. The others, the couples
with two tones, have lines that name the plain one.
"""
import json
import os
import re
import sys

TONES = {0x1F3FB: "light", 0x1F3FC: "medium-light", 0x1F3FD: "medium",
         0x1F3FE: "medium-dark", 0x1F3FF: "dark"}
SHOWN = 0xFE0F
OUT = "ext/emoji/"


def read(folder):
    version, group, sub, out = "", "", "", []
    with open(os.path.join(folder, "emoji-test.txt"), encoding="utf-8") as f:
        for line in f:
            if line.startswith("# Version:"):
                version = line.split(":")[1].strip()
            elif line.startswith("# group:"):
                group = line.split(":", 1)[1].strip()
            elif line.startswith("# subgroup:"):
                sub = line.split(":", 1)[1].strip()
            elif line.strip() and line[0] != "#":
                codes, rest = line.split(";", 1)
                status, note = rest.split("#", 1)
                m = re.match(r"\s*\S+ E(\d+\.\d+) (.*)", note)
                if status.strip() in ("fully-qualified", "component"):
                    out.append((tuple(int(x, 16) for x in codes.split()),
                                m[1], m[2].strip(), group, sub))
    return version, out


def text(codes):
    return "".join(map(chr, codes))


def key(codes):
    return text(c for c in codes if c != SHOWN)


def plain(codes):
    return tuple(c for c in codes if c not in TONES)


def toned_name(name, tone):
    said = TONES[tone] + " skin tone"
    if ": " in name:
        return name.replace(": ", ": " + said + ", ", 1)
    return name + ": " + said


def name_key(name):
    # how names.tsv is searched: `nameKey` in emoji.sndl
    name = name.lower().replace("\u2019", "'")
    return name.replace("\u201c", '"').replace("\u201d", '"')


def write(path, rows):
    rows = sorted(rows, key=lambda r: r[0].encode())
    assert len({r[0] for r in rows}) == len(rows), path
    for r in rows:
        assert not any(c in x for x in r for c in "\t\n"), r
    with open(OUT + path, "w", encoding="utf-8", newline="\n") as f:
        f.writelines("\t".join(r) + "\n" for r in rows)


def main(folder):
    version, emoji = read(folder)
    by_key = {key(e[0]): e for e in emoji}
    by_name = {e[2]: e for e in emoji}
    assert len(by_key) == len(emoji) == len(by_name)
    with open(os.path.join(folder, "gemoji.json"), encoding="utf-8") as f:
        codes = {key(map(ord, g["emoji"])): g["aliases"] for g in json.load(f)}
    assert not set(codes) - set(by_key)

    groups, toned, rows, derived = [], {}, [], 0
    for codes_, since, name, group, sub in emoji:
        if (group, sub) not in groups:
            groups.append((group, sub))
        tones = [c for c in codes_ if c in TONES]
        if not tones or group == "Component":
            rows.append((codes_, since, name, group, sub, ""))
            continue
        base = by_key.get(key(plain(codes_)))
        if base and len(tones) == 1:
            b = base[0]
            rest = b[2:] if b[1:2] == (SHOWN,) else b[1:]
            assert (b[0], tones[0]) + rest == codes_, name
            assert toned_name(base[2], tones[0]) == name, name
            toned.setdefault(key(b), []).append(since)
            derived += 1
            continue
        if not base:
            # a couple of one sign: `handshake`
            base = by_name[name.split(":")[0]]
        rows.append((codes_, since, name, group, sub, key(base[0])))
    for k, v in toned.items():
        assert len(v) == 5 and len(set(v)) == 1, k

    write("data/emoji.tsv", [
        (key(c), text(c) if SHOWN in c else "", name,
         str(groups.index((group, sub))), since,
         toned.get(key(c), [""])[0], base, str(order),
         " ".join(codes.get(key(c), [])))
        for order, (c, since, name, group, sub, base) in enumerate(rows)])
    write("data/names.tsv", [(name_key(r[2]), key(r[0])) for r in rows])
    write("data/codes.tsv", [(a, k) for k, v in codes.items() for a in v])
    with open(OUT + "data/groups.tsv", "w", encoding="utf-8") as f:
        f.writelines("%s\t%s\n" % g for g in groups)
    with open(OUT + "src/emoji/version.sndl", "w", encoding="utf-8") as f:
        f.write("""// ext/emoji/src/emoji/version.sndl
// Written by ext/emoji/scripts/emoji_tables.py.
// Do not edit.

let tableVersion: Str = "%s"
""" % version)
    print("Unicode %s: %d emoji, %d lines, %d with a tone from a rule"
          % (version, len(emoji), len(rows), derived))


main(sys.argv[1])
