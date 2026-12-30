#!/usr/bin/env python3
"""Tries `for` loops whose body uses what the generator has in-out.

A generator gets a part of a variable in-out, changes it between its
yields and in a `defer`, passes parts of it on, and may hold a loop of
the same kind. It may get a part of a second variable too. It gets the
part itself or through a function value or generic code, and the loop
may be over a local function. The index of an item may be a number that
changes, and a value may wait in a `yield` of its own. At times a
`handle` stands in the place of the loop. The body gives the variable,
or a part of it, other values, keeps old ones, and may leave by `break`,
`continue`, `return`, an exit or a bug. The variable is a record, a list
or a map.

Each function is also run by a model here, in Python, and that says what
is right. The native program runs once with freed memory overwritten and
once with live objects counted; `--eval` runs the interpreter as well.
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

HEAD = '''data O = (a: Int, s: Str, t: Int)
data V = (x: Float, y: Float, z: Float)
data P = (a: Int, b: Int)
data W = (o: O, l: List<Str>, v: V, n: Int, q: P,
          g: List<List<Int>>)
fn showW(w: W): Str =
  let a = "{w.o.a} {w.o.s} {w.o.t} {w.l.join("/")}"
  "{a} {w.v.x} {w.v.y} {w.v.z} {w.n} {w.q.a} {w.q.b} {w.g}"
fn ask(n: Int): Int needs Yield<Int> =
  yield(n)
  (n + 7) % 1000
fn viaT<T>(p: !T, f: (!T) -> () needs Yield<Int>) needs Yield<Int> =
  f(!p)
fn viaR<T ..R>(p: !T, f: (!T) -> () needs ..R) needs ..R = f(!p)
fn viaTwo<T>(p: !T, f: (!T) -> () needs Yield<Int>) needs Yield<Int> =
  f(!p)
  f(!p)
fn viaO(p: !O, f: (!O) -> () needs Yield<Int>) needs Yield<Int> = f(!p)
fn viaP(p: !P, f: (!P) -> () needs Yield<Int>) needs Yield<Int> = f(!p)
fn viaV(p: !V, f: (!V) -> () needs Yield<Int>) needs Yield<Int> =
  let old = p.x
  f(!p)
  p.y = old
fn through(f: () -> () needs Yield<Int>) needs Yield<Int> =
  f()
'''

# The parts of each type: how a part is written, and its type. A value
# in the model is a tuple of its parts.
PARTS = {
    'O': [('.a', 'I'), ('.s', 'S'), ('.t', 'I')],
    'V': [('.x', 'F'), ('.y', 'F'), ('.z', 'F')],
    'W': [('.o', 'O'), ('.l', 'L'), ('.v', 'V'), ('.n', 'I'),
          ('.q', 'P'), ('.g', 'LG')],
    'P': [('.a', 'I'), ('.b', 'I')],
    'L': [('[0]', 'S'), ('[1]', 'S')],
    'LG': [('[0]', 'G'), ('[1]', 'G')],
    'LW': [('[0]', 'W'), ('[1]', 'W')],
    'MW': [('["a"]', 'W'), ('["b"]', 'W')],
}
NAMES = {'I': 'Int', 'S': 'Str', 'F': 'Float', 'L': 'List<Str>',
         'G': 'List<Int>', 'LG': 'List<List<Int>>',
         'O': 'O', 'V': 'V', 'P': 'P', 'W': 'W', 'LW': 'List<W>',
         'MW': 'Map<Str, W>'}
START = {
    'W': (('W(O(1, "s", 2), ["p", "q"], V(1.0, 2.0, 3.0), 4, P(5, 6), [[1], [2]])'),
          ((1, 's', 2), ('p', 'q'), (1.0, 2.0, 3.0), 4, (5, 6), ((1,), (2,)))),
}


class Leave(Exception):
    """A way out: of a round, a loop or a function."""


class Place:
    """A variable, or a part of it."""

    def __init__(self, cell, path=()):
        self.cell, self.path = cell, path

    def part(self, path):
        return Place(self.cell, self.path + path)

    def get(self):
        v = self.cell[0]
        for i in self.path:
            v = v[i]
        return v

    def put(self, x):
        def go(v, path):
            if not path:
                return x
            i = path[0]
            return v[:i] + (go(v[i], path[1:]),) + v[i + 1:]
        self.cell[0] = go(self.cell[0], self.path)


def paths(ty):
    """Every part of a type, itself too: its path and its type."""
    out = [((), ty)]
    for i, (_, t) in enumerate(PARTS.get(ty, [])):
        out += [((i,) + p, u) for p, u in paths(t)]
    return out


def part_text(name, ty, path, last=None):
    """The text of a part; `last` is the text of the last index."""
    for k, i in enumerate(path):
        s, ty = PARTS[ty][i]
        name += '[%s]' % last if last and k == len(path) - 1 else s
    return name


class Case:
    def __init__(self, seed):
        self.r = random.Random(seed)
        self.seed, self.n, self.gens, self.asks = seed, 0, [], False
        for _ in range(self.r.randint(2, 5)):
            self.generator()
        self.var = self.r.choice(['W', 'W', 'LW', 'MW'])
        scope = [('v', self.var, True), ('u', 'W', True)]
        self.closures = []
        self.body = self.block(scope, [], 'top', self.r.randint(2, 4), 0)
        if not any(s[0] == 'for' for s in self.body):
            self.body.append(self.loop(scope, [], 'top', 0))

    def name(self, c):
        self.n += 1
        return '%s%d' % (c, self.n)

    # ---- drawing. A scope lists the variables: name, type, and
    # whether they can change; `ints` the names of numbers.

    def generator(self):
        ty = self.r.choice(['I', 'I', 'S', 'F', 'O', 'O', 'V', 'V', 'P', 'L', 'G', 'LG', 'W',
                            'W'])
        scope = [('p', ty, True)]
        also = self.r.choice([None, None, 'I', 'I', 'O', 'P', 'LG'])
        if also:
            scope.append(('q', also, True))
        body, self.asks = [], False
        if self.r.random() < .4:
            body.append(('defer', self.changes(scope, [], 2)))
        body += self.block(scope, [], 'gen', self.r.randint(2, 4), 0)
        if not any(s[0] == 'yield' for s in body):
            body.insert(self.r.randint(len(body) - 1, len(body)),
                        ('yield', self.number(scope, [])))
        self.gens.append((ty, body, also))

    def changes(self, scope, ints, most):
        return [self.change(scope, ints)
                for _ in range(self.r.randint(1, most))]

    def change(self, scope, ints):
        n, ty, _ = self.r.choice([x for x in scope if x[2]])
        path, t = self.r.choice(paths(ty) + [((), ty)] * 3)
        return ('set', n, ty, path, self.expr(t, scope, ints, 0),
                self.index(ty, path, scope, ints))

    def index(self, ty, path, scope, ints):
        """At times a number for the last step into a list."""
        for i in path[:-1]:
            ty = PARTS[ty][i][1]
        if not path or ty not in ('L', 'LG', 'LW') or self.r.random() < .4:
            return None
        return self.number(scope, ints)

    def fits(self, scope):
        """The generators that something in reach fits."""
        return [(g, n, ty, p) for g, (t, _, also) in enumerate(self.gens)
                for n, ty, w in scope if w for p, u in paths(ty)
                if u == t and (not also or self.seconds(scope, n, also))]

    def seconds(self, scope, but, also):
        """The parts of a type in other variables than `but`."""
        return [(n, ty, p) for n, ty, w in scope if w and n != but
                for p, u in paths(ty) if u == also]

    def lend(self, scope, ints, fit, typed=True):
        """How a generator gets its part: the way, and an index.

        A loop over `viaR` has to know what it yields: a function
        around it says so."""
        g, n, ty, p = fit
        t, _, also = self.gens[g]
        if also:
            return ('', self.index(ty, p, scope, ints),
                    self.r.choice(self.seconds(scope, n, also)))
        ways = ['', '', 'T', 'R' if typed else 'T', 'Two'] \
            + [t] * 2 * (t in 'OPV')
        return self.r.choice(ways), self.index(ty, p, scope, ints), None

    def expr(self, ty, scope, ints, deep):
        r = self.r
        if ty == 'I':
            return self.number(scope, ints)
        old = [(n, t, p) for n, t, _ in scope for p, u in paths(t) if u == ty]
        if ty == 'G':
            if r.random() < .2:
                return ('list', self.number(scope, ints))
            return ('grow', r.choice(['[..%s, %s]', '%s + [%s]',
                                      '%s.push(%s)']),
                    ('read',) + r.choice(old), self.number(scope, ints)) \
                if old else ('list', self.number(scope, ints))
        if old and r.random() < (.35 if deep else .25):
            x = ('read',) + r.choice(old)
            if ty == 'S':
                return ('join', x, r.choice('abc'))
            return ('plus', x) if ty == 'F' else x
        if ty == 'S':
            return ('text', r.choice('uvw'), self.number(scope, ints))
        if ty == 'F':
            return ('lit', r.randint(0, 9) + .5)
        return ('make', ty, [self.expr(t, scope, ints, deep + 1)
                             for _, t in PARTS[ty]])

    def number(self, scope, ints):
        r = self.r
        if self.asks and r.random() < .15:
            self.asks = False
            x = self.number(scope, ints)
            self.asks = True
            return ('ask', x)
        old = [('read', n, t, p) for n, t, _ in scope
               for p, u in paths(t) if u == 'I'] + [('int', n) for n in ints] * 2
        if not old or r.random() < .2:
            return ('lit', r.randint(0, 9))
        return ('more', r.choice(old), r.randint(0, 40))

    def loop(self, scope, ints, where, deep):
        """A `for` over a generator that gets a part of a variable."""
        fits = self.fits(scope)
        if not fits:
            return self.change(scope, ints)
        g, n, ty, p = self.r.choice(fits)
        x, asks = self.name('x'), self.asks
        how = self.r.choice(['', '', 'go', 'own', 'own', 'through',
                             'handle']) \
            if where == 'top' else self.r.choice(['', '', 'go', 'own']) \
            if where == 'body' else ''
        body = self.block(scope, ints + [x], 'clause' if how == 'handle'
                          else 'round' if where in ('clause', 'round')
                          else 'body' if where in ('top', 'body')
                          else 'inner', self.r.randint(1, 4), deep + 1)
        inside = []
        if how == 'own':
            inside = self.block(scope, ints, 'gen', self.r.randint(1, 3), 1)
            inside.append(('yield', self.number(scope, ints)))
        self.asks = asks
        return ('for', x, g, n, ty, p, how, self.name('go'), body,
                self.lend(scope, ints, (g, n, ty, p), how in ('go', 'through')),
                inside)

    def block(self, scope, ints, where, size, deep):
        r, out, scope = self.r, [], list(scope)
        in_gen = where in ('gen', 'inner')
        for _ in range(size):
            self.asks = in_gen
            k = r.random()
            if k < .4:
                out.append(self.change(scope, ints))
            elif k < .5:
                n, ty, _ = r.choice(scope)
                w = self.name('w')
                out.append(('keep', w, n, ty))
                scope.append((w, ty, False))
            elif k < .65 and deep < 2:
                out.append(self.loop(scope, ints, where, deep))
            elif k < .72 and deep < 2:
                i = self.name('i')
                out.append(('rep', i, self.block(scope, ints + [i], where, 2,
                                                 deep + 1)))
            elif in_gen and k < .9:
                fits = self.fits(scope)
                if fits and r.random() < .4:
                    fit = r.choice(fits)
                    out.append(('call',) + fit
                               + (self.lend(scope, ints, fit),))
                else:
                    out.append(('yield', self.number(scope, ints)))
            elif where in ('body', 'inner', 'round') and ints:
                ways = ['break', 'continue']
                if where == 'body':
                    ways += ['return', 'exit', 'bug', 'log']
                out.append(('when', self.number(scope, ints), r.randint(2, 4),
                            r.choice(ways)))
            else:
                out.append(('log',) if not in_gen
                           else self.change(scope, ints))
        return out

    # ---- the text

    def etext(self, e):
        k = e[0]
        if k == 'lit':
            return str(e[1])
        if k == 'int':
            return e[1]
        if k == 'read':
            return part_text(e[1], e[2], e[3])
        if k == 'more':
            return '(%s + %d) %% 1000' % (self.etext(e[1]), e[2])
        if k == 'ask':
            return 'ask(%s)' % self.etext(e[1])
        if k == 'list':
            return '[%s]' % self.etext(e[1])
        if k == 'grow':
            return e[1] % (self.etext(e[2]), self.etext(e[3]))
        if k == 'join':
            return '%s + "%s"' % (self.etext(e[1]), e[2])
        if k == 'text':
            return '"%s{%s}"' % (e[1], self.etext(e[2]))
        if k == 'plus':
            return '%s + 1.0' % self.etext(e[1])
        xs = [self.etext(x) for x in e[2]]
        if e[1] == 'MW':
            return '["a": %s, "b": %s]' % tuple(xs)
        if e[1] in ('L', 'LG', 'LW'):
            return '[%s]' % ', '.join(xs)
        return '%s(%s)' % (e[1], ', '.join(xs))

    def itext(self, e):
        return e and '(%s) %% 2' % self.etext(e)

    def run_text(self, g, n, ty, p, how):
        way, i, also = how
        part = part_text(n, ty, p, self.itext(i))
        if way:
            return 'via%s(!%s, g#_%d)' % (way, part, g)
        if also:
            part += ', !' + part_text(*also)
        return 'g#_%d(!%s)' % (g, part)

    def shown(self):
        return 'showW(u) + ";" + ' + {
            'W': 'showW(v)', 'LW': 'v.map(showW).join(";")',
                'MW': 'showW(v["a"]) + ";" + showW(v["b"])'}[self.var]

    def lines(self, body, ind):
        out = []
        for s in body:
            k = s[0]
            if k == 'set':
                out.append('%s = %s' % (
                    part_text(s[1], s[2], s[3], self.itext(s[5])),
                    self.etext(s[4])))
            elif k == 'keep':
                out.append('let %s = %s' % (s[1], s[2]))
            elif k == 'yield':
                out.append('yield(%s)' % self.etext(s[1]))
            elif k == 'call':
                out.append(self.run_text(*s[1:]))
            elif k == 'log':
                out.append('log .= push(%s)' % self.shown())
            elif k == 'defer':
                out += ['defer'] + self.lines(s[1], '  ')
            elif k == 'rep':
                out += ['for %s in 0..2' % s[1]] + self.lines(s[2], '  ')
            elif k == 'when':
                do = {'break': 'break', 'continue': 'continue',
                      'return': 'return "back " + %s' % self.shown(),
                      'exit': 'exit odd(%s)' % self.shown(),
                      'bug': 'bug("stop")',
                      'log': 'log .= push("log")'}[s[3]]
                out.append('if (%s) %% %d == 1 then %s'
                           % (self.etext(s[1]), s[2], do))
            else:
                _, x, g, n, ty, p, how, go, sub, lend, inside = s
                run = self.run_text(g, n, ty, p, lend)
                if how == 'handle':
                    out += ['handle %s' % run, '  .yield(%s) =>' % x] \
                        + self.lines(sub, '    ') + ['    resume(())']
                    continue
                if how:
                    out += ['fn %s() needs Yield<Int> =' % go] \
                        + self.lines(inside, '  ') if how == 'own' \
                        else ['fn %s() needs Yield<Int> = %s' % (go, run)]
                    run = '%s()' % go if how in ('go', 'own') else 'through(%s)' % go
                out += ['for %s in %s' % (x, run)] + self.lines(sub, '  ')
        return [ind + x for x in out]

    def text(self):
        out = []
        for i, (ty, body, also) in enumerate(self.gens):
            more = ', q: !' + NAMES[also] if also else ''
            out += ['fn g#_%d(p: !%s%s) needs Yield<Int> =' % (
                i, NAMES[ty], more)] \
                + self.lines(body, '  ')
        w = START['W'][0]
        first = {'W': w, 'LW': '[%s, %s]' % (w, w),
                 'MW': '["a": %s, "b": %s]' % (w, w)}[self.var]
        out += ['fn t#(log: !List<Str>): Str | odd: Str =',
                '  var v = %s' % first, '  var u = %s' % w] \
            + self.lines(self.body, '  ') + ['  "end " + ' + self.shown()]
        out += ['fn run#() =', '  var log: List<Str> = []',
                '  let r = supervise', '    on bug(e) => "bug {e.message}"',
                '    t#(!log) on odd(s) => "odd " + s',
                '  print(r)', '  for x in log', '    print(x)']
        return [x.replace('#', str(self.seed)) for x in out]

    # ---- the model

    def value(self, e, env):
        """The value of an expression; what it yields goes on."""
        k = e[0]
        if k == 'lit':
            return e[1]
        if k == 'int':
            return env[e[1]]
        if k == 'read':
            return env[e[1]].part(e[3]).get()
        if k == 'make':
            out = []
            for x in e[2]:
                out.append((yield from self.value(x, env)))
            return tuple(out)
        if k == 'text':
            return '%s%d' % (e[1], (yield from self.value(e[2], env)))
        if k == 'grow':
            x = yield from self.value(e[2], env)
            return x + ((yield from self.value(e[3], env)),)
        x = yield from self.value(e[1], env)
        if k == 'list':
            return (x,)
        if k == 'ask':
            yield x
            return (x + 7) % 1000
        if k == 'more':
            return (x + e[2]) % 1000
        return x + e[2] if k == 'join' else x + 1.0

    def place(self, n, p, index, env):
        """A part of a variable, with its index read now."""
        if index:
            p = p[:-1] + ((yield from self.value(index, env)) % 2,)
        return env[n].part(p)

    def lent(self, g, n, p, lend, env):
        place = yield from self.place(n, p, lend[1], env)
        old = place.get()
        also = lend[2] and env[lend[2][0]].part(lend[2][2])
        for _ in range(2 if lend[0] == 'Two' else 1):
            yield from self.gen(g, place, also)
        if lend[0] == 'V':
            place.part((1,)).put(old[0])

    def show(self, env):
        v, u = env['v'].get(), env['u'].get()
        return ';'.join('%d %s %d %s %s %s %s %d %d %d %s' % (
            w[0] + ('/'.join(w[1]),) + w[2] + (w[3],) + w[4]
            + (str([list(x) for x in w[5]]),))
            for w in ((u, v) if self.var == 'W' else (u,) + v))

    def gen(self, g, place, also):
        body = self.gens[g][1]
        env = {'p': place, 'q': also}
        late = body[0][1] if body[0][0] == 'defer' else []
        try:
            yield from self.run(body[1:] if late else body, env)
        finally:
            for _ in self.run(late, env):
                pass

    def run(self, body, env):
        env = dict(env)
        for s in body:
            self.steps += 1
            if self.steps > 20000:
                raise OverflowError
            k = s[0]
            if k == 'set':
                x = yield from self.value(s[4], env)
                at = yield from self.place(s[1], s[3], s[5], env)
                at.put(x)
            elif k == 'keep':
                env[s[1]] = Place([env[s[2]].get()])
            elif k == 'yield':
                yield (yield from self.value(s[1], env))
            elif k == 'call':
                yield from self.lent(s[1], s[2], s[4], s[5], env)
            elif k == 'log':
                self.log.append(self.show(env))
            elif k == 'when':
                if (yield from self.value(s[1], env)) % s[2] == 1:
                    if s[3] == 'log':
                        self.log.append('log')
                    elif s[3] in ('return', 'exit'):
                        raise Leave(s[3], self.show(env))
                    else:
                        raise Leave(s[3])
            elif k == 'rep':
                yield from self.rounds(iter(range(2)), s[1], s[2], env)
            else:
                g = self.run(s[10], env) if s[6] == 'own' \
                    else self.lent(s[2], s[3], s[5], s[9], env)
                try:
                    yield from self.rounds(g, s[1], s[8], env)
                finally:
                    g.close()

    def rounds(self, it, x, body, env):
        for n in it:
            try:
                yield from self.run(body, dict(env, **{x: n}))
            except Leave as e:
                if e.args[0] == 'break':
                    return
                if e.args[0] != 'continue':
                    raise

    def want(self):
        """The lines it prints, or None when it runs for long."""
        self.steps, self.log = 0, []
        w = START['W'][1]
        env = {'v': Place([w if self.var == 'W' else (w, w)]),
               'u': Place([w])}
        try:
            for _ in self.run(self.body, env):
                pass
            r = 'end ' + self.show(env)
        except Leave as e:
            r = {'return': 'back ', 'exit': 'odd ', 'bug': 'bug stop'}[
                e.args[0]] + ''.join(e.args[1:])
        except OverflowError:
            return None
        return [r] + self.log


def program(cases):
    out = [HEAD.rstrip()]
    for c in cases:
        out += c.text()
    out.append('fn main() =')
    for c in cases:
        out += ['  print("# %d")' % c.seed, '  run%d()' % c.seed]
    return '\n'.join(out) + '\n'


def parts(text):
    got, cur = {}, None
    for ln in text.rstrip('\n').split('\n'):
        if ln.startswith('# ') and ln[2:].isdigit():
            cur = int(ln[2:])
            got[cur] = []
        elif cur is not None:
            got[cur].append(ln)
    return got


def compare(side, r, cases, wants):
    got = parts(r[1])
    bad = ['%d: %s differs: %r, the model %r' % (
        c.seed, side, got[c.seed][:6], wants[c.seed][:6])
        for c in cases if c.seed in got and got[c.seed] != wants[c.seed]]
    if r[0] != 0:
        bad.append('%d: %s ends with %s' % (
            max(got, default=cases[0].seed), side, tail(r[2], r[0])))
    return bad


def batch(job):
    """The faults of the functions of some seeds, a line for each."""
    seeds, tmp, a = job
    cases = [Case(s) for s in seeds]
    wants = {c.seed: c.want() for c in cases}
    cases = [c for c in cases if wants[c.seed] is not None]
    if not cases:
        return 0, []
    with tempfile.TemporaryDirectory(dir=tmp) as d:
        src, exe = os.path.join(d, 'lentloops.sndl'), os.path.join(d, 'x')
        with open(src, 'w') as f:
            f.write(program(cases))
        b = sh([SNDL, 'build'] + (['--target', a.target] if a.target else [])
               + ['-o', exe, src], {'SNDL_OUT': os.path.join(d, 'out')}, 300)
        if b[0] != 0:
            if len(seeds) > 1:
                n, bad = 0, []
                for s in seeds:
                    k, x = batch(([s], tmp, a))
                    n, bad = n + k, bad + x
                return n, bad
            return 1, ['%d: no build: %s' % (seeds[0], (b[1] + b[2])[:400])]
        bad = compare('native', sh(a.wrap.split() + [exe],
                                   {'SNDL_POISON': '1'}, 120), cases, wants)
        live = sh(a.wrap.split() + [exe], {'SNDL_LIVE': '1'}, 120)
        m = re.search(r'live objects: (-?\d+)', live[2])
        if live[0] == 0 and (m is None or m.group(1) != '0'):
            bad.append('%d..%d: leak: %s objects' % (
                seeds[0], seeds[-1], m.group(1) if m else 'no count of'))
        if a.eval:
            bad += compare('interpreter', sh([EVAL, 'run', src], timeout=300),
                           cases, wants)
    return len(cases), bad


def main():
    p = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--seed', type=int, default=1)
    p.add_argument('--count', type=int, default=400)
    p.add_argument('--batch', type=int, default=20)
    p.add_argument('--jobs', type=int, default=os.cpu_count())
    p.add_argument('--eval', action='store_true',
                   help='the interpreter as well')
    p.add_argument('--target', help='build for it, such as linux-arm64')
    p.add_argument('--wrap', default='',
                   help='what runs a program, such as qemu-aarch64')
    p.add_argument('--show', type=int, help='prints the program of a seed')
    a = p.parse_args()
    if a.show is not None:
        c = Case(a.show)
        print(program([c]) + ''.join('// %s\n' % x for x in c.want() or []),
              end='')
        return
    tmp = os.path.join(ROOT, 'out/gen/tmp')
    os.makedirs(tmp, exist_ok=True)
    seeds = list(range(a.seed, a.seed + a.count))
    n, k = 0, 0
    with ProcessPoolExecutor(a.jobs) as ex:
        for did, bad in ex.map(batch, [(seeds[i:i + a.batch], tmp, a)
                                       for i in range(0, len(seeds), a.batch)]):
            n, k = n + did, k + len(bad)
            for x in bad:
                print(x, flush=True)
    print('%d functions, %d faults' % (n, k))
    sys.exit(1 if k else 0)


if __name__ == '__main__':
    main()
