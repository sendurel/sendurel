#!/usr/bin/env python3
"""Kinds of values by the operations that store them.

A value is held as a number, as an object, or as two to four words, and a
list, an array or a map holds it in a word, in a box or in line. Which one it
is follows from the type, and every step of the compiler must give the same
answer. So this tries each kind of value with each operation: a kind is a
type such as `F32x8`, alone or in one or two of the forms of FORMS (a tuple, a
record of one field, a generic record, an `Option`, a case). Each operation
stands twice in the program: written for the type, and in generic code.

The program prints what it reads, and Python says what that must be. It runs
with freed memory overwritten, and must leave no object behind.

  held.py [--twice] [--every N] [--kinds TEXT] [--only OP,OP] [--batch N]
          [--jobs N] [--eval] [--show N] [--target T] [--wrap PROGRAM]

With `--twice` the kinds are those of two forms, one in the other. `--every 5`
takes one kind in five, and `--kinds Mask` those with the text in their type.
"""
import argparse
import os
import re
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from run import EVAL, SNDL, sh, tail  # noqa: E402


class Kind:
    """A type: `mk` and `rd` are the code that makes its value number `i`
    and reads the number back, and `val` is what the read gives. `decl` are
    the types it needs."""

    def __init__(self, ty, mk, rd, val, decl=()):
        self.ty, self.mk, self.rd, self.val = ty, mk, rd, val
        self.decl = list(decl)


def splat(t, lane, n):
    return Kind(t, '%s.splat(%s)' % (t, lane),
                'same(whole(%%s[0]), whole(%%s[%d]))' % (n - 1), lambda i: i)


LEAVES = [
    Kind('Int', 'i', '%s', lambda i: i),
    Kind('U8', 'i.wrapU8', '%s.toInt', lambda i: i),
    Kind('F32', 'i.toF32', 'whole(%s)', lambda i: i),
    Kind('Str', '"{i}"', 'number(%s)', lambda i: i),
    Kind('Color', '(if i % 2 == 0 then Red else Blue)',
         '(if %s == Red then 0 else 1)', lambda i: i % 2),
    Kind('Ob', 'ob(i)', '%s.n()', lambda i: i),
    Kind('P2', 'P2(i, i + 1)', 'same(%s.a, %s.b - 1)', lambda i: i),
    Kind('P3', 'P3(i, i.toFloat, true)', 'same(%s.a, whole(%s.b))',
         lambda i: i),
    Kind('P5', 'P5(i, i.toFloat, true, i.toF32, i + 1)',
         'same(%s.a, %s.e - 1)', lambda i: i),
    Kind('P9', 'P9(P2(i, 1), P3(i, 0.5, false), i.wrapU8, i, i, i)',
         'same(%s.p.a, same(%s.q.a, %s.f))', lambda i: i),
    splat('F32x4', 'i.toF32', 4),
    splat('F32x8', 'i.toF32', 8),
    splat('F64x8', 'i.toFloat', 8),
    Kind('Mask<F32, 8>', 'F32x8.splat(i.toF32).gt(F32x8.splat(1.5))',
         '%s.count', lambda i: 8 if i > 1 else 0),
]
HEAD = '''data Color = | Red | Blue
  derives Eq
data P2 = (a: Int, b: Int)
data P3 = (a: Int, b: Float, c: Bool)
data P5 = (a: Int, b: Float, c: Bool, d: F32, e: Int)
data P9 = (p: P2, q: P3, c: U8, d: Int, e: Int, f: Int)
data Gen<T> = (x: T)
data Far<T> = (g: Gen<T>)
data Both<T> = (a: T, b: T)
data More<T> = (a: T, n: Int, s: Str)
data Cell<T> = | Full(x: T, n: Int) | Bare(x: T) | Empty
data Held<T> = (n: Int, xs: List<T>, ys: Array<T>)

codata Ob =
  .n(): Int
fn ob(i: Int): Ob =
  .n() => i

fn whole(x: F32): Int = x.toFloat.truncate orelse -9
fn whole(x: Float): Int = x.truncate orelse -9
fn number(s: Str): Int = s.parseInt orelse -8
// Both halves of a value have to say the same.
fn same(a: Int, b: Int): Int = if a == b then a else -99
fn gSet<T>(xs: ![T], i: Int, x: T) =
  xs[i] = x
fn gAt<T>(xs: &[T], i: Int): T = xs[i]
fn gIn<T>(p: !T, x: T): T =
  let old = p
  p = x
  old
fn arr<T>(xs: List<T>): Array<T> = [..xs]
fn say(what: Str, xs: List<Int>) =
  print(what + xs.map(x => " {x}").join(""))

'''


