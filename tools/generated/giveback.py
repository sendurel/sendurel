#!/usr/bin/env python3
"""Tries small functions and methods that give a value back.

Each makes or takes a value, puts it in one to three shared collections
and gives it back. Such a function is short enough for the passes that
choose registers and tidy moves to hold all of it at once, so a wrong
register shows as a wrong result. A program holds `--batch` of them. It
runs on the interpreter and as native code, once with freed memory
overwritten and once with live objects counted.
"""
import argparse
import os
import re
import sys
import random
import tempfile
from concurrent.futures import ProcessPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from run import EVAL, ROOT, SNDL, sh, tail  # noqa: E402

HEAD = '''data P = (a: Int, b: Int)
  derives Show
data N = (n: Int, s: Str)
  derives Show
data V = (x: Float, y: Float, z: Float)
  derives Show
fn same(p: Str): Str = p
fn putMap(m: Shared<Map<Str, Int>>, p: Str) =
  m.update(x => x with [p: 1])
fn putSet(m: Shared<Set<Str>>, p: Str) =
  m.update(x => x.add(p))
fn putList(m: Shared<List<Str>>, p: Str): Str =
  m.update(x => x + [p])
  p
fn count(m: Shared<Int>, n: Int): Int =
  m.update(x => x + n)
  m.value
'''

TYPES = {'Str': 'Str', 'Int': 'Int', 'List': 'List<Int>', 'Opt': 'Option<Str>',
         'Pair': '(Str, Int)', 'P': 'P', 'N': 'N', 'V': 'V'}

# How a value is made: $s is a text at hand, $i a number.
MAKE = {
    'Str': ['"x{$s}"', '$s + "y"', 'same($s)', '$s'],
    'Int': ['$i + 1', '$i * 3 % 50', '$i'],
    'List': ['[$i, 2]'],
    'Opt': ['Some($s)'],
    'Pair': ['($s, $i)'],
    'P': ['P($i, 2)'],
    'N': ['N($i, $s)'],
    'V': ['V($i.toFloat, 1.0, 2.0)'],
}

# The shared collections: the type, a new one, and what puts something in.
CELLS = {
    'set': ('Shared<Set<Str>>', 'Shared(Set.empty)',
            ['$h.update(x => x.add($s))', 'putSet($h, $s)']),
    'map': ('Shared<Map<Str, Int>>', 'Shared(none0)',
            ['$h.update(x => x with [$s: $i])', 'putMap($h, $s)']),
    'list': ('Shared<List<Str>>', 'Shared(["z"])',
             ['$h.update(x => x + [$s])', 'let _ = putList($h, $s)']),
    'int': ('Shared<Int>', 'Shared(0)',
            ['$h.update(x => x + $i)', 'let _ = count($h, $i)']),
}


class Case:
    """One function: its text, what makes it, and a call of it."""

    def __init__(self, seed):
        r = self.r = random.Random(seed)
        cells = [('h%d' % i, r.choice(['set', 'map', 'list'] * 2 + ['int']))
                 for i in range(r.randint(1, 3))]
        params = [('p%d' % i, r.choice(['Str', 'Str', 'Int']))
                  for i in range(r.randint(1, 3))]
        kept = [('k%d' % i, r.choice(['Str', 'Int']))
                for i in range(r.randint(0, 2))]
        self.names = params + kept
        body = []
        for i in range(r.randint(0, 2)):
            body.append(self.local('a%d' % i, r.choice(['Str'] * 4 + list(TYPES))))
        for i in range(r.randint(1, 4)):
            h, c = r.choice(cells)
            body.append(self.fill(r.choice(CELLS[c][2])).replace('$h', h))
            if r.random() < .15:
                body.append(self.local('b%d' % i, r.choice(['Str', 'Int'])))
            if r.random() < .1:
                body.append(self.fill('if $i > 2 then %s.update(x => x)' % h))
        if r.random() < .2:
            back, ty = self.fill(r.choice(MAKE['Str'])), 'Str'
        else:
            back, ty = r.choice([x for x in self.names if x[1] != 'Int']
                                or self.names)
        body.append(back)
        held = ['%s: %s' % (h, CELLS[c][0]) for h, c in cells] \
            + ['%s: %s' % (n, t) for n, t in kept]
        own = ', '.join('%s: %s' % x for x in params)
        first = ['c' + c for _, c in cells] \
            + ['"cap"' if t == 'Str' else '5' for _, t in kept]
        args = [r.choice(['"w{i}"', '"big{i}" + "z"', '"const"']) if t == 'Str'
                else r.choice(['i', 'i * 7', '3']) for _, t in params]
        if r.random() < .6:
            self.decl = ['codata C# =', '  .m(%s): %s' % (own, TYPES[ty]),
                         'fn make#(%s): C# =' % ', '.join(held),
                         '  .m(%s) =>' % ', '.join(n for n, _ in params)] \
                + ['    ' + x for x in body]
            self.setup = ['let o = make#(%s)' % ', '.join(first)]
            call = 'o.m(%s)' % ', '.join(args)
        else:
            self.decl = ['fn f#(%s): %s =' % (', '.join(held + [own]),
                                              TYPES[ty])] \
                + ['  ' + x for x in body]
            self.setup = []
            call = 'f#(%s)' % ', '.join(first + args)
        self.use = ['print(same(%s))' % call] \
            if ty == 'Str' and r.random() < .7 \
            else ['let r = %s' % call, 'print("r {r}")']

    def at_hand(self, ty):
        ns = [n for n, t in self.names if t == ty]
        return self.r.choice(ns) if ns else {'Str': 'same("lit")',
                                             'Int': '4'}[ty]

    def fill(self, s):
        s = re.sub(r'\$s', lambda m: self.at_hand('Str'), s)
        s = re.sub(r'\$i', lambda m: self.at_hand('Int'), s)
        # a literal in a text would be only a string
        return s.replace('{same("lit")}', 'lit')

    def local(self, name, ty):
        x = self.fill(self.r.choice(MAKE[ty]))
        self.names = self.names + [(name, ty)]
        return 'let %s: %s = %s' % (name, TYPES[ty], x)


