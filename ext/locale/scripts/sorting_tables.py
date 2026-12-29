#!/usr/bin/env python3
"""ext/locale/scripts/sorting_tables.py <export>

Writes data/sorting/ from the output of
sorting_export.cpp. Run from the root.

The weights are numbered anew, in the same order.
An element is one number:
  primary, 33 bits; secondary, 15; tertiary, 14
- A primary of the root order is its rank times
  65536. A language puts its own ones between.
- A character of Han, or one not assigned, has 2^32
  and its code point: see `implicit`.
- Secondaries and tertiaries are numbered with a gap
  where a language puts its own. The case (0, 1, 2)
  stands above the tertiary, times 4096.

root.bin, all numbers with the low byte first:
  the size of the table of blocks, of the values and
  of the elements, 4 bytes each
  blocks: 2 bytes for each 64 code points below
    U+20000, then for U+E0000 to U+E0FFF
  values: 64 of 4 bytes for each block; 0 is not
    assigned; with the top bit clear a primary rank,
    16 bits, a place in the list of
    secondaries, 9, and a place in the
    list of tertiaries, 6; with the top bit set a
    place in the elements, 24 bits, and a count, 7
  elements: 4 bytes, as a value of one element, or
    with the top bit set a place in the list of
    tertiaries, 7 bits, and an implicit primary, 24
root.txt:
  t   the list of tertiaries
  s   the list of secondaries
  r   more of the tertiaries from the place 64 on, each with its
      secondary, for an implicit primary
  v   the last primary of spaces and punctuation
  0   the primary of the digit 0
  S   first and last of the Seal characters, which
      stand in one row, and the element of the first
  U   the ranges of Han, first and last
  characters and their elements, where several
  characters count as one
marks.txt: the ranges of marks, first and last, and
  their combining classes, each row of one size
<xx>.txt: a part for the language and one for each
  variant, after a line such as `=Hant`
  !   `u` for capitals first, `b` for accents from
      the end, `s` for punctuation left out
  @   the order of the scripts: `first:last:new` for
      each range of primaries that moves
  *   an element, and characters that each have a
      primary one higher than the one before
  +   a secondary, characters of Han and elements:
      each has them, and in the last one the secondary,
      one higher than the character before
  characters and their elements
Characters are code points in base 16, and so are
elements.
"""
import pathlib
import struct
import sys

out = pathlib.Path("ext/locale/data/sorting")
HAN = 1 << 32
COMMON = 0x500

root = {}          # code points -> [(p, s, case, t)]
tailored = {}      # tag -> its settings, moves and strings
han_ranges = []
mark_ranges = []
mark_class = {}
han_by_primary = {}  # the character of each
current = None
for line in open(sys.argv[1], encoding="ascii"):
    kind, rest = line[0], line[2:].rstrip("\n")
    if kind in "RT":
        left, right = rest.split(";")
        key = tuple(int(c, 16) for c in left.split())
        ces = [tuple(int(x, 16) for x in ce.split(".")) for ce in right.split()]
        # marks of ICU for the start of a script
        if 0xFDD0 in key or 0xFDD1 in key:
            continue
        if kind == "R":
            root[key] = ces
        else:
            current["strings"][key] = ces
    elif kind == "U":
        han_ranges.append(tuple(int(x, 16) for x in rest.split()))
    elif kind == "M":
        a, b, k = (int(x, 16) for x in rest.split())
        mark_ranges.append((a, b, k))
        mark_class.update(dict.fromkeys(range(a, b + 1), k))
    elif kind == "P":
        c, p = (int(x, 16) for x in rest.split())
        han_by_primary[p] = c
    elif kind == "H":
        han_first = int(rest, 16)
    elif kind == "h":
        han_last = int(rest, 16)
    elif kind == "L":
        tag, *pairs = rest.split()
        current = dict(p.split("=") for p in pairs)
        current["strings"], current["moves"], current["own"] = {}, {}, {}
        tailored[tag] = current
    elif kind in "Oo":
        a, b = (int(x, 16) for x in rest.split())
        current["moves" if kind == "O" else "own"][a] = b


