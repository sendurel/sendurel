#!/usr/bin/env python3
"""Functions that hold many values over a wait.

A unit is a few functions with many locals of every kind: integers,
floats, texts, lists, maps, options and records of two to four numbers.
They wait in loops, branches, function values, in-out calls and blocks
that a bug or an exit ends. A wait gives way to other tasks, or performs
an operation whose clause resumes once or twice, at once or later, and on
another thread. A value that is lost or wrong after a wait changes the
number that the unit prints.

Each unit is also written as Python, and that says what is right. The
native program prints the numbers with one thread, and then compares
them with those of four.

  waits.py [--seed N] [--count N] [--batch N] [--jobs N] [--runs N]
           [--seconds N] [--apart] [--target T] [--keep DIR] [--show N]
"""
import argparse
import os
import random
import struct
import sys
import tempfile
import time
from concurrent.futures import ProcessPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from run import SNDL, sh, tail  # noqa: E402

M = 1000003
ROOTS = 6       # a unit runs with the arguments 0 to 5
ASKS = 5        # the most operations of a run: each doubles the rounds

# The types, by a letter, and how often a local has each.
TYPES = {'I': 'Int', 'F': 'Float', 'B': 'Bool', 'S': 'Str',
         'L': 'List<Int>', 'P': 'P2', 'V': 'V3', 'W': 'V4',
         'O': 'Option<Int>', 'M': 'Map<Int, Str>'}
OFTEN = 'IIIIFFBSLPVWOM'
HASH = {'I': '{}', 'F': 'ofFloat({})', 'B': 'ofBool({})', 'S': 'ofStr({})',
        'L': 'ofList({})', 'P': 'ofP2({})', 'V': 'ofV3({})',
        'W': 'ofV4({})', 'O': 'ofOption({}, 17)', 'M': 'ofMap({})'}

HEAD = '''\
import std/sync { giveWay, parMap }
import std/test { expectBug }

data P2 = (a: Int, b: Int)
data V3 = (x: Float, y: Float, z: Float)
data V4 = (a: Int, b: Int, c: Int, d: Int)

effect Ask =
  @multishot .ask(q: Int): Int

fn ofStr(x: Str): Int =
  var n = 5
  for c in x.bytes
    n = (n * 33 + c.toInt) % 1000003
  n

fn ofList(x: List<Int>): Int =
  var n = 3
  for c in x
    n = (n * 37 + c) % 1000003
  n

fn ofMap(m: Map<Int, Str>): Int =
  var n = 11
  for (k, v) in m
    n = (n * 41 + k + ofStr(v)) % 1000003
  n

fn ofOption(o: Option<Int>, other: Int): Int =
  match o
    Some(x) => x
    None => other

fn ofFloat(x: Float): Int = x.bits.wrapI64 % 1000003
fn ofBool(b: Bool): Int = if b then 1 else 2
fn ofP2(p: P2): Int = (p.a * 3 + p.b) % 1000003
fn ofV3(v: V3): Int =
  (ofFloat(v.x) * 9 + ofFloat(v.y) * 3 + ofFloat(v.z)) % 1000003
fn ofV4(w: V4): Int = (w.a * 27 + w.b * 9 + w.c * 3 + w.d) % 1000003

fn put(m: Map<Int, Str>, k: Int, v: Str): Map<Int, Str> =
  if m.size >= 6 then [k: v] else m with [k: v]
fn half(a: Int): Option<Int> = if a % 2 == 0 then Some(a / 2) else None
fn more(l: List<Int>, k: Int): List<Int> =
  if l.size < 6 then l.push(k) else l[3..].push(k)
fn text(k: Int): Str = "{k}x"
fn cut(s: Str): Str = if s.byteSize < 24 then s else s[9..]
fn rest(s: Str): Str = if s.byteSize > 1 then s[1..] else "ab"

fn answer1(q: Int): Int = (q * 7 + 1) % 1000003
fn answer2(q: Int): Int = (q * 5 + 2) % 1000003
fn both(a: Int, b: Int): Int = (a * 3 + b) % 1000003

'''

