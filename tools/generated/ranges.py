#!/usr/bin/env python3
"""Loops over ranges of every integer type, at the ends of the type.

Each case is a range with random ends, steps and turns, used in many
ways: loops with jumps, loops in loops, generic loops, functions of the
library, slices and patterns. The interpreter, native code and Python's
own ranges must agree.

  ranges.py [--seed N] [--count N] [--batch N] [--jobs N] [--show N]
             [--quick] [--all]
"""
import argparse
import os
import random
import resource
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor

sys.path.insert(0, os.path.dirname(__file__))
from run import EVAL, SNDL, sh, split, tail  # noqa: E402

TYPES = {'I8': (8, 1), 'I16': (16, 1), 'I32': (32, 1), 'Int': (64, 1),
         'ISize': (64, 1), 'U8': (8, 0), 'U16': (16, 0), 'U32': (32, 0),
         'U64': (64, 0), 'USize': (64, 0)}
MOST = 24       # the values a loop walks before it stops itself
INT = 2**63 - 1

HEAD = '''\
fn walk<C, T>(tag: Str, c: C) needs Seq<C => T>, Show<T> =
  var n = 0
  var s = ""
  for x in c
    n += 1
    s += "{x} "
    if n == %d then break
  print("{tag} {s}")

fn each<T>(r: Range<T>) needs Seq<Range<T> => T>, Yield<T> =
  for x in r
    yield(x)

fn kind<T, ..R>(b: {T ..R}): Str ..R needs Show<T> =
  supervise
    on bug(e) =>
      match e.kind
        Overflow => "Overflow"
        IndexOutOfRange => "IndexOutOfRange"
        _ => "another bug"
    "{b()}"

fn safe<..R>(tag: Str, b: {() ..R}): () ..R =
  supervise
    on bug(e) => print("{tag} ended: {e.message}")
    b()
''' % MOST


def span(t):
    bits, signed = TYPES[t]
    return (-2**(bits - 1), 2**(bits - 1) - 1) if signed \
        else (0, 2**bits - 1)


