#!/usr/bin/env python3
"""Tries resources that patterns, blocks and guards take over.

A program has functions that open resources, alone and in options,
records, cases, tuples and lists. They bind them with `use`, match
them, with guards, alternatives and `as`, take a field, move them in
`par`, `race`, `supervise`, `scope` and loops, and leave by an exit, a
bug, `return`, `break` and `continue`.

Each resource counts its opening and its close. Each function runs for
many seeds, and after a run every resource that was opened is closed
once. Anything else is a fault.

The functions follow the rules of docs/spec/21-resources.md, so a
message of the checker is a fault too. With `--change` each function
gets a small random change. Then a message is a right answer, and a
function that is accepted still closes each resource once.

  python3 tools/generated/patterns.py --seed 1 --count 20
  python3 tools/generated/patterns.py --change --count 20
  python3 tools/generated/patterns.py --show 7

SNDL names the tool, out/gen/sndl when it is not set.
"""
import argparse
import os
import random
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '../..'))

HEAD = '''import std/sync { Atomic, atomic }
import std/time { sleep }

data S = (o: Atomic<Int>, c: Atomic<Int>, i: Atomic<Int>, r: Atomic<Int>)

resource codata Held =
  .id(): Int
  .close()

resource data P = (a: Held, b: Held)
resource data Q = (a: Option<Held>, n: Int)
resource data R = (q: Q, m: Int)
resource data W =
  | A(h: Held)
  | B(h: Held, n: Int)
  | C(a: Held, o: Option<Held>)
  | E
resource data N = (p: P, w: W, n: Int)

fn k(s: S, n: Int): Int =
  let x = s.r.add(1)
  (x * 7919 + x * x % 1009) % 10007 % n

fn held(s: S): Held =
  let i = s.i.add(1)
  let w = if i < 15 then 1 << (4 * i) else 0
  s.o.add(w)
  .id() => i
  .close() =>
    s.c.add(w)

fn wrap(h: Held): Held =
  .id() => h.id() + 1
  .close() => h.close()

fn boom(s: S): Int | fail =
  let x = k(s, 24)
  if x == 0 then exit fail
  if x == 1 then bug("boom")
  if x == 2 then giveWay()
  if x == 3 then sleep(1.ms)
  x

fn oops(s: S): Int =
  if k(s, 12) == 0 then bug("oops")
  1

fn mkH(s: S): Held = held(s)
fn mkO(s: S): Option<Held> = if k(s, 3) > 0 then Some(held(s)) else None
fn mkP(s: S): P = P(held(s), held(s))
fn mkQ(s: S): Q = Q(mkO(s), 1)
fn mkR(s: S): R = R(mkQ(s), 2)
fn mkW(s: S): W =
  let x = k(s, 4)
  if x == 0 then A(held(s))
  else if x == 1 then B(held(s), 3)
  else if x == 2 then C(held(s), mkO(s))
  else E
fn mkT(s: S): (Held, Option<Held>) = (held(s), mkO(s))
fn mkL(s: S): List<Held> =
  let x = k(s, 4)
  if x == 0 then []
  else if x == 1 then [held(s)]
  else if x == 2 then [held(s), held(s)]
  else [held(s), held(s), held(s)]
fn mkN(s: S): N = N(mkP(s), mkW(s), 4)
'''

TYPES = {'H': 'Held', 'O': 'Option<Held>', 'P': 'P', 'Q': 'Q', 'R': 'R',
         'W': 'W', 'T': '(Held, Option<Held>)', 'L': 'List<Held>', 'N': 'N'}
for _t, _n in TYPES.items():
    HEAD += '''fn look%s(x: &%s): Int = 1
fn take%s(x: %s): Int =
  use y = x
  look%s(&y)
''' % (_t, _n, _t, _n, _t)


