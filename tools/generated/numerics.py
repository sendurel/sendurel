#!/usr/bin/env python3
"""Tries generic code over the number interfaces, with `convert`.

A unit is one function over `Integer<T>` and `Real<U>`: sums, products,
floored divisions, comparisons and conversions to `U`, to `Float` and
back, in a loop. It is written twice, once with `@specialize`. Both are
called with `T` as each of the eight sized integers and `U` as any
number type, mostly at the ends of the type, so many calls end in a
bug of an overflow, a division by zero or a value that does not fit.

The same function runs here on whole numbers of any size, and that says
what is right. `slices.py` has the runner.
"""
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import slices  # noqa: E402

INTS = {'I8': (-2**7, 2**7 - 1), 'I16': (-2**15, 2**15 - 1),
        'I32': (-2**31, 2**31 - 1), 'Int': (-2**63, 2**63 - 1),
        'U8': (0, 2**8 - 1), 'U16': (0, 2**16 - 1), 'U32': (0, 2**32 - 1),
        'U64': (0, 2**64 - 1)}
FLOATS = {'Float': 53, 'F32': 24}

HEAD = ''


class Bug(Exception):
    pass


def fit(v, ty):
    lo, hi = INTS[ty]
    if not lo <= v <= hi:
        raise Bug()
    return v


def rounded(v, bits):
    """A whole number as the nearest float of `bits` digits, ties to
    even. The result is a whole number again."""
    n = abs(v)
    over = n.bit_length() - bits
    if over <= 0:
        return v
    q, rest = n >> over, n & ((1 << over) - 1)
    half = 1 << (over - 1)
    if rest > half or (rest == half and q & 1):
        q += 1
    n = q << over
    return -n if v < 0 else n


def through(v, ty, u):
    """`convert<U, T>(convert<T, U>(v))`."""
    if u in INTS:
        return fit(fit(v, u), ty)
    return fit(rounded(v, FLOATS[u]), ty)


