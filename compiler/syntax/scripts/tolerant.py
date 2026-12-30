#!/usr/bin/env python3
# compiler/syntax/scripts/tolerant.py
# Breaks copies of the files of the corpus and reads
# each copy with sndl.syntax. A copy passes when
# `ast` and `parse` end with 0 or 1 (no crash), no
# message comes twice, and `print` gives the broken
# copy back byte for byte. Four ways to break a copy:
# delete a line, cut the file, change the indent of
# a line, insert a token. The same seed gives the
# same copies.
#
# Usage: python3 compiler/syntax/scripts/tolerant.py [n] [seed]
# n copies in all (default 2000), run from the root.
import os, random, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor

MAIN = os.environ.get("MAIN", "out/p1/syntax")
DIRS = ["tests", "std", "compiler", "cli", "design"]
KINDS = ["line", "cut", "indent", "token"]
# tokens to insert: brackets, operators, words that
# open a construct, quotes, comments, a tab, a sign
# outside ASCII; never a byte that is not UTF-8, as
# the library reads text and the tool decodes a bad
# byte to U+FFFD
INSERTS = [b")", b"(", b"]", b"[", b"{", b"}", b"=", b"=>", b"|",
           b":", b",", b".", b"..", b"!", b"?", b"+", b"-", b"<", b">",
           b"fn", b"data", b"match", b"if", b"then", b"else", b"let",
           b"on", b"with", b"exit", b"import", b"@", b"\"", b"\"\"\"",
           b"'", b"r#\"", b"{x", b"//", b"///", b"//!", b"\t", b"\n",
           b"\n  ", b"\\", b"$", "\u20ac".encode(),
           "\u200b".encode(), b"0x", b"1e", b"_"]


def corpus():
    out = []
    for d in DIRS:
        for root, _, files in os.walk(d):
            out += [os.path.join(root, f) for f in files
                    if f.endswith(".sndl")]
    return sorted(out)


def charStart(data, at):
    """The start of the character that byte `at` is in."""
    while 0 < at < len(data) and data[at] & 0xC0 == 0x80:
        at -= 1
    return at


def breakCopy(kind, data, rnd):
    lines = data.split(b"\n")
    if kind == "line":
        full = [i for i, l in enumerate(lines) if l.strip()]
        if not full:
            return None
        i = rnd.choice(full)
        return b"\n".join(lines[:i] + lines[i + 1:])
    if kind == "cut":
        if not data:
            return None
        return data[:charStart(data, rnd.randrange(0, len(data)))]
    if kind == "indent":
        full = [i for i, l in enumerate(lines) if l.strip()]
        if not full:
            return None
        i = rnd.choice(full)
        body = lines[i].lstrip(b" ")
        old = len(lines[i]) - len(body)
        new = max(0, old + rnd.choice([-4, -2, -1, 1, 2, 4]))
        if new == old:
            new = old + 2
        lines[i] = b" " * new + body
        return b"\n".join(lines)
    if kind == "token":
        at = charStart(data, rnd.randrange(0, len(data) + 1))
        t = rnd.choice(INSERTS)
        sp = rnd.choice([b"", b" "])
        return data[:at] + sp + t + sp + data[at:]
    return None


def run(args):
    try:
        p = subprocess.run(args, capture_output=True, timeout=60)
        return p.returncode, p.stdout, p.stderr
    except subprocess.TimeoutExpired:
        return 124, b"", b"did not end in 60 s"


def check(job):
    kind, src, path, data = job
    with open(path, "wb") as f:
        f.write(data)
    problems = []
    rc, out, err = run([MAIN, "ast", path])
    if rc not in (0, 1):
        problems.append("ast ended with %d: %s"
                        % (rc, err.decode(errors="replace")[-200:]))
    rc2, _, err2 = run([MAIN, "parse", path])
    if rc2 not in (0, 1):
        problems.append("parse ended with %d" % rc2)
    elif rc2 != rc:
        problems.append("ast ended with %d and parse with %d" % (rc, rc2))
    msgs = [l for l in err2.decode(errors="replace").split("\n")
            if l.startswith(path + ":")]
    if len(msgs) != len(set(msgs)):
        problems.append("a message comes twice")
    rc3, back, _ = run([MAIN, "print", path])
    if rc3 not in (0, 1):
        problems.append("print ended with %d" % rc3)
    elif back != data:
        problems.append("print does not give the copy back")
    if problems:
        kept = path
    else:
        kept = None
        os.unlink(path)
    return kind, src, kept, problems, len(msgs)


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 2000
    seed = int(sys.argv[2]) if len(sys.argv) > 2 else 1
    rnd = random.Random(seed)
    files = corpus()
    tmp = tempfile.mkdtemp(prefix="tolerant-")
    jobs = []
    while len(jobs) < n:
        kind = KINDS[len(jobs) % len(KINDS)]
        src = rnd.choice(files)
        with open(src, "rb") as f:
            data = f.read()
        new = breakCopy(kind, data, rnd)
        if new is None or new == data:
            continue
        path = os.path.join(tmp, "copy%05d.sndl" % len(jobs))
        jobs.append((kind, src, path, new))
    with ThreadPoolExecutor(os.cpu_count() or 4) as ex:
        results = list(ex.map(check, jobs))
    bad = 0
    for kind, src, kept, problems, _ in results:
        for p in problems:
            print("%s %s (kept as %s): %s" % (kind, src, kept, p))
        bad += 1 if problems else 0
    if bad == 0:
        os.rmdir(tmp)
    for k in KINDS:
        rs = [r for r in results if r[0] == k]
        print("%-6s %5d copies, %.2f messages a copy, %d with none"
              % (k, len(rs), sum(r[4] for r in rs) / max(len(rs), 1),
                 sum(1 for r in rs if r[4] == 0)))
    print("tolerant: %d copies (seed %d), %d with a problem"
          % (len(results), seed, bad))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