# How a unit is run: `once_U` resumes each operation once, and `twice_U`
# twice. Here the clause resumes.
DIRECT = '''
fn once_U(i: Int): Int needs Async =
  handle root_U(i)
    .ask(q) => resume(answer1(q))

fn twice_U(i: Int): Int needs Async =
  handle root_U(i)
    .ask(q) =>
      let a = resume(answer1(q))
      let b = resume(answer2(q))
      both(a, b)
'''

# Here the clause keeps the rest of the block. With one round each step
# is a task, which may run on another thread. With two they take turns.
KEPT = '''
data Step_U =
  | Asks_U(q: Int, rest: Resume<Int, Int ..Ask>)
  | Gives_U(value: Int)

fn start_U(i: Int): Step_U =
  handle root_U(i)
    .ask(q) => Asks_U(q, resume)
    done(v) => Gives_U(v)

fn next_U(k: Resume<Int, Int ..Ask>, a: Int): Step_U =
  handle k.resume(a)
    .ask(q) => Asks_U(q, resume)
    done(v) => Gives_U(v)

fn all_U(st: Step_U): Int =
  match st
    Gives_U(v) => v
    Asks_U(q, k) =>
      let c = k.copy()
      let s = next_U(c, answer1(q))
      let t = next_U(k, answer2(q))
      let b = all_U(t)
      let a = all_U(s)
      both(a, b)

fn drive_U(st: Step_U): Int needs Async =
  match st
    Gives_U(v) => v
    Asks_U(q, k) =>
      par
        s = next_U(k, answer1(q))
        t = ofList((0..50).toList)
      if t < 0 then 0 else drive_U(s)

fn once_U(i: Int): Int needs Async = drive_U(start_U(i))
fn twice_U(i: Int): Int = all_U(start_U(i))
'''

# With --apart, the two rounds also end in two tasks, and so on two
# threads. Before that, both, one or none of them goes on by a step on
# the thread that copied.
APART = '''
fn apart_U(st: Step_U): Int needs Async =
  match st
    Gives_U(v) => v
    Asks_U(q, k) =>
      let c = k.copy()
      if q % 3 == 0 then
        par
          a = apart_U(next_U(c, answer1(q)))
          b = apart_U(next_U(k, answer2(q)))
        return both(a, b)
      let s = next_U(c, answer1(q))
      if q % 3 == 1 then
        par
          a = apart_U(s)
          b = apart_U(next_U(k, answer2(q)))
        return both(a, b)
      let t = next_U(k, answer2(q))
      par
        a = apart_U(s)
        b = apart_U(t)
      both(a, b)
'''

TASKS = '''\
    let z = (0..12).toList.parMap(i =>
      if apart_U(start_U(i % 6)) == t[i % 6] then 0 else 1)
    bad += z.sum
'''

MAIN = '''
fn main_U() needs Console, Async =
  let o = (0..6).toList.map(i => once_U(i))
  let t = (0..6).toList.map(i => twice_U(i))
  print("_U once {o}")
  print("_U twice {t}")
  with Async = threadPool(4)
  var bad = 0
  for turn in 0..6
    let x = (0..12).toList.parMap(i =>
      if once_U(i % 6) == o[i % 6] then 0 else 1)
    let y = (0..12).toList.parMap(i =>
      if twice_U(i % 6) == t[i % 6] then 0 else 1)
    bad += x.sum + y.sum
_TASKS  print("_U wrong on four threads: {bad}")

'''


class Fn:
    """A function of a unit, for the calls of later ones."""

    def __init__(self, name, params, inout, exits, cost):
        self.name, self.params = name, params
        self.inout, self.exits, self.cost = inout, exits, cost


