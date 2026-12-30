#!/usr/bin/env python3
# compiler/form/scripts/check_sndf.py
# Tries the binary form on every unit of the
# corpus of compiler/core/scripts/check_core.py
# with `out/p3/form sndf`: each module of a unit is
# written as binary and read back, which must give
# an equal tree, and its text read back must give
# the same bytes. With `--damage n` each module is
# also damaged n times, its hash made right again,
# and read: the reader must refuse it or read it.
# Prints the totals per group. A unit the checker
# refuses is counted apart. Used by check-sndf.sh.
# Run from the root.
#
#   check_sndf.py [--group g]... [--damage n] [--show n]
import os, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor

sys.dont_write_bytecode = True
sys.path.insert(0, "compiler/core/scripts")
import check_core  # the corpus: units() and its groups

OURS = os.environ.get("FORM", "out/p3/form")

TOTAL = re.compile(r"^sndf: (\d+) modules, (\d+) read back the same, "
                   r"(\d+) the same bytes from the text, (\d+) with a text "
                   r"that does not read back, (\d+) wrong, "
                   r"(\d+) bytes of text, (\d+) of binary")
DAMAGE = re.compile(r"^damage: (\d+) refused, (\d+) read")
TREE = re.compile(r"^tree: (\d+) units, (\d+) written block after block")
NOTREE = re.compile(r"^(.*): no tree: (.*)$")


def one(unit, damage):
    cmd = [OURS, "sndf", "--damage", str(damage), unit]
    try:
        r = subprocess.run(cmd, capture_output=True, timeout=900)
        return unit, r.returncode, r.stderr.decode("utf-8", "replace")
    except subprocess.TimeoutExpired:
        return unit, 124, ""


def main():
    groups = []
    show = 3
    damage = 0
    a = sys.argv[1:]
    i = 0
    while i < len(a):
        if a[i] == "--group":
            i += 1
            groups.append(a[i])
        elif a[i] == "--show":
            i += 1
            show = int(a[i])
        elif a[i] == "--damage":
            i += 1
            damage = int(a[i])
        i += 1
    us = [u for u in check_core.units() if not groups or u[1] in groups]
    group_of = dict(us)
    # units, modules, same, same bytes from the text,
    # wrong, crashed, refused by the checker, bytes of
    # text, bytes of binary, damaged refused, damaged
    # read, modules whose text does not read back
    tot = {}
    order = []
    tree = [0, 0]
    notree = []
    with ThreadPoolExecutor(4) as ex:
        results = list(ex.map(lambda u: one(u[0], damage), us))
    for unit, c, e in results:
        g = group_of[unit]
        if g not in tot:
            tot[g] = [0] * 12
            order.append(g)
        t = tot[g]
        t[0] += 1
        lines = e.splitlines()
        total = [TOTAL.match(l) for l in lines if TOTAL.match(l)]
        if c not in (0, 1) or not total:
            t[5] += 1
            print("CRASH %s (exit %d)" % (unit, c))
            for l in lines[-show:]:
                print("    " + l)
            continue
        m = total[0]
        nums = [int(x) for x in m.groups()]
        if c == 1 and nums[4] == 0 and nums[1] == nums[0]:
            # only the checker's messages
            t[6] += 1
        t[1] += nums[0]
        t[2] += nums[1]
        t[3] += nums[2]
        t[11] += nums[3]
        t[4] += nums[4]
        t[7] += nums[5]
        t[8] += nums[6]
        if (nums[4] > 0 or nums[1] != nums[0]
                or nums[2] + nums[3] != nums[0]):
            print("WRONG %s" % unit)
            for l in lines[:show]:
                print("    " + l)
        for l in lines:
            d = DAMAGE.match(l)
            if d:
                t[9] += int(d.group(1))
                t[10] += int(d.group(2))
            d = TREE.match(l)
            if d:
                tree[0] += int(d.group(1))
                tree[1] += int(d.group(2))
            if NOTREE.match(l):
                notree.append(l)
    all_ = [0] * 12
    for g in order:
        t = tot[g]
        for k in range(12):
            all_[k] += t[k]
        print("  %-13s %4d units, %5d modules: %5d same, %5d same from "
              "the text, %d no text, %d wrong, %d crashed, %d checker"
              % (g, t[0], t[1], t[2], t[3], t[11], t[4], t[5], t[6]))
    t = all_
    print("sndf: %d units, %d modules, %d read back the same, %d the same "
          "bytes from the text, %d with a text that does not read back, "
          "%d wrong, %d crashed, %d refused by the checker"
          % (t[0], t[1], t[2], t[3], t[11], t[4], t[5], t[6]))
    print("sndf: %d bytes of text, %d of binary" % (t[7], t[8]))
    print("tree: %d units of code, %d written block after block"
          % (tree[0], tree[1]))
    for l in notree[:show * 10]:
        print("    " + l)
    if damage:
        print("damage: %d refused, %d read, none stopped the reader"
              % (t[9], t[10]) if t[5] == 0 else
              "damage: %d refused, %d read" % (t[9], t[10]))
    bad = t[4] or t[5] or t[2] != t[1] or t[3] + t[11] != t[1]
    sys.exit(1 if bad else 0)


main()
