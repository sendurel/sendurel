#!/usr/bin/env python3
"""Tries slices that read and slices that store.

A unit has two arrays and a list of one item type. It reads parts of
them through `&[T]`, stores through `![T]`, gives a slice a name, lends
a part of a part on, splits, sorts, swaps and copies, and passes two
parts of one array into one call. The item is a number, a record of two
to four numbers, a vector, a text, a tuple or a list. The list lends as a slice
that reads and stays a value beside it.

The writer keeps the values as it writes, so it knows each line that
the unit must print. A program holds `--batch` units. It runs on the
interpreter and as native code, once with freed memory overwritten and
once with live objects counted.
"""
import argparse
import os
import random
import re
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from run import EVAL, ROOT, SNDL, sh, tail  # noqa: E402


class Kind:
    """An item type: its text, and the same functions in Python."""

    def __init__(self, name, ty, decl, mk, key, bump, show, lends=True,
                 field=None):
        self.name, self.ty, self.decl = name, ty, decl
        self.mk, self.key, self.bump, self.show = mk, key, bump, show
        self.lends, self.field = lends, field


KINDS = [
    Kind('I', 'Int', '''fn mk#(n: Int): Int = n
fn key#(v: Int): Int = v
fn bump#(v: !Int, d: Int) =
  v += d
fn sh#(v: Int): Str = "{v}"
''', lambda n: n, lambda v: v, lambda v, d: v + d, str),
    Kind('F', 'Float', '''fn mk#(n: Int): Float = n.toFloat * 0.5
fn key#(v: Float): Int = ((v * 2.0).truncate orelse 0)
fn bump#(v: !Float, d: Int) =
  v += d.toFloat
fn sh#(v: Float): Str = "{key#(v)}"
''', lambda n: n, lambda v: v, lambda v, d: v + 2 * d, str),
    Kind('B', 'U8', '''fn mk#(n: Int): U8 = (n % 256).toU8
fn key#(v: U8): Int = v.toInt
fn bump#(v: !U8, d: Int) =
  v = ((v.toInt + d) % 256).toU8
fn sh#(v: U8): Str = "{v}"
''', lambda n: n % 256, lambda v: v, lambda v, d: (v + d) % 256, str,
         lends=False),
    Kind('P', 'P2', '''data P2 = (a: Int, b: Int)
fn mk#(n: Int): P2 = P2(n, n + 1)
fn key#(v: P2): Int = v.a * 3 + v.b
fn bump#(v: !P2, d: Int) =
  v.a += d
fn sh#(v: P2): Str = "{v.a},{v.b}"
''', lambda n: (n, n + 1), lambda v: v[0] * 3 + v[1],
         lambda v, d: (v[0] + d, v[1]), lambda v: '%d,%d' % v,
         field=('.b += %d', lambda v, d: (v[0], v[1] + d))),
    Kind('V', 'V3', '''data V3 = (x: Float, y: Float, z: Float)
fn mk#(n: Int): V3 = V3(n.toFloat, 0.5, n.toFloat * 2.0)
fn key#(v: V3): Int = ((v.x + v.y * 2.0 + v.z).truncate orelse 0)
fn bump#(v: !V3, d: Int) =
  v.x += d.toFloat
fn sh#(v: V3): Str = "{v.x.truncate orelse 0},{v.z.truncate orelse 0}"
''', lambda n: (n, 2 * n), lambda v: v[0] + 1 + v[1],
         lambda v, d: (v[0] + d, v[1]), lambda v: '%d,%d' % v,
         field=('.z += %d.0', lambda v, d: (v[0], v[1] + d))),
    Kind('Q', 'Q4', '''data Q4 = (a: Int, b: Int, c: Int, d: Int)
fn mk#(n: Int): Q4 = Q4(n, 1, n * 2, 3)
fn key#(v: Q4): Int = v.a + v.b + v.c * 2 + v.d
fn bump#(v: !Q4, d: Int) =
  v.c += d
  v.a += 1
fn sh#(v: Q4): Str = "{v.a},{v.b},{v.c},{v.d}"
''', lambda n: (n, 1, n * 2, 3), lambda v: v[0] + v[1] + v[2] * 2 + v[3],
         lambda v, d: (v[0] + 1, v[1], v[2] + d, v[3]),
         lambda v: '%d,%d,%d,%d' % v,
         field=('.d += %d', lambda v, d: (v[0], v[1], v[2], v[3] + d))),
    Kind('X', 'I32x4', '''fn mk#(n: Int): I32x4 =
  let m: I32x4 = [1, 0, 2, 0]
  let p: I32x4 = [0, 1, 0, 3]
  I32x4.splat(n.toI32) *% m +% p
fn key#(v: I32x4): Int =
  let l = v.toList
  l[0].toInt + l[1].toInt + l[2].toInt + l[3].toInt
fn bump#(v: !I32x4, d: Int) =
  let m: I32x4 = [1, 0, 0, 1]
  v = v +% I32x4.splat(d.toI32) *% m
fn sh#(v: I32x4): Str = v.toList.map(x => "{x}").join(",")
''', lambda n: (n, 1, n * 2, 3), sum,
         lambda v, d: (v[0] + d, v[1], v[2], v[3] + d),
         lambda v: '%d,%d,%d,%d' % v),
    Kind('N', '(Int, Float)', '''fn mk#(n: Int): (Int, Float) = (n, 1.5)
fn key#(v: (Int, Float)): Int = v.0 + (v.1.truncate orelse 0)
fn bump#(v: !(Int, Float), d: Int) =
  v = (v.0 + d, v.1 + 1.0)
fn sh#(v: (Int, Float)): Str = "{v.0}~{v.1.truncate orelse 0}"
''', lambda n: (n, 1), lambda v: v[0] + v[1],
         lambda v, d: (v[0] + d, v[1] + 1), lambda v: '%d~%d' % v),
    Kind('M', 'M3', '''data M3 = (a: U8, b: I32, c: Float)
fn mk#(n: Int): M3 = M3((n % 256).toU8, n.toI32 - 20, 0.5)
fn key#(v: M3): Int = v.a.toInt + v.b.toInt + (v.c.truncate orelse 0)
fn bump#(v: !M3, d: Int) =
  v.b += d.toI32
  v.c += 1.0
fn sh#(v: M3): Str = "{v.a}.{v.b}.{v.c.truncate orelse 0}"
''', lambda n: (n % 256, n - 20, 0), lambda v: v[0] + v[1] + v[2],
         lambda v, d: (v[0], v[1] + d, v[2] + 1),
         lambda v: '%d.%d.%d' % v,
         field=('.a = %d', lambda v, d: (d, v[1], v[2]))),
    Kind('S', 'Str', '''fn mk#(n: Int): Str = "s{n}"
fn key#(v: Str): Int = v.byteSize
fn bump#(v: !Str, d: Int) =
  v = if d % 2 == 1 then v + "x" else v + "yy"
fn sh#(v: Str): Str = v
''', lambda n: 's%d' % n, len,
         lambda v, d: v + ('x' if d % 2 == 1 else 'yy'), str),
    Kind('T', '(Int, Str)', '''fn mk#(n: Int): (Int, Str) = (n, "t{n}")
fn key#(v: (Int, Str)): Int = v.0 + v.1.byteSize
fn bump#(v: !(Int, Str), d: Int) =
  v = (v.0 + d, v.1 + "!")
fn sh#(v: (Int, Str)): Str = "{v.0}{v.1}"
''', lambda n: (n, 't%d' % n), lambda v: v[0] + len(v[1]),
         lambda v, d: (v[0] + d, v[1] + '!'), lambda v: '%d%s' % v),
    Kind('L', 'List<Int>', '''fn mk#(n: Int): List<Int> = [n, n + 1]
fn key#(v: List<Int>): Int = v.size * 10 + v[0]
fn bump#(v: !List<Int>, d: Int) =
  v .= push(d)
fn sh#(v: List<Int>): Str = "{v.size}:{v[0]}:{v[v.size - 1]}"
''', lambda n: (n, n + 1), lambda v: len(v) * 10 + v[0],
         lambda v, d: v + (d,), lambda v: '%d:%d:%d' % (len(v), v[0], v[-1])),
]

