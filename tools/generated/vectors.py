#!/usr/bin/env python3
"""Operations on vectors and masks of every lane type and size.

Each case is a chain of operations on vectors: the values start from lists of
numbers near the ends of the type, and each step makes a new value from old
ones, in the function itself, in a function of its own or in a loop. The
interpreter, native code and a model of the lanes in Python must agree bit
for bit, and a native program must leave no object behind.

  vectors.py [--seed N] [--count N] [--batch N] [--jobs N] [--show N]
             [--quick] [--steps N] [--only OP,OP] [--bytes N]
             [--target T] [--wrap PROGRAM]
"""
import argparse
import math
import os
import random
import struct
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor
from fractions import Fraction

sys.path.insert(0, os.path.dirname(__file__))
from run import EVAL, SNDL, sh, tail  # noqa: E402

# name: bytes of a lane, a sign, a float
TYPES = {'U8': (1, 0, 0), 'I8': (1, 1, 0), 'U16': (2, 0, 0),
         'I16': (2, 1, 0), 'U32': (4, 0, 0), 'I32': (4, 1, 0),
         'U64': (8, 0, 0), 'I64': (8, 1, 0), 'F32': (4, 1, 1),
         'F64': (8, 1, 1)}
WIDER = {'U8': 'U16', 'U16': 'U32', 'U32': 'U64', 'I8': 'I16', 'I16': 'I32',
         'I32': 'I64', 'F32': 'F64'}
NARROWER = {w: t for t, w in WIDER.items()}
NAN = float('nan')
INF = float('inf')


# ---- the numbers of the model ----

def single(x):
    """The F32 nearest to a Float."""
    if x != x or x in (INF, -INF):
        return x
    try:
        return struct.unpack('<f', struct.pack('<f', x))[0]
    except OverflowError:
        return math.copysign(INF, x)


def nearest(q, t):
    """The float of a type that is nearest to a fraction, a tie to even."""
    if q == 0:
        return 0.0
    digits, least, most = (24, -149, 128) if t == 'F32' else (53, -1074, 1024)
    a = abs(q)
    e = a.numerator.bit_length() - a.denominator.bit_length()
    if a < Fraction(2) ** e:
        e -= 1
    unit = max(e - digits + 1, least)
    n = round(a / Fraction(2) ** unit)     # a tie goes to the even one
    if n * Fraction(2) ** unit >= Fraction(2) ** most:
        r = INF
    else:
        r = math.ldexp(n, unit)
    return -r if q < 0 else r


def rounded(x, t):
    return single(x) if t == 'F32' else x


def bits_of(x, t):
    size, _, flt = TYPES[t]
    if not flt:
        return x & ((1 << (8 * size)) - 1)
    if t == 'F32':
        return struct.unpack('<I', struct.pack('<f', x))[0]
    return struct.unpack('<Q', struct.pack('<d', x))[0]


def of_bits(b, t):
    size, signed, flt = TYPES[t]
    if t == 'F32':
        return struct.unpack('<f', struct.pack('<I', b))[0]
    if flt:
        return struct.unpack('<d', struct.pack('<Q', b))[0]
    if signed and b >> (8 * size - 1):
        return b - (1 << (8 * size))
    return b


def wrap(x, t):
    return of_bits(x & ((1 << (8 * TYPES[t][0])) - 1), t)


def ends(t):
    size, signed, _ = TYPES[t]
    if signed:
        return -(1 << (8 * size - 1)), (1 << (8 * size - 1)) - 1
    return 0, (1 << (8 * size)) - 1


def stop(x, t):
    lo, hi = ends(t)
    return max(lo, min(hi, x))


def less(a, b):
    """The plain `<`: a NaN is less than every number."""
    if a != a:
        return b == b
    return a < b


def same(a, b):
    return a == b or (a != a and b != b)


def divided(a, b):
    if b == 0:
        if a == 0 or a != a:
            return NAN
        return math.copysign(INF, a) * math.copysign(1, b)
    return a / b