def one(k, n):
    t = 'One%d' % n
    return Kind(t, '%s(%s)' % (t, k.mk), rd_of(k, '%s.v'), k.val,
                k.decl + ['data %s = (v: %s)' % (t, k.ty)])


def rd_of(k, at):
    """The code that reads a part of `%s`."""
    return k.rd.replace('%s', at)


def read(k, v):
    return k.rd.replace('%s', v)


def sums(k, parts):
    return ' + '.join(rd_of(k, p) for p in parts)


NONE = 3        # every fourth value is a `None` or the last case


FORMS = {
    'item': lambda k, n: Kind('(%s, Int)' % k.ty, '(%s, i)' % k.mk,
                              '(%s + %%s.1)' % rd_of(k, '%s.0'),
                              lambda i: k.val(i) + i, k.decl),
    'text': lambda k, n: Kind('(Str, %s)' % k.ty, '("{i}", %s)' % k.mk,
                              '(number(%%s.0) + %s)' % rd_of(k, '%s.1'),
                              lambda i: k.val(i) + i, k.decl),
    'three': lambda k, n: Kind('(Int, %s, Int)' % k.ty,
                               '(i, %s, 7)' % k.mk,
                               '(%s + %%s.2)' % rd_of(k, '%s.1'),
                               lambda i: k.val(i) + 7, k.decl),
    'one': one,
    'rec': lambda k, n: Kind('Rec%d' % n, 'Rec%d(i, %s)' % (n, k.mk),
                             '(%%s.n + %s)' % rd_of(k, '%s.v'),
                             lambda i: i + k.val(i), k.decl
                             + ['data Rec%d = (n: Int, v: %s)' % (n, k.ty)]),
    'gen': lambda k, n: Kind('Gen<%s>' % k.ty, 'Gen(%s)' % k.mk,
                             rd_of(k, '%s.x'), k.val, k.decl),
    'far': lambda k, n: Kind('Far<%s>' % k.ty, 'Far(Gen(%s))' % k.mk,
                             rd_of(k, '%s.g.x'), k.val, k.decl),
    'both': lambda k, n: Kind('Both<%s>' % k.ty,
                              'Both(%s, %s)' % (k.mk, k.mk),
                              '(%s)' % sums(k, ['%s.a', '%s.b']),
                              lambda i: 2 * k.val(i), k.decl),
    'more': lambda k, n: Kind('More<%s>' % k.ty, 'More(%s, i, "{i}")' % k.mk,
                              '(%s + number(%%s.s))' % rd_of(k, '%s.a'),
                              lambda i: k.val(i) + i, k.decl),
    'option': lambda k, n: Kind(
        'Option<%s>' % k.ty,
        '(if i %% 4 == %d then None else Some(%s))' % (NONE, k.mk),
        '(if %%s is Some(o%d) then %s else -3)' % (n, rd_of(k, 'o%d' % n)),
        lambda i: -3 if i % 4 == NONE else k.val(i), k.decl),
    'cell': lambda k, n: Kind(
        'Cell<%s>' % k.ty,
        '(if i %% 4 == %d then Empty else if i %% 4 == 1 then Bare(%s)'
        ' else Full(%s, i))' % (NONE, k.mk, k.mk),
        '(if %%s is Full(f%d, m%d) then %s + m%d'
        ' else if %%s is Bare(b%d) then %s else -3)' % (
            n, n, rd_of(k, 'f%d' % n), n, n, rd_of(k, 'b%d' % n)),
        lambda i: -3 if i % 4 == NONE else k.val(i) if i % 4 == 1
        else k.val(i) + i, k.decl),
}

# An operation: its name, the code, and the numbers of the values it reads in
# the end. The code is the body of a function that gives a `List<T>`, and
# `five` stands for a list of the values 0 to 4. A list of Python that is
# made by a function gets the kind, for an order that follows what is read.
def swapped(xs, i, j):
    xs = list(xs)
    xs[i], xs[j] = xs[j], xs[i]
    return xs


