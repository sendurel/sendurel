# ext/markdown/scripts/entities.py <folder>
# Writes src/markdown/entitytable.sndl from the
# entities.json that fetch.sh downloads. A line of the
# table has a name, a tab and the numbers of its
# characters. The lines are sorted by the bytes of the
# name, and only the names with a semicolon are there:
# Markdown has no others. Run from the root.
import json
import os
import sys

HEAD = '''\
// ext/markdown/src/markdown/entitytable.sndl
// SPDX-License-Identifier: BSD-3-Clause
// SPDX-FileCopyrightText: WHATWG (Apple, Google, Mozilla, Microsoft)
//
// The named characters of HTML, from the WHATWG's
// entities.json. NOTICE has the license.
// Written by scripts/entities.py. Do not edit.

'''

names = json.load(open(os.path.join(sys.argv[1], "entities.json")))
rows = sorted(
    (name[1:-1], " ".join(map(str, e["codepoints"])))
    for name, e in names.items() if name.endswith(";"))
where = "ext/markdown/src/markdown/entitytable.sndl"
with open(where, "w", newline="\n") as f:
    f.write(HEAD)
    f.write('let entityTable: Str = """\n')
    for name, codes in rows:
        f.write("  %s\\t%s\n" % (name, codes))
    f.write('\n  """\n')
print(len(rows), "entities")