class Fn:
    """One function: its text, and a Python function of the same."""

    def __init__(self, r):
        self.r = r
        self.n = r.randint(1, 4)
        self.start = self.expr(2, 'abc')
        self.step = self.expr(3, 'abcsk')
        self.last = self.expr(2, 'abcs')

    def expr(self, depth, names):
        t, f, _ = self.part(depth, names)
        return t, f

    def var(self, names):
        x = self.r.choice(names)
        return x, (lambda e, ty, u: e[x]), False

    def part(self, depth, names):
        """An expression: its text, its function here, and whether it
        is only literals, which alone are an `Int` and not a `T`."""
        r = self.r
        if depth == 0 or r.random() < .2:
            if r.random() < .3:
                k = r.randint(0, 9)
                return str(k), (lambda e, ty, u: k), True
            return self.var(names)
        z = r.random()
        (ta, fa, la), (tb, fb, lb) = self.part(depth - 1, names), \
            self.part(depth - 1, names)
        if la and lb:
            tb, fb, lb = self.var(names)
        if z < .45:
            op = r.choice('+-*')
            py = {'+': lambda x, y: x + y, '-': lambda x, y: x - y,
                  '*': lambda x, y: x * y}[op]
            return '(%s %s %s)' % (ta, op, tb), \
                (lambda e, ty, u: fit(py(fa(e, ty, u), fb(e, ty, u)), ty)), \
                False
        if z < .6:
            op = r.choice('/%')

            def div(e, ty, u):
                x, y = fa(e, ty, u), fb(e, ty, u)
                if y == 0:
                    raise Bug()
                return fit(x // y if op == '/' else x % y, ty)
            return '(%s %s %s)' % (ta, op, tb), div, False
        if z < .75:
            tc, fc, lc = self.part(depth - 1, names)
            if lb and lc:
                tc, fc, lc = self.var(names)
            op = r.choice(['<', '==', '<=', '>'])
            py = {'<': lambda x, y: x < y, '==': lambda x, y: x == y,
                  '<=': lambda x, y: x <= y, '>': lambda x, y: x > y}[op]

            def pick(e, ty, u):
                x, y = fa(e, ty, u), fb(e, ty, u)
                return fc(e, ty, u) if py(x, y) else y
            return '(if %s %s %s then %s else %s)' % (ta, op, tb, tc, tb), \
                pick, lb and lc
        if z < .87:
            return 'convert<U, T>(convert<T, U>(%s))' % ta, \
                (lambda e, ty, u: through(fa(e, ty, u), ty, u)), False
        if z < .95:
            return 'convert<Float, T>(convert<T, Float>(%s))' % ta, \
                (lambda e, ty, u: through(fa(e, ty, u), ty, 'Float')), False
        return 'convert<Int, T>(convert<T, Int>(%s))' % ta, \
            (lambda e, ty, u: through(fa(e, ty, u), ty, 'Int')), False

    def text(self, name, mark):
        return ([mark] if mark else []) + [
            'fn %s<T, U>(a: T, b: T, c: T): T' % name,
            '    needs Integer<T>, Real<U> =',
            '  var s: T = ' + self.start[0],
            '  for i in 0..%d' % self.n,
            '    let k = convert<Int, T>(i)',
            '    s = ' + self.step[0],
            '  ' + self.last[0]]

    def run(self, args, ty, u):
        e = dict(zip('abc', args))
        try:
            e['s'] = self.start[1](e, ty, u)
            for i in range(self.n):
                e['k'] = fit(i, ty)
                e['s'] = self.step[1](e, ty, u)
            return str(self.last[1](e, ty, u))
        except Bug:
            return 'bug'


def arg(r, ty):
    """A number of a type, often near its ends: its text and value."""
    lo, hi = INTS[ty]
    z = r.random()
    if z < .2:
        d = r.randint(0, 3)
        return ('%s.max - %d' % (ty, d) if d else ty + '.max'), hi - d
    if z < .35 and lo < 0:
        d = r.randint(0, 3)
        return ('%s.min + %d' % (ty, d) if d else ty + '.min'), lo + d
    if z < .5 and lo < 0:
        v = -r.randint(1, 12)
        return '0 - %d' % -v, v
    if z < .6:
        # a number that a float cannot hold
        v = min(hi, 2**r.choice([24, 53, 62]) + r.randint(1, 3))
        return str(v), v
    v = r.randint(0, min(hi, 12))
    return str(v), v


class Unit:
    def __init__(self, seed):
        r = random.Random(seed)
        f = Fn(r)
        self.decl = f.text('fp#', None) + f.text('fs#', '@specialize')
        self.body, self.want = [], []
        for i in range(r.randint(3, 6)):
            ty = r.choice(list(INTS))
            u = r.choice(list(INTS) + list(FLOATS) * 3)
            args = [arg(r, ty) for _ in range(3)]
            call = '<%s, %s>(%s)' % (ty, u, ', '.join(t for t, _ in args))
            for n, fn in (('p', 'fp#'), ('s', 'fs#')):
                self.body += ['let %s%d = supervise' % (n, i),
                              '  on bug(b) => "bug"',
                              '  "{%s%s}"' % (fn, call)]
            self.body.append('print("{p%d} {s%d}")' % (i, i))
            v = f.run([v for _, v in args], ty, u)
            self.want.append('%s %s' % (v, v))


def program(seeds):
    out, want = [], {}
    for s in seeds:
        u = Unit(s)
        out += [x.replace('#', str(s)) for x in u.decl]
        out.append('fn run%d() =' % s)
        out += ['  ' + x.replace('#', str(s)) for x in u.body]
        want[s] = u.want
    out.append('fn main() =')
    for s in seeds:
        out += ['  print("# %d")' % s, '  run%d()' % s]
    return '\n'.join(out) + '\n', want


if __name__ == '__main__':
    slices.main(program)