OPS = [
    ('literal', 'let xs = [mk(3), mk(1), mk(2)]\nxs', [3, 1, 2]),
    ('index', 'let xs = five\n[xs[4], xs[0], gAt(arr(xs), 2)]', [4, 0, 2]),
    ('put', 'var xs = five\nxs[0] = xs[3]\nxs[1] = mk(9)\nxs',
     [3, 9, 2, 3, 4]),
    ('putShared', 'var xs = five\nlet old = xs\nxs[0] = xs[3]\nold + xs',
     [0, 1, 2, 3, 4, 3, 1, 2, 3, 4]),
    ('putGeneric', 'var xs = arr(five)\ngSet(!xs, 2, xs[1])\nxs.toList',
     [0, 1, 1, 3, 4]),
    ('with', 'let xs = five\nlet ys = xs with [0: xs[1], 4: mk(7)]\nxs + ys',
     [0, 1, 2, 3, 4, 1, 1, 2, 3, 7]),
    ('push', 'var xs: List<T> = []\nfor i in 0..20\n  xs .= push(mk(i))\nxs',
     list(range(20))),
    ('pop', 'var xs = five\nlet x = xs.pop() orelse mk(8)\n'
     'let y = xs.popLast() orelse mk(8)\n[x, y] + xs', None),
    ('takeDrop', 'let xs = five\nxs.take(2) + xs.drop(3) + xs[1..3]',
     [0, 1, 3, 4, 1, 2]),
    ('reverse', 'five.reverse', [4, 3, 2, 1, 0]),
    ('filter', 'five.filter(x => rd(x) != rd(mk(1)))',
     lambda k: [i for i in range(5) if k.val(i) != k.val(1)]),
    ('swapAt', 'var xs = five\nxs.swapAt(0, 3)\nxs.swapAt(2, 2)\nxs',
     [3, 1, 2, 0, 4]),
    ('sortBy', '[mk(4), mk(2), mk(5), mk(0), mk(1)].sortBy(x => rd(x))',
     lambda k: sorted([4, 2, 5, 0, 1], key=k.val)),
    ('sortLong', '(0..40).toList.map(i => mk(i * 7 % 40))'
     '.sortBy(x => rd(x))',
     lambda k: sorted([i * 7 % 40 for i in range(40)], key=k.val)),
    ('insertRemove', 'let xs = five\nxs.insertAt(1, mk(9)) + xs.removeAt(2)',
     [0, 9, 1, 2, 3, 4, 0, 1, 3, 4]),
    ('zip', 'let xs = five\nlet ps = xs.zip(xs.reverse)\n'
     '[ps[0].1, ps[1].0] + ps.map(p => p.1)', [4, 1, 4, 3, 2, 1, 0]),
    ('chunks', 'let cs = five.chunks(2)\n'
     'cs[2] + cs[0] + cs.flatten + five.windows(3)[1]',
     [4, 0, 1, 0, 1, 2, 3, 4, 1, 2, 3]),
    ('repeat', 'var xs = List.repeat(mk(2), 3)\nxs[1] = mk(6)\nxs', [2, 6, 2]),
    ('last', 'let xs = five\nlet a = xs.last orelse mk(9)\n'
     'let b = xs.at(7) orelse mk(5)\nlet c = xs.at(1) orelse mk(5)\n'
     '[a, b, c]', [4, 5, 1]),
    ('fold', 'five.fold([mk(6)], (acc, x) => acc.push(x))',
     [6, 0, 1, 2, 3, 4]),
    ('groupBy', 'let m = five.groupBy(x => rd(x) % 2)\n'
     '(m.get(0) orelse []) + (m.get(1) orelse [])',
     lambda k: [i for i in range(5) if k.val(i) % 2 == 0]
     + [i for i in range(5) if k.val(i) % 2 == 1]),
    ('loop', 'let xs = five\nvar last = xs[0]\nvar out: List<T> = []\n'
     'for x in xs\n  out .= push(last)\n  last = x\nout.push(last)',
     [0, 0, 1, 2, 3, 4]),
    ('nested', 'var xs = [five, [mk(7)], five]\nxs[0][1] = xs[1][0]\n'
     'xs[1] = xs[2].take(1)\nxs.swapAt(0, 1)\nxs.flatten',
     [0, 0, 7, 2, 3, 4, 0, 1, 2, 3, 4]),
    ('place', 'var xs = five\nlet old = gIn(!xs[2], xs[0])\nxs.push(old)',
     [0, 1, 0, 3, 4, 2]),
    ('array', 'var a = Array<T>(4, fill: mk(2))\na[0] = mk(5)\n'
     'a[3] = a[0]\n[a[0], a[1], a[2], a[3]]', [5, 2, 2, 5]),
    ('arraySwap', 'var a = arr(five)\na.swapAt(1, 4)\na[0] = a[1]\n'
     'let old = gIn(!a[2], a[4])\na.toList.push(old)', [4, 4, 1, 3, 1, 2]),
    ('arraySort', 'var a = arr(five)\na.sort(less: (x, y) => '
     'rd(x) < rd(y))\na.toList',
     lambda k: sorted(range(5), key=k.val)),
    ('arrayFill', 'var a = arr(five)\na.fill(mk(3))\n'
     'var b = arr(five)\nb.copyFrom(a)\nb[1] = mk(8)\n'
     'a.toList + b.toList', [3] * 5 + [3, 8, 3, 3, 3]),
    ('arrayEach', 'var a = arr(five)\nvar out: List<T> = []\n'
     'for x in a[1..4]\n  out .= push(x)\nout + a.toList',
     [1, 2, 3, 0, 1, 2, 3, 4]),
    ('held', 'var h = Held(1, five, arr(five))\nh.xs[1] = h.ys[2]\n'
     'h.ys[0] = h.xs[4]\nh.xs.swapAt(0, 4)\nh.xs + h.ys.toList',
     [4, 2, 2, 3, 0, 4, 1, 2, 3, 4]),
    ('map', 'var m: Map<Int, T> = [:]\nfor i in 0..5\n'
     '  m = m with [i: mk(i)]\nlet old = m\nm[2] = m[4]\nm .= remove(0)\n'
     'm.values + old.values + [m.get(9) orelse mk(6), m[1]]',
     [1, 4, 3, 4, 0, 1, 2, 3, 4, 6, 1]),
    ('mapLarge', 'var m: Map<Int, T> = [:]\nfor i in 0..90\n'
     '  m = m with [i: mk(i)]\nm[70] = m[3]\nfor i in 5..85\n'
     '  m .= remove(i)\nm.values', [0, 1, 2, 3, 4, 85, 86, 87, 88, 89]),
    ('mapPlace', 'var m = ["a": mk(1), "b": mk(2)]\n'
     'let old = gIn(!m["a"], m["b"])\n'
     'm .= update("b", mk(0), x => if rd(x) == -77 then x else mk(5))\n'
     'm.values.push(old)', None),
    ('mapValues', 'let m = ["a": mk(1), "b": mk(2)]\n'
     'let n = m.mapValues(x => (x, 3))\nvar out: List<T> = []\n'
     'for (k, v) in n\n  out .= push(v.0)\n'
     'let (_, l) = m.last orelse ("", mk(7))\nout.push(l)', [1, 2, 2]),
    ('option', 'let a = Some(mk(4))\nlet b: Option<T> = None\n'
     'var o = [a, b, Some(mk(2))]\no[1] = o[0]\no.swapAt(0, 2)\n'
     'o.map(x => x.get orelse mk(9))', [2, 4, 4]),
    ('closure', 'let xs = five\nvar x = xs[1]\nlet f = (i: Int) => xs[i]\n'
     'let g = () =>\n  let y = x\n  y\nlet z = g()\nx = f(3)\n[z, x, f(0)]',
     [1, 3, 0]),
    ('pair', 'var p = (mk(1), mk(2))\np = (p.1, p.0)\nvar q = Both(p.0, p.1)\n'
     'q.a = mk(6)\nlet r = q with (b: q.a)\n[p.0, p.1, q.b, r.b]',
     [2, 1, 1, 6]),
    ('wrapped', 'var g = [Gen(mk(1)), Gen(mk(2)), Gen(mk(3))]\ng[0] = g[2]\n'
     'g.swapAt(1, 2)\nlet h = g with [0: Gen(mk(8))]\n'
     '(g + h).sortBy(x => -rd(x.x)).map(x => x.x)',
     lambda k: sorted([3, 3, 2, 8, 3, 2], key=lambda i: -k.val(i))),
]


