#!/usr/bin/env python3
"""Quoted code: the source, the tree and the value of random lambdas.

Each case gives three lambdas over two numbers to a function that takes
a `Code<(Int, Int) -> Int>`. The function prints the source, the tree
as `std/code` shows it, and what the compiled function gives. The
lambdas name a `let` and a `var` of the function around them. The
interpreter, native code and the model here must agree, and a native
program must free every object.

  quoted.py [--seed N] [--count N] [--batch N] [--jobs N] [--show N]
            [--quick]
"""
import argparse
import os
import random
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor

sys.path.insert(0, os.path.dirname(__file__))
from run import EVAL, SNDL, sh, split, tail  # noqa: E402

HEAD = '''\
import std/code { * }

fn add2(x: Int, y: Int): Int = x + y

// the function first, then the code is read again
fn first(c: Code<(Int, Int) -> Int>, a: Int, b: Int) =
  let f = c.call
  let n = f(a, b)
  print("{c.text} | {c.expr} | {n}")

// the code is read, and the function is taken last
fn last(c: Code<(Int, Int) -> Int>, a: Int, b: Int) =
  let e = c.expr
  let s = c.text
  let f = c.call
  print("{s} | {e} | {f(a, b)}")

// the code is passed on while its function is held
fn on(c: Code<(Int, Int) -> Int>, a: Int, b: Int) =
  let f = c.call
  first(c, a, b)
  print("{f(b, a)}")
'''

OPS = {'+': ('add', 3), '-': ('sub', 3), '*': ('mul', 4),
       '<': ('lt', 2), '<=': ('le', 2), '==': ('eq', 2), '!=': ('ne', 2),
       '>': ('gt', 2), '>=': ('ge', 2), 'and': ('And', 1), 'or': ('Or', 0)}


class Case:
    """One function with three quoted lambdas."""

    def __init__(self, seed):
        self.r = random.Random(seed)
        self.k = self.r.randint(-9, 9)
        self.h = self.r.randint(-9, 9)
        self.uses = []
        for _ in range(3):
            e = self.top(3)
            self.uses.append((self.r.choice(['first', 'last', 'on']), e,
                              self.r.randint(-9, 9), self.r.randint(-9, 9)))

    # ---- the expressions: (kind, ...) ----

    def num(self, d):
        r = self.r
        x = r.random()
        if d <= 0 or x < 0.3:
            return r.choice([('lit', r.randint(0, 9)), ('var', 'a'),
                             ('var', 'b'), ('var', 'k'), ('var', 'h')])
        if x < 0.75:
            return ('op', r.choice('+-*'), self.num(d - 1), self.num(d - 1))
        if x < 0.82:
            return ('neg', ('var', r.choice('ab')))
        return ('call', r.choice(['add2', 'min', 'max']),
                self.num(d - 1), self.num(d - 1))

    def test(self, d):
        r = self.r
        if d <= 0 or r.random() < 0.6:
            return ('op', r.choice(['<', '<=', '==', '!=', '>', '>=']),
                    self.num(1), self.num(1))
        return ('op', r.choice(['and', 'or']), self.test(d - 1),
                self.test(d - 1))

    def top(self, d):
        if self.r.random() < 0.3:
            return ('if', self.test(2), self.num(d - 1), self.num(d - 1))
        return self.num(d)

    # ---- the source ----

    def text(self, e, above=-1, right=False):
        k = e[0]
        if k == 'lit':
            return str(e[1])
        if k == 'var':
            return e[1]
        if k == 'neg':
            return '-' + e[1][1]
        if k == 'call':
            return '%s(%s, %s)' % (e[1], self.text(e[2]), self.text(e[3]))
        if k == 'if':
            return 'if %s then %s else %s' % (
                self.text(e[1]), self.text(e[2]), self.text(e[3]))
        p = OPS[e[1]][1]
        s = '%s %s %s' % (self.text(e[2], p), e[1], self.text(e[3], p, True))
        # a comparison does not chain, and the right side of
        # an operator of the same level has brackets
        if p < above or p == above and (right or p == 2):
            return '(' + s + ')'
        return s

    # ---- the tree, as `Show<Expr>` writes it ----

    def tree(self, e, ids):
        k = e[0]
        if k == 'lit':
            return 'Lit(%d)' % e[1]
        if k == 'var':
            n = e[1]
            if n not in ids:
                ids[n] = len(ids)
            kind = {'a': 'Local', 'b': 'Local', 'k': 'Outside',
                    'h': 'Held'}[n]
            return '%s(%s#%d)' % (kind, n, ids[n])
        if k == 'neg':
            return 'Call(neg, %s)' % self.tree(e[1], ids)
        if k == 'call':
            return 'Call(%s, %s, %s)' % (
                e[1], self.tree(e[2], ids), self.tree(e[3], ids))
        if k == 'if':
            return 'If(%s, %s, %s)' % tuple(
                self.tree(x, ids) for x in e[1:])
        name = OPS[e[1]][0]
        a, b = self.tree(e[2], ids), self.tree(e[3], ids)
        if name in ('And', 'Or'):
            return '%s(%s, %s)' % (name, a, b)
        return 'Call(%s, %s, %s)' % (name, a, b)

    # ---- the value ----

    def value(self, e, env):
        k = e[0]
        if k == 'lit':
            return e[1]
        if k == 'var':
            return env[e[1]]
        if k == 'neg':
            return -self.value(e[1], env)
        if k == 'call':
            x, y = self.value(e[2], env), self.value(e[3], env)
            return {'add2': x + y, 'min': min(x, y), 'max': max(x, y)}[e[1]]
        if k == 'if':
            return self.value(e[2] if self.value(e[1], env) else e[3], env)
        x = self.value(e[2], env)
        if e[1] == 'and':
            return x and self.value(e[3], env)
        if e[1] == 'or':
            return x or self.value(e[3], env)
        y = self.value(e[3], env)
        return {'+': x + y, '-': x - y, '*': x * y, '<': x < y,
                '<=': x <= y, '==': x == y, '!=': x != y, '>': x > y,
                '>=': x >= y}[e[1]]

    def make(self, tag):
        """The function of the case, and the lines it must print."""
        body = 'fn c%s() =\n  let k = %d\n  var h = %d\n' % (
            tag, self.k, self.h)
        want = []
        h = self.h
        for how, e, a, b in self.uses:
            src = '(a, b) => ' + self.text(e)
            body += '  %s(%s, %d, %d)\n  h += 1\n' % (how, src, a, b)
            ids = {'a': 0, 'b': 1}
            tree = 'Lambda(params(pBind(a#0), pBind(b#1)), %s)' % (
                self.tree(e, ids))
            env = {'a': a, 'b': b, 'k': self.k, 'h': h}
            want.append('%s | %s | %d' % (src, tree, self.value(e, env)))
            if how == 'on':
                want.append('%d' % self.value(e, dict(env, a=b, b=a)))
            h += 1
        return body, want