class Unit:
    """The text of one unit, in Sendurel and in Python.

    An expression is a pair of the two texts. `env` has the names in
    reach: the type of each, and whether it may be written."""

    def __init__(self, seed, apart=False):
        self.r = random.Random(seed)
        self.tag = 'u%d' % seed
        self.kept = seed % 2 == 0
        self.apart = apart and self.kept
        self.needs = 'Ask' if self.kept else 'Ask, Async'
        self.names, self.fns, self.sq, self.py = 0, [], [], []
        for i in range(self.r.randrange(2, 5)):
            self.function('w%d_U' % i, self.r.choice([1, 1, 2]))
        self.function('root_U', ASKS, root=True)

    def text(self):
        s = '\n'.join(self.sq) + (KEPT if self.kept else DIRECT) + (
            APART if self.apart else '') + MAIN.replace(
                '_TASKS', TASKS if self.apart else '')
        return s.replace('_U', '_' + self.tag).replace('"_' + self.tag,
                                                       '"' + self.tag)

    # ---- names and lines

    def name(self, start='v'):
        self.names += 1
        return '%s%d' % (start, self.names)

    def pick(self, t, written=False):
        c = [n for n, (u, w) in self.env.items()
             if u == t and (w or not written)]
        return self.r.choice(c) if c else None

    def line(self, depth, sq, *py):
        """One line of Sendurel, and the lines of Python for it."""
        self.sq.append('  ' * depth + sq)
        for s in py or [sq]:
            self.py.append('  ' * depth + s)

    def bind(self, depth, t, e, written):
        n = self.name()
        self.line(depth, '%s %s: %s = %s' % (
            'var' if written else 'let', n, TYPES[t], e[0]),
            '%s = %s' % (n, e[1]))
        self.env[n] = (t, written)
        return n

    # ---- expressions, which never wait

    def form(self, sq, py, *parts):
        """The two texts with the parts put in."""
        return sq % tuple(p[0] for p in parts), py % tuple(
            p[1] for p in parts)

    def same(self, s, *parts):
        return self.form(s, s, *parts)

    def least(self, t):
        k = self.r.randrange(1, 1000)
        return {
            'I': ('%d' % k,) * 2,
            'F': ('%d.5' % k,) * 2,
            'B': ('true', 'True'),
            'S': ('"s%d"' % k,) * 2,
            'L': ('[%d, %d]' % (k, k + 1),) * 2,
            'P': ('P2(%d, 7)' % k,) * 2,
            'V': ('V3(%d.0, 0.5, 2.0)' % k,) * 2,
            'W': ('V4(%d, 1, 2, 3)' % k,) * 2,
            'O': ('Some(%d)' % k,) * 2,
            'M': ('[%d: "m%d"]' % (k, k), '{%d: "m%d"}' % (k, k)),
        }[t]

    def expr(self, t, depth=2):
        v = self.pick(t)
        if v and (depth <= 0 or self.r.random() < .35):
            return v, v
        if depth <= 0:
            return self.least(t)
        return getattr(self, 'expr' + t)(lambda u: self.expr(u, depth - 1))

    def exprI(self, e):
        k = self.r.randrange(2, 99)
        q = self.r.randrange(11)
        if q < 3:
            return self.same('((%%s * %d %s %%s + %%s) %%%% %d)' % (
                k, self.r.choice('+-'), M), e('I'), e('I'), e('I'))
        if q == 3:
            return self.same('((%%s.a + %%s.d) %%%% %d)' % M, e('P'), e('W'))
        if q == 4:
            return self.same('%s.' + self.r.choice('abcd'), e('W'))
        if q == 5:
            return self.same('ofOption(%s, %s)', e('O'), e('I'))
        if q == 6:
            return self.form('(if %s then %s else %s)',
                             'choose(%s, %s, %s)', e('B'), e('I'), e('I'))
        t = 'SLFM'[q - 7]
        return self.same(HASH[t].format('%s'), e(t))

    def exprF(self, e):
        q = self.r.randrange(4)
        if q == 0:
            return self.form('(%s %% 4096).toFloat', 'float(%s %% 4096)',
                             e('I'))
        if q == 1:
            return self.same('%s.' + self.r.choice('xyz'), e('V'))
        return self.same('(%%s * 0.5 %s %%s * 0.25)' % self.r.choice('+-'),
                         e('F'), e('F'))

    def exprB(self, e):
        if self.r.random() < .3:
            return self.same('(%s < %s)', e('F'), e('F'))
        return self.same('(%s %% 7 < %s %% 7)', e('I'), e('I'))

    def exprS(self, e):
        q = self.r.randrange(3)
        if q == 0:
            return self.same('text(%s)', e('I'))
        if q == 1:
            return self.same('cut(%s + text(%s))', e('S'), e('I'))
        return self.same('rest(%s)', e('S'))

    def exprL(self, e):
        if self.r.random() < .5:
            return self.same('more(%s, %s)', e('L'), e('I'))
        return self.same('[%s, ofList(%s)]', e('I'), e('L'))

    def exprP(self, e):
        return self.same('P2(%s, %s)', e('I'), e('I'))

    def exprV(self, e):
        return self.same('V3(%s, %s, %s)', e('F'), e('F'), e('F'))

    def exprW(self, e):
        v = self.pick('W')
        if v and self.r.random() < .5:
            return self.form('(%s with (c: %%s))' % v,
                             '%s._replace(c=%%s)' % v, e('I'))
        return self.same('V4(%s, %s, %s, %s)', *[e('I') for _ in range(4)])

    def exprO(self, e):
        return self.same(self.r.choice(['Some(%s)', 'half(%s)']), e('I'))

    def exprM(self, e):
        return self.same('put(%s, %s, %s)', e('M'), e('I'), e('S'))

    # ---- statements
    #
    # `times` is how often a statement runs at most. `cost` counts the
    # operations of the function, and stays within `cap`.

    def pays(self, n):
        if self.cost + n > self.cap:
            return False
        self.cost += n
        return True

    def give(self, n):
        self.env[n] = ('I', False)

    def wait(self, depth, times):
        if not self.kept and self.r.random() < .55 or not self.pays(times):
            if not self.kept:
                self.line(depth, 'giveWay()', 'pass')
            return
        e, n = self.expr('I', 1), self.name()
        self.line(depth, 'let %s = ask(%s)' % (n, e[0]),
                  '%s = yield %s' % (n, e[1]))
        self.give(n)

    def call(self, depth, times):
        c = [f for f in self.fns if self.cost + times * f.cost <= self.cap]
        if not c:
            return self.wait(depth, times)
        f = self.r.choice(c)
        self.pays(times * f.cost)
        if f.inout:
            return self.lend(depth, f)
        args = [self.expr(t, 1) for t in f.params]
        n = self.name()
        sq = 'let %s = %s(%s)' % (n, f.name, ', '.join(a[0] for a in args))
        py = '%s = yield from %s(%s)' % (
            n, f.name, ', '.join(a[1] for a in args))
        if f.exits:
            self.line(depth, sq + ' on odd(e) => (e * 3 + 1) % ' + str(M),
                      'try: ' + py, 'except Odd as e: %s = '
                      '(e.args[0] * 3 + 1) %% %d' % (n, M))
        else:
            self.line(depth, sq, py)
        self.give(n)

    def lend(self, depth, f):
        """A call with an in-out argument, by name or as a value."""
        v = self.pick(f.inout, True) or self.bind(
            depth, f.inout, self.expr(f.inout, 1), True)
        e, g = self.expr('I', 1), f.name
        if self.r.random() < .5:
            g = self.name('g')
            self.line(depth, 'let %s = (w: !%s, k: Int) => %s(!w, k)' % (
                g, TYPES[f.inout], f.name), 'pass')
        self.line(depth, '%s(!%s, %s)' % (g, v, e[0]),
                  '%s = yield from %s(%s, %s)' % (v, f.name, v, e[1]))

    def assign(self, depth):
        c = [n for n, (_, w) in self.env.items() if w]
        if c:
            n = self.r.choice(c)
            e = self.expr(self.env[n][0])
            self.line(depth, '%s = %s' % (n, e[0]), '%s = %s' % (n, e[1]))

    def loop(self, depth, times, inner):
        n, i = self.r.randrange(2, 4), self.name('i')
        self.line(depth, 'for %s in 0..%d' % (i, n),
                  'for %s in range(%d):' % (i, n))
        env = dict(self.env)
        self.give(i)
        self.block(depth + 1, self.r.randrange(2, 5), times * n, inner)
        self.env = env

    def branch(self, depth, times, inner):
        e = self.expr('B')
        self.line(depth, 'if %s then' % e[0], 'if %s:' % e[1])
        self.block(depth + 1, self.r.randrange(1, 4), times, inner)
        if self.r.random() < .5:
            self.line(depth, 'else', 'else:')
            self.block(depth + 1, self.r.randrange(1, 4), times, inner)

    def bug(self, depth, times, inner):
        """A block that ends in a bug, which is caught. It performs no
        operation: a block that waits in there cannot be copied yet."""
        self.line(depth, 'let _ = expectBug {', 'try:')
        cap, self.cap = self.cap, self.cost
        self.block(depth + 1, self.r.randrange(2, 5), times, inner)
        self.cap = cap
        self.line(depth + 1, 'bug("on purpose")', 'raise Bug()')
        self.line(depth, '}', 'except Bug: pass')

    def lamb(self, depth, times):
        """A function value that waits and writes what is around it."""
        f, p = self.name('f'), self.name()
        w = [n for n, (_, w) in self.env.items() if w]
        self.line(depth, 'let %s = (%s: Int) =>' % (f, p),
                  'def %s(%s):' % (f, p),
                  '  nonlocal ' + ', '.join(w) if w else '  pass',
                  '  if 0: yield 0')
        env, cost, self.inside = dict(self.env), self.cost, True
        self.give(p)
        self.block(depth + 1, self.r.randrange(2, 5), times, False)
        e = self.expr('I', 1)
        self.line(depth + 1, e[0], 'return ' + e[1])
        self.env, self.inside = env, False
        for _ in range(2 if self.pays(self.cost - cost) else 1):
            e, n = self.expr('I', 1), self.name()
            self.line(depth, 'let %s = %s(%s)' % (n, f, e[0]),
                      '%s = yield from %s(%s)' % (n, f, e[1]))
            self.give(n)

    def block(self, depth, count, times, exits):
        env = dict(self.env)
        for _ in range(count):
            q = self.r.random()
            if q < .22:
                t = self.r.choice(OFTEN)
                self.bind(depth, t, self.expr(t), self.r.random() < .6)
            elif q < .46:
                self.assign(depth)
            elif q < .62:
                self.wait(depth, times)
            elif q < .72:
                self.call(depth, times)
            elif q < .81 and depth < 3:
                self.loop(depth, times, exits)
            elif q < .88 and depth < 3:
                self.branch(depth, times, exits)
            elif q < .92 and depth < 3:
                self.bug(depth, times, exits)
            elif q < .97 and depth < 3 and not self.inside:
                self.lamb(depth, times)
            elif exits and depth > 1:
                b, e = self.expr('B'), self.expr('I', 1)
                self.line(depth, 'if %s then exit odd(%s)' % (b[0], e[0]),
                          'if %s: raise Odd(%s)' % (b[1], e[1]))
            else:
                self.assign(depth)
        self.env = env
        self.line(depth, '()', 'pass')

    def function(self, name, cap, root=False):
        self.cap, self.cost, self.inside = cap, 0, False
        r = self.r
        inout = r.choice('VWPLI') if not root and r.random() < .35 else None
        exits = not root and not inout and r.random() < .4
        types = 'I' if root else inout + 'I' if inout else [
            r.choice(OFTEN) for _ in range(r.randrange(1, 8))]
        ps = [self.name('p') for _ in types]
        self.env = {p: (t, bool(inout) and p == ps[0])
                    for p, t in zip(ps, types)}
        self.line(0, 'fn %s(%s)%s%s needs %s =' % (
            name, ', '.join('%s: %s%s' % (
                p, '!' if self.env[p][1] else '', TYPES[t])
                for p, t in zip(ps, types)),
            '' if inout else ': Int', ' | odd: Int' if exits else '',
            self.needs),
            'def %s(%s):' % (name, ', '.join(ps)), '  if 0: yield 0')
        for _ in range(r.randrange(4, 11)):
            t = r.choice(OFTEN)
            self.bind(1, t, self.expr(t), r.random() < .6)
        self.block(1, r.randrange(4, 9), 1, exits)
        # every value that is alive goes into the number
        parts = [HASH[t].format(n) for n, (t, _) in self.env.items()]
        r.shuffle(parts)
        self.line(1, 'var sum = 7', 'sum = 7')
        for p in parts:
            self.line(1, 'sum = (sum * 31 + %s) %% %d' % (p, M))
        if inout:
            self.end(ps[0], inout)
        else:
            self.line(1, 'sum', 'return sum')
        self.sq.append('')
        self.fns.append(Fn(name, types, inout, exits, self.cost))

    def end(self, v, t):
        """The last write of an in-out parameter."""
        e = {'I': ('sum',) * 2,
             'P': ('P2(sum, %s.a)' % v,) * 2,
             'L': ('more(%s, sum)' % v,) * 2,
             'V': ('%s with (y: (sum %% 512).toFloat)' % v,
                   '%s._replace(y=float(sum %% 512))' % v),
             'W': ('%s with (b: sum)' % v, '%s._replace(b=sum)' % v)}[t]
        self.line(1, '%s = %s' % (v, e[0]), 'return ' + e[1])

    # ---- the model

    def right(self):
        """The lines that the unit must print."""
        env = dict(MODEL)
        exec('\n'.join(self.py), env)
        root = env['root_U']

        def run(i, answers):
            """The result, or the question after those answers."""
            g = root(i)
            try:
                q = next(g)
                for a in answers:
                    q = g.send(a)
                return None, q
            except StopIteration as e:
                return e.value, None

        def result(i, twice, answers=()):
            v, q = run(i, answers)
            if q is None:
                return v
            a = result(i, twice, answers + ((q * 7 + 1) % M,))
            if not twice:
                return a
            b = result(i, twice, answers + ((q * 5 + 2) % M,))
            return (a * 3 + b) % M
        return ['%s %s %s' % (self.tag, how, [
            result(i, how == 'twice') for i in range(ROOTS)])
            for how in ('once', 'twice')] + [
            self.tag + ' wrong on four threads: 0']