def expect(name, want, k):
    if callable(want):
        want = want(k)
    return ' '.join(str(k.val(i)) for i in want)


# the two whose numbers are longer to say
OPS = [(n, c, {'pop': [0, 4, 1, 2, 3], 'mapPlace': [2, 5, 1]}.get(n, w))
       for n, c, w in OPS]


def kinds(a):
    out, n = [], 0
    for k in LEAVES:
        if not a.twice:
            out.append(k)
        for f in FORMS.values():
            n += 1
            x = f(k, n)
            if not a.twice:
                out.append(x)
                continue
            for g in FORMS.values():
                n += 1
                out.append(g(x, n))
    return [k for k in out if a.kinds in k.ty][a.first::a.every]


def body(code, t, mk, rd):
    code = code.replace('five', '(0..5).toList.map(i => mk(i))')
    code = re.sub(r'\bT\b', lambda _: t, code)
    code = re.sub(r'\bmk\(', lambda _: mk + '(', code)
    code = re.sub(r'\brd\(', lambda _: rd + '(', code)
    return ''.join('  %s\n' % x for x in code.split('\n'))


def program(ks, ops):
    """The program of some kinds, and the lines it prints."""
    decls, out, main, want = [], [], [], []
    for name, code, _ in ops:
        out.append('fn g_%s<T>(mk: Int -> T, rd: T -> Int): List<T> =\n%s'
                   % (name, body(code, 'T', 'mk', 'rd')))
    for j, k in enumerate(ks):
        decls += [d for d in k.decl if d not in decls]
        out.append('fn mk%d(i: Int): %s = %s\nfn rd%d(x: %s): Int = %s\n'
                   % (j, k.ty, k.mk, j, k.ty, read(k, 'x')))
        for name, code, w in ops:
            out.append('fn f%d_%s(): List<%s> =\n%s' % (
                j, name, k.ty, body(code, k.ty, 'mk%d' % j, 'rd%d' % j)))
            call = ['f%d_%s()' % (j, name),
                    'g_%s(x => mk%d(x), x => rd%d(x))' % (name, j, j)]
            for c, where in zip(call, ['', ' generic']):
                main.append('  say("%d %s%s:", %s.map(x => rd%d(x)))'
                            % (j, name, where, c, j))
                want.append('%d %s%s: %s' % (j, name, where,
                                             expect(name, w, k)))
    return '%s\n%s\n%s\nfn main() =\n%s\n' % (
        HEAD, '\n'.join(decls), '\n'.join(out), '\n'.join(main)), want


