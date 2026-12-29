# compiler/syntax/scripts/check_docs.py
# The work of check-docs.sh.
import glob
import os
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

MAIN = os.environ.get("MAIN", "out/p1/syntax")
CLASSES = "compiler/syntax/scripts/docs-classes.txt"


def blocks():
    # (file, line of its first line, text) of each
    # fenced block, less the indent of its fence; a
    # block marked `grammar` is in the grammar's own
    # notation, and is left out
    out = []
    for f in ["docs/syntax-sheet.md"] + sorted(
            glob.glob("docs/spec/*.md")):
        with open(f, encoding="utf-8") as h:
            lines = h.read().split("\n")
        start = None
        for i, l in enumerate(lines):
            s = l.lstrip()
            if not s.startswith("```"):
                continue
            if start is None:
                start, indent = i + 1, len(l) - len(s)
                grammar = s.strip() == "```grammar"
                continue
            if grammar:
                start = None
                continue
            body = [b[indent:] if not b[:indent].strip() else b
                    for b in lines[start:i]]
            out.append((f, start + 1, "\n".join(body) + "\n"))
            start = None
    return out


def first(text):
    return next((l.strip() for l in text.split("\n") if l.strip()), "")


def classes():
    # (file, first line of the block) -> (class, note)
    out = {}
    with open(CLASSES, encoding="utf-8") as h:
        for l in h:
            if l.strip() and not l.startswith("#"):
                f, line, cls, note = l.rstrip("\n").split("\t")
                out[(f, line)] = (cls, note)
    return out


def run(tmp, n, block):
    # the exit code, and the messages at the lines of
    # the document
    _, line, text = block
    path = os.path.join(tmp, "b%04d.sndl" % n)
    with open(path, "w", encoding="utf-8") as h:
        h.write(text)
    p = subprocess.run([MAIN, "parse", "--fragment", path],
                       capture_output=True, timeout=60)
    out = []
    for l in p.stderr.decode(errors="replace").splitlines():
        if l.startswith(path + ":"):
            at, col, msg = l[len(path) + 1:].split(":", 2)
            out.append("%d:%s:%s" % (line + int(at) - 1, col, msg))
        elif l.strip():
            out.append(l)
    return p.returncode, out


def main(args):
    if not os.path.isfile(MAIN):
        print("check-docs: there is no %s" % MAIN)
        return 2
    all_blocks = blocks()
    known = classes()
    used = set()
    counts = {"read": 0, "not-sndl": 0, "elision": 0, "wrong": 0}
    with tempfile.TemporaryDirectory() as tmp, \
            ThreadPoolExecutor(os.cpu_count() or 2) as ex:
        ran = list(ex.map(lambda b: run(tmp, *b), enumerate(all_blocks)))
    for (f, line, text), (code, messages) in zip(all_blocks, ran):
        if code == 0 and not messages:
            counts["read"] += 1
            continue
        key = (f, first(text))
        cls, note = known.get(key, ("wrong", ""))
        if code > 1:
            cls, note = "wrong", "exit %d" % code
        used.add(key)
        counts[cls] += 1
        if cls == "wrong" or "--list" in args:
            print("%s:%d: %s %s" % (f, line, cls, note))
            print("  | " + key[1])
            for m in messages[:3]:
                print("  " + m)
    stale = [k for k in known if k not in used]
    for f, line in stale:
        print("%s: no block that gives a message starts with: %s"
              % (f, line))
    print("check-docs: %d blocks: %d read, %d not Sendurel, %d elisions, "
          "%d wrong; %d classes of no block"
          % (len(all_blocks), counts["read"], counts["not-sndl"],
             counts["elision"], counts["wrong"], len(stale)))
    return 1 if counts["wrong"] or stale else 0


sys.exit(main(sys.argv[1:]))