# ---- the functions of HEAD in Python

class Odd(Exception):
    pass


class Bug(Exception):
    pass


def record(name, fields):
    import collections
    return collections.namedtuple(name, fields)


def fold(start, by, items):
    n = start
    for x in items:
        n = (n * by + x) % M
    return n


def ofStr(s):
    return fold(5, 33, s.encode())


def ofFloat(x):
    return struct.unpack('<q', struct.pack('<d', x))[0] % M


MODEL = {
    'Odd': Odd, 'Bug': Bug,
    'P2': record('P2', 'a b'), 'V3': record('V3', 'x y z'),
    'V4': record('V4', 'a b c d'), 'Some': lambda x: (x,),
    'choose': lambda c, a, b: a if c else b,
    'ofStr': ofStr, 'ofFloat': ofFloat,
    'ofList': lambda x: fold(3, 37, x),
    'ofMap': lambda m: fold(11, 41, (k + ofStr(m[k]) for k in sorted(m))),
    'ofOption': lambda o, other: o[0] if o else other,
    'ofBool': lambda b: 1 if b else 2,
    'ofP2': lambda p: (p.a * 3 + p.b) % M,
    'ofV3': lambda v: fold(0, 3, map(ofFloat, v)),
    'ofV4': lambda w: fold(0, 3, w),
    'put': lambda m, k, v: {k: v} if len(m) >= 6 else {**m, k: v},
    'half': lambda a: (a // 2,) if a % 2 == 0 else None,
    'more': lambda x, k: (x if len(x) < 6 else x[3:]) + [k],
    'text': lambda k: '%dx' % k,
    'cut': lambda s: s if len(s) < 24 else s[9:],
    'rest': lambda s: s[1:] if len(s) > 1 else 'ab',
}


# ---- the runs

def program(units):
    return HEAD + ''.join(u.text() for u in units) + 'fn main() =\n' + \
        ''.join('  main_%s()\n' % u.tag for u in units)


def build(path, exe, target):
    """By the machine tool when MACHINE names one, else by `sndl`."""
    to = ['--target', target] if target else []
    tool = os.environ.get('MACHINE')
    cmd = [tool, 'build'] + to + ['-o', exe, path] if tool else \
        [SNDL, 'build'] + to + [path, '-o', exe]
    code, out, err = sh(cmd, {'SNDL_OUT': exe + '.out'}, timeout=600)
    return '' if code == 0 and os.path.exists(exe) else tail(out + err, code)


def batch(job):
    seeds, a, end = job
    if end and time.time() > end:
        return 0, []
    units = [Unit(s, a.apart) for s in seeds]
    want = [x for u in units for x in u.right()]
    cmd = ['qemu-aarch64-static'] if 'arm64' in (a.target or '') else []
    bad = []
    with tempfile.TemporaryDirectory() as d:
        path, exe = d + '/waits.sndl', d + '/waits'
        with open(path, 'w') as f:
            f.write(program(units))
        why = build(path, exe, a.target)
        if why:
            bad.append((units[0].tag, 'no build', why))
        for i in range(0 if why else a.runs):
            env = {'SNDL_LIVE': '1'}
            if i != 1:
                env['SNDL_POISON'] = '1'
            code, out, err = sh(cmd + [exe], env, timeout=600)
            got = out.splitlines()
            wrong = [(g, w) for g, w in zip(got, want) if g != w]
            if wrong:
                g, w = wrong[0]
                bad.append((w.split()[0], 'wrong', '%s\n    not %s' % (g, w)))
            elif code != 0 or len(got) != len(want):
                at = want[min(len(got), len(want) - 1)].split()[0]
                bad.append((at, 'ended', tail(err, code)))
            elif 'live objects: 0\n' not in err:
                bad.append((units[0].tag, 'live', err.strip()[-150:]))
            if bad:
                break
        if bad and a.keep:
            os.makedirs(a.keep, exist_ok=True)
            with open('%s/%s.sndl' % (a.keep, units[0].tag), 'w') as f:
                f.write(program(units))
    return len(units), bad


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--seed', type=int, default=1)
    p.add_argument('--count', type=int, default=600)
    p.add_argument('--batch', type=int, default=15)
    p.add_argument('--jobs', type=int, default=os.cpu_count())
    p.add_argument('--runs', type=int, default=4)
    p.add_argument('--seconds', type=float,
                   help='start no batch after this time')
    p.add_argument('--apart', action='store_true',
                   help='finish two copies of a block on two threads')
    p.add_argument('--target', help='such as linux-arm64, run by qemu')
    p.add_argument('--keep', help='a folder for the programs that fail')
    p.add_argument('--show', type=int, help='print one unit and its lines')
    a = p.parse_args()
    if a.show is not None:
        u = Unit(a.show, a.apart)
        print(program([u]) + ''.join('// %s\n' % x for x in u.right()), end='')
        return
    end = time.time() + a.seconds if a.seconds else None
    seeds = list(range(a.seed, a.seed + a.count))
    jobs = [(seeds[i:i + a.batch], a, end)
            for i in range(0, len(seeds), a.batch)]
    done = faults = 0
    with ProcessPoolExecutor(a.jobs) as ex:
        for n, bad in ex.map(batch, jobs):
            done += n
            for b in bad:
                faults += 1
                print('%s: %s: %s' % b, flush=True)
    print('%d units, %d faults' % (done, faults))
    sys.exit(1 if faults else 0)


if __name__ == '__main__':
    main()
