#!/usr/bin/env python3
"""Tries named borrows, in-out items and calls that use other fields.

A unit has a record with lists, a list of arrays, a list of lists and a
map. It gives a borrow a name and uses the places beside it, passes two
items or two fields in-out in one call, swaps and exchanges them, and
calls a function with one field in-out while a lambda, a block or a
local function of the call reads and changes the others. A copy of the
record is taken now and then, and must keep its value.

The writer keeps the values as it writes, so it knows each line that
the unit must print. `slices.py` has the runner.
"""
import copy
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import slices  # noqa: E402

HEAD = '''import std/test { expectBug }
data Inner = (b: List<Int>, c: Int)
data S = (order: List<Int>, act: List<Int>, seen: Int, log: List<Int>,
          inner: Inner)
fn showS(s: &S): Str =
  "{s.order} {s.act} {s.seen} {s.log} {s.inner.b} {s.inner.c}"
fn showR(rows: &List<Array<Int>>): Str =
  var t = ""
  for i in 0..rows.size
    t = t + "{rows[i].toList}"
  t
fn each(xs: !List<Int>, f: Int -> ()) =
  var i = 0
  while i < xs.size
    f(xs[i])
    xs[i] = xs[i] * 2
    i += 1
fn eachB(xs: !List<Int>, f: {()}) =
  var i = 0
  while i < xs.size
    f()
    xs[i] += 1
    i += 1
fn put(xs: !List<Int>, x: Int) =
  xs .= push(x)
fn two(a: !Int, b: !Int) =
  a += 1
  b += 10
fn mix(a: !List<Int>, b: !List<Int>) =
  a .= push(b.size)
  b .= push(a[0])
fn total(xs: &List<Int>): Int =
  var t = 0
  for x in xs
    t = t * 2 + x
  t
fn weigh(i: &Inner, k: Int): Int = total(&i.b) + i.c * k
fn pick(s: &S, first: Bool): &List<Int> =
  if first then s.order else s.log
fn next(i: !Int): Int =
  i += 1
  i
fn putRow(r: !Array<Int>, v: Int) =
  r[0] = r[0] + v
'''

LISTS = ['order', 'act', 'log', 'inner.b']
INTS = ['seen', 'inner.c']


def tot(xs):
    t = 0
    for x in xs:
        t = t * 2 + x
    return t


