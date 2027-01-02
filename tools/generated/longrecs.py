#!/usr/bin/env python3
"""Runs code over arrays of records of five numbers and more.

An array holds the words of such a record in line, and the compiler makes no
object for one that is only looked at, changed and stored. A program here
reads, changes and stores whole records and fields of them: in arrays, in
slices that it is lent, in lists, in variables and in values. Some lines need
an object, such as a call, a closure or an `if` that gives a record. An index
may be out of range, which ends the function in a bug.

A model here, in Python, says what is right.

The native program runs once with freed memory overwritten and once with
live objects counted; `--eval` runs the interpreter as well.
"""
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from objects import command_line  # noqa: E402

HEAD = '''data V = (x: Int, y: Int)
  derives Eq
data P = (a: Int, b: F32, v: V, c: Float, d: U8, ok: Bool)
  derives Eq
data Hold = (ps: Array<P>, n: Int)
fn whole(x: F32): Int = x.toFloat.truncate orelse -9
fn whole(x: Float): Int = x.truncate orelse -9
fn num(b: Bool): Int = if b then 1 else 0
fn mk(a: Int, b: Int, x: Int, y: Int, c: Int, d: Int, k: Int): P =
  P(a, b.toF32, V(x, y), c.toFloat, (d % 256).wrapU8, k % 2 == 1)
@noinline
fn sum(p: P): Int =
  let P(a, b, V(x, y), c, d, ok) = p
  (a + whole(b) * 2 + x * 3 + y * 5 + whole(c) * 7 + d.toInt + num(ok)) % 1000
fn same<T>(x: T): T = x
fn old<T>(xs: ![T], i: Int, x: T): T =
  let was = xs[i]
  xs[i] = x
  was
fn bump(p: !P, n: Int): Int =
  let was = p.a
  p.a = (p.a + n) % 1000
  p = p with (c: p.b.toFloat, ok: not p.ok)
  was
fn raise(x: !Int, n: Int) =
  x = (x + n) % 1000
fn turn(v: !V) =
  v = V(v.y, v.x)
'''
# a field: how it is read as a number, how a number is written to it, and
# what that leaves of it
FIELDS = {
    'a': ('%s.a', '%s', lambda n: n),
    'b': ('whole(%s.b)', '(%s).toF32', lambda n: n),
    'v.x': ('%s.v.x', '%s', lambda n: n),
    'v.y': ('%s.v.y', '%s', lambda n: n),
    'c': ('whole(%s.c)', '(%s).toFloat', lambda n: n),
    'd': ('%s.d.toInt', '(%s %% 256).wrapU8', lambda n: n % 256),
    'ok': ('num(%s.ok)', '%s %% 2 == 1', lambda n: n % 2),
}
NAMES = list(FIELDS)


class Bug(Exception):
    pass


def total(p):
    return (p['a'] + p['b'] * 2 + p['v.x'] * 3 + p['v.y'] * 5 + p['c'] * 7
            + p['d'] + p['ok']) % 1000