def whole(f):
    def g(x, t):
        if x != x or x in (INF, -INF):
            return x
        return math.copysign(f(x), x)
    return g


def away(x):
    f = math.floor(abs(x))
    return f + 1 if abs(x) - f >= 0.5 else f


def fused(a, b, c, t):
    if any(x != x or x in (INF, -INF) for x in (a, b, c)):
        if all(x == x and abs(x) != INF for x in (a, b)):
            return c
        return a * b + c if (a == a and b == b and c == c
                             and not (abs(a) == INF and b == 0)
                             and not (abs(b) == INF and a == 0)) else NAN
    q = Fraction(a) * Fraction(b) + Fraction(c)
    if q == 0:
        return a * b + c if a * b == 0 else 0.0
    return nearest(q, t)


def turned(x, f, t):
    """A lane of `f` as the nearest of `t`."""
    _, _, ff = TYPES[f]
    _, _, tf = TYPES[t]
    if tf:
        if ff:
            return rounded(x, t)
        return nearest(Fraction(x), t)
    if ff:
        if x != x:
            return 0
        if abs(x) == INF:
            return ends(t)[x > 0]
        return stop(math.trunc(x), t)
    return stop(x, t)


# ---- the values of a case ----

class Val:
    def __init__(self, name, t, lanes, mask=False):
        self.name, self.t, self.lanes, self.mask = name, t, lanes, mask

    def type(self):
        if self.mask:
            return 'Mask<%s, %d>' % (self.t, len(self.lanes))
        return '%sx%d' % (self.t, len(self.lanes))

    def size(self):
        return TYPES[self.t][0] * len(self.lanes)


