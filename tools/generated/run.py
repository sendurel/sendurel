#!/usr/bin/env python3
"""Runs generated programs on the interpreter and as native code.

  run.py [--seed N] [--count N] [--size N] [--batch N] [--jobs N]
         [--out DIR] [--off NAME,..] [--quick]
  run.py --show SEED        the text of one unit
  run.py --shrink SEED      makes one failing unit smaller

A batch is one program that holds many units. Each unit runs in a
process of its own as native code, with freed memory overwritten
(SNDL_POISON) and live objects counted (SNDL_LIVE), and by the model in
model.py. README.md says what is reported.
"""
import argparse
import collections
import os
import re
import subprocess
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor

sys.setrecursionlimit(200000)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gen  # noqa: E402
import ir  # noqa: E402
import model  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
SNDL = os.environ.get('SNDL', os.path.join(ROOT, 'out/gen/sndl'))
EVAL = os.environ.get('EVAL', os.path.join(ROOT, 'out/gen/eval'))
ENV = dict(os.environ, SNDL_HOME=os.environ.get('TREE', ROOT), SNDL_CONFIG='', SNDL_HASH_SEED='1')


def sh(cmd, env=None, timeout=60):
    """(code, stdout, stderr); the code of a run cut off is 'time'."""
    try:
        p = subprocess.run(cmd, env=dict(ENV, **(env or {})), cwd=ENV['SNDL_HOME'],
                           stdin=subprocess.DEVNULL, capture_output=True,
                           timeout=timeout)
        return p.returncode, p.stdout.decode('utf8', 'replace'), \
            p.stderr.decode('utf8', 'replace')
    except subprocess.TimeoutExpired as e:
        return 'time', (e.stdout or b'').decode('utf8', 'replace'), ''


def make(seed, size, off):
    """The unit of a seed. A tree the text cannot hold is drawn again."""
    for i in range(50):
        try:
            u = gen.Gen('%s/%d' % (seed, i), size, off).u
            ir.unit_text(u, '1')
            return u
        except ir.Big:
            continue
    raise SystemExit('seed %s gives no program' % seed)


MSG = re.compile(r'^(\S+\.sndl):(\d+):(\d+): (.*)$')


# Faults that are known, a name and a text for each. A name in `--off`
# keeps the generator from writing what shows the fault, or the runner
# from reporting it. `gen.py` still knows the names of the faults that
# were fixed (`self.off`), so one that comes back can be left out again.
KNOWN = {}


# the checker asks for a type to be written: a limit of it, no fault
LIMIT = re.compile('not known here[;,:]|not known here, so|cannot tell what'
                   '|the type `[?]` has no|no function `(item|[01]|f[0-9_]+)` is known'
                   '|nothing to handle: |give the (value|argument) a type'
                   '|for `[?]`|the type `[?]`|cannot tell which given')


def split(out, tags):
    """The lines each unit printed."""
    got, cur = {}, None
    for ln in out.split('\n')[:-1] if out.endswith('\n') else out.split('\n'):
        if ln.startswith('# ') and ln[2:] in tags:
            cur = ln[2:]
            got[cur] = []
        elif cur is not None:
            got[cur].append(ln)
    return got