def is_han(c):
    return any(a <= c <= b for a, b in han_ranges)


def implicit(c):
    if 0x4E00 <= c <= 0x9FFF or 0xF900 <= c <= 0xFAFF:
        return HAN + c
    return HAN + (0x200000 if is_han(c) else 0x400000) + c


han_order = sorted((c for a, b in han_ranges for c in range(a, b + 1)), key=implicit)

# ---- the ranks of the root order

primaries = sorted({ce[0] for ces in root.values() for ce in ces})
low = [p for p in primaries if p < han_first]
top = [p for p in primaries if p > han_last]
rank = {p: i << 16 for i, p in enumerate(low)}
for i, p in enumerate(top):
    rank[p] = HAN + 0x600000 + i
for p, c in han_by_primary.items():
    rank[p] = implicit(c)
assert low[0] == 0 and len(low) < 65536
def last_up_to(sorted_list, x):
    lo, hi = 0, len(sorted_list)
    while lo < hi:
        mid = (lo + hi) // 2
        if sorted_list[mid] <= x:
            lo = mid + 1
        else:
            hi = mid
    return sorted_list[lo - 1]


def spaced(weights, field):
    """Numbers for the weights of the root, with room
    after each for the ones any language puts there."""
    room, known = {}, set(weights)
    for t in tailored.values():
        after = {}
        for w in {ce[field] for ces in t["strings"].values() for ce in ces}:
            if w not in known:
                base = last_up_to(weights, w)
                after[base] = after.get(base, 0) + 1
        for base, n in after.items():
            room[base] = max(room.get(base, 0), n)
    numbers, next_one = {}, 0
    for w in weights:
        numbers[w] = next_one
        next_one += 1 + room.get(w, 0)
    return numbers


seconds = sorted({ce[1] for ces in root.values() for ce in ces} | {0, COMMON})
assert len(seconds) < 512
second = spaced(seconds, 1)
thirds = sorted({ce[3] for ces in root.values() for ce in ces} | {0, COMMON})
assert len(thirds) < 64
third = spaced(thirds, 3)
assert max(second.values()) < 1 << 15 and max(third.values()) < 1 << 12
kinds = sorted({ce[2:] for ces in root.values() for ce in ces})
assert len(kinds) <= 64
# some radicals differ from their character in the
# secondary
radical = sorted({ce[1:] for ces in root.values() for ce in ces
                  if ce[0] >= han_first and ce[1] != COMMON})
assert len(radical) <= 64


def full(p, s, case, t):
    return p << 29 | s << 14 | case << 12 | t


def element(ce):
    p, s, case, t = ce
    return full(rank[p], second[s], case, third[t])


table = {key: [element(ce) for ce in ces] for key, ces in root.items()}

# ---- root.bin

elements, places = [], {}


def small(ce):
    p, s, case, t = ce
    kind = kinds.index((case, t))
    if p >= han_first:
        if s != COMMON:
            kind = 64 + radical.index(ce[1:])
        return 1 << 31 | kind << 24 | rank[p] - HAN
    return (rank[p] >> 16) << 15 | seconds.index(s) << 6 | kind


def value(c):
    ces = root.get((c,))
    if ces is None:
        return 0
    if len(ces) == 1 and ces[0][0] < han_first:
        return small(ces[0])
    many = tuple(small(ce) for ce in ces)
    if many not in places:
        places[many] = len(elements)
        elements.extend(many)
    return 1 << 31 | places[many] << 7 | len(many)


blocks, values, known = [], [], {}
for start in [*range(0, 0x20000, 64), *range(0xE0000, 0xE1000, 64)]:
    block = tuple(value(c) for c in range(start, start + 64))
    if block not in known:
        known[block] = len(known)
        values.extend(block)
    blocks.append(known[block])
