#!/usr/bin/env python3
# compiler/form/scripts/check_lower.py
# Lowers every unit of the corpus of
# compiler/check/scripts/check-outcomes.sh to the
# form with `out/p3/lower lower --check`, which
# writes the text of each module of the unit, reads
# it back, compares the trees and runs the checker
# of the form. Prints the totals per group, the
# reasons of what is not built, then compares the
# text of each program of compiler/form/tests/lower
# with its pinned text (`.sndft`). Used by
# check-lower.sh. Run from the root. A unit the
# checker refuses is counted apart, as the last
# column, and nothing else is counted of it.
#
#   check_lower.py [--group g]... [--show n] [--pin] [--list]
#                  [--pinned-only]
import os, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor

sys.dont_write_bytecode = True
sys.path.insert(0, "compiler/core/scripts")
import check_core  # the corpus: units() and its groups

OURS = os.environ.get("LOWER", "out/p3/lower")
CASES = "compiler/form/tests/lower"

TOTAL = re.compile(r"^lower: \d+ modules, (\d+) shown, (\d+) units, "
                   r"(\d+) read back the same, (\d+) findings, "
                   r"(\d+) not built, (\d+) checker errors")
REASON = re.compile(r"^  not built: +(\d+) (.*)$")


def run(cmd):
    try:
        r = subprocess.run(cmd, capture_output=True, timeout=600)
        return (r.returncode, r.stdout.decode("utf-8", "replace"),
                r.stderr.decode("utf-8", "replace"))
    except subprocess.TimeoutExpired:
        return 124, "", ""


def one(unit):
    c, o, e = run([OURS, "lower", "--check", unit])
    return unit, c, o, e


def pinned(pin, show):
    if not os.path.isdir(CASES):
        print("  %-13s %4d programs" % ("pinned", 0))
        return 0
    names = sorted(f[:-5] for f in os.listdir(CASES) if f.endswith(".sndl"))
    same = diff = 0
    for n in names:
        src = os.path.join(CASES, n + ".sndl")
        want_f = os.path.join(CASES, n + ".sndft")
        c, o, e = run([OURS, "lower", "--no-pos", src])
        if pin:
            open(want_f, "w").write(o)
        want = open(want_f).read() if os.path.isfile(want_f) else None
        if want == o and c == 0:
            same += 1
        else:
            diff += 1
            print("PIN %s (exit %d)" % (n, c))
            for l in e.splitlines()[:show]:
                print("    " + l)
            if want is None:
                print("    no pinned text")
                continue
            wl, ol = want.splitlines(), o.splitlines()
            shown = 0
            for i in range(max(len(wl), len(ol))):
                a = wl[i] if i < len(wl) else "<none>"
                b = ol[i] if i < len(ol) else "<none>"
                if a != b and shown < show:
                    print("  line %d pinned: %s" % (i + 1, a))
                    print("  line %d now:    %s" % (i + 1, b))
                    shown += 1
    print("  %-13s %4d programs: %4d same, %4d different"
          % ("pinned", same + diff, same, diff))
    return diff


def main():
    groups = []
    show = 3
    pin = False
    listing = False
    only_pinned = False
    a = sys.argv[1:]
    i = 0
    while i < len(a):
        if a[i] == "--group":
            i += 1
            groups.append(a[i])
        elif a[i] == "--show":
            i += 1
            show = int(a[i])
        elif a[i] == "--pin":
            pin = True
        elif a[i] == "--list":
            listing = True
        elif a[i] == "--pinned-only":
            only_pinned = True
        i += 1
    if only_pinned:
        sys.exit(1 if pinned(pin, show) else 0)
    us = [u for u in check_core.units() if not groups or u[1] in groups]
    group_of = dict(us)
    # units, lowered, same, refused, not built, crashed,
    # refused by the checker
    tot = {}
    order = []
    reasons = {}
    with ThreadPoolExecutor(4) as ex:
        results = list(ex.map(lambda u: one(u[0]), us))
    for unit, c, o, e in results:
        g = group_of[unit]
        if g not in tot:
            tot[g] = [0, 0, 0, 0, 0, 0, 0]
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
        if int(m.group(6)) > 0:
            # the checker refuses the unit: it is not
            # lowered for running, and not counted
            t[6] += 1
            continue
        t[1] += 1
        if int(m.group(3)) == int(m.group(1)):
            t[2] += 1
        else:
            print("DIFFERENT %s" % unit)
            for l in [l for l in lines if "read back" in l][:show]:
                print("    " + l)
        if int(m.group(4)) > 0:
            t[3] += 1
            print("REFUSED %s (%s findings)" % (unit, m.group(4)))
            for l in [l for l in lines if ": " in l and not
                      l.startswith("lower:") and not
                      l.startswith("  not built")][:show]:
                print("    " + l)
        if int(m.group(5)) > 0:
            t[4] += 1
            if listing:
                rs = [REASON.match(l) for l in lines]
                print("NOT BUILT %s (exit %d): %s" % (unit, c, "; ".join(
                    "%s %s" % (r.group(1), r.group(2)) for r in rs if r)))
        for l in lines:
            r = REASON.match(l)
            if r:
                reasons[r.group(2)] = reasons.get(r.group(2), 0) + int(
                    r.group(1))
    print("check-lower:")
    alls = [0] * 7
    fmt = ("  %-13s %4d units: %4d lowered, %4d the same, %3d refused, "
           "%3d with not built, %3d crashed, %3d with checker errors")
    for g in order:
        t = tot[g]
        for k in range(7):
            alls[k] += t[k]
        print(fmt % (g, *t))
    print(fmt % ("all", *alls))
    print("Not built, by reason:")
    for r, n in sorted(reasons.items(), key=lambda x: (-x[1], x[0])):
        print("  %5d %s" % (n, r))
    d = pinned(pin, show)
    bad = alls[5] + alls[3] + (alls[1] - alls[2]) + d
    sys.exit(1 if bad else 0)


main()
