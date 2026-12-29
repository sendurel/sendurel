#!/usr/bin/env python3
"""Runs the generated programs that have tasks on several threads.

`threadPool(n)` stands in the place of `deterministic()`. Each program runs
several times, and each run repeats it, with freed memory overwritten and
with live objects counted. A
signal, a freed object in use, a run with no end and an object left alive are
faults. The order of the tasks is free, so other lines than the interpreter's
are no fault; the last line counts such programs, and --differ names them.
`crossed` counts those that met a bug the runtime still has for a value that
may not go to another thread."""
import argparse
import collections
import os
import re
import sys
import tempfile
import time
from concurrent.futures import ProcessPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ir  # noqa: E402
from run import KNOWN, LIMIT, ROOT, Batch, bug_of, crashed, make, tail  # noqa: E402


# not built yet: a `Weak` and a kept continuation
CROSSED = re.compile('crossed to another thread')


class Pool(Batch):
    runs, times = 6, 40

    def run(self):
        if not self.built():
            return self
        for t in self.live():
            self.res[t] = self.tries(t)
        return self

    def tries(self, t):
        seen = set()
        # a program that sleeps a lot gets the time it needs
        t0 = time.monotonic()
        self.one(t, [self.exe, t], {})
        limit = 20 + 4 * self.times * (time.monotonic() - t0)
        for i in range(self.runs):
            how = 'SNDL_LIVE' if i % 2 else 'SNDL_POISON'
            r = self.one(t, [self.exe] + [t] * self.times, {how: '1'},
                         limit)
            if crashed(r):
                return 'crash', 'run %d: %s' % (i + 1, tail(r[2], r[0]))
            m = re.search(r'live objects: (-?\d+)', r[2])
            if r[0] == 0 and m and m.group(1) != '0' \
                    and 'leaks' not in self.off:
                return 'leak', 'run %d: %s objects' % (i + 1, m.group(1))
            if CROSSED.search(r[2]):
                return 'crossed', bug_of(r[2])
            seen.add((r[0], tuple(sorted(r[1])), bug_of(r[2])))
        if len(seen) > 1:
            return 'order', '%d results' % len(seen)
        return 'ok', ''


def batch(job):
    seeds, a = job
    ir.ASYNC = 'threadPool(%d)' % a.pool
    Pool.runs, Pool.times = a.runs, a.times
    units = [(s, make(s, a.size, a.off)) for s in seeds]
    units = [(str(s), u) for s, u in units if u.tasks]
    with tempfile.TemporaryDirectory(dir=a.tmp) as d:
        b = Pool(units, d, True, a.off).run()
    return [(t, b.res.get(t, ('ok', ''))) for t, _ in units]


def main():
    p = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--seed', type=int, default=1)
    p.add_argument('--count', type=int, default=400)
    p.add_argument('--size', type=int, default=60)
    p.add_argument('--batch', type=int, default=40)
    p.add_argument('--jobs', type=int, default=2)
    p.add_argument('--pool', type=int, default=4)
    p.add_argument('--runs', type=int, default=6)
    p.add_argument('--times', type=int, default=40,
                   help='how often each run repeats the program')
    p.add_argument('--off', type=lambda s: s.split(','), default=list(KNOWN))
    p.add_argument('--differ', action='store_true')
    p.add_argument('--show', type=int)
    a = p.parse_args()
    a.tmp = os.path.join(ROOT, 'out/gen/tmp')
    os.makedirs(a.tmp, exist_ok=True)
    if a.show is not None:
        ir.ASYNC = 'threadPool(%d)' % a.pool
        print(ir.program([('1', make(a.show, a.size, a.off))])[0])
        return
    seeds = list(range(a.seed, a.seed + a.count))
    jobs = [(seeds[i:i + a.batch], a) for i in range(0, len(seeds), a.batch)]
    n, bad = collections.Counter(), False
    with ProcessPoolExecutor(a.jobs) as ex:
        for rs in ex.map(batch, jobs):
            for t, (k, d) in rs:
                if k == 'refused' and LIMIT.search(d):
                    k = 'limit'
                n[k] += 1
                if k in ('crash', 'leak', 'no build', 'refused') or \
                        k == 'order' and a.differ:
                    print('%s: %s: %s' % (t, k, d), flush=True)
                bad |= k in ('crash', 'leak', 'no build')
    print(', '.join('%s %d' % x for x in n.most_common()))
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