# The functions over slices, written once for each item type.
OVER = '''fn less#(p: $T, q: $T): Bool = key#(p) / 4 < key#(q) / 4
fn sum#(xs: &[$T]): Int =
  var s = 0
  for x in xs
    s = s * 3 + key#(x)
  s
fn back#(xs: &[$T]): Int =
  var s = 0
  var i = xs.size
  while i > 0
    i -= 1
    s = s * 3 + key#(xs[i])
  s
fn rec#(xs: &[$T]): Int =
  if xs.size == 0 then return 7
  if xs.size == 1 then return key#(xs[0])
  let m = xs.size / 2
  rec#(&xs[..m]) * 5 + rec#(&xs[m..])
fn both#(a: &[$T], b: &[$T]): Int = sum#(a) * 31 + back#(b)
fn bumpAll#(xs: ![$T], d: Int) =
  for i in 0..xs.size
    bump#(!xs[i], d + i)
fn bumpOne#(xs: ![$T]) = bumpAll#(!xs, 1)
fn addTo#(to: ![$T], from: &[$T]) =
  for i in 0..to.size
    bump#(!to[i], key#(from[i]) % 7)
fn rev#(xs: ![$T]) =
  if xs.size < 2 then return
  xs.swapAt(0, xs.size - 1)
  rev#(!xs[1..xs.size - 1])
fn halves#(a: ![$T], k: Int) = addTo#(!a[..k], &a[k..])
fn show#(xs: &[$T]): Str = xs.toList.map(sh#).join(" ")
fn each#(xs: &[$T]) needs Yield<Int> =
  for i in 0..xs.size
    yield(key#(xs[i]) + i)
'''