class Fn:
    """One function: its name, its lines, and how `main` calls it."""

    def __init__(self, n, rnd, others):
        self.name = 'f%d' % n
        self.rnd = rnd
        self.others = others
        self.count = 0
        self.param = rnd.choice(list(TYPES)) if rnd.random() < .4 else ''
        env, lines = [], []
        if self.param:
            lines += self.consume('p', self.param, env, 3, False)
        lines += self.block(env, 3, rnd.randint(2, 4))
        p = ', p: %s' % TYPES[self.param] if self.param else ''
        self.lines = ['fn %s(s: S%s): Int | fail =' % (self.name, p),
                      '  var t = 0'] + ['  ' + x for x in lines] + ['  t']

    def call(self, s='s'):
        return '%s(%s%s)' % (self.name, s,
                             ', mk%s(%s)' % (self.param, s)
                             if self.param else '')

    def new(self, pre='x'):
        self.count += 1
        return '%s%d' % (pre, self.count)

    def one(self, *xs):
        return self.rnd.choice(xs)

    def may(self, p):
        return self.rnd.random() < p

    # ---- patterns ----

    def arms(self, t, d=2):
        """Patterns that cover `t`, each with the names it binds."""
        if t == 'H' or d == 0 or self.may(.2):
            x = self.new()
            return [(x, [(x, t)])]
        sub = self.arms
        if t == 'O':
            return [('Some(%s)' % p, b) for p, b in sub('H', d - 1)] \
                + [('None', [])]
        if t == 'P':
            (p, b), (q, c) = sub('H', 0)[0], sub('H', 0)[0]
            return [(self.one('P(%s, %s)', '(a: %s, b: %s)') % (p, q), b + c)]
        if t == 'Q':
            f = self.one('Q(%s, _)', '(a: %s, ..)', 'Q(%s, ..)')
            return [(f % p, b) for p, b in sub('O', d - 1)]
        if t == 'R':
            return [('R(%s, _)' % p, b) for p, b in sub('Q', d - 1)]
        if t == 'T':
            x = self.new()
            return [('(%s, %s)' % (x, p), [(x, 'H')] + b)
                    for p, b in sub('O', d - 1)]
        if t == 'L':
            x, r = self.new(), self.new()
            out = [('[]', [])]
            if self.may(.3):
                y = self.new()
                out.append(('[%s]' % y, [(y, 'H')]))
            f = self.one('[%s, ..%s]', '%s :: %s', '[..%s, %s]')
            if f[1] == '.':
                return out + [(f % (r, x), [(r, 'L'), (x, 'H')])]
            return out + [(f % (x, r), [(x, 'H'), (r, 'L')])]
        if t == 'W':
            x, y = self.new(), self.new()
            out = [('A(%s) | B(%s, _)' % (x, x), [(x, 'H')])] \
                if self.may(.5) else \
                [('B(%s, _)' % x, [(x, 'H')]), ('A(%s)' % y, [(y, 'H')])]
            for p, b in sub('O', d - 1):
                z = self.new()
                out.append(('C(%s, %s)' % (z, p), [(z, 'H')] + b))
            return out + [('E', [])]
        p, b = sub('P', d - 1)[0]
        out = []
        for q, c in sub('W', d - 1):
            # each arm has its own names
            p2, b2 = p, []
            for x, xt in b:
                y = self.new()
                p2 = re.sub(r'\b%s\b' % x, y, p2)
                b2.append((y, xt))
            if ' | ' in q:
                q = '(%s)' % q
            out.append(('N(%s, %s, _)' % (p2, q), b2 + c))
        return out

    # ---- statements ----

    def read(self, x, t):
        return '%s.id()' % x if t == 'H' and self.may(.7) \
            else 'look%s(&%s)' % (t, x)

    def risk(self, pend):
        if not pend:
            return ['t += boom(s)']
        return ['t += oops(s)']

    def consume(self, x, t, env, d, pend, loop=False):
        """Lines that take `x` over: an owned name has to go."""
        r = self.rnd.random()
        if r < .3 or d <= 0:
            return ['t += take%s(%s)' % (t, x)]
        if r < .5:
            y = self.new('u')
            env.append((y, t))
            return ['use %s = %s' % (y, x)]
        if r < .6 and t == 'H':
            return ['%s.close()' % x]
        if r < .7 and t == 'H':
            return ['t += takeH(wrap(%s))' % x]
        if r < .75 and not pend:
            fs = [f for f in self.others if f.param == t]
            if fs:
                return ['t += %s(s, %s)' % (self.one(*fs).name, x)]
        if t == 'H':
            return ['t += takeH(%s)' % x]
        arms = self.arms(t)
        if any(not b and p not in ('None', '[]', 'E') for p, b in arms):
            # such an arm shows no end of `x` to the checker
            return ['t += take%s(%s)' % (t, x)]
        return self.match(x, t, env, d, pend, False, loop, arms)

    def body(self, binds, env, d, pend, loop):
        """An arm that takes all it binds, then goes on."""
        out, mine = [], list(env)
        binds = list(binds)
        self.rnd.shuffle(binds)
        for i, (x, t) in enumerate(binds):
            rest = pend or i + 1 < len(binds)
            if self.may(.25):
                out += ['t += ' + self.read(x, t)]
            if self.may(.2):
                out += self.risk(True)
            out += self.consume(x, t, mine, d - 1, rest, loop)
        if d > 0 and not pend and self.may(.5):
            out += self.block(mine, d - 1, 1, loop)
        self.gone(env, mine)
        return out or ['t += 1']

    def gone(self, env, mine):
        """What a block took of `env` is gone after it."""
        env[:] = [v for v in env if v in mine]

    def match(self, x, t, env, d, pend, used, loop=False,
              arms=None):
        """A `match` on `x`. `used`: it has a name of a `use`.
        A pattern on `&x` only reads, and one on `x` takes."""
        arms = arms or self.arms(t)
        if used and self.may(.3):
            return self.reads(x, t, env, d, pend, loop, arms)
        out = ['match %s' % x]
        left = list(env)
        cut = self.rnd.randrange(len(arms)) if used and self.may(.25) else 99
        full = []
        for i, (p, b) in enumerate(arms):
            if self.may(.25) and b and b[0][1] == 'H':
                q, c = p, []
                for n, nt in b:
                    m = self.new()
                    q = re.sub(r'\b%s\b' % n, m, q)
                    c.append((m, nt))
                g = self.one('%s.id() %% 2 == 0', 'lookH(&%s) == k(s, 3)') \
                    % c[0][0]
                full.append((q + ' if ' + g, c))
            full.append((p, b) if i < cut else ('_', []))
            if i >= cut:
                break
        if not used and full[-1][0] in ('None', 'E') and self.may(.4) \
                and sum(p[0] == 'C' for p, _ in arms) < 2:
            # the arms above take each case with a resource
            full[-1] = ('_', [])
        for p, b in full:
            mine = list(env)
            both = ''
            if b and ' if ' not in p and ' | ' not in p and self.may(.3):
                q = self.new('w')
                p += ' as ' + q
                way = self.rnd.random()
                if way < .4:
                    b = [(q, t)]
                elif way < .7:
                    both = q
            if both:
                lines = self.either(b, both, t, mine, d, pend, loop)
            else:
                lines = self.body(b, mine, d, pend, loop)
            left = [v for v in left if v in mine]
            out += ['  %s =>' % p] + ['    ' + n for n in lines]
        env[:] = left
        return out

    def reads(self, x, t, env, d, pend, loop, arms):
        """A `match` on `&x`, whose arms only read."""
        out = ['match &%s' % x]
        left = list(env)
        for p, b in arms:
            if b and self.may(.25):
                p += ' if %s' % self.read(*b[0]) + ' > 0'
                out += ['  %s => t += 1' % p]
                p = p.split(' if ')[0]
            b = list(b)
            if b and ' | ' not in p and self.may(.3):
                b.append((self.new('w'), t))
                p += ' as ' + b[-1][0]
            lines = ['t += ' + self.read(n, nt) for n, nt in b
                     if self.may(.7)] or ['t += 1']
            if not pend and self.may(.4):
                lines += self.risk(False)
            mine = list(env)
            if d > 0 and not pend and self.may(.3):
                lines += self.block(mine, d - 1, 1, loop)
            left = [v for v in left if v in mine]
            out += ['  %s =>' % p] + ['    ' + n for n in lines]
        env[:] = left
        # `x` still has its value
        if re.fullmatch(r'u\d+', x):
            env.append((x, t))
        return out

    def either(self, b, w, t, env, d, pend, loop):
        """`w` and the names `b` are one value: one way moves
        `w`, the other each of `b`."""
        other = list(env)
        ways = [self.body(b, env, d, pend, loop),
                self.body([(w, t)], other, 0, pend, loop)]
        self.gone(env, other)
        self.rnd.shuffle(ways)
        return ['if k(s, 2) == 0 then'] + ['  ' + x for x in ways[0]] \
            + ['else'] + ['  ' + x for x in ways[1]]

    def unnamed(self, env, d, loop):
        """An `if` or a `while` with a pattern on a value that
        has no name. What does not match holds nothing."""
        x, y = self.new(), self.new()
        t, p, b = self.one(
            ('O', 'Some(%s)' % x, [(x, 'H')]),
            ('Q', 'Q(Some(%s), _)' % x, [(x, 'H')]),
            ('L', '%s :: %s' % (x, y), [(x, 'H'), (y, 'L')]),
            ('T', '(%s, %s)' % (x, y), [(x, 'H'), (y, 'O')]))
        loops = t != 'T' and self.may(.3)
        out = '%s mk%s(s) is %s' % ('while' if loops else 'if', t, p)
        out += self.one('', ' and k(s, 2) == 0', ' and t % 2 == 0',
                        ' and oops(s) == 0', ' and lookH(&%s) > 0' % x)
        if loops:
            return [out] + ['  ' + n for n in self.body(b, [], d, False, True)]
        mine = list(env)
        out = [out + ' then'] + ['  ' + n for n in
                                 self.body(b, mine, d, False, loop)]
        if self.may(.4):
            out += ['else'] + self.branch(env, d, 1, loop)
        self.gone(env, mine)
        return out

    def branch(self, env, d, n, loop):
        """The lines of a block that may run or not."""
        mine = list(env)
        out = self.block(mine, d - 1, n, loop) or ['t += 1']
        self.gone(env, mine)
        return ['  ' + x for x in out]

    def pick(self, env):
        v = self.one(*env)
        env.remove(v)
        return v

    def block(self, env, d, n, loop=False):
        out = []
        for _ in range(n):
            out += self.stmt(env, d, loop)
        return out

    def stmt(self, env, d, loop):
        r = self.rnd.random()
        if r < .25 or not env:
            t = self.one(*TYPES)
            if self.may(.12) and d > 0:
                return self.unnamed(env, d, loop)
            if self.may(.25) and d > 0:
                return self.match('mk%s(s)' % t, t, env, d, False, False, loop)
            x = self.new('u')
            env.append((x, t))
            return ['use %s = mk%s(s)' % (x, t)]
        if r < .33:
            return self.risk(False)
        if r < .38:
            return ['t += ' + self.read(*self.one(*env))]
        if r < .42:
            way = self.one('exit fail', 'return t',
                           *(['break', 'continue'] * 2 if loop else []))
            out = ['if k(s, 5) == 0 then']
            if self.may(.5):
                mine = list(env)
                x, t = self.pick(mine)
                out += ['  ' + y for y in self.consume(x, t, mine, 1, False)]
            return out + ['  ' + way]
        if d <= 0:
            x, t = self.pick(env)
            return ['t += take%s(%s)' % (t, x)]
        if r < .58:
            x, t = self.pick(env)
            return self.match(x, t, env, d, False, True, loop)
        if r < .64:
            return self.test(env, d, loop)
        if r < .68:
            vs = [v for v in env if v[1] in 'QR']
            if vs:
                x, t = self.one(*vs)
                env.remove((x, t))
                way = x + ('.a' if t == 'Q' else '.q.a')
                if self.may(.3):
                    return ['t += takeO(%s)' % way]
                return self.match(way, 'O', env, d, False, True, loop)
        if r < .73:
            x, t = self.pick(env)
            return self.consume(x, t, env, d, False, loop)
        if r < .80:
            out = ['if k(s, 2) == 0 then'] if self.may(.7) \
                else ['if t % 2 == 0 and k(s, 3) > 0 then']
            mine = list(env)
            out += self.branch(env, d, 2, loop)
            if self.may(.5):
                out += ['else'] + self.branch(mine, d, 1, loop)
                self.gone(env, mine)
            return out
        if r < .86:
            return self.tasks(env)
        if r < .90:
            # a jump does not leave the block of these two
            on = ['supervise', '  on bug(b) => t += 1']
            return on + self.branch(env, d, 2, False) if self.may(.6) \
                else ['scope c%d' % self.count] \
                + self.branch(env, d, 2, False)
        if r < .96:
            mine = []
            out = ['for i in 0..3'] if self.may(.6) else \
                ['while k(s, 3) > 0']
            out += ['  ' + x for x in self.block(mine, d - 1, 2, True)]
            if env and self.may(.3):
                x, t = self.pick(env)
                out += ['  if k(s, 2) == 0 then',
                        '    t += take%s(%s)' % (t, x), '    break']
            return out
        x, t = self.pick(env)
        y = self.new('u')
        env.append((y, t))
        return ['use %s = %s' % (y, x)]

    def test(self, env, d, loop):
        """An `if` with a pattern on a name of a `use`."""
        x, t = self.pick(env)
        arms = [a for a in self.arms(t) if a[1] and '|' not in a[0]]
        if not arms:
            return ['t += take%s(%s)' % (t, x)]
        p, b = self.one(*arms)
        reads = self.may(.35)
        out = 'if %s%s is %s' % ('&' if reads else '', x, p)
        mine = list(env)
        n, nt = b[0]
        if self.may(.3):
            out += ' and %s > 0' % self.read(n, nt)
        if not reads and len(b) == 1 and self.may(.2):
            out += ' and take%s(%s) > 0' % (nt, n)
            lines = ['t += 1']
        elif reads:
            lines = ['t += ' + self.read(n, nt)] + self.risk(False)
        else:
            lines = self.body(b, mine, d, False, loop)
        out = [out + ' then'] + ['  ' + y for y in lines]
        if self.may(.4):
            out += ['else'] + self.branch(env, d, 1, loop)
        self.gone(env, mine)
        if reads:
            env.append((x, t))
        return out

    def tasks(self, env):
        """`par` or `race`, where branches move names."""
        parts = []
        for _ in range(self.rnd.randint(2, 3)):
            r = self.rnd.random()
            if r < .6 and env:
                x, t = self.pick(env)
                e = 'take%s(%s)' % (t, x)
                # a leave before the move
                if self.may(.4):
                    e = 'boom(s) + ' + e
            elif r < .8:
                e = 'boom(s)'
            else:
                t = self.one(*TYPES)
                e = 'take%s(mk%s(s))' % (t, t)
            parts.append(e)
        if self.may(.5):
            return ['t += race'] + ['  ' + e for e in parts]
        ns = [self.new('n') for _ in parts]
        return ['par'] + ['  %s = %s' % x for x in zip(ns, parts)] \
            + ['t += ' + ' + '.join(ns)]