def program(cases):
    text, calls, want = HEAD, '', {}
    for tag, c in cases:
        body, want[tag] = c.make(tag)
        text += '\n' + body
        calls += '      "%s" => c%s()\n' % (tag, tag)
    return text + '\nfn main(args: List<Str>) =\n  for a in args\n' \
        '    print("# {a}")\n    match a\n' + calls + '      _ => ()\n', want


def batch(job):
    seeds, native = job
    bad = []
    cases = [(str(s), Case(s)) for s in seeds]
    tags = [t for t, _ in cases]
    with tempfile.TemporaryDirectory() as d:
        path, exe = d + '/quoted.sndl', d + '/quoted'
        text, want = program(cases)
        with open(path, 'w') as f:
            f.write(text)
        sides = {}
        code, out, err = sh([EVAL, 'run', path] + tags, timeout=120)
        sides['interpreter'] = split(out, set(tags))
        if code != 0:
            bad.append((seeds[0], 'interpreter', tail(out + err, code)))
        if native:
            code, out, err = sh([SNDL, 'build', path, '-o', exe], timeout=300,
                                env={'SNDL_OUT': d + '/o'})
            if code != 0:
                bad.append((seeds[0], 'build', tail(out + err, code)))
            else:
                code, out, err = sh([exe] + tags, {
                    'SNDL_POISON': '1', 'SNDL_LIVE': '1'}, timeout=60)
                sides['native'] = split(out, set(tags))
                if code != 0:
                    bad.append((seeds[0], 'native', tail(err, code)))
                elif 'live objects: 0\n' not in err:
                    bad.append((seeds[0], 'live', err.strip()[-150:]))
        for t in tags:
            for name, got in sides.items():
                g = got.get(t, ['nothing'])
                if g != want[t]:
                    for x, w in zip(g + [''] * len(want[t]), want[t]):
                        if x != w:
                            bad.append((t, name, '\n    %s\n  not\n    %s'
                                        % (x[:300], w[:300])))
                            break
    return bad


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--seed', type=int, default=1)
    p.add_argument('--count', type=int, default=400)
    p.add_argument('--batch', type=int, default=25)
    p.add_argument('--jobs', type=int, default=os.cpu_count())
    p.add_argument('--quick', action='store_true',
                   help='only the interpreter')
    p.add_argument('--show', type=int)
    a = p.parse_args()
    if a.show is not None:
        text, want = program([(str(a.show), Case(a.show))])
        print(text + ''.join('// %s\n' % x for x in want[str(a.show)]), end='')
        return
    seeds = list(range(a.seed, a.seed + a.count))
    jobs = [(seeds[i:i + a.batch], not a.quick)
            for i in range(0, len(seeds), a.batch)]
    n = 0
    with ProcessPoolExecutor(a.jobs) as ex:
        for bad in ex.map(batch, jobs):
            for b in bad:
                n += 1
                print("%s: %s: %s" % b, flush=True)
    print('%d cases of quoted code, %d faults' % (len(seeds), n))
    sys.exit(1 if n else 0)


if __name__ == '__main__':
    main()