class Case:
    """`zs` is a slice that the function is lent, `ws` an array of its own,
    `h` a record with an array, `ls` a list, and `g` a record it is given."""

    def __init__(self, seed, _shapes=''):
        self.r, self.seed, self.n = random.Random(seed), seed, 0
        self.size, self.lo = self.r.randint(2, 5), self.r.randint(0, 2)
        scope = {'k': 'i', 'g': 'p', 'zs': 'A', 'ws': 'A', 'h.ps': 'A',
                 'ls': 'L'}
        self.body = self.block(scope, self.r.randint(4, 12), 0)

    def name(self, c):
        self.n += 1
        return '%s%d' % (c, self.n)

    # ---- drawing. In a scope `i` is a number, `I` a variable of one, `p` a
    # record, `P` a variable, `A` an array, `L` a list and `F` a closure.

    def block(self, scope, k, deep):
        scope = dict(scope)
        return [self.line(scope, deep) for _ in range(k)]

    def one(self, scope, kinds):
        have = [n for n, t in scope.items() if t in kinds]
        return self.r.choice(have) if have else None

    def line(self, scope, deep):
        r, k = self.r, self.r.random()
        if k < .16:
            n, x = self.name('p'), self.rec(scope)
            scope[n] = 'p'
            return ('let', n, x)
        if k < .25:
            n, x = self.name('q'), self.rec(scope)
            scope[n] = 'P'
            return ('var', n, x)
        if k < .30:
            n, x = self.name('n'), self.num(scope)
            scope[n] = 'i'
            return ('let', n, x)
        if k < .34:
            n, x = self.name('t'), self.num(scope)
            scope[n] = 'I'
            return ('var', n, x)
        if k < .40 and self.one(scope, 'I'):
            return ('set', self.one(scope, 'I'), self.num(scope))
        if k < .48 and self.one(scope, 'P'):
            return ('set', self.one(scope, 'P'), self.rec(scope))
        if k < .62:
            return ('put', self.place(scope), self.rec(scope))
        if k < .76:
            return ('field', self.place(scope), r.choice(NAMES),
                    self.num(scope))
        if k < .80:
            n = self.name('m')
            f = r.choice(['bump', 'raise', 'turn'])
            line = ('lend', f, self.place(scope), self.num(scope), n)
            if f == 'bump':
                scope[n] = 'i'
            return line
        if k < .83:
            parts = [(f, self.name('u')) for f in ('a', 'b', 'c', 'd', 'ok')
                     if r.random() < .6]
            x = self.rec(scope)
            for f, u in parts:
                scope[u] = 'i'
            return ('match', parts, x)
        if k < .87 and not self.one(scope, 'A'):
            return self.line(scope, deep)
        if k < .85:
            a = self.one(scope, 'A')
            return ('swap', a, self.num(scope, 2), self.num(scope, 2))
        if k < .87:
            n = self.name('p')
            x = (self.one(scope, 'A'), self.num(scope, 2), self.rec(scope))
            scope[n] = 'p'
            return ('old', n) + x
        if k < .89:
            n, x = self.name('f'), self.num(
                {n: t for n, t in scope.items() if t in 'ipL'}, 0, 'y')
            scope[n] = 'F'
            return ('fun', n, x)
        if deep > 2:
            return self.line(scope, deep)
        if k < .93:
            i = self.name('i')
            return ('for', i, r.randint(1, 4), self.block(
                dict(scope, **{i: 'i'}), r.randint(1, 4), deep + 1))
        if k < .965:
            # the array stays as it is while the loop reads it
            e, a = self.name('e'), self.one(scope, 'AL')
            inner = {n: t for n, t in scope.items() if t != 'A'}
            return ('each', e, a, self.block(
                dict(inner, **{e: 'p'}), r.randint(1, 3), deep + 1))
        return ('if', self.num(scope), self.block(scope, r.randint(1, 3),
                                                  deep + 1),
                self.block(scope, r.randint(0, 2), deep + 1))

    def place(self, scope):
        """A variable, or an item of an array: what a line may change."""
        v, a = self.one(scope, 'P'), self.one(scope, 'A')
        if v and (not a or self.r.random() < .35):
            return ('name', v)
        if a:
            return ('item', a, self.index(scope))
        v = self.name('q')
        return ('new', v)

    def index(self, scope):
        r = self.r
        if r.random() < .5:
            return ('lit', r.randint(0, 1))
        i = self.one(scope, 'iI')
        return ('mod', ('name', i), r.choice([1, 2, 2, 2, 2, 7]))

    def num(self, scope, deep=0, own=None):
        r, k = self.r, self.r.random()
        if own and k < .3:
            return ('name', own)
        if k < .5:
            return ('get', self.rec(scope, deep + 1), r.choice(NAMES))
        if k < .6 or deep > 2:
            n = self.one(scope, 'iI')
            return ('name', n) if n and k < .55 else ('lit', r.randint(0, 99))
        if k < .68:
            return ('sum', self.rec(scope, deep + 1))
        if k < .72 and self.one(scope, 'F'):
            return ('app', self.one(scope, 'F'), self.num(scope, deep + 1))
        return ('mix', self.num(scope, deep + 1, own),
                self.num(scope, deep + 1, own), r.randint(0, 9))

    def rec(self, scope, deep=0):
        r, k = self.r, self.r.random()
        a = self.one(scope, 'AAL')
        if k < .45 and a:
            return ('item', a, self.index(scope))
        n = self.one(scope, 'pP')
        if k < .68 and n or deep > 2:
            return ('name', n) if n else ('make', [('lit', j)
                                                   for j in range(7)])
        if k < .82:
            fs = r.sample(NAMES[:2] + NAMES[4:], r.randint(1, 3))
            return ('with', self.rec(scope, deep + 1),
                    [(f, self.num(scope, deep + 1)) for f in fs])
        if k < .90:
            return ('make', [self.num(scope, 2) for _ in NAMES])
        if k < .95:
            return ('same', self.rec(scope, deep + 1))
        return ('if', self.num(scope, 2), self.rec(scope, deep + 1),
                self.rec(scope, deep + 1))

    # ---- the text

    def etext(self, x):
        k, e = x[0], self.etext
        if k in ('name', 'new'):
            return x[1]
        if k == 'lit':
            return str(x[1])
        if k == 'mod':
            return '%s %% %d' % (e(x[1]), x[2])
        if k == 'item':
            return '%s[%s]' % (x[1], e(x[2]))
        if k == 'get':
            return FIELDS[x[2]][0] % self.recv(x[1])
        if k in ('sum', 'same'):
            return '%s(%s)' % (k, e(x[1]))
        if k == 'app':
            return '%s(%s)' % (x[1], e(x[2]))
        if k == 'mix':
            return '((%s + %s * 3 + %d) %% 1000)' % (e(x[1]), e(x[2]), x[3])
        if k == 'make':
            return 'mk(%s)' % ', '.join(map(e, x[1]))
        if k == 'with':
            return '(%s with (%s))' % (e(x[1]), ', '.join(
                '%s: %s' % (f, FIELDS[f][1] % e(y)) for f, y in x[2]))
        return '(if %s %% 2 == 0 then %s else %s)' % tuple(map(e, x[1:]))

    def recv(self, x):
        return self.etext(x)

    def lines(self, body):
        r, e = [], self.etext
        for s in body:
            k = s[0]
            if k in ('let', 'var'):
                r.append('%s %s = %s' % (k, s[1], e(s[2])))
            elif k == 'set':
                r.append('%s = %s' % (s[1], e(s[2])))
            elif k in ('put', 'field', 'lend'):
                at = s[2] if k == 'lend' else s[1]
                if at[0] == 'new':
                    r.append('var %s = g' % at[1])
                if k == 'put':
                    r.append('%s = %s' % (e(at), e(s[2])))
                elif k == 'field':
                    r.append('%s.%s = %s' % (e(at), s[2],
                                             FIELDS[s[2]][1] % e(s[3])))
                elif s[1] == 'bump':
                    r.append('let %s = bump(!%s, %s)' % (s[4], e(at),
                                                         e(s[3])))
                elif s[1] == 'raise':
                    r.append('raise(!%s.a, %s)' % (e(at), e(s[3])))
                else:
                    r.append('turn(!%s.v)' % e(at))
            elif k == 'match':
                # the numbers of the parts, by their readers
                names = dict(s[1])
                r.append('let P(%s) = %s' % (', '.join(
                    names[f] + 'r' if f in names else '_'
                    for f in ('a', 'b', 'v', 'c', 'd', 'ok')), e(s[2])))
                for f, u in s[1]:
                    r.append('let %s = %s' % (u, FIELDS[f][0].replace(
                        '%s.' + f, u + 'r')))
            elif k == 'swap':
                r.append('%s.swapAt(%s %% 2, %s %% 2)' % (s[1], e(s[2]),
                                                          e(s[3])))
            elif k == 'old':
                r.append('let %s = old(!%s[0..], %s %% 2, %s)' % (
                    s[1], s[2], e(s[3]), e(s[4])))
            elif k == 'fun':
                r.append('let %s = (y: Int) => %s' % (s[1], e(s[2])))
            elif k == 'for':
                r += ['for %s in 0..%d' % s[1:3]] + self.inner(s[3])
            elif k == 'each':
                r += ['for %s in %s' % s[1:3]] + self.inner(s[3])
            else:
                r += ['if %s %% 2 == 0 then' % e(s[1])] + self.inner(s[2])
                if s[3]:
                    r += ['else'] + self.inner(s[3])
        return r

    def inner(self, body):
        return ['  ' + x for x in self.lines(body)]

    def text(self):
        n = self.seed
        return ['fn u%d(zs: ![P], g: P, k: Int): Str =' % n,
                '  var ws = Array<P>(3, fill: g)',
                '  var h = Hold(Array<P>(2, fill: zs[0]), k)',
                '  let ls = zs.toList'] + self.inner(self.body) + [
            '  "{ws.toList.map(p => sum(p))} {h.ps.toList.map(p => sum(p))}"',
            'fn run%d() =' % n,
            '  var xs = Array<P>(%d, fill: mk(1, 2, 3, 4, 5, 6, 7))'
            % (self.size + self.lo),
            '  for i in 0..xs.size',
            '    xs[i] = mk(i, i + 1, i * 2, i * 3, 50 - i, i * 40, i)',
            '  let r = supervise', '    on bug(_) => "bug"',
            '    u%d(!xs[%d..], mk(9, 8, 7, 6, 5, 4, 3), %d)' % (
                n, self.lo, n % 10),
            '  print("%d {r} {xs.toList.map(p => sum(p))}")' % n]

    # ---- the model: a record is a map of its fields that no one changes

    def want(self):
        xs = [self.make([i, i + 1, i * 2, i * 3, 50 - i, i * 40, i])
              for i in range(self.size + self.lo)]
        zs, g = Slice(xs, self.lo), self.make([9, 8, 7, 6, 5, 4, 3])
        env = {'zs': zs, 'g': g, 'k': self.seed % 10, 'ws': Slice([g] * 3),
               'h.ps': Slice([zs.get(0)] * 2), 'ls': Slice(xs[self.lo:])}
        try:
            self.run(self.body, [env])
            x = '%s %s' % tuple([total(p) for p in env[n].xs]
                                for n in ('ws', 'h.ps'))
        except Bug:
            x = 'bug'
        return '%d %s %s' % (self.seed, x, [total(p) for p in xs])

    def make(self, ns):
        return {f: FIELDS[f][2](n) for f, n in zip(NAMES, ns)}

    def find(self, env, n):
        for e in reversed(env):
            if n in e:
                return e
        raise KeyError(n)

    def change(self, at, env, f):
        if at[0] == 'item':
            xs = self.find(env, at[1])[at[1]]
            i = self.value(at[2], env)
            xs.put(i, f(xs.get(i)))
            return
        if at[0] == 'new':
            env[-1][at[1]] = self.find(env, 'g')['g']
        e = self.find(env, at[1])
        e[at[1]] = f(e[at[1]])

    def run(self, body, env):
        env = env + [{}]
        for s in body:
            k = s[0]
            if k in ('let', 'var'):
                env[-1][s[1]] = self.value(s[2], env)
            elif k == 'set':
                x = self.value(s[2], env)
                self.find(env, s[1])[s[1]] = x
            elif k == 'put':
                if s[1][0] == 'new':
                    env[-1][s[1][1]] = self.find(env, 'g')['g']
                x = self.value(s[2], env)
                self.change(s[1], env, lambda _: x)
            elif k == 'field':
                x = FIELDS[s[2]][2](self.value(s[3], env))
                self.change(s[1], env, lambda p: dict(p, **{s[2]: x}))
            elif k == 'lend':
                x = 0 if s[1] == 'turn' else self.value(s[3], env)
                if s[1] == 'bump':
                    was = []

                    def f(p):
                        was.append(p['a'])
                        return dict(p, a=(p['a'] + x) % 1000, c=p['b'],
                                    ok=1 - p['ok'])
                    self.change(s[2], env, f)
                    env[-1][s[4]] = was[0]
                elif s[1] == 'raise':
                    self.change(s[2], env, lambda p: dict(
                        p, a=(p['a'] + x) % 1000))
                else:
                    self.change(s[2], env, lambda p: dict(
                        p, **{'v.x': p['v.y'], 'v.y': p['v.x']}))
            elif k == 'match':
                p = self.value(s[2], env)
                for f, u in s[1]:
                    env[-1][u] = p[f]
            elif k == 'swap':
                xs = self.find(env, s[1])[s[1]]
                i, j = [self.value(x, env) % 2 for x in s[2:]]
                a, b = xs.get(i), xs.get(j)
                xs.put(i, b)
                xs.put(j, a)
            elif k == 'old':
                xs = self.find(env, s[2])[s[2]]
                i, x = self.value(s[3], env) % 2, self.value(s[4], env)
                env[-1][s[1]] = xs.get(i)
                xs.put(i, x)
            elif k == 'fun':
                env[-1][s[1]] = (s[2], list(env))
            elif k == 'for':
                for i in range(s[2]):
                    self.run(s[3], env + [{s[1]: i}])
            elif k == 'each':
                xs = self.find(env, s[2])[s[2]]
                for p in xs.xs[xs.lo:]:
                    self.run(s[3], env + [{s[1]: p}])
            else:
                self.run(s[2 if self.value(s[1], env) % 2 == 0 else 3], env)

    def value(self, x, env):
        k, v = x[0], self.value
        if k == 'name':
            return self.find(env, x[1])[x[1]]
        if k == 'lit':
            return x[1]
        if k == 'mod':
            return v(x[1], env) % x[2]
        if k == 'item':
            return self.find(env, x[1])[x[1]].get(v(x[2], env))
        if k == 'get':
            return v(x[1], env)[x[2]]
        if k == 'sum':
            return total(v(x[1], env))
        if k == 'same':
            return v(x[1], env)
        if k == 'app':
            body, around = self.find(env, x[1])[x[1]]
            return v(body, around + [{'y': v(x[2], env)}])
        if k == 'mix':
            return (v(x[1], env) + v(x[2], env) * 3 + x[3]) % 1000
        if k == 'make':
            return self.make([v(y, env) for y in x[1]])
        if k == 'with':
            return dict(v(x[1], env), **{
                f: FIELDS[f][2](v(y, env)) for f, y in x[2]})
        return v(x[2 if v(x[1], env) % 2 == 0 else 3], env)


class Slice:
    """An array, or what is left of one from `lo` on."""

    def __init__(self, xs, lo=0):
        self.xs, self.lo = xs, lo

    def get(self, i):
        if i >= len(self.xs) - self.lo:
            raise Bug
        return self.xs[self.lo + i]

    def put(self, i, x):
        self.get(i)
        self.xs[self.lo + i] = x


def program(cases):
    out = [HEAD.rstrip()]
    for c in cases:
        out += c.text()
    return '\n'.join(out + ['fn main() =']
                     + ['  run%d()' % c.seed for c in cases]) + '\n'


if __name__ == '__main__':
    command_line(__doc__, Case, program)