# `LISTS=0` stores through slices of arrays only.
LISTS = os.environ.get('LISTS') != '0'

HEAD = '''import std/test { expectBug }
fn viaG<T>(xs: &[T], f: (&[T]) -> Int): Int = f(xs)
fn storeG<T>(xs: ![T], f: (![T]) -> ()) = f(!xs)
'''


def s3(vals, k):
    s = 0
    for v in vals:
        s = s * 3 + k.key(v)
    return s


def rec(vals, k):
    if not vals:
        return 7
    if len(vals) == 1:
        return k.key(vals[0])
    m = len(vals) // 2
    return rec(vals[:m], k) * 5 + rec(vals[m:], k)


def m(t):
    """The receiver of a method that stores: a list's part says `!`."""
    return '(!%s)' % t if t.startswith('l[') else t


class Unit:
    """One unit: the lines of its function and the lines it prints."""

    def __init__(self, seed):
        r = self.r = random.Random(seed)
        k = self.k = r.choice(KINDS)
        self.n = k.name
        self.c = {'a': [k.mk(r.randint(0, 40)) for _ in range(r.randint(1, 8))],
                  'b': [k.mk(r.randint(0, 40)) for _ in range(r.randint(1, 8))],
                  'l': [k.mk(r.randint(0, 40)) for _ in range(r.randint(1, 6))]}
        self.views = {}
        self.body, self.want, self.uid = [], [], 0
        for x in 'ab':
            self.emit('let %s: Array<%s> = [%s]' % (x, k.ty, ', '.join(
                self.mk_text(v) for v in self.c[x])))
        self.emit('var l: List<%s> = [%s]' % (k.ty, ', '.join(
            self.mk_text(v) for v in self.c['l'])))
        self.emit('let keep = l')
        self.keep = list(self.c['l'])
        ops = [self.read, self.read, self.two, self.gen, self.par,
               self.named_read, self.bump_all, self.add_to, self.fill,
               self.copy, self.swap, self.sort, self.named_store, self.split,
               self.item, self.item, self.list_op, self.generic, self.bug,
               self.halves]
        for _ in range(r.randint(3, 12)):
            r.choice(ops)()
            self.state()
        self.emit('print(show#(&keep))') if k.lends else None
        if k.lends:
            self.want.append(self.show(self.keep))

    # ---- texts
    def emit(self, *lines):
        self.body += lines

    def mk_text(self, v):
        """An item with the value `v`, which `mk` made from a number."""
        k = self.k
        n = {'I': lambda: v, 'F': lambda: v, 'B': lambda: v,
             'P': lambda: v[0], 'V': lambda: v[0], 'Q': lambda: v[0],
             'X': lambda: v[0], 'N': lambda: v[0],
             'M': lambda: v[1] + 20,
             'S': lambda: int(v[1:]), 'T': lambda: v[0],
             'L': lambda: v[0]}[k.name]()
        assert k.mk(n) == v
        return 'mk#(%d)' % n

    def show(self, vals):
        return ' '.join(self.k.show(v) for v in vals)

    def state(self):
        k = self.k
        if k.lends:
            self.emit('print(show#(&a) + " / " + show#(&b) + " / " + show#(l))')
        else:
            self.emit('print(show#(&a) + " / " + show#(&b) + " / " + '
                      'l.map(sh#).join(" "))')
        self.want.append(' / '.join(self.show(self.c[x]) for x in 'abl'))

    def fresh(self, p):
        self.uid += 1
        return '%s%d' % (p, self.uid)

    def bounds(self, n, least=0):
        """A part of a slice of `n` items: its text and its ends."""
        r = self.r
        lo = r.randint(0, n - least) if r.random() < .7 else 0
        hi = r.randint(lo + least, n) if r.random() < .7 else n
        return self.part_text(lo, hi, n), lo, hi

    def part_text(self, lo, hi, n):
        r = self.r
        forms = ['%d..%d' % (lo, hi)]
        if hi == n:
            forms.append('%d..' % lo)
        if lo == 0:
            forms.append('..%d' % hi)
        if hi > lo:
            forms.append('%d..=%d' % (lo, hi - 1))
            if lo == 0:
                forms.append('..=%d' % (hi - 1))
        return r.choice(forms)

    def src(self, lists=True, least=0, names='abl'):
        """Something to read: its text and its items."""
        r = self.r
        names = [x for x in names if (x != 'l' or (lists and self.k.lends))
                 and len(self.c[x]) >= least]
        if not names:
            return None
        x = r.choice(names)
        vals = self.c[x]
        if r.random() < .3 and not least:
            return ('l' if x == 'l' and r.random() < .5 else '&' + x), vals
        t, lo, hi = self.bounds(len(vals), least)
        return '&%s[%s]' % (x, t), vals[lo:hi]

    def dst(self, least=0):
        """A part of an array to store into: text, array, ends."""
        x = self.r.choice('ab')
        n = len(self.c[x])
        if n < least:
            x = 'a' if x == 'b' else 'b'
            n = len(self.c[x])
            if n < least:
                return None
        if LISTS and self.k.lends and len(self.c['l']) >= max(least, 1) \
                and self.r.random() < .4:
            # a slice of a list of a `var` stores into that list
            x, n = 'l', len(self.c['l'])
        elif self.r.random() < .25 and not least:
            return x, x, 0, n
        t, lo, hi = self.bounds(n, least)
        return '%s[%s]' % (x, t), x, lo, hi

    def out(self, text, value):
        self.emit('print("{%s}")' % text)
        self.want.append(str(value))

    # ---- what reads
    def read(self):
        k, r = self.k, self.r
        t, vals = self.src()
        f = r.choice(['sum', 'back', 'rec', 'via', 'size', 'list'])
        if f == 'sum':
            self.out('sum#(%s)' % t, s3(vals, k))
        elif f == 'back':
            self.out('back#(%s)' % t, s3(vals[::-1], k))
        elif f == 'rec':
            self.out('rec#(%s)' % t, rec(vals, k))
        elif f == 'via':
            self.out('viaG(%s, sum#)' % t, s3(vals, k))
        elif f == 'size' and t != 'l':
            self.out('(%s).size' % t, len(vals))
        else:
            self.out('sum#(%s) + 1' % t, s3(vals, k) + 1)

    def two(self):
        k = self.k
        (t, v), (u, w) = self.src(), self.src()
        self.out('both#(%s, %s)' % (t, u), s3(v, k) * 31 + s3(w[::-1], k))

    def gen(self):
        t, vals = self.src()
        n = self.fresh('g')
        self.emit('var %s = 0' % n, 'for y in each#(%s)' % t,
                  '  %s = %s * 2 + y' % (n, n))
        s = 0
        for i, v in enumerate(vals):
            s = s * 2 + self.k.key(v) + i
        self.out(n, s)

    def par(self):
        k = self.k
        (t, v), (u, w) = self.src(names='ab'), self.src(names='ab')
        x, y = self.fresh('x'), self.fresh('y')
        # The slices are made before the branches: a branch that takes
        # a part of an array itself uses the array, and two may not.
        # A whole array is lent as a part too, since `&a` is a borrow
        # of the array and no slice.
        h, g = self.fresh('h'), self.fresh('h')
        self.emit('let %s = %s' % (h, t if '[' in t else t + '[0..]'),
                  'let %s = %s' % (g, u if '[' in u else u + '[0..]'))
        self.emit('par', '  %s = sum#(%s)' % (x, h), '  %s = rec#(%s)' % (y, g))
        self.out('%s} {%s' % (x, y), '%d %d' % (s3(v, k), rec(w, k)))

    def named_read(self):
        k, r = self.k, self.r
        got = self.src()
        t, vals = got
        if t == 'l':
            t = '&l'
        h = self.fresh('h')
        self.emit('let %s = %s' % (h, t))
        for _ in range(r.randint(1, 3)):
            c = r.random()
            if c < .3:
                self.out('sum#(%s)' % h, s3(vals, k))
            elif c < .6:
                pt, lo, hi = self.bounds(len(vals))
                self.out('rec#(&%s[%s])' % (h, pt), rec(vals[lo:hi], k))
            elif c < .8 and vals:
                i = r.randrange(len(vals))
                self.out('key#(%s[%d]) + %s.size' % (h, i, h),
                         k.key(vals[i]) + len(vals))
            else:
                # another slice that reads stands beside it
                u, w = self.src()
                self.out('both#(%s, %s)' % (h, u),
                         s3(vals, k) * 31 + s3(w[::-1], k))

    # ---- what stores
    def bump_all(self):
        t, x, lo, hi = self.dst()
        d = self.r.randint(0, 5)
        self.emit('bumpAll#(!%s, %d)' % (t, d))
        for i in range(lo, hi):
            self.c[x][i] = self.k.bump(self.c[x][i], d + i - lo)

    def generic(self):
        t, x, lo, hi = self.dst()
        self.emit('storeG(!%s, bumpOne#)' % t)
        for i in range(lo, hi):
            self.c[x][i] = self.k.bump(self.c[x][i], 1 + i - lo)

    def add_vals(self, x, lo, hi, vals):
        for i in range(lo, hi):
            self.c[x][i] = self.k.bump(self.c[x][i],
                                       self.k.key(vals[i - lo]) % 7)

    def add_to(self):
        r = self.r
        x = r.choice('ab')
        n = len(self.c[x])
        if r.random() < .5 and n >= 2:
            # two parts of one array, which their bounds keep apart
            m = r.randint(1, n // 2)
            lo = r.randint(0, n - 2 * m)
            k2 = r.randint(lo + m, n - m)
            hi = r.randint(k2 + m, n)
            if r.random() < .5:
                self.emit('addTo#(!%s[%s], &%s[%s])' % (
                    x, self.part_text(lo, lo + m, n),
                    x, self.part_text(k2, hi, n)))
                self.add_vals(x, lo, lo + m, list(self.c[x][k2:hi]))
            else:
                # the part that stores is the later one
                lo2 = r.randint(0, k2 - m)
                self.emit('addTo#(!%s[%d..%d], &%s[%d..%d])' % (
                    x, k2, k2 + m, x, lo2, lo2 + m))
                self.add_vals(x, k2, k2 + m, list(self.c[x][lo2:lo2 + m]))
            return
        y = 'b' if x == 'a' else 'a'
        got = self.src(names=y + 'l', least=1)
        if got is None:
            return
        u, vals = got
        m = r.randint(0, min(n, len(vals)))
        lo = r.randint(0, n - m)
        self.emit('addTo#(!%s[%d..%d], %s)' % (x, lo, lo + m, u))
        self.add_vals(x, lo, lo + m, vals)

    def halves(self):
        r = self.r
        t, x, lo, hi = self.dst()
        k = r.randint(0, (hi - lo) // 2)
        self.emit('halves#(!%s, %d)' % (t, k))
        self.add_vals(x, lo, lo + k, list(self.c[x][lo + k:hi]))

    def fill(self):
        t, x, lo, hi = self.dst()
        v = self.k.mk(self.r.randint(0, 40))
        self.emit('%s.fill(%s)' % (m(t), self.mk_text(v)))
        for i in range(lo, hi):
            self.c[x][i] = v

    def copy(self):
        r = self.r
        t, x, lo, hi = self.dst()
        y = 'b' if x == 'a' else 'a'
        got = self.src(names='ab' if x == 'l' else y + 'l')
        u, vals = got
        if len(vals) > hi - lo:
            self.emit('let _ = expectBug { %s.copyFrom(%s) }' % (m(t), u))
            return
        self.emit('%s.copyFrom(%s)' % (m(t), u))
        self.c[x][lo:lo + len(vals)] = vals

    def swap(self):
        r = self.r
        got = self.dst(least=1)
        if got is None:
            return
        t, x, lo, hi = got
        if r.random() < .5:
            i, j = r.randrange(hi - lo), r.randrange(hi - lo)
            self.emit('%s.swapAt(%d, %d)' % (m(t), i, j))
            c = self.c[x]
            c[lo + i], c[lo + j] = c[lo + j], c[lo + i]
        else:
            self.emit('rev#(!%s)' % t)
            self.c[x][lo:hi] = self.c[x][lo:hi][::-1]

    def sort(self):
        r = self.r
        t, x, lo, hi = self.dst()
        if r.random() < .3:
            self.emit('%s.sort(order: Descending, less: less#)' % m(t))
            # stable: equal items keep their order
            self.c[x][lo:hi] = sorted(self.c[x][lo:hi],
                                      key=lambda v: -(self.k.key(v) // 4))
        else:
            self.emit('%s.sort(less: less#)' % m(t))
            self.c[x][lo:hi] = sorted(self.c[x][lo:hi],
                                      key=lambda v: self.k.key(v) // 4)

    def named_store(self):
        k, r = self.k, self.r
        t, x, lo, hi = self.dst()
        w = self.fresh('w')
        if t == x:
            # a whole array has no `!` of its own
            t = x + '[0..]'
        self.emit('let %s = !%s' % (w, t))
        c, n = self.c[x], hi - lo
        for _ in range(r.randint(1, 4)):
            p = r.random()
            if p < .2 and n:
                i = r.randrange(n)
                v = k.mk(r.randint(0, 40))
                self.emit('%s[%d] = %s' % (w, i, self.mk_text(v)))
                c[lo + i] = v
            elif p < .4 and n:
                i, d = r.randrange(n), r.randint(0, 5)
                self.emit('bump#(!%s[%d], %d)' % (w, i, d))
                c[lo + i] = k.bump(c[lo + i], d)
            elif p < .55:
                d = r.randint(0, 5)
                self.emit('bumpAll#(!%s, %d)' % (w, d))
                for i in range(lo, hi):
                    c[i] = k.bump(c[i], d + i - lo)
            elif p < .7:
                pt, l2, h2 = self.bounds(n)
                d = r.randint(0, 5)
                self.emit('bumpAll#(!%s[%s], %d)' % (w, pt, d))
                for i in range(lo + l2, lo + h2):
                    c[i] = k.bump(c[i], d + i - lo - l2)
            elif p < .8:
                self.out('sum#(%s)' % w, s3(c[lo:hi], k))
            elif p < .9:
                pt, l2, h2 = self.bounds(n)
                self.out('rec#(&%s[%s])' % (w, pt),
                         rec(c[lo + l2:lo + h2], k))
            elif n and k.field:
                i, d = r.randrange(n), r.randint(0, 5)
                self.emit('%s[%d]%s' % (w, i, k.field[0] % d))
                c[lo + i] = k.field[1](c[lo + i], d)
            else:
                kk = r.randint(0, n // 2)
                self.emit('halves#(!%s, %d)' % (w, kk))
                self.add_vals(x, lo, lo + kk, list(c[lo + kk:hi]))

    def split(self):
        k, r = self.k, self.r
        t, x, lo, hi = self.dst()
        at = r.randint(0, hi - lo)
        p, q = self.fresh('p'), self.fresh('q')
        self.emit('let (%s, %s) = %s.split(at: %d)' % (p, q, t, at))
        c, mid = self.c[x], lo + at
        for _ in range(r.randint(1, 3)):
            z = r.random()
            if z < .3:
                d = r.randint(0, 5)
                self.emit('bumpAll#(!%s, %d)' % (p, d))
                for i in range(lo, mid):
                    c[i] = k.bump(c[i], d + i - lo)
            elif z < .5:
                v = k.mk(r.randint(0, 40))
                self.emit('%s.fill(%s)' % (q, self.mk_text(v)))
                for i in range(mid, hi):
                    c[i] = v
            elif z < .7 and hi - mid >= mid - lo:
                self.emit('addTo#(!%s, %s)' % (p, q))
                self.add_vals(x, lo, mid, list(c[mid:hi]))
            elif z < .85 and mid - lo >= hi - mid:
                self.emit('addTo#(!%s, %s)' % (q, p))
                self.add_vals(x, mid, hi, list(c[lo:mid]))
            else:
                self.out('both#(%s, %s)' % (p, q),
                         s3(c[lo:mid], k) * 31 + s3(c[mid:hi][::-1], k))

    def item(self):
        k, r = self.k, self.r
        x = r.choice('abl')
        c = self.c[x]
        if not c:
            return
        i, d = r.randrange(len(c)), r.randint(0, 5)
        z = r.random()
        if z < .35:
            v = k.mk(r.randint(0, 40))
            self.emit('%s[%d] = %s' % (x, i, self.mk_text(v)))
            c[i] = v
        elif z < .7 or not k.field:
            self.emit('bump#(!%s[%d], %d)' % (x, i, d))
            c[i] = k.bump(c[i], d)
        else:
            self.emit('%s[%d]%s' % (x, i, k.field[0] % d))
            c[i] = k.field[1](c[i], d)

    def list_op(self):
        k, r = self.k, self.r
        c = self.c['l']
        if len(c) < 7 and r.random() < .6:
            v = k.mk(r.randint(0, 40))
            self.emit('l .= push(%s)' % self.mk_text(v))
            c.append(v)
        elif k.lends and c:
            # a part read before the list changes
            pt, lo, hi = self.bounds(len(c))
            n = self.fresh('n')
            self.emit('let %s = sum#(&l[%s])' % (n, pt))
            was = s3(c[lo:hi], k)
            i = r.randrange(len(c))
            self.emit('bump#(!l[%d], 2)' % i)
            c[i] = k.bump(c[i], 2)
            self.out(n, was)

    def bug(self):
        x = self.r.choice('ab')
        n = len(self.c[x])
        lo = self.r.randint(0, n)
        self.emit('let _ = expectBug { let _ = sum#(&%s[%d..%d]) }' % (
            x, lo, n + self.r.randint(1, 3)))


def program(seeds):
    out = [HEAD.rstrip()]
    want = {}
    for k in KINDS:
        out.append((k.decl + OVER).replace('#', k.name)
                   .replace('$T', k.ty).rstrip())
    for s in seeds:
        u = Unit(s)
        out.append('fn run%d() =' % s)
        out += ['  ' + x.replace('#', u.n) for x in u.body]
        want[s] = u.want
    out.append('fn main() =')
    for s in seeds:
        out += ['  print("# %d")' % s, '  run%d()' % s]
    return '\n'.join(out) + '\n', want


def parts(text):
    """The lines of each unit, by its seed."""
    got, cur = {}, None
    for ln in text.split('\n'):
        if ln.startswith('# ') and ln[2:].isdigit():
            cur = int(ln[2:])
            got[cur] = []
        elif cur is not None:
            got[cur].append(ln)
    for v in got.values():
        while v and v[-1] == '':
            v.pop()
    return got


def first_diff(a, b):
    for i, (x, y) in enumerate(zip(a, b)):
        if x != y:
            return 'line %d: %r, right is %r' % (i + 1, x, y)
    return '%d lines, right is %d' % (len(a), len(b))


def batch(job):
    """The faults of the units of some seeds, a line for each."""
    seeds, tmp, wrap, args, evals, prog = job
    with tempfile.TemporaryDirectory(dir=tmp) as d:
        src, exe = os.path.join(d, 'units.sndl'), os.path.join(d, 'units')
        text, want = prog(seeds)
        with open(src, 'w') as f:
            f.write(text)
        b = sh([SNDL, 'build'] + args + ['-o', exe, src],
               {'SNDL_OUT': os.path.join(d, 'out')}, 300)
        if b[0] != 0:
            if len(seeds) > 1:
                h = len(seeds) // 2
                return batch((seeds[:h],) + job[1:]) \
                    + batch((seeds[h:],) + job[1:])
            return ['%d: no build: %s' % (seeds[0], (b[1] + b[2])[:400])]
        ev = sh([EVAL, 'run', src], timeout=300) if evals else None
        run = sh(wrap + [exe], {'SNDL_POISON': '1'}, 120)
        live = sh(wrap + [exe], {'SNDL_LIVE': '1'}, 120)
    bad = []
    sides = [('native', run)] + ([('interpreter', ev)] if evals else [])
    for side, got in sides:
        g = parts(got[1])
        bad += ['%d: %s: %s' % (s, side, first_diff(g[s], want[s]))
                for s in seeds if s in g and g[s] != want[s]
                and (got[0] == 0 or s != max(g))]
        if got[0] != 0:
            bad.append('%d: %s ends with %s: %s' % (
                max(g, default=seeds[0]), side, got[0], tail(got[2], got[0])))
    m = re.search(r'live objects: (-?\d+)', live[2])
    if live[0] == 0 and (m is None or m.group(1) != '0'):
        if len(seeds) > 1:
            h = len(seeds) // 2
            return bad + [x for x in batch((seeds[:h],) + job[1:])
                          + batch((seeds[h:],) + job[1:]) if 'leak' in x]
        bad.append('%d: leak: %s objects' % (
            seeds[0], m.group(1) if m else 'no count of'))
    return bad


def main(prog=program, what='units'):
    p = argparse.ArgumentParser(
        description=sys.modules['__main__'].__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--seed', type=int, default=1)
    p.add_argument('--count', type=int, default=400)
    p.add_argument('--batch', type=int, default=20)
    p.add_argument('--jobs', type=int, default=os.cpu_count())
    p.add_argument('--quick', action='store_true',
                   help='leaves the interpreter out')
    p.add_argument('--target', help='build for it, such as linux-arm64')
    p.add_argument('--wrap', default='',
                   help='what runs a program, such as qemu-aarch64')
    p.add_argument('--show', type=int, help='prints the program of a seed')
    a = p.parse_args()
    if a.show is not None:
        text, want = prog([a.show])
        print(text, end='')
        print('// prints:')
        for ln in want[a.show]:
            print('//   ' + ln)
        return
    tmp = os.path.join(ROOT, 'out/gen/tmp')
    os.makedirs(tmp, exist_ok=True)
    args = ['--target', a.target] if a.target else []
    seeds = list(range(a.seed, a.seed + a.count))
    jobs = [(seeds[i:i + a.batch], tmp, a.wrap.split(), args, not a.quick,
             prog) for i in range(0, len(seeds), a.batch)]
    n = 0
    with ProcessPoolExecutor(a.jobs) as ex:
        for bad in ex.map(batch, jobs):
            n += len(bad)
            for x in bad:
                print(x, flush=True)
    print('%d %s, %d faults' % (len(seeds), what, n))
    sys.exit(1 if n else 0)


if __name__ == '__main__':
    main()