class Batch:
    """Units in one program, and what each side made of them.

    `res` maps a tag to the verdict: (kind, detail)."""

    def __init__(self, units, dir_, native=True, off=()):
        self.native = native
        self.units, self.dir = dict(units), dir_
        self.res, self.outs = {}, {}
        self.off = off
        self.path = os.path.join(dir_, 'batch.sndl')
        self.exe = os.path.join(dir_, 'batch')

    def write(self, tags):
        text, self.lines = ir.program([(t, self.units[t]) for t in tags])
        with open(self.path, 'w') as f:
            f.write(text)

    def unit_at(self, line):
        cur = None
        for first, tag in self.lines:
            if line >= first:
                cur = tag
        return cur

    def refused(self, err, side):
        """Marks the units a message names, and says whether any was."""
        hit = {}
        for ln in err.split('\n'):
            m = MSG.match(ln)
            if m and m.group(1).endswith('batch.sndl'):
                t = self.unit_at(int(m.group(2)))
                if t is not None and t not in self.res:
                    hit.setdefault(t, m.group(4))
        for t, s in hit.items():
            self.res[t] = (side, s)
        return bool(hit)

    def live(self):
        return [t for t in self.units if t not in self.res]

    def halve(self, tags, build, side):
        """Finds the units that break a build with no line named."""
        if len(tags) == 1:
            self.write(tags)
            code, out, err = build()
            if code != 0 and not self.refused(err, side):
                self.res[tags[0]] = (side, tail(err or out, code))
            return
        for part in (tags[:len(tags) // 2], tags[len(tags) // 2:]):
            self.write(part)
            code, out, err = build()
            if code != 0:
                self.halve(part, build, side)

    def built(self):
        """Builds what the checker takes; the interpreter checks first,
        for it is the faster."""
        def check():
            return sh([EVAL, 'run', self.path], timeout=120)

        def build():
            return sh([SNDL, 'build', self.path, '-o', self.exe],
                      timeout=300, env={'SNDL_OUT': self.dir + '/o'})
        steps = [(check, 'refused'), (build, 'no build')]
        for step, side in steps if self.native else steps[:1]:
            while self.live():
                self.write(self.live())
                code, out, err = step()
                if code == 0:
                    break
                if not self.refused(err, side):
                    self.halve(self.live(), step, side)
        return bool(self.live())

    def run(self):
        if not self.built():
            return self
        tags = self.live()
        want = {}
        for t in tags:
            try:
                want[t] = model.run(self.units[t], t)
            except model.GiveUp as e:
                want[t] = None
                if str(e) == 'steps':
                    # too long for the others as well
                    self.res[t] = 'limit', 'steps'
            except RecursionError:
                want[t] = None
        tags = [t for t in tags if t in want and t not in self.res]
        # the interpreter runs many units at once; the one that ends the
        # run is the last it named, and the rest run again without it
        evals, left = {}, sorted(
            tags, key=lambda t: want[t] is not None and want[t][1] is not None)
        while left:
            code, out, err = sh([EVAL, 'run', self.path] + left, timeout=120)
            ev = split(out, set(left))
            for t in left:
                if t in ev:
                    evals[t] = (0, ev[t], '')
                    last = t
            if not ev:
                last = left[0]
                evals[last] = (code, [], err)
            if code != 0:
                evals[last] = (code, evals[last][1], err)
            left = [t for t in left if t not in evals]
        for t in tags:
            nat = self.one(t, [self.exe, t], {'SNDL_POISON': '1'}) \
                if self.native else evals[t]
            self.res[t] = verdict(want[t], evals[t], nat, self.off)
            if self.native and self.res[t][0] == 'ok':
                live = self.one(t, [self.exe, t], {'SNDL_LIVE': '1'})
                self.res[t] = after(evals[t], live)
                if self.res[t][0] == 'leak' and 'leaks' in self.off:
                    self.res[t] = 'ok', ''
            self.outs[t] = (want[t], evals[t], nat)
        return self

    def one(self, t, cmd, env, timeout=20):
        code, out, err = sh(cmd, env, timeout=timeout)
        return code, split(out, {t}).get(t, []), err


def tail(s, code):
    ls = [x for x in s.strip().split('\n') if x]
    return '%s: %s' % (code, ' / '.join(ls[:2])[:300])


def bug_of(err):
    m = re.search(r'^bug: (.*)$', err, re.M)
    return m.group(1) if m else None


def crashed(r):
    return isinstance(r[0], int) and (r[0] < 0 or r[0] in (102, 134, 139)) \
        or r[0] == 'time'


KINDS = [('division by zero', 'DivisionByZero'), ('overflow', 'Overflow'),
         ('out of range', 'IndexOutOfRange'), ('no key', 'KeyMissing'),
         ('not in the map', 'KeyMissing')]


def verdict(want, ev, nat, off):
    """Compares the three: the model, the interpreter, native code."""
    if '  at ' in ev[2] and 'compiler/' in ev[2] or crashed(ev):
        return 'interpreter crash', tail(ev[2], ev[0])
    if crashed(nat):
        return 'native crash', tail(nat[2], nat[0])
    be, bn = bug_of(ev[2]), bug_of(nat[2])
    if 'indextext' in off:
        be, bn = [b and b.replace('out of bounds', 'out of range')
                  for b in (be, bn)]
    if 'not built' in ev[2]:
        return 'not built (interpreter)', tail(ev[2], ev[0])
    if (ev[0], ev[1]) != (nat[0], nat[1]) or be != bn:
        return 'differ', first_diff(ev, nat)
    if want is not None:
        if want[0] != ev[1] or (want[1] is None) != (ev[0] == 0):
            return 'both against the model', first_diff(
                (want[1] or 0, want[0], ''), ev)
    return 'ok', ''


def after(ev, live):
    """With no poison: the same lines, and no object left alive."""
    if crashed(live):
        return 'native crash', tail(live[2], live[0])
    if live[1] != ev[1]:
        return 'differ', 'only with no poison: ' + first_diff(ev, live)
    m = re.search(r'live objects: (-?\d+)', live[2])
    if ev[0] == 0 and m and m.group(1) != '0':
        return 'leak', m.group(1) + ' objects'
    return 'ok', ''


def first_diff(a, b):
    for i in range(max(len(a[1]), len(b[1]))):
        x = a[1][i] if i < len(a[1]) else '(end)'
        y = b[1][i] if i < len(b[1]) else '(end)'
        if x != y:
            return 'line %d: %.80s | %.80s' % (i + 1, x, y)
    return 'end: %s %s | %s %s' % (a[0], bug_of(a[2]) or '',
                                   b[0], bug_of(b[2]) or '')


def batch(job):
    seeds, a = job
    units = [('%d' % (i + 1), make(s, a.size, a.off))
             for i, s in enumerate(seeds)]
    with tempfile.TemporaryDirectory(dir=a.tmp) as d:
        b = Batch(units, d, not a.quick, a.off).run()
    return [(s, b.units[t], b.res.get(t, ('ok', '')), b.outs.get(t))
            for s, (t, _) in zip(seeds, units)]


def main():
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawTextHelpFormatter)
    p.add_argument('--seed', type=int, default=1)
    p.add_argument('--count', type=int, default=200)
    p.add_argument('--size', type=int, default=60)
    p.add_argument('--batch', type=int, default=25)
    p.add_argument('--jobs', type=int, default=os.cpu_count())
    p.add_argument('--out', default=os.path.join(ROOT, 'out/gen/found'))
    p.add_argument('--off', type=lambda s: s.split(','), default=list(KNOWN),
                   help='all: %s, or none' % ', '.join(KNOWN))
    p.add_argument('--maps', action='store_true',
                   help='large maps in every program')
    p.add_argument('--quick', action='store_true',
                   help='the interpreter and the model only')
    p.add_argument('--show', type=int)
    p.add_argument('--shrink', type=int, nargs='+')
    p.add_argument('--rounds', type=int, default=40)
    a = p.parse_args()
    if a.maps:
        a.off = a.off + ['+maps']
    a.tmp = os.path.join(ROOT, 'out/gen/tmp')
    os.makedirs(a.tmp, exist_ok=True)
    os.makedirs(a.out, exist_ok=True)
    if a.show is not None:
        print(ir.program([('1', make(a.show, a.size, a.off))])[0])
        return
    if a.shrink:
        import shrink
        for s in a.shrink:
            shrink.shrink(s, a)
        return
    seeds = list(range(a.seed, a.seed + a.count))
    jobs = [(seeds[i:i + a.batch], a) for i in range(0, len(seeds), a.batch)]
    n, bad = collections.Counter(), False
    maps = collections.Counter()
    with ProcessPoolExecutor(a.jobs) as ex:
        for rs in ex.map(batch, jobs):
            for s, u, (k, d), outs in rs:
                n[k] += 1
                maps['programs'] += '+maps' in u.shapes
                maps.update(u.seen)
                if k == 'refused' and LIMIT.search(d):
                    n[k] -= 1
                    n['limit'] += 1
                elif k not in ('ok', 'limit'):
                    bad = True
                    print('%d: %s: %s' % (s, k, d), flush=True)
    print(', '.join('%s %d' % x for x in n.most_common() if x[1]))
    if maps['programs']:
        print('large maps: ' + ', '.join(
            '%s %d' % x for x in maps.most_common()))
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
