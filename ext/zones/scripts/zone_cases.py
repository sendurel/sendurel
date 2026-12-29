#!/usr/bin/env python3
"""ext/zones/scripts/zone_cases.py <folder>

Writes <folder>/cases.tsv for check_zones.sndl: what
Python's zoneinfo says about each zone that
fetch-zones.sh compiled. A line is one of:
  z  name
  i  second  offset  saving  short name
     (an instant)
  c  second  the second of the next change
  l  second  one offset, or two with a word
     (a local time, as a second with the offset 0)
The seconds are around each change of the zone, up
to 2045 and in the years 2096 to 2105, and random
ones between.
"""
import pathlib
import random
import sys
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

root = pathlib.Path(sys.argv[1])
rnd = random.Random(1)
epoch = datetime(1970, 1, 1)
utc = epoch.replace(tzinfo=timezone.utc)


def seconds(d):
    return d.days * 86400 + d.seconds


def at(zone, second):
    d = (utc + timedelta(seconds=second)).astimezone(zone)
    return seconds(d.utcoffset()), int(bool(d.dst())), d.tzname()


def changes(zone, low, high):
    """The seconds where what the zone says changes."""
    step = 5 * 86400
    found = []
    last = at(zone, low)
    for s in range(low + step, high, step):
        now = at(zone, s)
        if now != last:
            a, b = s - step, s
            while b - a > 1:
                m = (a + b) // 2
                if at(zone, m) == last:
                    a = m
                else:
                    b = m
            found.append(b)
            last = now
    return found


def local(zone, second):
    d = epoch + timedelta(seconds=second)
    offsets = [seconds(d.replace(tzinfo=zone, fold=f).utcoffset())
               for f in (0, 1)]
    if offsets[0] == offsets[1]:
        return f"{offsets[0]}"
    there = at(zone, second - offsets[0])[0] == offsets[0]
    return f"{offsets[0]}\t{offsets[1]}\t{'twice' if there else 'skipped'}"


def year(y):
    return seconds(datetime(y, 1, 1) - epoch)


files = root / "zones"
seen = {}
with open(root / "cases.tsv", "w", newline="\n") as out:
    for path in sorted(p for p in files.rglob("*") if p.is_file()):
        name = path.relative_to(files).as_posix()
        body = path.read_bytes()
        if name == "Factory":
            continue
        if body in seen:
            out.write(f"s\t{name}\t{seen[body]}\n")
            continue
        seen[body] = name
        out.write(f"z\t{name}\n")
        with open(path, "rb") as f:
            zone = ZoneInfo.from_file(f, key=name)
        near = changes(zone, year(1840), year(2045))
        for a, b in zip([year(1840)] + near, near):
            out.write(f"c\t{a}\t{b}\n")
        all_changes = near + changes(zone, year(2096), year(2105))
        instants = [rnd.randrange(year(1800), year(2300)) for _ in range(100)]
        locals_ = [rnd.randrange(year(1800), year(2300)) for _ in range(100)]
        for c in all_changes:
            instants += [c - 1, c, c + 1]
            for o in {at(zone, c - 1)[0], at(zone, c)[0]}:
                locals_ += [c + o - 1, c + o, c + o + 1, c + o + 1800]
        for s in instants:
            out.write("i\t%d\t%d\t%d\t%s\n" % (s, *at(zone, s)))
        for s in locals_:
            out.write(f"l\t{s}\t{local(zone, s)}\n")
print(f"{len(seen)} zones written")
