#!/usr/bin/env python3
# tests/list.py
# Writes tests/list.md, the list of the programs of
# the suite, from the first comment of each file:
#
#   // T-049: break and continue in nested loops
#
# The text goes on in the comment lines below, to an
# empty line, to `// expect:` or to `// reference:`.
# A folder with a manifest or a `src/` is one program.
# The line is at the top of its `package.toml`, or of
# the file that shows what the program is for.
#
#   python3 tests/list.py          writes the list
#   python3 tests/list.py --check  fails when it is old
#
# Both fail when a program has no id, or two have one.
# Run from the root.
import os
import re
import sys

HEAD = re.compile(r"^(?://|#) ?(T-\d+):?\s+(\S.*)$")
STOP = re.compile(r"^(expect|reference|build|error|kind):")
OUT = "tests/list.md"

PARTS = [
    ("The language", "tests/lang/tests",
     "One folder for each topic. `samples/` has one or more files for each "
     "part of the language, each wider than one topic, and `diff/` generated "
     "expressions."),
    ("The language, as packages", "tests/lang/data",
     "Programs of several modules, each run on its own. Those under "
     "`waiting/` need a feature that is not built: "
     "[known gaps](../docs/known-gaps.md)."),
    ("Whole programs", "tests/programs/tests",
     "Algorithms, programs carried over from other languages, larger "
     "workloads, and parts of a compiler."),
    ("Whole programs, as packages", "tests/programs/data", ""),
    ("Programs that must not compile", "tests/reject/data",
     "Each breaks one rule, which its text names."),
]

TAIL = """## Notes

- `lang/tests/syntax/source_crlf.sndl` holds carriage returns and \
`source_bom.sndl` a byte order mark, on purpose. A tool that rewrites line \
endings must leave them alone.
- A generator wrote the files of `lang/tests/diff/`. Do not edit them by hand.
- `tests/foreign/` has a binding of zlib with its tests and an app. They need \
the system's zlib and a target with glibc, so the run of the suite leaves the \
folder out. `cli/scripts/check-foreign-sample.sh` runs them.
- The libraries of `compiler/`, `std/` and `ext/` have their own tests, and so \
has the checker: one small program for each of its messages, in \
`compiler/check/tests/cases.d/`.
"""


def title(path):
    # the id and the text of a program, or None: of a
    # folder, those of its manifest or of a file in it
    if os.path.isdir(path):
        for folder, dirs, files in os.walk(path):
            dirs.sort()
            files.sort(key=lambda f: (f != "package.toml", f))
            for f in files:
                got = f.endswith((".sndl", ".toml")) and \
                    title(os.path.join(folder, f))
                if got:
                    return got
        return None
    with open(path, encoding="utf-8-sig") as f:
        lines = [l.rstrip() for l in f.readlines()[:40]]
    for i, line in enumerate(lines):
        if line.startswith("//!"):
            continue
        m = HEAD.match(line)
        if not m:
            if line.startswith(("//", "#")):
                continue
            return None
        text = [m.group(2)]
        for more in lines[i + 1:]:
            m2 = re.match(r"^(?://|#)\s+(\S.*)$", more)
            if not m2 or STOP.match(m2.group(1)):
                break
            text.append(m2.group(1))
        said = " ".join(text).rstrip(".")
        return m.group(1), said[0].upper() + said[1:]
    return None


def programs(top):
    # (folder, name, file with the title)
    out = []
    for folder, dirs, files in os.walk(top):
        if "package.toml" in files or "src" in dirs:
            out.append((os.path.dirname(folder),
                        os.path.basename(folder) + "/", folder))
            dirs[:] = []
            continue
        dirs[:] = sorted(d for d in dirs if d != "out")
        for name in sorted(files):
            if name.endswith(".sndl"):
                out.append((folder, name, os.path.join(folder, name)))
    return sorted(out)


def main():
    page = ["# Test programs", "",
            "The programs of the test suite, one row for each. "
            "`python3 tests/list.py` writes this page from the first line of "
            "each program, so edit that line and not this page. "
            "[The rules for a test file](README.md) are a page of their own.",
            "", "A name that ends in `/` is a folder with its own manifest, "
            "because the program needs several modules.", ""]
    seen = {}
    bad = []
    for name, top, text in PARTS:
        page += ["## " + name, ""] + ([text, ""] if text else [])
        last = None
        for folder, file, path in programs(top):
            got = title(path)
            if not got:
                bad.append("%s has no id in its first comment" % path)
                continue
            number, said = got
            if number in seen:
                bad.append("%s has the id %s of %s"
                           % (path, number, seen[number]))
            seen[number] = path
            if folder != last:
                if last:
                    page.append("")
                if folder != top:
                    page += ["### `%s`" % folder[len(top) + 1:], ""]
                page += ["| Id | File | What it shows |", "| --- | --- | --- |"]
                last = folder
            page.append("| %s | `%s` | %s |"
                        % (number, file, said.replace("|", "\\|")))
        page.append("")
    text = "\n".join(page) + "\n" + TAIL
    text = text.replace("\n\n\n", "\n\n")
    for b in bad:
        print("list: " + b)
    if "--check" in sys.argv:
        with open(OUT, encoding="utf-8") as f:
            if f.read() != text:
                bad.append(OUT)
                print("list: tests/list.md is old: run python3 tests/list.py")
    else:
        with open(OUT, "w", encoding="utf-8") as f:
            f.write(text)
    top = max((int(n[2:]) for n in seen), default=0)
    print("list: %d programs, the next free id is T-%d" % (len(seen), top + 1))
    return 1 if bad else 0


sys.exit(main())