def lane(r, t):
    """A number of a type, mostly near its ends."""
    _, _, flt = TYPES[t]
    if flt:
        k = r.random()
        if k < 0.3:
            return rounded(r.choice([
                0.0, -0.0, 1.0, -1.0, 0.5, -0.5, 1.5, 2.5, -2.5, INF, -INF,
                NAN, 255.0, 256.0, -129.0, 2.0 ** 31, 2.0 ** 63, 2.0 ** 64,
                -2.0 ** 63, 0.49999997]), t)
        if k < 0.4:
            return rounded(of_bits(r.getrandbits(8 * TYPES[t][0]), t), t)
        if k < 0.7:
            return rounded(r.randint(-4000, 4000) / 8, t)
        return rounded(r.uniform(-1, 1) * 10.0 ** r.randint(-3, 20), t)
    lo, hi = ends(t)
    k = r.random()
    if k < 0.3:
        return stop(r.choice([0, 1, 2, -1, -2, 15, 16, 17, 127, 128, lo, hi,
                              lo + 1, hi - 1, hi // 2, hi // 2 + 1]), t)
    if k < 0.5:
        return stop(r.randint(-20, 20), t)
    return r.randint(lo, hi)


def text_of(x, t):
    """A lane as Sendurel writes it."""
    if not TYPES[t][2]:
        return str(x)
    if x != x:
        return 'Float.nan' if t == 'F64' else 'Float.nan.toF32'
    if abs(x) == INF:
        s = ('-' if x < 0 else '') + 'Float.infinity'
        return s if t == 'F64' else '(%s).toF32' % s
    b = bits_of(x, t)
    if t == 'F32':
        return 'f32FromBits(%d)' % b
    return 'floatFromBits(%d)' % b


class Case:
    def __init__(self, seed, steps, only, sizes):
        self.r = random.Random(seed)
        self.seed, self.only, self.sizes = seed, only, sizes
        self.vals, self.lines, self.want, self.fns = [], [], [], []
        self.n = 0
        t = self.r.choice(list(TYPES))
        self.start(t, self.r.choice(self.sizes))
        for _ in range(steps):
            self.step()

    def name(self):
        self.n += 1
        return 'v%d' % self.n

    # a new value, as a line of the function, in a function of its own, or
    # in a loop that makes it three times
    def put(self, t, lanes, expr, args, mask=False):
        v = Val(self.name(), t, lanes, mask)
        names = [a.name for a in args]
        how = self.r.random()
        text = expr % tuple(names)
        if how < 0.25 and args:
            f = 'f%d_%s' % (self.seed, v.name)
            ps = ', '.join(['p%d: %s' % (i, a.type())
                            for i, a in enumerate(args)] + ['turns: Int'])
            self.fns.append('%sfn %s(%s): %s =\n  %s\n' % (
                '@noinline\n' if how < 0.15 else '', f, ps, v.type(),
                expr % tuple('p%d' % i for i in range(len(args)))))
            text = '%s(%s)' % (f, ', '.join(names + ['turns']))
        if how > 0.93:
            self.lines.append('var %s: %s = %s' % (v.name, v.type(), text))
            self.lines.append('for _ in 0..turns')
            self.lines.append('  %s = %s' % (v.name, text))
        elif how > 0.86:
            # kept in a list for a while
            k = self.name()
            self.lines.append('let %s: List<%s> = [%s]' % (
                k, v.type(), text))
            self.lines.append('let %s = %s[turns - 3]' % (v.name, k))
        else:
            self.lines.append('let %s: %s = %s' % (v.name, v.type(), text))
        self.vals.append(v)
        self.show(v)

    def say(self, expr, want):
        tag = '%d.%d' % (self.seed, len(self.want))
        self.lines.append('print("%s {%s}")' % (tag, expr))
        self.want.append(want)

    def show(self, v):
        if v.mask:
            self.say('%s.toBits' % v.name,
                     str(sum(1 << i for i, x in enumerate(v.lanes) if x)))
            return
        size, _, flt = TYPES[v.t]
        if flt:
            # the bits of a NaN are not fixed
            self.say('bare%s(%s)' % (v.t, '%s.toList' % v.name),
                     '[%s]' % ', '.join(
                         str(7 if x != x else bits_of(x, v.t))
                         for x in v.lanes))
        else:
            self.say(v.name, '[%s]' % ', '.join(map(str, v.lanes)))

    def start(self, t, size):
        r = self.r
        n = size // TYPES[t][0]
        lanes = [lane(r, t) for _ in range(n)]
        how = r.randint(0, 3)
        items = ', '.join(text_of(x, t) for x in lanes)
        if how == 0:
            self.put(t, lanes, '[%s]' % items, [])
        elif how == 1:
            x = lanes[0]
            self.put(t, [x] * n, '%sx%d.splat(%s)' % (t, n, text_of(x, t)),
                     [])
        else:
            # from a longer array, or a list
            before = [lane(r, t) for _ in range(r.randint(0, 3))]
            after = [lane(r, t) for _ in range(r.randint(0, 3))]
            a = self.name()
            kind = 'List' if TYPES[t][0] == 8 and r.random() < .5 else 'Array'
            self.lines.append('let %s: %s<%s> = [%s]' % (
                a, kind, t, ', '.join(
                    text_of(x, t) for x in before + lanes + after)))
            if how == 2 or after:
                self.put(t, lanes, '%sx%d.load(%s, at: %d)' % (
                    t, n, a, len(before)), [])
            else:
                k = r.randint(1, n)
                fill = lane(r, t)
                all_ = before + lanes
                got = [all_[len(before) + k + i]
                       if len(before) + k + i < len(all_) else fill
                       for i in range(n)]
                self.put(t, got, '%sx%d.loadPadded(%s, at: %d, fill: %s)' % (
                    t, n, a, len(before) + k, text_of(fill, t)), [])

    def like(self, a, mask=False):
        """Another value of the type of `a`, or a new one."""
        xs = [v for v in self.vals if v.t == a.t and v.mask == mask
              and len(v.lanes) == len(a.lanes)]
        if not xs or (not mask and self.r.random() < .3):
            if mask:
                n = len(a.lanes)
                lanes = [self.r.random() < .5 for _ in range(n)]
                b = sum(1 << i for i, x in enumerate(lanes) if x)
                self.put(a.t, lanes, 'Mask<%s, %d>.fromBits(%d)' % (
                    a.t, n, b), [], True)
            else:
                self.start(a.t, a.size())
            return self.vals[-1]
        return self.r.choice(xs)

    def step(self):
        r = self.r
        if r.random() < .12:
            self.start(r.choice(list(TYPES)), r.choice(self.sizes))
            return
        a = r.choice(self.vals[-12:])
        ops = MASK_OPS if a.mask else OPS
        size, signed, flt = TYPES[a.t]
        names = [n for n, (when, _) in ops.items()
                 if when(a.t, a.size()) and (not self.only or n in self.only)]
        if names:
            ops[r.choice(names)][1](self, a)


# ---- the operations ----

def always(t, size):
    return True


def floats(t, size):
    return TYPES[t][2]


def wholes(t, size):
    return not TYPES[t][2]


OPS = {}
MASK_OPS = {}


def op(name, when=always, table=OPS):
    def add(f):
        table[name] = (when, f)
        return f
    return add


def two(name, expr, f, when):
    """An operation of two vectors, lane by lane."""
    def go(c, a):
        b = c.like(a)
        c.put(a.t, [f(x, y, a.t) for x, y in zip(a.lanes, b.lanes)], expr,
              [a, b])
    OPS[name] = (when, go)


def one(name, expr, f, when):
    def go(c, a):
        c.put(a.t, [f(x, a.t) for x in a.lanes], expr, [a])
    OPS[name] = (when, go)


def compare(name, f, when=always):
    def go(c, a):
        b = c.like(a)
        if c.r.random() < .3:
            a, b = a, a
        c.put(a.t, [f(x, y) for x, y in zip(a.lanes, b.lanes)],
              '%s.' + name + '(%s)', [a, b], True)
    OPS[name] = (when, go)


two('+', '%s + %s', lambda x, y, t: rounded(x + y, t), floats)
two('-', '%s - %s', lambda x, y, t: rounded(x - y, t), floats)
two('*', '%s * %s', lambda x, y, t: rounded(x * y, t), floats)
two('/', '%s / %s', lambda x, y, t: rounded(divided(x, y), t), floats)
two('+%', '%s +%% %s', lambda x, y, t: wrap(x + y, t), wholes)
two('-%', '%s -%% %s', lambda x, y, t: wrap(x - y, t), wholes)
two('*%', '%s *%% %s', lambda x, y, t: wrap(x * y, t), wholes)
two('&', '%s & %s', lambda x, y, t: x & y, wholes)
two('|', '%s | %s', lambda x, y, t: x | y, wholes)
two('^', '%s ^ %s', lambda x, y, t: x ^ y, wholes)
two('saturatingAdd', '%s.saturatingAdd(%s)',
    lambda x, y, t: stop(x + y, t), wholes)
two('saturatingSub', '%s.saturatingSub(%s)',
    lambda x, y, t: stop(x - y, t), wholes)
two('min', '%s.min(%s)', lambda x, y, t: y if less(y, x) else x, always)
two('max', '%s.max(%s)', lambda x, y, t: y if less(x, y) else x, always)
one('neg', '-%s', lambda x, t: -x, floats)
one('~', '~%s', lambda x, t: wrap(~x, t), wholes)
one('abs', 'abs(%s)', lambda x, t: abs(x) if TYPES[t][2]
    else wrap(abs(x), t), always)
one('floor', 'floor(%s)', whole(math.floor), floats)
one('ceil', 'ceil(%s)', whole(math.ceil), floats)
one('round', 'round(%s)', whole(away), floats)
one('truncate', 'truncate(%s)', whole(math.trunc), floats)
one('sqrt', 'sqrt(%s)', lambda x, t: NAN if x < 0 else
    rounded(math.sqrt(x), t), floats)
one('countOnes', '%s.countOnes',
    lambda x, t: bin(bits_of(x, t)).count('1'), wholes)
compare('eq', same)
compare('ne', lambda x, y: not same(x, y))
compare('lt', less)
compare('le', lambda x, y: not less(y, x))
compare('gt', lambda x, y: less(y, x))
compare('ge', lambda x, y: not less(x, y))
compare('ieeeEq', lambda x, y: x == y, floats)
compare('ieeeNe', lambda x, y: x != y, floats)
compare('ieeeLt', lambda x, y: x < y, floats)
compare('ieeeLe', lambda x, y: x <= y, floats)
compare('ieeeGt', lambda x, y: x > y, floats)
compare('ieeeGe', lambda x, y: x >= y, floats)


@op('==')
def _(c, a):
    b = c.like(a)
    c.say('%s == %s' % (a.name, b.name), str(all(
        same(x, y) for x, y in zip(a.lanes, b.lanes))).lower())


@op('isNaN', floats)
def _(c, a):
    c.put(a.t, [x != x for x in a.lanes], 'isNaN(%s)', [a], True)


@op('shift', wholes)
def _(c, a):
    b = 8 * TYPES[a.t][0]
    k = c.r.choice([0, 1, b - 1, c.r.randrange(b)])
    left = c.r.random() < .5
    c.put(a.t, [wrap(x << k, a.t) if left else x >> k for x in a.lanes],
          '%%s %s %s' % ('<<' if left else '>>', c.r.choice(
              ['%d' % k, '(%d + turns)' % (k - 3)])), [a])


@op('mulAdd', floats)
def _(c, a):
    b, d = c.like(a), c.like(a)
    c.put(a.t, [fused(x, y, z, a.t) for x, y, z in
                zip(a.lanes, b.lanes, d.lanes)],
          '%s.mulAdd(%s, %s)', [a, b, d])


@op('sum', floats)
def _(c, a):
    xs, ys = a.lanes, a.lanes
    while len(xs) > 1:
        h = len(xs) // 2
        xs = [rounded(xs[i] + xs[i + h], a.t) for i in range(h)]
        ys = [rounded(ys[2 * i] + ys[2 * i + 1], a.t) for i in range(h)]
    for how, x in (('sum', xs[0]), ('sumNeighbors', ys[0])):
        c.say('bare%s([%s.%s])' % (a.t, a.name, how), '[%d]' % (
            7 if x != x else bits_of(x, a.t)))


@op('sumWide', lambda t, size: wholes(t, size) and TYPES[t][0] < 8)
def _(c, a):
    c.say('%s.sumWide' % a.name, str(sum(a.lanes)))


@op('ends')
def _(c, a):
    lo = hi = a.lanes[0]
    for x in a.lanes[1:]:
        lo = x if less(x, lo) else lo
        hi = x if less(hi, x) else hi
    for how, x in (('minLane', lo), ('maxLane', hi)):
        if TYPES[a.t][2]:
            c.say('bare%s([%s.%s])' % (a.t, a.name, how), '[%d]' % (
                7 if x != x else bits_of(x, a.t)))
        else:
            c.say('%s.%s' % (a.name, how), str(x))


@op('turn')
def _(c, a):
    n = len(a.lanes)
    ts = [t for t in TYPES if TYPES[t][0] * n in (16, 32, 64)]
    t = c.r.choice(ts)
    c.put(t, [turned(x, a.t, t) for x in a.lanes], '%s.to' + t, [a])


@op('widen', lambda t, size: t in WIDER)
def _(c, a):
    w, h = WIDER[a.t], len(a.lanes) // 2
    c.put(w, a.lanes[:h], '%s.widenLow', [a])
    c.put(w, a.lanes[h:], '%s.widenHigh', [a])


@op('narrow', lambda t, size: t in NARROWER)
def _(c, a):
    b = c.like(a)
    t = NARROWER[a.t]
    c.put(t, [turned(x, a.t, t) for x in a.lanes + b.lanes],
          '%s.narrow(%s)', [a, b])


@op('cast')
def _(c, a):
    # a NaN has no fixed bits
    if any(x != x for x in a.lanes):
        return
    data = b''.join(bits_of(x, a.t).to_bytes(TYPES[a.t][0], 'little')
                    for x in a.lanes)
    t = c.r.choice(list(TYPES))
    s = TYPES[t][0]
    c.put(t, [of_bits(int.from_bytes(data[i:i + s], 'little'), t)
              for i in range(0, len(data), s)], '%s.cast<' + t + '>()', [a])


@op('pick')
def _(c, a):
    n = len(a.lanes)
    ps = c.r.choice([
        [c.r.randrange(n) for _ in range(n)], [c.r.randrange(n)] * n,
        list(range(n))[::-1], [(i + 1) % n for i in range(n)],
        [i ^ 1 for i in range(n)]])
    c.put(a.t, [a.lanes[p] for p in ps], '%s.pick([' + ', '.join(
        map(str, ps)) + '])', [a])


@op('zip')
def _(c, a):
    b = c.like(a)
    h = len(a.lanes) // 2
    for how, x, y in (('Low', a.lanes[:h], b.lanes[:h]),
                      ('High', a.lanes[h:], b.lanes[h:])):
        c.put(a.t, [z for p in zip(x, y) for z in p],
              '%s.zip' + how + '(%s)', [a, b])


@op('half', lambda t, size: size > 16)
def _(c, a):
    h = len(a.lanes) // 2
    c.put(a.t, a.lanes[:h], '%s.low', [a])
    c.put(a.t, a.lanes[h:], '%s.high', [a])


@op('join', lambda t, size: size < 64)
def _(c, a):
    b = c.like(a)
    c.put(a.t, a.lanes + b.lanes, '%s.join(%s)', [a, b])


@op('after')
def _(c, a):
    b = c.like(a)
    n = len(a.lanes)
    k = c.r.randint(0, n)
    back = c.r.choice(['%d' % k, '%d + turns' % (k - 3)])
    c.put(a.t, (b.lanes + a.lanes)[n - k:2 * n - k],
          '%s.after(%s, back: ' + back + ')', [a, b])


@op('lookup16', lambda t, size: t == 'U8')
def _(c, a):
    table = Val('', 'U8', [0] * 16)
    table = c.like(table)
    c.put('U8', [table.lanes[x] if x < 16 else 0 for x in a.lanes],
          '%s.lookup16(%s)', [table, a])


@op('mulAddPairs', lambda t, size: t == 'I16')
def _(c, a):
    b = c.like(a)
    ps = [x * y for x, y in zip(a.lanes, b.lanes)]
    c.put('I32', [wrap(ps[i] + ps[i + 1], 'I32')
                  for i in range(0, len(ps), 2)], '%s.mulAddPairs(%s)', [a, b])


@op('lane')
def _(c, a):
    i = c.r.randrange(len(a.lanes))
    x = a.lanes[i]
    at = c.r.choice(['%d' % i, '%d + turns' % (i - 3)])
    if TYPES[a.t][2]:
        c.say('bare%s([%s[%s]])' % (a.t, a.name, at),
              '[%d]' % (7 if x != x else bits_of(x, a.t)))
    else:
        c.say('%s[%s]' % (a.name, at), str(x))


@op('with')
def _(c, a):
    i = c.r.randrange(len(a.lanes))
    x = lane(c.r, a.t)
    at = c.r.choice(['%d' % i, '%d + turns' % (i - 3)])
    c.put(a.t, a.lanes[:i] + [x] + a.lanes[i + 1:],
          '%s with [' + at + ': ' + text_of(x, a.t) + ']', [a])


@op('store')
def _(c, a):
    r, n = c.r, len(a.lanes)
    kind = 'List' if TYPES[a.t][0] == 8 and r.random() < .5 else 'Array'
    old = [lane(r, a.t) for _ in range(n + r.randint(0, 4))]
    at = r.randint(0, len(old) - n)
    k = r.choice([n, r.randint(0, n)])
    name = c.name()
    c.lines.append('var %s: %s<%s> = [%s]' % (
        name, kind, a.t, ', '.join(text_of(x, a.t) for x in old)))
    c.lines.append('%s.store(into: !%s, at: %d)' % (a.name, name, at)
                   if k == n else '%s.storePart(into: !%s, at: %d, count: %d)'
                   % (a.name, name, at, k))
    new = old[:at] + a.lanes[:k] + old[at + k:]
    if TYPES[a.t][2]:
        c.say('bare%s(%s.toList)' % (a.t, name), '[%s]' % ', '.join(
            str(7 if x != x else bits_of(x, a.t)) for x in new))
    else:
        c.say('%s.toList' % name, '[%s]' % ', '.join(map(str, new)))


@op('bytes')
def _(c, a):
    r, n = c.r, len(a.lanes)
    size = TYPES[a.t][0]
    bs = [r.randrange(256) for _ in range(n * size + 3)]
    at = r.randint(0, 3)
    big = r.random() < .5
    name = c.name()
    got = [of_bits(int.from_bytes(bytes(bs[i:i + size]),
                                  'big' if big else 'little'), a.t)
           for i in range(at, at + n * size, size)]
    c.lines.append('let %s = b"%s"' % (
        name, ''.join('\\x%02x' % b for b in bs)))
    c.put(a.t, got, '%sx%d.load%s(%s, at: %d)' % (
        a.t, n, 'Be' if big else 'Le', name, at), [])


@op('select', table=OPS)
def _(c, a):
    b, m = c.like(a), c.like(a, True)
    c.put(a.t, [x if y else z for x, y, z in
                zip(a.lanes, m.lanes, b.lanes)], '%s.select(%s, %s)',
          [m, a, b])


def masks(name, expr, f):
    def go(c, a):
        b = c.like(a, True)
        c.put(a.t, [f(x, y) for x, y in zip(a.lanes, b.lanes)], expr, [a, b],
              True)
    MASK_OPS[name] = (always, go)


masks('m&', '%s & %s', lambda x, y: x and y)
masks('m|', '%s | %s', lambda x, y: x or y)
masks('m^', '%s ^ %s', lambda x, y: x != y)


@op('m~', table=MASK_OPS)
def _(c, a):
    c.put(a.t, [not x for x in a.lanes], '~%s', [a], True)


@op('asks', table=MASK_OPS)
def _(c, a):
    n = len(a.lanes)
    first = a.lanes.index(True) if True in a.lanes else n
    for how, x in (('any', any(a.lanes)), ('all', all(a.lanes)),
                   ('none', not any(a.lanes)), ('count', sum(a.lanes)),
                   ('first', first)):
        c.say('%s.%s' % (a.name, how), str(x).lower())


@op('mselect', table=MASK_OPS)
def _(c, a):
    OPS['select'][1](c, c.like(a))


@op('mcast', table=MASK_OPS)
def _(c, a):
    t = c.r.choice([t for t in TYPES if TYPES[t][0] == TYPES[a.t][0]])
    c.put(t, a.lanes, '%s.cast<' + t + '>()', [a], True)


@op('mstore', table=MASK_OPS)
def _(c, a):
    r, n = c.r, len(a.lanes)
    kind = r.choice(['List', 'Array'])
    old = [r.random() < .5 for _ in range(n + 3)]
    at = r.randint(0, 3)
    name = c.name()
    c.lines.append('var %s: %s<Bool> = [%s]' % (
        name, kind, ', '.join(str(x).lower() for x in old)))
    c.put(a.t, old[at:at + n], 'Mask<%s, %d>.load(%s, at: %d)' % (
        a.t, n, name, at), [], True)
    c.lines.append('%s.store(into: !%s, at: %d)' % (a.name, name, at))
    c.say('%s.toList' % name, '[%s]' % ', '.join(
        str(x).lower() for x in old[:at] + a.lanes + old[at + n:]))


@op('upTo', table=MASK_OPS)
def _(c, a):
    n = len(a.lanes)
    k = c.r.randint(0, n)
    c.put(a.t, [i < k for i in range(n)], 'Mask<%s, %d>.upTo(%d)' % (
        a.t, n, k), [], True)


# ---- the run ----

HEAD = '''import std/math { mulAdd, sqrt }

// the bits of floats, 7 for a NaN
fn bareF64(xs: List<F64>): List<U64> =
  let none: U64 = 7
  xs.map(x => if x.isNaN then none else x.bits)

fn bareF32(xs: List<F32>): List<U32> =
  let none: U32 = 7
  xs.map(x => if x.isNaN then none else x.bits)

'''


def program(cases):
    text = HEAD
    for c in cases:
        text += '\n'.join(c.fns) + '\nfn case%d(turns: Int) =\n' % c.seed
        text += ''.join('  %s\n' % x for x in c.lines) + '\n'
    return text + 'fn main() =\n  let turns = "abc".byteSize\n' + ''.join(
        '  case%d(turns)\n' % c.seed for c in cases)


def batch(job):
    seeds, steps, only, sizes, native, target, wrap = job
    cases = [Case(s, steps, only, sizes) for s in seeds]
    bad = []
    with tempfile.TemporaryDirectory() as d:
        path, exe = d + '/vectors.sndl', d + '/vectors'
        with open(path, 'w') as f:
            f.write(program(cases))
        runs = {}
        code, out, err = sh([EVAL, 'run', path], timeout=600)
        runs['interpreter'] = (out, tail(err, code))
        if native:
            code, out, err = sh([SNDL, 'build'] + target + ['-o', exe, path],
                                timeout=600, env={'SNDL_OUT': d + '/o'})
            if code != 0:
                bad.append((seeds[0], 'build', tail(out + err, code)))
            else:
                code, out, err = sh(wrap + [exe], timeout=60, env={
                    'SNDL_POISON': '1', 'SNDL_LIVE': '1'})
                runs['native'] = (out, tail(err, code))
                if 'live objects: 0\n' not in err:
                    bad.append((seeds[0], 'live', err.strip()[-300:]))
        for side, (out, err) in runs.items():
            if not out:
                bad.append((seeds[0], side, err))
                continue
            got = dict(x.split(' ', 1) for x in out.splitlines() if ' ' in x)
            for c in cases:
                for i, w in enumerate(c.want):
                    g = got.get('%d.%d' % (c.seed, i), 'nothing ' + err[:300])
                    if g != w:
                        tag = 'print("%d.%d ' % (c.seed, i)
                        at = [x for x in range(len(c.lines))
                              if c.lines[x].startswith(tag)][0]
                        bad.append((c.seed, side, '%d: %s\n    %s\n  not %s'
                                    % (i, c.lines[at - 1][:400], g, w)))
                        break
    return bad


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--seed', type=int, default=1)
    p.add_argument('--count', type=int, default=200)
    p.add_argument('--steps', type=int, default=12)
    p.add_argument('--batch', type=int, default=10)
    p.add_argument('--jobs', type=int, default=os.cpu_count())
    p.add_argument('--quick', action='store_true',
                   help='only the interpreter')
    p.add_argument('--only', default='', help='these operations only')
    p.add_argument('--bytes', type=int, help='vectors that start as large')
    p.add_argument('--target', help='build for it, such as linux-arm64-musl')
    p.add_argument('--wrap', default='',
                   help='what runs a program, such as qemu-aarch64')
    p.add_argument('--show', type=int)
    a = p.parse_args()
    only = [x for x in a.only.split(',') if x]
    sizes = [a.bytes] if a.bytes else [16, 16, 32, 64]
    if a.show is not None:
        c = Case(a.show, a.steps, only, sizes)
        print(program([c]) + ''.join('// %s\n' % x for x in c.want), end='')
        return
    target = ['--target', a.target] if a.target else []
    seeds = list(range(a.seed, a.seed + a.count))
    jobs = [(seeds[i:i + a.batch], a.steps, only, sizes, not a.quick,
             target, a.wrap.split())
            for i in range(0, len(seeds), a.batch)]
    n = 0
    with ProcessPoolExecutor(a.jobs) as ex:
        for bad in ex.map(batch, jobs):
            for b in bad:
                n += 1
                print('%s: %s: %s' % b, flush=True)
    print('%d cases, %d faults' % (len(seeds), n))
    sys.exit(1 if n else 0)


if __name__ == '__main__':
    main()