def batch(job):
    ks, ops, a = job
    bad = []
    text, want = program(ks, ops)
    names = ', '.join(k.ty for k in ks)
    with tempfile.TemporaryDirectory() as d:
        path, exe = d + '/held.sndl', d + '/held'
        with open(path, 'w') as f:
            f.write(text)
        runs = {}
        if a.eval:
            code, out, err = sh([EVAL, 'run', path], timeout=600)
            runs['interpreter'] = (out, err, code)
        target = ['--target', a.target] if a.target else []
        code, out, err = sh([SNDL, 'build'] + target + ['-o', exe, path],
                            timeout=600, env={'SNDL_OUT': d + '/o'})
        if code != 0:
            return ['%s: build: %s' % (names, (out + err)[:1500])]
        code, out, err = sh(a.wrap.split() + [exe], timeout=60, env={
            'SNDL_POISON': '1', 'SNDL_LIVE': '1'})
        runs['native'] = (out, err, code)
        if 'live objects: 0\n' not in err:
            bad.append('%s: not all freed: %s' % (names, tail(err, code)))
        for side, (out, err, code) in runs.items():
            got = out.splitlines()
            for i, w in enumerate(want):
                g = got[i] if i < len(got) else 'nothing, ' + tail(err, code)
                if g != w:
                    bad.append('%s: %s: %s\n  not %s' % (
                        ks[int(w.split()[0])].ty, side, g, w))
                    if i >= len(got):
                        break
    return bad


def main():
    p = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--twice', action='store_true')
    p.add_argument('--every', type=int, default=1)
    p.add_argument('--first', type=int, default=0)
    p.add_argument('--kinds', default='')
    p.add_argument('--only', default='')
    p.add_argument('--batch', type=int, default=4)
    p.add_argument('--jobs', type=int, default=os.cpu_count())
    p.add_argument('--eval', action='store_true')
    p.add_argument('--target')
    p.add_argument('--wrap', default='')
    p.add_argument('--show', type=int, help='prints the program of a batch')
    a = p.parse_args()
    only = [x for x in a.only.split(',') if x]
    ops = [x for x in OPS if not only or x[0] in only]
    ks = kinds(a)
    jobs = [(ks[i:i + a.batch], ops) for i in range(0, len(ks), a.batch)]
    if a.show is not None:
        text, want = program(*jobs[a.show])
        print(text + ''.join('// %s\n' % w for w in want), end='')
        return
    n = 0
    with ThreadPoolExecutor(a.jobs) as ex:
        for bad in ex.map(batch, [(j[0], j[1], a) for j in jobs]):
            for b in bad:
                n += 1
                print(b, flush=True)
    print('%d kinds, %d operations, %d faults' % (len(ks), len(ops), n))
    sys.exit(1 if n else 0)


if __name__ == '__main__':
    main()
