#!/usr/bin/env python3
# dist/release/pack.py <folder> <archive>
# Packs a folder as .tar.gz or .zip, and writes the
# archive's sha256 beside it, as sha256sum does.
# Names are sorted, and times, owners and modes are
# fixed, so the same files give the same bytes with
# the same Python.
import gzip
import hashlib
import io
import os
import sys
import tarfile
import zipfile

folder, archive = sys.argv[1:3]
base = os.path.dirname(os.path.abspath(folder))
files = []
for root, dirs, names in os.walk(folder):
    dirs.sort()
    for n in names:
        p = os.path.join(root, n)
        files.append((os.path.relpath(p, base).replace(os.sep, "/"), p))
files.sort()


def mode(name):
    parts = name.split("/")
    return 0o755 if len(parts) == 3 and parts[1] == "bin" else 0o644


# 1 January 2026, the first time a .zip and a .tar
# both hold with no time zone in the way
if archive.endswith(".zip"):
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED,
                         compresslevel=9) as z:
        for name, p in files:
            i = zipfile.ZipInfo(name, (2026, 1, 1, 0, 0, 0))
            i.compress_type = zipfile.ZIP_DEFLATED
            i.create_system = 3
            i.external_attr = (0o100000 | mode(name)) << 16
            with open(p, "rb") as f:
                z.writestr(i, f.read())
else:
    raw = io.BytesIO()
    with tarfile.open(fileobj=raw, mode="w", format=tarfile.USTAR_FORMAT) as t:
        for name, p in files:
            i = tarfile.TarInfo(name)
            i.size = os.path.getsize(p)
            i.mtime = 1767225600
            i.mode = mode(name)
            with open(p, "rb") as f:
                t.addfile(i, f)
    with open(archive, "wb") as f:
        with gzip.GzipFile("", "wb", 9, f, mtime=0) as g:
            g.write(raw.getvalue())
with open(archive, "rb") as f:
    h = hashlib.sha256(f.read()).hexdigest()
name = os.path.basename(archive)
stem = name[:-4] if name.endswith(".zip") else name[:-7]
with open(os.path.join(os.path.dirname(archive), stem + ".sha256"), "w",
          newline="\n") as f:
    f.write("%s  %s\n" % (h, name))
print("%s: %d files, %.1f MB, sha256 %s"
      % (name, len(files), os.path.getsize(archive) / 1e6, h))