# Seal characters, 11,328 of them, stand in one row
seal = sorted(k[0] for k in root if 0x20000 <= k[0] < 0xE0000)
common = full(0, second[COMMON], 0, third[COMMON])
seal_first = table[(seal[0],)][0]
assert seal[-1] - seal[0] + 1 == len(seal)
for i, c in enumerate(seal):
    assert table[(c,)] == [seal_first + (i << 16 + 29)], hex(c)
assert max(k[0] for k in root) < 0xE1000
out.mkdir(exist_ok=True)
for old in out.iterdir():
    old.unlink()
data = struct.pack("<III", len(blocks), len(values), len(elements))
data += struct.pack(f"<{len(blocks)}H", *blocks)
data += struct.pack(f"<{len(values)}I", *values)
data += struct.pack(f"<{len(elements)}I", *elements)
(out / "root.bin").write_bytes(data)
print("root.bin", len(data), "bytes,", len(low), "primaries,",
      len(known), "blocks,", len(elements), "elements")


def written(numbers):
    return " ".join(f"{n:x}" for n in numbers)


lines = ["t\t" + written(case << 12 | third[t] for case, t in kinds),
         "s\t" + written(second[s] for s in seconds),
         "r\t" + written(second[s] << 14 | case << 12 | third[t]
                         for s, case, t in radical),
         f"v\t{rank[last_up_to(low, 0xBFFFFFF)]:x}",
         f"0\t{rank[root[(0x30,)][0][0]]:x}",
         f"S\t{seal[0]:x}\t{seal[-1]:x}\t{seal_first:x}",
         "U\t" + " ".join(f"{a:x}-{b:x}" for a, b in han_ranges)]
for key in sorted(k for k in table if len(k) > 1):
    lines.append(written(key) + "\t" + written(table[key]))
(out / "marks.txt").write_text(" ".join(
    f"{a:05x}-{b:05x}:{k:02x}" for a, b, k in mark_ranges) + "\n",
    newline="\n")
(out / "root.txt").write_text("\n".join(lines) + "\n", newline="\n")

# ---- the languages


def combining(c):
    return c in mark_class


# the strings of several characters, by the first one
of_root = {}
for key in sorted(table, key=len, reverse=True):
    if len(key) > 1:
        of_root.setdefault(key[0], []).append(key)


def look_up(text, own, several):
    """What the package gives: the same steps as in sorting.sndl."""
    text = list(text)
    result = []
    while text:
        match = tuple(text[:1])
        for key in several.get(text[0], ()):
            if tuple(text[:len(key)]) == key:
                match = key
                break
        rest = text[len(match):]
        # marks that stand further on may still join
        last, i = 0, 0
        while i < len(rest) and combining(rest[i]):
            k = mark_class[rest[i]]
            longer = match + (rest[i],)
            if last != k and (longer in own or longer in table) \
                    and longer in several.get(match[0], ()):
                match = longer
                del rest[i]
                continue
            last = k
            i += 1
        ces = own.get(match) or (own[match] if match in own else table.get(match))
        if ces is None:
            ces = [full(implicit(match[0]), second[COMMON], 0, third[COMMON])]
        result += ces
        text = rest
    return result


def numbered(ces, known_weights, ranks):
    """Weights of a language: each between two of the root."""
    groups = {}
    for w in ces:
        if w not in ranks:
            groups.setdefault(last_up_to(known_weights, w), []).append(w)
    new = dict(ranks)
    for base, ws in groups.items():
        ws.sort()
        for i, w in enumerate(ws):
            new[w] = ranks[base] + i + 1
    return new