def changed(f, rnd):
    """The lines of `f` with one small change."""
    ls = list(f.lines)
    for _ in range(40):
        i = rnd.randrange(2, len(ls))
        ln = ls[i]
        names = re.findall(r'\b[xuw]\d+\b', '\n'.join(ls))
        r = rnd.random()
        new = ln
        if r < .3 and '=>' in ln or ' is ' in ln:
            xs = re.findall(r'\bx\d+\b', ln)
            if xs:
                new = re.sub(r'\b%s\b' % rnd.choice(xs), '_', ln, count=1)
        elif r < .5:
            new = re.sub(r'\b([xuw]\d+)\.id\(\)', r'takeH(\1)', ln, count=1)
            if new == ln:
                new = re.sub(r'look(\w)\(&', r'take\1(', ln, count=1)
        elif r < .65 and names:
            xs = re.findall(r'\b[xuw]\d+\b', ln)
            if xs:
                new = re.sub(r'\b%s\b' % rnd.choice(xs), rnd.choice(names), ln)
        elif r < .8 and ln.strip().startswith('t += '):
            j = rnd.randrange(2, len(ls))
            pad = re.match(' *', ls[j]).group()
            if not ls[j].strip().startswith(('on ', 'else', 'match')):
                ls.insert(j, pad + ln.strip())
                return ls
        elif r < .9 and ln.strip().startswith('t += '):
            new = re.match(' *', ln).group() + 't += 1'
        elif '=>' in ln:
            new = re.sub(r'\S.*=>', '_ =>', ln)
        if new != ln:
            ls[i] = new
            return ls
    return ls


