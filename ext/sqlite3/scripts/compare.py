#!/usr/bin/env python3
# ext/sqlite3/scripts/compare.py <driver> [seed] [rounds]
# Tries ext/sqlite3 against the module sqlite3 of Python
# on the same files. <driver> is tools/main.sndl, built:
#   sndl build -o out/sqlite3 ext/sqlite3/tools/main.sndl
# A round makes random tables and rows from the seed.
# Python writes them into one file and the driver into
# another, then each reads both files, and the four
# readings must be the same. Last, each of the two
# waits for a file that the other holds. Exits with 1
# on any difference.
import os
import random
import shutil
import sqlite3
import struct
import subprocess
import sys
import tempfile
import time

DRIVER = os.path.abspath(sys.argv[1])
SEED = int(sys.argv[2]) if len(sys.argv) > 2 else 1
ROUNDS = int(sys.argv[3]) if len(sys.argv) > 3 else 20
MOST = 2 ** 63 - 1
TYPES = ["", "integer", "text", "real", "blob", "numeric"]
CHARS = ["a", "Z", "0", " ", "'", '"', ";", "-", "?", "\n", "\0",
         "é", "ő", "ß", "日", "\U0001F600", "\u0301", "%", "\\"]
failures = []


def hexed(b):
    return b.hex()


def number(r):
    return r.choice([
        0, 1, -1, MOST, -MOST - 1, MOST - 1, 2 ** 53, 2 ** 53 + 1,
        r.randrange(-1000, 1000), r.randrange(-MOST - 1, MOST + 1),
        r.randrange(-2 ** 31, 2 ** 32)])


def real(r):
    return r.choice([
        0.0, -0.0, 1.5, -2.25, 0.1, 1e300, 5e-324,
        1.7976931348623157e308, float("inf"), float("-inf"),
        float("nan"), r.random(), r.uniform(-1e9, 1e9),
        float(r.randrange(-100, 100))])


def text(r):
    n = r.choice([0, 1, 2, 5, 20, 300])
    return "".join(r.choice(CHARS) for _ in range(n))


def blob(r):
    n = r.choice([0, 1, 3, 16, 500])
    return bytes(r.randrange(256) for _ in range(n))


def value(r):
    # a value as Python binds it, and as the driver reads it
    k = r.randrange(5)
    if k == 0:
        return None, "N"
    if k == 1:
        n = number(r)
        return n, "I%d" % n
    if k == 2:
        x = real(r)
        return x, "R" + struct.pack(">d", x).hex()
    if k == 3:
        t = text(r)
        return t, "T" + hexed(t.encode())
    b = blob(r)
    return b, "B" + hexed(b)


def spec(r):
    # the lines for the driver, and the same steps for Python
    lines, steps = [], []
    for t in range(r.randrange(2, 5)):
        name = r.choice(["t%d", "T %d", 'q"%d', "é%d", "semi;%d"]) % t
        quoted = '"' + name.replace('"', '""') + '"'
        cols = r.randrange(1, 6)
        decl = ["c%d %s" % (i, r.choice(TYPES)) for i in range(cols)]
        if r.randrange(3) == 0:
            decl[0] = "c0 integer primary key"
        sql = "-- a table; with a comment\ncreate table %s (%s);\n" \
            % (quoted, ", ".join(decl)) \
            + "create index %s on %s (c0); /* more; */" \
            % ('"i' + name.replace('"', '""') + '"', quoted)
        lines.append("X " + hexed(sql.encode()))
        steps.append(("X", sql))
        # a text that is not UTF-8 goes in as bytes
        marks = [r.choice(["?", "?", "?", "cast(? as text)"])
                 for _ in range(cols)]
        if decl[0].endswith("key"):
            marks[0] = "null"
        insert = "insert into %s values (%s)" % (quoted, ", ".join(marks))
        lines.append("S " + hexed(insert.encode()))
        steps.append(("S", insert))
        for _ in range(r.randrange(0, 40)):
            pairs = [value(r) for m in marks if m != "null"]
            lines.append(" ".join(["V"] + [p[1] for p in pairs]))
            steps.append(("V", [p[0] for p in pairs]))
    return "\n".join(lines) + "\n", steps


def fill(path, steps):
    con = sqlite3.connect(path, isolation_level=None)
    sql = ""
    opened = False
    for kind, what in steps:
        if kind == "X":
            if opened:
                con.execute("commit")
                opened = False
            con.executescript(what)
        elif kind == "S":
            sql = what
        else:
            if not opened:
                con.execute("begin")
                opened = True
            con.execute(sql, what)
    if opened:
        con.execute("commit")
    con.close()


