#!/usr/bin/env python3
# compiler/core/scripts/check_core.py
# Lowers every unit of the corpus with the tool of
# sndl.core and counts what it gives; then compares
# the pinned dumps of compiler/core/tests/cases.
# Used by check-core.sh. Run from the root.
#
#   check_core.py [--group g]... [--show n] [--pin] [--list]
import os, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor

sys.dont_write_bytecode = True
sys.path.insert(0, "compiler/check/scripts")
from check_outcomes import units  # the corpus

OURS = os.environ.get("CORE", "out/p3/core")
CASES = "compiler/core/tests/cases"

TOTAL = re.compile(r"^core: \d+ files, \d+ declarations, (\d+) unsupported")
REASON = re.compile(r"^  unsupported: +(\d+) (.*)$")


def run(cmd):
    try:
        r = subprocess.run(cmd, capture_output=True, timeout=600)
        return (r.returncode, r.stdout.decode("utf-8", "replace"),
                r.stderr.decode("utf-8", "replace"))
    except subprocess.TimeoutExpired:
        return 124, "", ""


def one(unit):
    c, o, e = run([OURS, "core", unit])
    return unit, c, o, e


def pinned(pin, show):
    names = sorted(f[:-5] for f in os.listdir(CASES) if f.endswith(".sndl"))
    same = diff = 0
    for n in names:
        src = os.path.join(CASES, n + ".sndl")
        want_f = os.path.join(CASES, n + ".core")
        c, o, e = run([OURS, "core", src])
        if pin:
            open(want_f, "w").write(o)
        want = open(want_f).read() if os.path.isfile(want_f) else None
        if want == o and c in (0, 1):
            same += 1
        else:
            diff += 1
            print("PIN %s (exit %d)" % (n, c))
            if want is None:
                print("    no pinned dump")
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
        i += 1
    us = [u for u in units() if not groups or u[1] in groups]
    group_of = dict(us)
    tot = {}
    order = []
    reasons = {}
    with ThreadPoolExecutor(4) as ex:
        results = list(ex.map(lambda u: one(u[0]), us))
    for unit, c, o, e in results:
        g = group_of[unit]
        if g not in tot:
            tot[g] = [0, 0, 0, 0]
            order.append(g)
        t = tot[g]
        t[0] += 1
        lines = e.splitlines()
        total = [l for l in lines if TOTAL.match(l)]
        if c not in (0, 1) or not total:
            t[3] += 1
            print("CRASH %s (exit %d)" % (unit, c))
            for l in lines[-show:]:
                print("    " + l)
            continue
        t[1] += 1
        if int(TOTAL.match(total[0]).group(1)) > 0:
            t[2] += 1
            if listing:
                rs = [REASON.match(l) for l in lines]
                print("UNSUPPORTED %s (exit %d): %s" % (unit, c, "; ".join(
                    "%s %s" % (m.group(1), m.group(2)) for m in rs if m)))
        for l in lines:
            m = REASON.match(l)
            if m:
                reasons[m.group(2)] = reasons.get(m.group(2), 0) + int(
                    m.group(1))
    print("check-core:")
    all_ = [0, 0, 0, 0]
    for g in order:
        t = tot[g]
        print("  %-13s %4d units: %4d lowered, %4d with Unsupported, "
              "%3d crashed" % (g, t[0], t[1], t[2], t[3]))
        for j in range(4):
            all_[j] += t[j]
    print("  %-13s %4d units: %4d lowered, %4d with Unsupported, "
          "%3d crashed" % ("all", all_[0], all_[1], all_[2], all_[3]))
    print("Unsupported, by reason:")
    for r, n in sorted(reasons.items(), key=lambda x: (-x[1], x[0])):
        print("  %5d %s" % (n, r))
    d = pinned(pin, show)
    sys.exit(0 if all_[3] == 0 and d == 0 else 1)


if __name__ == "__main__":
    main()