def functions(seed, opt):
    rnd = random.Random(seed)
    fs = []
    for i in range(opt.size):
        fs.append(Fn(i, rnd, list(fs)))
    if opt.change:
        for f in fs:
            f.lines = changed(f, rnd)
    return fs


def text(fs, runs):
    """The program, and the function of each line."""
    out, where = HEAD.rstrip().split('\n'), {}
    for f in fs:
        out.append('')
        for ln in f.lines:
            out.append(ln)
            where[len(out)] = f
    out += ['', 'fn main() =']
    for f in fs:
        out += ['  for n in 1..=%d' % runs,
                '    let s = S(atomic(0), atomic(0), atomic(0), '
                'atomic(n * 101))',
                '    supervise',
                '      on bug(b) =>',
                '        if b.message != "boom" and b.message != "oops" then',
                '          print("%s {n}: {b.message}")' % f.name,
                '      let _ = %s orelse 0' % f.call(),
                '    if s.o.get() != s.c.get() then',
                '      print("%s {n}: opened {s.o.get()} '
                'closed {s.c.get()}")' % f.name]
    return '\n'.join(out + ['  print("end")']) + '\n', where


def tool(args, limit):
    env = dict(os.environ, SNDL_HOME=ROOT, SNDL_CONFIG='')
    sndl = os.environ.get('SNDL') or os.path.join(ROOT, 'out/gen/sndl')
    try:
        r = subprocess.run([sndl] + args, env=env, capture_output=True,
                           text=True, timeout=limit, errors='replace')
    except subprocess.TimeoutExpired:
        return -99, 'no end after %d s' % limit
    return r.returncode, r.stdout + r.stderr


