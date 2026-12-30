#!/usr/bin/env python3
# tools/lint/pages.py [--wide] [file...]
# Checks the pages, the tracked .md files but those
# of vendor/, of the template of a package, and
# those a test reads (under data/, tests/ or
# resources/):
#   - a link to a file of the repository finds it,
#     and a link to a heading finds the heading;
#   - a fence that opens is closed.
# With --wide it also names each line of a code block
# of docs/ that is over 45 columns, which fails
# nothing. A link to another site is not followed.
# Exits with 1 when a check fails. Run from the root.
import os
import re
import subprocess
import sys

LINK = re.compile(r"(?<!\\)\[(?:[^\]\\]|\\.)*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
REF = re.compile(r"^\s{0,3}\[[^\]]+\]:\s*(\S+)")
SKIP = ("vendor/", "std/.template/")
READ = ("/data/", "/tests/", "/resources/")
KEEP = ("tests/README.md", "tests/list.md")


def pages():
    out = subprocess.run(["git", "ls-files", "-z", "*.md"],
                         capture_output=True, text=True, check=True).stdout
    for f in out.split("\0"):
        if not f or f.startswith(SKIP):
            continue
        if f not in KEEP and any(d in "/" + f for d in READ):
            continue
        yield f


def slug(heading):
    # the anchor GitHub gives a heading
    s = re.sub(r"`|\*|_(?=\w)|(?<=\w)_", "", heading.strip().lower())
    s = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", s)
    s = re.sub(r"[^\w\- ]", "", s)
    return s.replace(" ", "-")


def read(f, cache={}):
    # the lines outside code, the anchors, and whether
    # a fence is left open
    if f in cache:
        return cache[f]
    text, anchors, seen, fence, wide = [], set(), {}, None, []
    with open(f, encoding="utf-8") as h:
        lines = h.read().split("\n")
    for n, l in enumerate(lines, 1):
        s = l.lstrip()
        m = re.match(r"(`{3,}|~{3,})", s)
        if m:
            if fence is None:
                fence = (m.group(1), n)
            elif s.startswith(fence[0]) and s.strip(fence[0][0]) == "":
                fence = None
            continue
        if fence:
            if len(l) > 45 and "|" not in l:
                wide.append(n)
            continue
        text.append((n, re.sub(r"`[^`]*`", "``", l)))
        m = re.match(r"#{1,6}\s+(.*?)\s*#*$", l)
        if m:
            a = slug(m.group(1))
            k = seen.get(a, 0)
            seen[a] = k + 1
            anchors.add(a if k == 0 else "%s-%d" % (a, k))
        for m in re.finditer(r"<a\s+(?:name|id)=\"([^\"]+)\"", l):
            anchors.add(m.group(1))
    cache[f] = (text, anchors, fence, wide)
    return cache[f]


def main():
    args = sys.argv[1:]
    show_wide = "--wide" in args
    files = [a for a in args if a != "--wide"] or list(pages())
    bad = 0
    for f in files:
        text, anchors, fence, wide = read(f)
        if fence:
            bad += 1
            print("%s:%d: this fence is not closed" % (f, fence[1]))
        if show_wide and f.startswith("docs/"):
            for n in wide:
                print("%s:%d: a code line over 45 columns" % (f, n))
        for n, l in text:
            for t in LINK.findall(l) + REF.findall(l):
                t = t.strip("<>")
                if re.match(r"[a-z][a-z0-9+.-]*:", t):
                    continue
                path, _, anchor = t.partition("#")
                if path.startswith("/"):
                    to = path.lstrip("/")
                else:
                    to = os.path.normpath(
                        os.path.join(os.path.dirname(f), path)) if path else f
                if not os.path.exists(to):
                    bad += 1
                    print("%s:%d: no file %s" % (f, n, t))
                elif anchor and to.endswith(".md") and \
                        anchor.lower() not in read(to)[1]:
                    bad += 1
                    print("%s:%d: no heading #%s in %s" % (f, n, anchor, to))
    print("pages: %d files, %d faults" % (len(files), bad))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
