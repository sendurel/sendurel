#!/usr/bin/env python3
"""Tries local functions with defaults, called with names in any order.

A program declares functions inside functions, loops, lambdas, blocks of
`supervise` and clauses of objects. Their parameters have defaults that
use the earlier parameters, the values around, operations of effects,
other local functions and an exit. Calls name their arguments in any
order, leave some out, lend a variable, and may be of the function
itself. Functions read and change the variables around them.

A model here, in Python, says what is right: the arguments run in the
order they are written, then the defaults in the order of the
parameters, and a default runs once for each call that leaves its
argument out. What a default performs is the caller's.

The native program runs once with freed memory overwritten and once with
live objects counted; `--eval` runs the interpreter as well.
"""
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from objects import command_line  # noqa: E402

HEAD = '''effect Say =
  .say(s: Str): Str
effect Ask =
  .ask(q: Int): Int
codata Ob =
  .go(s: Int): Int
fn tag(t: Str): Say =
  .say(s) => t + s
fn plus(n: Int): Ask =
  .ask(q) => (q + n) % 1000
fn even(n: Int): Int | odd: Int =
  if n % 2 == 1 then exit odd(n)
  n
fn twice(n: Int): Int = n * 2 % 1000
'''
TYPES = {'I': 'Int', 'S': 'Str', 'L': 'List<Int>', 'F': '(Int) -> Int',
         'M': '!Int', 'O': 'Ob'}


class Skip(Exception):
    """A program that is too long."""


class Bug(Exception):
    pass


class Odd(Exception):
    pass


class Fn:
    """What the writer knows of a local function.

    `outer`: it reads or changes a variable around it, itself or through
    another function. `pure`: it performs nothing. `lent`: it uses a
    function that is lent, which no object may hold. `open`: it is being
    written, so none of them is final."""

    def __init__(self, name, params, ret):
        self.name, self.params, self.ret = name, params, ret
        self.outer, self.pure, self.lent, self.open = False, True, False, True


class Name:
    def __init__(self, name, ty, var=False, level=0, fn=None):
        self.name, self.ty, self.var = name, ty, var
        self.level, self.fn = level, fn


class Scope:
    """The variables of a block, over those around it."""

    def __init__(self, up=None):
        self.up, self.vs = up, {}

    def of(self, n):
        s = self
        while n not in s.vs:
            s = s.up
        return s.vs