def attempt(seed, opt):
    """Runs one seed: the faults, and how many functions ran."""
    fs = functions(seed, opt)
    d = os.path.join(ROOT, 'out/gen/patterns')
    os.makedirs(d, exist_ok=True)
    path = os.path.join(d, 's%d.sndl' % seed)
    while fs:
        src, where = text(fs, opt.runs)
        with open(path, 'w') as f:
            f.write(src)
        code, out = tool(['check', path], 120)
        bad = [(int(m.group(1)), ln) for ln in out.split('\n')
               if 'warning:' not in ln
               for m in [re.match(r'.*?\.sndl:(\d+):', ln)] if m]
        if not bad:
            if code != 0:
                return ['check: ' + out[-500:]], 0
            break
        if not opt.change:
            return ['refused: ' + ln for _, ln in bad], 0
        gone = [where[n] for n, _ in bad if n in where]
        if not gone:
            return ['check: ' + out[-500:]], 0
        # who calls a function that is gone goes too
        while True:
            names = {f.name for f in gone}
            more = [f for f in fs if f not in gone and any(
                re.search(r'\b%s\(' % n, '\n'.join(f.lines)) for n in names)]
            if not more:
                break
            gone += more
        fs = [f for f in fs if f not in gone]
    if not fs:
        return [], 0
    code, out = tool(['run', path], 300)
    lines = [ln for ln in out.strip().split('\n') if 'warning' not in ln]
    faults = lines[:-1]
    if code != 0 or lines[-1] != 'end':
        faults = lines[-8:] + ['code %d' % code]
    if not faults:
        os.remove(path)
    return faults, len(fs)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--seed', type=int, default=1)
    ap.add_argument('--count', type=int, default=20)
    ap.add_argument('--size', type=int, default=12,
                    help='functions in a program')
    ap.add_argument('--runs', type=int, default=60,
                    help='runs of each function')
    ap.add_argument('--jobs', type=int, default=os.cpu_count())
    ap.add_argument('--change', action='store_true')
    ap.add_argument('--show', type=int)
    opt = ap.parse_args()
    if opt.show is not None:
        print(text(functions(opt.show, opt), opt.runs)[0], end='')
        return 0
    seeds = range(opt.seed, opt.seed + opt.count)
    bad = ran = 0
    with ThreadPoolExecutor(opt.jobs) as pool:
        for s, (faults, n) in zip(seeds, pool.map(
                lambda s: attempt(s, opt), seeds)):
            ran += n
            if faults:
                bad += 1
                print('seed %d:' % s)
                for ln in faults[:6]:
                    print('  ' + ln)
                sys.stdout.flush()
    print('%d programs, %d functions ran, %d with a fault'
          % (len(seeds), ran, bad))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