class Case:
    def __init__(self, seed):
        r = self.r = random.Random('ranges %d' % seed)
        t = self.t = r.choice(list(TYPES))
        lo, hi = self.lo, self.hi = span(t)
        ends = [lo, lo + 1, lo + 2, hi, hi - 1, hi - 2, 0, 1, hi // 2]
        near = r.random() < 0.7
        a = r.choice(ends) if near else r.randint(lo, hi)
        if r.random() < 0.8:
            b = a + r.choice([-3, -1, 0, 1, 1, 2, 3, 5, 9, 20])
        else:
            b = r.choice(ends)
        if r.random() < 0.5:
            a, b = b, a
        self.a, self.b = [min(max(x, lo), hi) for x in (a, b)]
        self.incl = r.random() < 0.5
        self.ops = []
        for _ in range(r.choice([0, 0, 0, 1, 1, 1, 2, 2, 3])):
            if r.random() < 0.45:
                self.ops.append(None)
            else:
                s = r.choice([1, 2, 2, 3, 3, 7, hi, hi - 1, hi // 2,
                              hi // 2 + 1, hi // 3, r.randint(1, hi)])
                self.ops.append(max(1, s))
        self.v = range(self.a, self.b + self.incl)
        for s in self.ops:
            self.v = self.v[::-1] if s is None else self.v[::s]

    def num(self, x):
        return '(%d)' % x if x < 0 else '%d' % x

    def text(self, a, b, steps):
        s = '(%s%s%s)' % (a, '..=' if self.incl else '..', b)
        for i, op in enumerate(self.ops):
            s += '.reverse' if op is None else '.by(%s)' % steps(i, op)
        return s

    def walked(self, tag, v, end=' '):
        return '%s %s' % (tag, ''.join('%d%s' % (x, end) for x in v[:MOST]))

    def make(self, tag):
        """The text of the case and the lines it must print."""
        t, v, r = self.t, self.v, self.r
        n = len(v) if self.fits(v) else INT + 1
        few = n <= MOST
        uses, want = [], []
        name = 'case%s' % tag

        def add(lines, *wants):
            uses.append((wants[0].split(' ')[0], lines))
            want.extend(wants)
        ps = ['a: ' + t, 'b: ' + t]
        args = [self.num(self.a), self.num(self.b)]
        for i, s in enumerate(self.ops):
            if s is not None:
                ps.append('s%d: %s' % (i, t))
                args.append(str(s))
        run = self.text('a', 'b', lambda i, _: 's%d' % i)
        # the start is typed, so the literals are of the type
        fixed = self.text('lo', self.num(self.b), lambda _, s: s)
        guard = [] if few else ['    if n == %d then break' % MOST]

        def loop(name, head, note, body=(), vals=v[:MOST]):
            add(['  var %s = ""' % name, '  var n = 0', fix,
                 '  for x in ' + head,
                 '    n += 1', '    %s += "{x} "' % name] + list(body)
                + guard + ['  print("%s {%s}")' % (note, name)],
                self.walked(note, vals))
        fix = '  let lo: %s = %s' % (t, self.num(self.a))
        loop('p', run, 'loop')
        loop('q', fixed, 'fixed')
        both = ['    if n == %d then break' % MOST]
        c = r.randint(1, 5)
        add(['  var c = ""', '  var n = 0', '  for x in ' + run, '    n += 1',
             both[0], '    if n %% %d == 0 then continue' % c]
            + ['    c += "{x} "', '  print("continue {c}")'],
            self.walked('continue', [x for i, x in enumerate(v[:MOST], 1)
                                     if i % c and i != MOST]))
        add(['  walk("generic", %s)' % run], self.walked('generic', v))
        add(['  var g = ""', '  var n = 0', '  for x in each(%s)' % run,
             '    n += 1', '    g += "{x} "'] + guard
            + ['  print("yields {g}")'], self.walked('yields', v))
        # the ends change in the body: the range is made once
        add(['  var hi = b', '  var lows = a', '  var m = ""', '  var n = 0',
             '  for x in ' + run.replace('(a.', '(lows.').replace(
                 '=b)', '=hi)').replace('.b)', '.hi)'),
             '    n += 1', '    hi = 1', '    lows = 1',
             '    m += "{x} "'] + guard + ['  print("moved {m} {hi == lows}")'],
            self.walked('moved', v) + ' %s' % (
                'true' if n else str(self.a == self.b).lower()))
        # two loops, where the inner one starts at the outer one
        w = v[:4]
        inner = ['%d/%d ' % (x, y) for x in w for y in
                 range(x, self.b + self.incl)[:3]]
        add(['  var z = ""', '  var n = 0', '  for x in ' + run, '    n += 1',
             '    if n > 4 then break', '    var k = 0',
             '    for y in x%sb' % ('..=' if self.incl else '..'),
             '      k += 1', '      if k > 3 then break',
             '      z += "{x}/{y} "', '  print("nested {z}")'],
            'nested ' + ''.join(inner))
        # what a loop keeps of its value
        add(['  var fs: List<keep () -> %s> = []' % t, '  var n = 0',
             '  for x in ' + run, '    n += 1', '    fs .= push(() => x)']
            + guard + ['  print("kept {fs.map(f => f())}")'],
            'kept [%s]' % ', '.join(str(x) for x in v[:MOST]))
        # a sum that may pass the end of the type
        s, over = 0, False
        for x in v[:MOST]:
            s += x
            over |= not self.lo <= s <= self.hi
        add(['  print("sum {kind {', '    var s: %s = 0' % t, '    var n = 0',
             '    for x in ' + run, '      n += 1', '      s += x']
            + ['  ' + g for g in guard] + ['    s', '  }}")'],
            'sum %s' % ('Overflow' if over else s))
        # one more than each value
        s = 'Overflow' if self.hi in v[:MOST] else str(
            [x + 1 for x in v[:MOST]][-1:] or [0]).strip('[]')
        add(['  print("next {kind {', '    var s: %s = 0' % t,
             '    var n = 0', '    for x in ' + run, '      n += 1',
             '      s = x + 1'] + ['  ' + g for g in guard]
            + ['    s', '  }}")'], 'next %s' % s)
        let = '  let r = ' + run
        add([let, '  print("empty {r.isEmpty}")'], 'empty %s' % str(n == 0).lower())
        if n <= INT:
            add([let, '  print("size {r.size}")'], 'size %d' % n)
        xs = sorted({min(max(x + d, self.lo), self.hi) for x in (
            self.a, self.b, self.a // 2 + self.b // 2) for d in (-1, 0, 1)}
            | {self.lo, self.hi})
        xl = '  let xs: List<%s> = [%s]' % (t, ', '.join(map(self.num, xs)))
        add([let, xl, '  print("has {xs.filter(x => r.has(x))}")'],
            'has [%s]' % ', '.join(str(x) for x in xs if x in v))
        add([let, '  print("take {r.take(3)}")'],
            'take [%s]' % ', '.join(map(str, v[:3])))
        add([let, '  print("first {r.first orelse 7}")'],
            'first %d' % (v[0] if n else 7))
        add([let, '  print("find {r.find(x => x != a) orelse 7}")'],
            'find %d' % next((x for x in v[:3] if x != self.a), 7))
        if few:
            ls = '[%s]' % ', '.join(map(str, v))
            add([let, '  print("list {r.toList} {toList { each(r) }}")'],
                'list %s %s' % (ls, ls))
            add([let, '  print("fold {r.fold("", (s, x) => s + "{x},")}")'],
                'fold ' + ''.join('%d,' % x for x in v))
            add([let, '  print("map {r.map(x => x == a)} '
                 '{r.filter(x => x != b)} {r.count(x => x > a)}")'],
                'map [%s] [%s] %d' % (
                    ', '.join(str(x == self.a).lower() for x in v),
                    ', '.join(str(x) for x in v if x != self.b),
                    sum(x > self.a for x in v)))
            add([let, '  var i2 = ""', '  for (i, x) in r.indexed',
                 '    i2 += "{i}:{x} "', '  print("indexed {i2}")'],
                'indexed ' + ''.join('%d:%d ' % p for p in enumerate(v)))
            add([let, '  print("ends {r.max orelse 7} {r.min orelse 7}")'],
                'ends %d %d' % (max(v), min(v)) if n else 'ends 7 7')
            add([let, '  print("any {r.any(x => x == b)} {r.all(x => x < b)}")'],
                'any %s %s' % (str(self.b in v).lower(),
                               str(all(x < self.b for x in v)).lower()))
        # patterns with the ends as constants
        if self.a <= self.b and not self.ops:
            pat = '%d%s%d' % (self.a, '..=' if self.incl else '..', self.b)
            if self.incl or self.a < self.b:
                add([xl, '  print("match {xs.filter(x => x is %s)}")' % pat],
                    'match [%s]' % ', '.join(
                        str(x) for x in xs if x in v))
        if t == 'Int' and not self.ops:
            lst = list(range(10, 16))
            a, b = self.r.randint(-1, 7), self.r.randint(-1, 7)
            e = b + self.incl
            ok = 0 <= a <= e <= 6
            add(['  let ls = [%s]' % ', '.join(map(str, lst)),
                 '  let (f, g) = (%d, %d)' % (a, b),
                 '  print("slice {kind { ls[f%sg] }}")' % (
                     '..=' if self.incl else '..')],
                'slice %s' % (lst[a:e] if ok else 'IndexOutOfRange'))
        text = ''.join('fn %s%s(%s) =\n%s\n\n' % (
            name, u, ', '.join(ps), '\n'.join(ls)) for u, ls in uses)
        return text, ['%s%s(%s)' % (name, u, ', '.join(args))
                      for u, _ in uses], want

    @staticmethod
    def fits(v):
        try:
            len(v)
            return True
        except OverflowError:
            return False


def known(c):
    """The range has a step of 2^63 or more, which is refused."""
    return max([1] + [s for s in c.ops if s is not None]) > INT


def program(cases):
    """The text of many cases, and what each must print."""
    text, calls, want = HEAD, '', {}
    for tag, c in cases:
        body, runs, want[tag] = c.make(tag)
        text += '\n' + body
        for i, (r, w) in enumerate(zip(runs, want[tag])):
            calls += '      "%s.%d" => safe("%s", { %s })\n' % (
                tag, i, w.split(' ')[0], r)
    return text + 'fn main(args: List<Str>) =\n  for a in args\n' \
        '    print("# {a}")\n    match a\n' + calls + '      _ => ()\n', want


def side(cmd, tags, env=None):
    """The lines of each case; a case that ends the run has its error."""
    got, left = {}, list(tags)
    while left:
        code, out, err = sh(cmd + left, env, timeout=20)
        ls = split(out, set(left))
        last = [t for t in left if t in ls][-1:] or left[:1]
        got.update(ls)
        if code != 0:
            got[last[0]] = ls.get(last[0], []) + [
                'ended with ' + tail(err, code)]
            left = left[left.index(last[0]) + 1:]
        else:
            break
    return got, err


def batch(job):
    seeds, native, everything = job
    bad = []
    cases = [(str(s), Case(s)) for s in seeds]
    with tempfile.TemporaryDirectory() as d:
        path, exe = d + '/ranges.sndl', d + '/ranges'
        text, want = program(cases)
        with open(path, 'w') as f:
            f.write(text)
        uses = [('%s.%d' % (t, i), c, w.split(' ')[0])
                for t, c in cases for i, w in enumerate(want[t])]

        def tags(side):
            return [t for t, c, u in uses
                    if everything or not known(c)]
        sides = {'interpreter': side([EVAL, 'run', path],
                                     tags('interpreter'))[0]}
        if native:
            code, out, err = sh([SNDL, 'build', path, '-o', exe], timeout=300,
                                env={'SNDL_OUT': d + '/o'})
            if code != 0:
                bad.append((seeds[0], 'build', tail(out + err, code)))
            else:
                sides['native'], err = side([exe], tags('native'), {
                    'SNDL_POISON': '1', 'SNDL_LIVE': '1'})
                if 'live objects: 0\n' not in err:
                    bad.append((seeds[0], 'live', err.strip()[-150:]))
        for t, c in cases:
            for name, got in sides.items():
                wrong = ''
                run = tags(name)
                for i, w in enumerate(want[t]):
                    if '%s.%d' % (t, i) not in run:
                        continue
                    g = got.get('%s.%d' % (t, i), ['nothing'])
                    if g != [w]:
                        wrong += '\n    %s, not %s' % (
                            ' / '.join(g)[:150], w[:150])
                if wrong:
                    bad.append((t, name, '%s %s%s' % (
                        c.t, c.text(c.a, c.b, lambda _, s: s), wrong)))
    return bad


def limit():
    """A list of a whole wide range must not take the machine."""
    resource.setrlimit(resource.RLIMIT_AS, (4 << 30, 4 << 30))


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--seed', type=int, default=1)
    p.add_argument('--count', type=int, default=400)
    p.add_argument('--batch', type=int, default=25)
    p.add_argument('--jobs', type=int, default=os.cpu_count())
    p.add_argument('--quick', action='store_true',
                   help='only the interpreter')
    p.add_argument('--all', action='store_true',
                   help='also the uses that meet a known fault')
    p.add_argument('--show', type=int)
    a = p.parse_args()
    if a.show is not None:
        text, want = program([(str(a.show), Case(a.show))])
        print(text + ''.join('// %s\n' % x for x in want[str(a.show)]), end='')
        return
    seeds = list(range(a.seed, a.seed + a.count))
    jobs = [(seeds[i:i + a.batch], not a.quick, a.all)
            for i in range(0, len(seeds), a.batch)]
    n = 0
    with ProcessPoolExecutor(a.jobs, initializer=limit) as ex:
        for bad in ex.map(batch, jobs):
            for b in bad:
                n += 1
                print("%s: %s: %s" % b, flush=True)
    print('%d ranges, %d faults' % (len(seeds), n))
    sys.exit(1 if n else 0)


if __name__ == '__main__':
    main()
