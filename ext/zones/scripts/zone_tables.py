#!/usr/bin/env python3
"""ext/zones/scripts/zone_tables.py <folder>

Writes the data of ext/zones from the folder that
fetch-zones.sh fills:
  data/zones.tzif   the compiled zones, one after
                    another, each kept once
  data/zones.tsv    name, start and size in
                    zones.tzif, and the name in
                    Windows; sorted by name
  data/windows.tsv  name in Windows, IANA name, and
                    the regions with another one,
                    as DE=Europe/Berlin
  src/zones/version.sndl   the release
Run from the root.
"""
import pathlib
import sys
import xml.etree.ElementTree as xml

root = pathlib.Path(sys.argv[1])
package = pathlib.Path("ext/zones")

names = {}
for file in (root / "zones").rglob("*"):
    if file.is_file():
        names[file.relative_to(root / "zones").as_posix()] = file.read_bytes()
# a mark for a machine that has no zone set
del names["Factory"]

# The names of CLDR. It keeps the first name a zone
# had, as Asia/Calcutta, so the one that zone.tab
# lists is put in its place.
listed = {line.split("\t")[2].strip()
          for line in open(root / "tz/zone.tab", encoding="utf-8")
          if not line.startswith("#")}
same = {}
for t in xml.parse(root / "timezone.xml").iter("type"):
    group = t.get("alias", "").split()
    for name in group:
        same[name] = group


def today(name):
    if name in listed:
        return name
    new = [n for n in same.get(name, []) if n in listed]
    assert len(new) <= 1, (name, new)
    return new[0] if new else name


windows = {}
to_windows = {}
for m in xml.parse(root / "windowsZones.xml").iter("mapZone"):
    other, region = m.get("other"), m.get("territory")
    kinds = [today(n) for n in m.get("type").split()]
    assert all(n in names for n in kinds), kinds
    for n in m.get("type").split():
        for s in same.get(n, [n]):
            assert to_windows.setdefault(s, other) == other, s
    # the first is the usual one of the region
    windows.setdefault(other, {})[region] = kinds[0]

rows = []
for other in sorted(windows):
    by_region = windows[other]
    usual = by_region.pop("001")
    rest = " ".join(f"{r}={n}" for r, n in sorted(by_region.items())
                    if n != usual)
    rows.append(f"{other}\t{usual}\t{rest}\n")
(package / "data/windows.tsv").write_text("".join(rows), newline="\n")

data = bytearray()
places = {}
lines = []
for name in sorted(names):
    body = names[name]
    assert body[:4] == b"TZif", name
    if body not in places:
        places[body] = len(data)
        data += body
    lines.append(f"{name}\t{places[body]}\t{len(body)}"
                 f"\t{to_windows.get(name, '')}\n")

release = (root / "release").read_text().strip()
(package / "data/zones.tzif").write_bytes(data)
(package / "data/zones.tsv").write_text("".join(lines), newline="\n")
(package / "src/zones/version.sndl").write_text(
    "// ext/zones/src/zones/version.sndl\n"
    "// Written by ext/zones/scripts/zone_tables.py.\n"
    "// Do not edit.\n\n"
    f'let tableVersion: Str = "{release}"\n', newline="\n")
print(f"{release}: {len(names)} names, {len(places)} zones, {len(data)} bytes")
print("no name in Windows:", *[n for n in names if n not in to_windows])