class Unit:
    def __init__(self, seed):
        r = self.r = random.Random(seed)
        ri = r.randint
        self.s = {'order': [ri(0, 9) for _ in range(ri(1, 4))],
                  'act': [ri(0, 9) for _ in range(ri(1, 4))],
                  'seen': ri(0, 5), 'log': [ri(0, 9) for _ in range(ri(0, 2))],
                  'inner.b': [ri(0, 9) for _ in range(ri(1, 3))],
                  'inner.c': ri(0, 5)}
        self.rows = [[ri(1, 9)] for _ in range(ri(2, 4))]
        self.g = [[ri(1, 9)] for _ in range(ri(2, 3))]
        self.m = {'a': [1], 'b': [2, 3]}
        self.body, self.want, self.uid, self.befores = [], [], 0, []
        s = self.s
        self.emit('var s = S(%s, %s, %d, %s, Inner(%s, %d))' % (
            s['order'], s['act'], s['seen'], s['log'], s['inner.b'],
            s['inner.c']))
        self.emit('var rows = [%s]' % ', '.join(
            'Array<Int>(1, fill: %d)' % x[0] for x in self.rows))
        self.emit('var g = %s' % self.g)
        self.emit('var m = ["a": [1], "b": [2, 3]]')
        self.emit('var at = 0')
        ops = [self.swap_items, self.swap_fields, self.swap_rows,
               self.exchange, self.each, self.each, self.each_block,
               self.local_fn, self.named, self.named, self.before,
               self.in_out_items, self.in_out_lists, self.result,
               self.map_items, self.moving_index]
        for _ in range(ri(3, 10)):
            r.choice(ops)()
            self.state()
        for n, v in self.befores:
            self.emit('print(showS(&%s))' % n)
            self.want.append(self.show_s(v))

    def emit(self, *lines):
        self.body += lines

    def fresh(self, p):
        self.uid += 1
        return '%s%d' % (p, self.uid)

    def out(self, text, value):
        self.emit('print("{%s}")' % text)
        self.want.append(str(value))

    def show_s(self, s):
        return '%s %s %d %s %s %d' % (s['order'], s['act'], s['seen'],
                                      s['log'], s['inner.b'], s['inner.c'])

    def state(self):
        self.emit('print(showS(&s))',
                  'print("{showR(&rows)} {g} {m["a"]} {m["b"]}")')
        self.want.append(self.show_s(self.s))
        self.want.append('%s %s %s %s' % (
            ''.join(str(x) for x in self.rows), self.g, self.m['a'],
            self.m['b']))

    def bug(self, line):
        self.emit('let _ = expectBug {', '  ' + line, '}')

    # ---- swaps
    def swap_items(self):
        r = self.r
        f = r.choice(LISTS)
        xs = self.s[f]
        if not xs:
            return
        i, j = r.randrange(len(xs)), r.randrange(len(xs))
        if r.random() < .5:
            self.emit('swap(!s.%s[%d], !s.%s[%d])' % (f, i, f, j))
        else:
            self.emit('s.%s.swapAt(%d, %d)' % (f, i, j))
        xs[i], xs[j] = xs[j], xs[i]

    def swap_fields(self):
        r, s = self.r, self.s
        if r.random() < .3:
            self.emit('swap(!s.seen, !s.inner.c)')
            s['seen'], s['inner.c'] = s['inner.c'], s['seen']
            return
        a, b = r.sample(LISTS, 2)
        self.emit('swap(!s.%s, !s.%s)' % (a, b))
        s[a], s[b] = s[b], s[a]

    def swap_rows(self):
        r = self.r
        rows = self.rows if r.random() < .6 else self.g
        name = 'rows' if rows is self.rows else 'g'
        i, j = r.randrange(len(rows)), r.randrange(len(rows))
        z = r.random()
        if z < .4:
            if i == j:
                return
            self.emit('swap(!%s[%d], !%s[%d])' % (name, i, name, j))
        elif z < .8:
            vi, vj = self.fresh('i'), self.fresh('j')
            self.emit('var %s = %d' % (vi, i), 'var %s = %d' % (vj, j))
            line = 'swap(!%s[%s], !%s[%s])' % (name, vi, name, vj)
            if i == j and name == 'rows':
                # one item that is not plain, passed twice
                self.bug(line)
                return
            self.emit(line)
        else:
            self.emit('%s.swapAt(%d, %d)' % (name, i, j))
        rows[i], rows[j] = rows[j], rows[i]

    def moving_index(self):
        n = len(self.rows)
        if n < 3:
            return
        self.emit('at = 0', 'swap(!rows[next(!at)], !rows[next(!at)])')
        self.rows[1], self.rows[2] = self.rows[2], self.rows[1]
        self.out('at', 2)

    def exchange(self):
        r, s = self.r, self.s
        if r.random() < .5:
            f = r.choice(LISTS)
            new = [r.randint(0, 9) for _ in range(r.randint(1, 3))]
            self.out('exchange(!s.%s, %s)' % (f, new), s[f])
            s[f] = new
        else:
            i = r.randrange(len(self.g))
            new = [r.randint(1, 9)]
            self.out('exchange(!g[%d], %s)' % (i, new), self.g[i])
            self.g[i] = new

    # ---- a call with one field in-out, and a function that uses others
    def effect(self, held, arg):
        """What a lambda does with `arg`: its text, and the same here."""
        r, s = self.r, self.s
        free = [f for f in LISTS if f != held
                and not (held.startswith('inner') and f.startswith('inner'))]
        z = r.random()
        if z < .25:
            return 's.seen += %s' % arg, lambda x: s.__setitem__(
                'seen', s['seen'] + x)
        if z < .5:
            f = r.choice(free)
            return 's.%s .= push(%s)' % (f, arg), lambda x: s[f].append(x)
        if z < .7:
            f = r.choice(free)
            return 'put(!s.%s, %s)' % (f, arg), lambda x: s[f].append(x)
        if z < .85 and not held.startswith('inner'):
            return 's.inner.c += %s' % arg, lambda x: s.__setitem__(
                'inner.c', s['inner.c'] + x)
        f = r.choice(free)
        return 's.seen += total(&s.%s) + %s' % (f, arg), \
            lambda x: s.__setitem__('seen', s['seen'] + tot(s[f]) + x)

    def run_each(self, held, fs):
        xs = self.s[held]
        i = 0
        while i < len(xs):
            for f in fs:
                f(xs[i])
            xs[i] = xs[i] * 2
            i += 1

    def each(self):
        r = self.r
        held = r.choice(LISTS)
        t1, f1 = self.effect(held, 'x')
        if r.random() < .5:
            self.emit('each(!s.%s, x => %s)' % (held, t1))
            self.run_each(held, [f1])
        elif r.random() < .6:
            t2, f2 = self.effect(held, 'x')
            self.emit('each(!s.%s, x =>' % held, '  ' + t1, '  %s)' % t2)
            self.run_each(held, [f1, f2])
        else:
            n = self.fresh('f')
            self.emit('let %s = (x: Int) => %s' % (n, t1),
                      'each(!s.%s, %s)' % (held, n))
            self.run_each(held, [f1])

    def each_block(self):
        held = self.r.choice(LISTS)
        t, f = self.effect(held, '1')
        self.emit('eachB(!s.%s) { %s }' % (held, t))
        xs = self.s[held]
        i = 0
        while i < len(xs):
            f(1)
            xs[i] += 1
            i += 1

    def local_fn(self):
        r = self.r
        held = r.choice(LISTS)
        t, f = self.effect(held, 'x')
        n = self.fresh('note')
        self.emit('fn %s(x: Int) =' % n, '  ' + t)
        if r.random() < .5:
            m = self.fresh('both')
            self.emit('fn %s(x: Int) =' % m, '  %s(x)' % n, '  %s(x + 1)' % n,
                      'each(!s.%s, %s)' % (held, m))
            self.run_each(held, [f, lambda x: f(x + 1)])
        else:
            self.emit('each(!s.%s, %s)' % (held, n))
            self.run_each(held, [f])

    # ---- borrows with a name
    def named(self):
        r, s = self.r, self.s
        c = self.fresh('c')
        z = r.random()
        if z < .35:
            f = r.choice(LISTS)
            self.emit('let %s = &s.%s' % (c, f))
            read = lambda: ('total(%s) + %s.size' % (c, c),  # noqa: E731
                            tot(s[f]) + len(s[f]))
            held = f
        elif z < .7:
            self.emit('let %s = &s.inner' % c)
            k = r.randint(1, 3)
            read = lambda: ('weigh(%s, %d) + %s.c' % (c, k, c),  # noqa: E731
                            tot(s['inner.b']) + s['inner.c'] * (k + 1))
            held = 'inner'
        elif z < .85:
            i = r.randrange(len(self.rows))
            self.emit('let %s = &rows[%d]' % (c, i))
            read = lambda: ('%s[0] + %s.size' % (c, c),  # noqa: E731
                            self.rows[i][0] + 1)
            held = 'rows'
        else:
            self.emit('let %s = &s' % c)
            read = lambda: ('total(&%s.order) + %s.seen' % (c, c),  # noqa: E731
                            tot(s['order']) + s['seen'])
            held = 'all'
        for _ in range(r.randint(1, 3)):
            self.out(*read())
            if held != 'all' and r.random() < .7:
                # the places beside it stay free
                free = [f for f in LISTS if f != held and not (
                    held == 'inner' and f.startswith('inner'))]
                y = r.random()
                if y < .3 and held != 'inner':
                    d = r.randint(1, 4)
                    self.emit('s.seen += %d' % d)
                    s['seen'] += d
                elif y < .6:
                    o, d = r.choice(free), r.randint(0, 9)
                    self.emit('s.%s .= push(%d)' % (o, d))
                    s[o].append(d)
                elif y < .8:
                    o = r.choice(free)
                    if s[o]:
                        self.emit('s.%s[0] += 1' % o)
                        s[o][0] += 1
                elif held != 'rows':
                    self.emit('putRow(!rows[0], 1)')
                    self.rows[0][0] += 1
                self.out(*read())
        # the place is free after the last use
        if held in LISTS and r.random() < .5:
            new = [r.randint(0, 9)]
            self.emit('s.%s = %s' % (held, new))
            s[held] = new
        elif held == 'inner' and r.random() < .5:
            self.emit('s.inner = Inner([4, 5], 6)')
            s['inner.b'], s['inner.c'] = [4, 5], 6
        elif held == 'rows' and r.random() < .5:
            self.emit('rows[%d] = Array<Int>(1, fill: 7)' % i)
            self.rows[i] = [7]

    def result(self):
        r, s = self.r, self.s
        first = r.random() < .5
        f = 'order' if first else 'log'
        w = 'true' if first else 'false'
        if r.random() < .5:
            self.out('total(pick(&s, %s))' % w, tot(s[f]))
        else:
            c = self.fresh('c')
            self.emit('let %s = pick(&s, %s)' % (c, w))
            self.out('%s.size' % c, len(s[f]))
            self.out('total(%s)' % c, tot(s[f]))
            self.emit('s.%s .= push(3)' % f)
            s[f].append(3)

    def before(self):
        n = self.fresh('before')
        self.emit('let %s = s' % n)
        self.befores.append((n, copy.deepcopy(self.s)))

    # ---- two in-out arguments
    def in_out_items(self):
        r, s = self.r, self.s
        z = r.random()
        if z < .3:
            self.emit('two(!s.seen, !s.inner.c)')
            s['seen'] += 1
            s['inner.c'] += 10
            return
        f = r.choice([x for x in LISTS if s[x]])
        xs = s[f]
        i, j = r.randrange(len(xs)), r.randrange(len(xs))
        if z < .65:
            self.emit('two(!s.%s[%d], !s.%s[%d])' % (f, i, f, j))
        else:
            vi, vj = self.fresh('i'), self.fresh('j')
            self.emit('var %s = %d' % (vi, i), 'var %s = %d' % (vj, j),
                      'two(!s.%s[%s], !s.%s[%s])' % (f, vi, f, vj))
        # with equal indexes both parameters are the one place
        xs[i] += 1
        xs[j] += 10

    def mix(self, a, b):
        a.append(len(b))
        b.append(a[0])

    def in_out_lists(self):
        r, s = self.r, self.s
        z = r.random()
        if z < .35:
            a, b = r.sample(LISTS, 2)
            if not s[a]:
                return
            self.emit('mix(!s.%s, !s.%s)' % (a, b))
            self.mix(s[a], s[b])
        elif z < .7:
            i, j = r.sample(range(len(self.g)), 2)
            self.emit('mix(!g[%d], !g[%d])' % (i, j))
            self.mix(self.g[i], self.g[j])
        else:
            i, j = r.randrange(len(self.g)), r.randrange(len(self.g))
            vi, vj = self.fresh('i'), self.fresh('j')
            self.emit('var %s = %d' % (vi, i), 'var %s = %d' % (vj, j))
            self.emit('mix(!g[%s], !g[%s])' % (vi, vj))
            # a plain item passed twice: both parameters are the one
            # place, as the compilers have it. The reference says that
            # each is stored, left to right.
            self.mix(self.g[i], self.g[j])

    def map_items(self):
        r, m = self.r, self.m
        z = r.random()
        if z < .4:
            self.emit('swap(!m["a"], !m["b"])')
            m['a'], m['b'] = m['b'], m['a']
        elif z < .7:
            self.emit('mix(!m["b"], !m["a"])')
            self.mix(m['b'], m['a'])
        else:
            k = self.fresh('k')
            self.emit('let %s = "b"' % k, 'mix(!m[%s], !m["b"])' % k)
            self.mix(m['b'], m['b'])


def program(seeds):
    out = [HEAD.rstrip()]
    want = {}
    for s in seeds:
        u = Unit(s)
        out.append('fn run%d() =' % s)
        out += ['  ' + x for x in u.body]
        want[s] = u.want
    out.append('fn main() =')
    for s in seeds:
        out += ['  print("# %d")' % s, '  run%d()' % s]
    return '\n'.join(out) + '\n', want


if __name__ == '__main__':
    slices.main(program)
