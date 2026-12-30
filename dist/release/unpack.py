#!/usr/bin/env python3
# dist/release/unpack.py <archive> <folder>
# Unpacks a .tar.gz or .zip that pack.py made, with
# the modes of its files, on any system.
import os
import sys
import tarfile
import zipfile

archive, to = sys.argv[1:3]
if archive.endswith(".zip"):
    with zipfile.ZipFile(archive) as z:
        for i in z.infolist():
            p = z.extract(i, to)
            if os.path.isfile(p):
                os.chmod(p, (i.external_attr >> 16) & 0o777 or 0o644)
else:
    with tarfile.open(archive) as t:
        t.extractall(to, filter="data")