def part(tag):
    t = tailored[tag]
    text = []
    flags = ("u" if t["case"] == "25" else "") + ("b" if t["back"] == "1" else "") \
        + ("s" if t["shifted"] == "1" else "")
    assert t["case"] in ("16", "25") and t["strength"] == "2" and t["top"] == "BFFFFFF"
    if flags:
        text.append("!\t" + flags)
    strings = t["strings"]
    every = [ce for ces in strings.values() for ce in ces]
    ps = numbered({ce[0] for ce in every if ce[0] < han_first}, low,
                  {p: rank[p] for p in low})
    ss = numbered({ce[1] for ce in every}, seconds, second)
    ts = numbered({ce[3] for ce in every}, thirds, third)

    # stretches of primaries that move together; the ones
    # of the language may leave the one before them
    if t["moves"]:
        points = [(rank[p], p, q) for p, q in t["moves"].items() if p < han_first]
        points += [(ps[p], p, t["own"][p]) for p in ps if p not in rank]
        points.append((HAN, han_last, t["moves"][han_last]))
        points.sort()
        ends = [n[0] - 1 for n in points[1:]] + [HAN + 0x3FFFFF]
        # neighbors that stay neighbors are one stretch
        order = sorted(range(len(points)), key=lambda i: points[i][2])
        place, before_it, stretches = 1 << 16, None, []
        for i in order:
            if before_it is not None and i == before_it + 1:
                stretches[-1][1] = ends[i]
            else:
                stretches.append([points[i][0], ends[i], place])
            place += ends[i] - points[i][0] + 1
            before_it = i
        moved = [s for s in stretches if s[0] != s[2]]
        text.append("@\t" + " ".join(f"{a:x}:{b:x}:{c:x}" for a, b, c in sorted(moved)))

    def own_primary(key, ce):
        if ce[0] < han_first:
            return ps[ce[0]]
        if ce[0] in rank:
            return rank[ce[0]]
        # a character of Han as it stands in the root
        raise KeyError(key, ce)

    own, several = {}, {c: list(k) for c, k in of_root.items()}
    singles, others, spoken = [], [], []
    for key in sorted(strings, key=lambda k: (len(k), k)):
        ces = [full(own_primary(key, ce), ss[ce[1]], ce[2], ts[ce[3]])
               for ce in strings[key]]
        if look_up(key, own, several if len(key) > 1 else {}) == ces:
            continue
        own[key] = ces
        if len(key) > 1 and key not in table:
            keys = several.setdefault(key[0], [])
            keys.append(key)
            keys.sort(key=len, reverse=True)
        common = full(0, second[COMMON], 0, third[COMMON])
        if len(key) == 1 and len(ces) == 1 and ces[0] & (1 << 29) - 1 == common:
            singles.append((ces[0], key[0]))
        elif len(key) == 1 and is_han(key[0]) and len(ces) > 1:
            # sorts as another text does, but for the
            # secondary of the last element
            s_ = ces[-1] >> 14 & 0x7fff
            plain = (*ces[:-1], ces[-1] - (s_ << 14))
            spoken.append((plain, s_, key[0]))
        else:
            others.append(key)
    singles.sort()
    spoken.sort()
    rows = []
    for plain, s_, c in spoken:
        if rows and rows[-1][0] == plain and rows[-1][1] + len(rows[-1][2]) == s_:
            rows[-1][2].append(c)
        else:
            rows.append((plain, s_, [c]))
    for plain, s_, cs in rows:
        text.append(f"+\t{s_:x}\t" + "".join(map(chr, cs)) + "\t" + written(plain))
    runs = []
    for ce, c in singles:
        if runs and runs[-1][0] + (len(runs[-1][1]) << 29) == ce and not combining(c):
            runs[-1][1].append(c)
        else:
            runs.append((ce, [c]))
    for ce, cs in runs:
        if len(cs) == 1:
            text.append(f"{cs[0]:x}\t{ce:x}")
        else:
            text.append(f"*\t{ce:x}\t" + "".join(map(chr, cs)))
    for key in others:
        text.append(written(key) + "\t" + written(own[key]))
    return text


files = {}
for tag in tailored:
    language, _, variant = tag.partition("-")
    files.setdefault(language, {})[variant] = part(tag)
total = 0
for language, parts in files.items():
    base = parts.get("", [])
    text = list(base)
    for variant, lines in parts.items():
        if variant and lines != base:
            text += ["=" + variant, *lines]
    if text:
        body = "\n".join(text) + "\n"
        (out / f"{language}.txt").write_text(body, encoding="utf-8", newline="\n")
        total += len(body.encode())
print(len(list(out.glob("*.txt"))) - 2, "languages,", total, "bytes")