class Case:
    def __init__(self, seed, _shapes=''):
        self.r, self.seed, self.n = random.Random(seed), seed, 0
        self.fns = []       # the functions that are being written
        self.lending = True     # a call here may lend a variable
        self.body = self.block([], self.r.randint(5, 9), 0, 'S')

    def name(self, c):
        self.n += 1
        return '%s%d' % (c, self.n)

    # ---- drawing

    def use(self, n):
        """Notes what the functions being written reach by a name."""
        out = n.var or n.fn is not None and n.fn.outer
        for f in self.fns[n.level:]:
            f.outer |= out
            f.lent |= n.ty in 'FG' or n.fn is not None and n.fn.lent
            if n.fn is not None and not n.fn.pure:
                f.pure = False
        return n.name

    def perform(self):
        for f in self.fns:
            f.pure = False

    def kept(self, scope):
        """What a kept block may use: no variable, not even by a call."""
        return [n for n in scope if not n.var
                and not (n.fn and (n.fn.outer or n.fn.open))]

    def block(self, scope, k, deep, ret):
        """Lines, and at the end a value of a type."""
        scope, out = list(scope), []
        out.append(self.local(scope, deep) if deep < 3 else
                   self.bind(scope))
        for _ in range(k):
            out.append(self.line(scope, deep))
        return out + [('give', self.expr(ret, scope, 0))]

    def ready(self, scope, t):
        """The local functions that give a type and may be called."""
        return [n for n in scope if n.ty == 'D' and n.fn.ret == t
                and not n.fn.open and (self.lending or all(
                    p[1] != 'M' for p in n.fn.params))]

    def bind(self, scope):
        r = self.r
        t = r.choice('IIISL')
        var = t in 'IS' and r.random() < .5
        n, x = self.name('v'), self.expr(t, scope, 0)
        scope.append(Name(n, t, var, len(self.fns)))
        return ('var' if var else 'let', n, t, x)

    def line(self, scope, deep):
        r, k = self.r, self.r.random()
        if k < .3 and deep < 3:
            return self.local(scope, deep)
        if k < .45:
            vs = [n for n in scope if n.var]
            if vs:
                n = r.choice(vs)
                x = self.expr(n.ty, scope, 0)
                return ('set', self.use(n), x)
        if k < .52:
            self.with_says = True
            e = r.choice(['Say', 'Ask'])
            return ('with', e, r.choice('pqr') if e == 'Say'
                    else r.randint(1, 99))
        if k < .6 and deep < 3:
            i, inner = self.name('i'), list(scope)
            inner.append(Name(i, 'I', False, len(self.fns)))
            return ('for', i, r.randint(1, 3),
                    self.block(inner, r.randint(0, 2), deep + 1, None)[:-1]
                    + [self.change(inner)])
        if k < .7 and deep < 3:
            n, t = self.name('v'), r.choice('IS')
            b = self.block(self.kept(scope), r.randint(0, 2), deep + 1, t)
            scope.append(Name(n, t, False, len(self.fns)))
            return ('supervise', n, t, r.randint(1, 9), b)
        if k < .78 and deep < 3:
            g = Fn(self.name('g'), [('q%d' % self.n, 'I', None)], 'I')
            inner = self.kept(scope)
            self.fns.append(g)
            inner.append(Name(g.params[0][0], 'I', False, len(self.fns)))
            b = self.block(inner, r.randint(0, 2), deep + 1, 'I')
            self.fns.pop()
            g.open = False
            scope.append(Name(g.name, 'G', False, len(self.fns), g))
            return ('lambda', g, b)
        if k < .88:
            fs = [n for n in scope if n.fn and n.ty == 'D'
                  and n.fn.ret != 'O'
                  and any(p[2] and p[2][0] == 'even' for p in n.fn.params)]
            if fs:
                f = r.choice(fs)
                x = self.call(f, scope, 0, exits=True)
                given = [p for p, _ in x[2] + x[3]]
                if all(p in given for p, _, d in f.fn.params
                       if d and d[0] == 'even'):
                    return ('drop', x)
                n = self.name('v')
                scope.append(Name(n, f.fn.ret, False, len(self.fns)))
                return ('orelse', n, x, self.expr(f.fn.ret, scope[:-1], 2))
        return self.bind(scope)

    def change(self, scope):
        """The last line of a loop: it changes a variable, or drops."""
        vs = [n for n in scope if n.var]
        if vs:
            n = self.r.choice(vs)
            return ('set', self.use(n), self.expr(n.ty, scope, 0))
        return ('drop', self.expr('I', scope, 0))

    def local(self, scope, deep):
        """A local function. It is in scope in its own body."""
        r = self.r
        f = Fn(self.name('f'), [], r.choice('IIISO'))
        level = len(self.fns)
        self.fns.append(f)
        rec = f.ret in 'IS' and r.random() < .3
        inner = list(scope)
        ts = ['I'] * rec + [r.choice('IIISLM' if f.ret == 'O' else 'IIISLFM')
                            for _ in range(r.randint(1, 4))]
        for j, t in enumerate(ts):
            # the names are the same in functions of one depth
            p, d = 'abcde'[j] + str(level), None
            if t != 'M' and not (rec and j == 0) and r.random() < .6:
                self.lending, before = False, self.lending
                if t == 'I' and r.random() < .15:
                    d = ('even', self.expr('I', inner, 1))
                else:
                    d = self.expr(t, [n for n in inner if n.ty != 'F'], 1)
                self.lending = before
            f.params.append((p, t, d))
            inner = [n for n in inner if n.name != p]
            inner.append(Name(p, 'I' if t == 'M' else t, t == 'M', level + 1))
        me = Name(f.name, 'D', False, level, f)
        if f.ret == 'O':
            s = self.name('s')
            around = [n for n in self.kept(inner) if n.ty not in 'FG'
                      and not (n.fn and n.fn.lent)]
            around.append(Name(s, 'I', False, level + 1))
            body = [('clause', s, self.block(around, r.randint(0, 2),
                                             deep + 1, 'I'))]
        elif rec:
            first = f.params[0][0]
            body = self.block(inner, r.randint(0, 1), deep + 1, f.ret)
            again = self.call(me, inner, 1, less=first)
            x = body[-1][1]
            body[-1] = ('rec', first, x, again, f.ret)
        else:
            body = self.block(inner, r.randint(0, 2), deep + 1, f.ret)
        self.fns.pop()
        f.open = False
        scope.append(me)
        return ('fn', f, body)

    def call(self, n, scope, deep, exits=False, less=None):
        """A call: the arguments as written, each with its parameter."""
        r, f, args = self.r, n.fn, []
        self.use(n)
        for j, (p, t, d) in enumerate(f.params):
            if d is not None and r.random() < .55 \
                    and (d[0] != 'even' or exits):
                continue
            if p == less and j == 0:
                x = ('less', p)
            elif t == 'M':
                x = ('lend', self.name('m'), self.r.randint(0, 99))
            elif j == 0 and f.name[0] == 'f' and t == 'I':
                # it may be how often the function calls itself
                x = ('lit', r.randint(0, 3))
            else:
                x = self.expr(t, scope, deep + 1)
            args.append((p, x))
        # those by position are the first ones, with none left out
        k = 0
        while k < len(args) and args[k][0] == f.params[k][0]:
            k += 1
        k = r.randint(0, k)
        named = args[k:]
        r.shuffle(named)
        return ('call', f, args[:k], named)

    def expr(self, t, scope, deep):
        r, k = self.r, self.r.random()
        if t is None:
            return ('lit', 0)
        have = [n for n in scope if n.ty == t]
        calls = self.ready(scope, t) if deep < 3 else []
        if calls and k < .45:
            return self.call(r.choice(calls), scope, deep)
        if t == 'F':
            one = [n for n in self.kept(scope) if n.fn and n.fn.pure
                   and [p[1:] for p in n.fn.params] == [('I', None)]
                   and n.fn.ret == 'I']
            if one and k < .6:
                return ('var', self.use(r.choice(one)))
            if have and k < .7:
                return ('var', self.use(r.choice(have)))
            if k < .75:
                return ('var', 'twice')
            y = self.name('y')
            xs = [n for n in scope if n.ty == 'I' and not n.var]
            z = ('var', self.use(r.choice(xs))) if xs else ('lit', 5)
            return ('fun', y, ('mix', ('var', y), z, r.randint(1, 99)))
        if have and k < .65:
            return ('var', self.use(r.choice(have)))
        if t == 'L':
            return ('list', [self.expr('I', scope, deep + 1)
                             for _ in range(r.randint(0, 3))])
        if deep > 2:
            return ('lit', r.randint(0, 99) if t == 'I' else r.choice('klm'))
        if t == 'S':
            if k < .75:
                return ('join', self.expr('S', scope, deep + 1),
                        self.expr('S', scope, deep + 1))
            if k < .9:
                self.perform()
                return ('say', self.expr('S', scope, deep + 1))
            return ('text', self.expr('I', scope, deep + 1))
        x = self.expr('I', scope, deep + 1)
        if k < .75:
            return ('mix', x, self.expr('I', scope, deep + 1),
                    r.randint(1, 99))
        if k < .8:
            self.perform()
            return ('ask', x)
        obs = self.ready(scope, 'O')
        if k < .87 and obs:
            return ('go', self.call(r.choice(obs), scope, deep), x)
        fs = [n for n in scope if n.ty in 'FG']
        if k < .93 and fs:
            return ('app', self.use(r.choice(fs)), x)
        ls = [n for n in scope if n.ty == 'L']
        if k < .95 and ls:
            return ('size', self.use(r.choice(ls)))
        if k < .96:
            return ('div', x)
        return ('if', x, self.expr('I', scope, deep + 1),
                self.expr('I', scope, deep + 1))

    # ---- the text. A variable that is lent stands before the line.

    def etext(self, x):
        k, e = x[0], self.etext
        if k == 'lit':
            return str(x[1]) if isinstance(x[1], int) else '"%s"' % x[1]
        if k == 'var':
            return x[1]
        if k == 'less':
            return '%s - 1' % x[1]
        if k == 'lend':
            self.lent.append('var %s = %d' % x[1:])
            return '!' + x[1]
        if k == 'even':
            return 'even(%s)' % e(x[1])
        if k == 'fun':
            return '%s => %s' % (x[1], e(x[2]))
        if k == 'list':
            return '[%s]' % ', '.join([e(y) for y in x[1]])
        if k == 'join':
            return '(%s + %s)' % (e(x[1]), e(x[2]))
        if k == 'text':
            return '"{%s}."' % x[1][1] if x[1][0] == 'var' \
                else 'show(%s)' % e(x[1])
        if k == 'mix':
            return '((%s * 3 + %s + %d) %% 1000)' % (e(x[1]), e(x[2]), x[3])
        if k in ('say', 'ask'):
            return '%s(%s)' % (k, e(x[1]))
        if k == 'go':
            return '%s.go(%s)' % (e(x[1]), e(x[2]))
        if k == 'app':
            return '%s(%s)' % (x[1], e(x[2]))
        if k == 'size':
            return '%s.size' % x[1]
        if k == 'div':
            return '(100 / (%s %% 5))' % e(x[1])
        if k == 'if':
            return '(if %s %% 2 == 0 then %s else %s)' % (
                e(x[1]), e(x[2]), e(x[3]))
        return '%s(%s)' % (x[1].name, ', '.join(
            [e(y) for _, y in x[2]]
            + ['%s: %s' % (p, e(y)) for p, y in x[3]]))

    def put(self, form, x):
        self.lent = []
        t = self.etext(x)
        return self.lent + [form % t]

    def lines(self, body):
        r = []
        for s in body:
            k = s[0]
            if k in ('let', 'var'):
                r += self.put('%s %s: %s = %%s' % (k, s[1], TYPES[s[2]]),
                              s[3])
            elif k == 'set':
                r += self.put(s[1] + ' = %s', s[2])
            elif k == 'drop':
                r += self.put('let _ = %s', s[1])
            elif k == 'give':
                r += self.put('%s', s[1])
            elif k == 'with':
                r.append('with Say = tag("%s")' % s[2] if s[1] == 'Say'
                         else 'with Ask = plus(%d)' % s[2])
            elif k == 'for':
                r += ['for %s in 0..%d' % s[1:3]] + self.inner(s[3])
            elif k == 'supervise':
                bug = s[3] if s[2] == 'I' else '"%d"' % s[3]
                r += ['let %s: %s = supervise' % (s[1], TYPES[s[2]]),
                      '  on bug(_) => %s' % bug] + self.inner(s[4])
            elif k == 'lambda':
                r += ['let %s = (%s: Int) =>' % (s[1].name,
                                                 s[1].params[0][0])]
                r += self.inner(s[2])
            elif k == 'orelse':
                self.lent = []
                a, b = self.etext(s[2]), self.etext(s[3])
                r += self.lent + ['let %s = %s on odd(_) => %s' % (
                    s[1], a, b)]
            elif k == 'clause':
                r += ['.go(%s) =>' % s[1]] + self.inner(s[2])
            elif k == 'rec':
                a, b = self.put('%s', s[2]), self.put('%s', s[3])
                r += ['if %s <= 0 then' % s[1]] + ['  ' + y for y in a]
                r += ['else'] + ['  ' + y for y in b[:-1]]
                r.append(('  "r" + %s' if s[4] == 'S'
                          else '  (1 + %s) %% 1000') % b[-1])
            else:
                f, ps = s[1], []
                for p, t, d in f.params:
                    ps.append('%s: %s' % (p, TYPES[t]) + (
                        ' = ' + self.etext(d) if d is not None else ''))
                r.append('fn %s(%s): %s =' % (f.name, ', '.join(ps),
                                              TYPES[f.ret]))
                r += self.inner(s[2])
        return r

    def inner(self, body):
        return ['  ' + x for x in self.lines(body)]

    def text(self):
        self.lent = []
        return ['fn u%d(): Str =' % self.seed] + self.inner(self.body) + [
            'fn run%d() =' % self.seed,
            '  with Say = tag("o")', '  with Ask = plus(1)',
            '  with Async = ' + ('threadPool(4)' if self.seed % 2 else
                                 'deterministic()'),
            '  let r = supervise', '    on bug(_) => "bug"',
            '    u%d()' % self.seed, '  print("%d {r}")' % self.seed]

    # ---- the model. A scope is shared by the functions that see it;
    # `env` has the provider of each effect.

    def want(self):
        self.steps = 0
        try:
            x = self.run(self.body, Scope(), {'Say': 'o', 'Ask': 1})
        except Bug:
            x = 'bug'
        except (Skip, RecursionError):
            return None
        return '%d %s' % (self.seed, x)

    def tick(self, x=''):
        self.steps += 1
        if self.steps > 20000 or isinstance(x, str) and len(x) > 2000:
            raise Skip
        return x

    def run(self, body, up, env):
        sc, env = Scope(up), dict(env)
        for s in body:
            self.tick()
            k = s[0]
            if k in ('let', 'var'):
                sc.vs[s[1]] = self.value(s[3], sc, env)
            elif k == 'set':
                x = self.value(s[2], sc, env)
                sc.of(s[1])[s[1]] = x
            elif k == 'drop':
                self.value(s[1], sc, env)
            elif k == 'give':
                return self.value(s[1], sc, env)
            elif k == 'with':
                env[s[1]] = s[2]
            elif k == 'for':
                for i in range(s[2]):
                    one = Scope(sc)
                    one.vs[s[1]] = i
                    self.run(s[3], one, env)
            elif k == 'supervise':
                try:
                    sc.vs[s[1]] = self.run(s[4], sc, env)
                except Bug:
                    sc.vs[s[1]] = s[3] if s[2] == 'I' else str(s[3])
            elif k == 'lambda':
                sc.vs[s[1].name] = self.lam(s[1].params[0][0], s[2], sc)
            elif k == 'orelse':
                try:
                    sc.vs[s[1]] = self.value(s[2], sc, env)
                except Odd:
                    sc.vs[s[1]] = self.value(s[3], sc, env)
            elif k == 'clause':
                at = self.lam(s[1], s[2], sc)
                return lambda x, _, env=env: at(x, env)
            elif k == 'rec':
                if sc.of(s[1])[s[1]] <= 0:
                    return self.value(s[2], sc, env)
                x = self.value(s[3], sc, env)
                return 'r' + x if s[4] == 'S' else (1 + x) % 1000
            else:
                sc.vs[s[1].name] = (s[2], sc)

    def lam(self, p, body, sc):
        def go(x, env):
            one = Scope(sc)
            one.vs[p] = x
            return self.run(body, one, env)
        return go

    def value(self, x, sc, env):
        k = x[0]
        self.tick()
        if k == 'lit':
            return x[1]
        if k == 'var':
            if x[1] == 'twice':
                return lambda y, _: y * 2 % 1000
            v = sc.of(x[1])[x[1]]
            if isinstance(v, tuple):
                # a local function as a value: it has one parameter
                f = self.byname(x[1])
                return lambda y, env: self.enter(f, v, {f.params[0][0]: y},
                                                 env)
            return v
        if k == 'less':
            return sc.of(x[1])[x[1]] - 1
        if k == 'lend':
            return x[2]
        if k == 'fun':
            return lambda y, env: self.value(x[2], self.with_one(
                sc, x[1], y), env)
        if k == 'list':
            return [self.value(y, sc, env) for y in x[1]]
        if k == 'size':
            return len(sc.of(x[1])[x[1]])
        if k == 'call':
            args = {p: self.value(y, sc, env) for p, y in x[2] + x[3]}
            return self.enter(x[1], sc.of(x[1].name)[x[1].name], args, env)
        if k == 'go':
            o = self.value(x[1], sc, env)
            return o(self.value(x[2], sc, env), env)
        if k == 'app':
            f = sc.of(x[1])[x[1]]
            return f(self.value(x[2], sc, env), env)
        a = self.value(x[1], sc, env)
        if k == 'even':
            if a % 2:
                raise Odd
            return a
        if k == 'text':
            return '%d%s' % (a, '.' if x[1][0] == 'var' else '')
        if k == 'say':
            return self.tick(env['Say'] + a)
        if k == 'ask':
            return (a + env['Ask']) % 1000
        if k == 'div':
            if a % 5 == 0:
                raise Bug
            return 100 // (a % 5)
        if k == 'if':
            return self.value(x[2 if a % 2 == 0 else 3], sc, env)
        b = self.value(x[2], sc, env)
        return self.tick(a + b) if k == 'join' else (a * 3 + b + x[3]) % 1000

    def with_one(self, sc, n, x):
        one = Scope(sc)
        one.vs[n] = x
        return one

    def byname(self, n):
        def find(body):
            for s in body:
                if s[0] == 'fn' and s[1].name == n:
                    return s[1]
                for y in s:
                    if isinstance(y, list) and y and isinstance(y[0], tuple):
                        f = find(y)
                        if f:
                            return f
        return find(self.body)

    def enter(self, f, made, args, env):
        body, up = made
        one = Scope(up)
        one.vs.update(args)
        for p, _, d in f.params:
            if p not in args:
                one.vs[p] = self.value(d, one, env)
        return self.run(body, one, env)


def program(cases):
    out = [HEAD.rstrip()]
    for c in cases:
        out += c.text()
    return '\n'.join(out + ['fn main() =']
                     + ['  run%d()' % c.seed for c in cases]) + '\n'


if __name__ == '__main__':
    command_line(__doc__, Case, program)
