#!/usr/bin/env python3
# std/xml/scripts/codepages.py
# Writes src/xml/codepages.sndl: the characters of
# the bytes 0x80 to 0xFF in ISO-8859-2 and
# Windows-1250. They are taken from the codecs of
# Python, which gencodec.py made from
# MAPPINGS/ISO8859/8859-2.TXT and
# MAPPINGS/VENDORS/MICSFT/WINDOWS/CP1250.TXT of
# unicode.org. Run from the root of the repository.

import encodings.cp1250
import encodings.iso8859_2

TABLES = [
    ("latin2", "ISO-8859-2", encodings.iso8859_2),
    ("windows1250", "Windows-1250", encodings.cp1250),
]

lines = [
    "// std/xml/src/xml/codepages.sndl",
    "// Made by scripts/codepages.py from the mapping",
    "// files of unicode.org. Do not edit.",
    "//",
    "// SPDX-License-Identifier: Unicode-3.0",
]
for name, title, module in TABLES:
    table = module.decoding_table
    assert len(table) == 256
    assert table[:128] == "".join(map(chr, range(128)))
    lines += [
        "",
        f"// the characters of {title} from 0x80 on; -1",
        "// for a byte that has none",
        f"let {name}Codes: List<Int> = [",
    ]
    high = [-1 if c == "\ufffe" else ord(c) for c in table[128:]]
    for i in range(0, 128, 8):
        row = ", ".join(
            "-1" if n < 0 else f"0x{n:04X}" for n in high[i:i + 8])
        lines.append(f"  {row},")
    lines.append("]")

with open("std/xml/src/xml/codepages.sndl", "w") as f:
    f.write("\n".join(lines) + "\n")