def program(seeds):
    out = [HEAD.rstrip()]
    for s in seeds:
        c = Case(s)
        lines = c.decl + ['fn run#() =',
                          '  var none0: Map<Str, Int> = [:]'] \
            + ['  let c%s: %s = %s' % (k, v[0], v[1]) for k, v in CELLS.items()] \
            + ['  ' + x for x in c.setup] + ['  for i in 0..3'] \
            + ['    ' + x for x in c.use] \
            + ['  print("{cset.value} {cmap.value} {clist.value} {cint.value}")']
        out += [x.replace('#', str(s)) for x in lines]
    out.append('fn main() =')
    for s in seeds:
        out += ['  print("# %d")' % s, '  run%d()' % s]
    return '\n'.join(out) + '\n'


def parts(text):
    """The lines of each function, by its seed."""
    got, cur = {}, None
    for ln in text.split('\n'):
        if ln.startswith('# ') and ln[2:].isdigit():
            cur = int(ln[2:])
            got[cur] = []
        elif cur is not None:
            got[cur].append(ln)
    return got


def batch(job):
    """The faults of the functions of some seeds, a line for each."""
    seeds, tmp, wrap, args = job
    with tempfile.TemporaryDirectory(dir=tmp) as d:
        src, exe = os.path.join(d, 'giveback.sndl'), os.path.join(d, 'giveback')
        with open(src, 'w') as f:
            f.write(program(seeds))
        b = sh([SNDL, 'build'] + args + ['-o', exe, src],
               {'SNDL_OUT': os.path.join(d, 'out')}, 300)
        if b[0] != 0:
            return ['%d..%d: no build: %s' % (seeds[0], seeds[-1],
                                             (b[1] + b[2])[:300])]
        want = sh([EVAL, 'run', src], timeout=300)
        run = sh(wrap + [exe], {'SNDL_POISON': '1'}, 120)
        live = sh(wrap + [exe], {'SNDL_LIVE': '1'}, 120)
    if want[0] != 0:
        return ['%d..%d: interpreter ends with %s: %s' % (
            seeds[0], seeds[-1], want[0], tail(want[2], want[0]))]
    a, b = parts(want[1]), parts(run[1])
    bad = ['%d: differ: %r, the interpreter %r' % (s, b[s], a[s])
           for s in seeds if s in b and b[s] != a.get(s)]
    if run[0] != 0:
        bad.append('%d: native ends with %s: %s' % (
            max(b, default=seeds[0]), run[0], tail(run[2], run[0])))
    m = re.search(r'live objects: (-?\d+)', live[2])
    if live[0] == 0 and (m is None or m.group(1) != '0'):
        bad.append('%d..%d: leak: %s objects' % (
            seeds[0], seeds[-1], m.group(1) if m else 'no count of'))
    return bad


def main():
    p = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--seed', type=int, default=1)
    p.add_argument('--count', type=int, default=400)
    p.add_argument('--batch', type=int, default=25)
    p.add_argument('--jobs', type=int, default=os.cpu_count())
    p.add_argument('--target', help='build for it, such as linux-arm64')
    p.add_argument('--wrap', default='',
                   help='what runs a program, such as qemu-aarch64')
    p.add_argument('--show', type=int, help='prints the program of a seed')
    a = p.parse_args()
    if a.show is not None:
        print(program([a.show]), end='')
        return
    tmp = os.path.join(ROOT, 'out/gen/tmp')
    os.makedirs(tmp, exist_ok=True)
    args = ['--target', a.target] if a.target else []
    seeds = list(range(a.seed, a.seed + a.count))
    jobs = [(seeds[i:i + a.batch], tmp, a.wrap.split(), args)
            for i in range(0, len(seeds), a.batch)]
    n = 0
    with ProcessPoolExecutor(a.jobs) as ex:
        for bad in ex.map(batch, jobs):
            n += len(bad)
            for x in bad:
                print(x, flush=True)
    print('%d functions, %d faults' % (len(seeds), n))
    sys.exit(1 if n else 0)


if __name__ == '__main__':
    main()