def dump(path):
    con = sqlite3.connect("file:%s?mode=ro" % path, uri=True)
    con.text_factory = bytes
    out = []
    tables = con.execute(
        "select name from sqlite_schema where type = 'table' "
        "and name not like 'sqlite_%' order by name").fetchall()
    for (name,) in tables:
        out.append("table " + hexed(name))
        quoted = '"' + name.decode().replace('"', '""') + '"'
        cur = con.execute("select * from %s limit 0" % quoted)
        cols = ['"%s"' % d[0] for d in cur.description]
        both = ", ".join("typeof(%s), %s" % (c, c) for c in cols)
        for row in con.execute("select %s from %s order by rowid"
                               % (both, quoted)):
            words = []
            for i in range(0, len(row), 2):
                kind, v = row[i], row[i + 1]
                if kind == b"null":
                    words.append("N")
                elif kind == b"integer":
                    words.append("I%d" % v)
                elif kind == b"real":
                    words.append("R" + struct.pack(">d", v).hex())
                elif kind == b"text":
                    words.append("T" + hexed(v))
                else:
                    words.append("B" + hexed(v))
            out.append(" ".join(words))
    con.close()
    return "\n".join(out) + "\n" if out else ""


def driver(*args):
    p = subprocess.run([DRIVER] + list(args), capture_output=True)
    if p.returncode != 0:
        raise RuntimeError("driver %s: %d\n%s%s" % (
            " ".join(args), p.returncode, p.stdout.decode(),
            p.stderr.decode(errors="replace")))
    return p.stdout.decode()


def first_difference(a, b):
    la, lb = a.split("\n"), b.split("\n")
    for i in range(max(len(la), len(lb))):
        x = la[i] if i < len(la) else "(nothing)"
        y = lb[i] if i < len(lb) else "(nothing)"
        if x != y:
            return "line %d: %s | %s" % (i + 1, x[:120], y[:120])
    return "the same"


def round_of(seed, work):
    r = random.Random(seed)
    lines, steps = spec(r)
    py, sn = work + "/py.db", work + "/sn.db"
    with open(work + "/spec", "w", encoding="utf-8") as f:
        f.write(lines)
    fill(py, steps)
    driver("fill", sn, work + "/spec")
    readings = {}
    for db in (py, sn):
        readings["python reads " + os.path.basename(db)] = dump(db)
        out = db + ".dump"
        driver("dump", db, out)
        with open(out, encoding="utf-8") as f:
            readings["driver reads " + os.path.basename(db)] = f.read()
    names = sorted(readings)
    for n in names[1:]:
        if readings[n] != readings[names[0]]:
            failures.append("seed %d: %s and %s differ: %s" % (
                seed, names[0], n,
                first_difference(readings[names[0]], readings[n])))
    con = sqlite3.connect(sn)
    ok = con.execute("pragma integrity_check").fetchall()
    con.close()
    if ok != [("ok",)]:
        failures.append("seed %d: integrity: %r" % (seed, ok))
    return len(lines.split("\n"))


def busy(work):
    # the driver waits for a file that Python holds
    db = work + "/busy.db"
    con = sqlite3.connect(db, isolation_level=None)
    con.execute("create table w (n)")
    con.execute("begin exclusive")
    p = subprocess.Popen([DRIVER, "wait", db, "5000"],
                         stdout=subprocess.PIPE)
    time.sleep(0.3)
    if p.poll() is not None:
        failures.append("busy: the driver did not wait")
    con.execute("commit")
    said = p.communicate()[0].decode().strip()
    if said != "done":
        failures.append("busy: after the wait the driver said %r" % said)
    con.execute("begin exclusive")
    start = time.time()
    said = driver("wait", db, "100").strip()
    took = time.time() - start
    if said != "busy" or took > 3:
        failures.append("busy: a held file: %r after %.1f s" % (said, took))
    con.execute("commit")
    if con.execute("select count(*) from w").fetchall() != [(1,)]:
        failures.append("busy: the row of the driver is missing")
    con.close()


def main():
    work = tempfile.mkdtemp(prefix="sqlite-compare-")
    lines = 0
    try:
        for i in range(ROUNDS):
            d = "%s/%d" % (work, i)
            os.mkdir(d)
            lines += round_of(SEED + i, d)
        busy(work)
    finally:
        shutil.rmtree(work, ignore_errors=True)
    for f in failures:
        print(f)
    print("compare: SQLite %s in Python, seeds %d to %d, %d lines, "
          "%d differences" % (sqlite3.sqlite_version, SEED,
                              SEED + ROUNDS - 1, lines, len(failures)))
    sys.exit(1 if failures else 0)


main()
