#!/usr/bin/env python3
"""Tries objects that are made under one provider and called under another.

Three effects with one operation each, and codata, have clauses that
call the operations of the others. An object is bound, kept in a list, a
record or a `var`, passed on, installed with `with`, given to a branch
of a `par`, or made in a block that a `handle` runs once or resumes
twice. In between other providers come into force.

A model here, in Python, says what is right:
- a clause runs in the scope where its object was made;
- a block that an operation is handed runs in the scope of the call;
- a function that an object keeps runs where the object was made;
- a `yield` in a clause goes to the `for` around the place where the
  object was made, or to the provider of `Yield` there.

`--shapes` says which of these a program may have beside plain clauses:
`b` a block handed to an operation, `k` a kept function, `y` a clause
that yields, `h` an object that is made where a `handle` or a `for`
answers an effect, and is called under another provider of it.

The native program runs once with freed memory overwritten and once with
live objects counted; `--eval` runs the interpreter as well.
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

HEAD = '''effect A =
  .opa(s: Str): Str
effect B =
  .opb(s: Str): Str
effect C =
  .opc(s: Str): Str
effect P =
  @multishot
  .pick(): Int
codata O =
  .go(s: Str): Str
  .alt(s: Str): Str
data Box = (o: O, n: Int)
fn same<T ..E>(f: () -> T needs ..E): T needs ..E = f()
'''
BLOCKS = '''effect W =
  .wr<..E>(f: {Str needs ..E}): Str needs ..E
'''
KEPT = '''fn over<..E>(f: keep (Str) -> Str needs ..E): O needs ..E =
  .go(s) => f(s)
  .alt(s) => f(s + "+") + "!"
'''
YIELDS = '''codata Y =
  .yo(s: Str): Str
fn coll(t: Str, log: Shared<List<Str>>): Yield<Str> =
  .yield(x) => log.update(l => l.push(t + x))
'''
# The operations of each type. `Y` is codata whose clauses may yield.
OPS = {'A': ['opa'], 'B': ['opb'], 'C': ['opc'], 'O': ['go', 'alt'],
       'W': ['wr'], 'Y': ['yo']}


class Skip(Exception):
    """A program that is too long, or has a shape that is left out."""


class Need(Exception):
    """The block needs one more answer of its `pick`."""


class Obj:
    """An object: its clauses, and what it has from where it was made.

    `handler` marks what a `handle` or a `for` answers with, and `made`
    counts the objects in the order they are made."""
    count = 0

    def __init__(self, clauses, vs, env, handler=False):
        self.clauses, self.vs, self.env = clauses, dict(vs), dict(env)
        self.handler = handler
        Obj.count += 1
        self.made = Obj.count


STALE = Obj({}, {}, {}, True)
# in `env`: the scope before the `for` or `handle` whose call it is
BEFORE = 'before'


def inside(env, **more):
    return dict(env, **more, **{BEFORE: env})


class Case:
    def __init__(self, seed, shapes):
        self.r, self.seed, self.n = random.Random(seed), seed, 0
        self.shapes, self.fns = shapes, []
        self.effects = 'ABCW' if 'b' in shapes else 'ABC'
        # what the function that is written may do: perform `pick`,
        # have clauses that yield, and use `par`
        self.picks = self.may_pick = self.yields = self.top = False
        r = self.r
        for t in self.effects + 'O' + 'Y' * ('y' in shapes):
            self.fns.append(self.plain(t))
        more = 'AABBCOOO' + 'WW' * ('b' in shapes) + 'YYY' * ('y' in shapes)
        for _ in range(r.randint(3, 6)):
            self.fns.append(self.factory(r.choice(more)))
            if r.random() < .6:
                self.fns.append(self.work('S'))
            if 'y' in shapes and r.random() < .7:
                self.fns.append(self.work('G'))
        self.fns.append(self.work('S'))
        self.main = self.work('S', top=True)
        self.by = {f['name']: f for f in self.fns}

    def name(self, c):
        self.n += 1
        return '%s%d' % (c, self.n)

    # ---- drawing. A scope lists the variables: name, type, and
    # whether they can change. `S` is a text.

    def start(self, picks, yields, top=False):
        self.picks, self.may_pick = False, picks
        self.yields, self.top = yields, top

    def params(self, counts):
        ts = self.effects + 'O' + 'YY' * self.yields
        return [(self.name('q'), self.r.choice(ts))
                for _ in range(self.r.choice(counts))]

    def done(self, name, params, ret, body):
        return {'name': name, 'params': params, 'ret': ret, 'body': body,
                'picks': self.picks, 'yields': self.yields}

    def plain(self, t):
        """A function that makes an object that needs nothing."""
        self.start(False, False)
        name = self.name('mk')
        if t == 'W':
            cs = [('wr', [], [('lit', '['), ('block',), ('lit', ']')])]
        elif t == 'Y':
            cs = [('yo', [('yield', [('lit', 'y'), ('var', 's')])],
                   [('var', 's'), ('lit', 'r')])]
        else:
            cs = [(op, [], [('lit', name[2:] + op[-1]), ('var', 's')])
                  for op in OPS[t]]
        return self.done(name, [], t, [('clauses', cs)])

    def factory(self, t):
        r = self.r
        self.start(t != 'Y', t == 'Y')
        name, params, body = self.name('mk'), self.params([0, 0, 1, 2]), []
        scope = [(n, u, False) for n, u in params]
        self.before(body, scope, r.randint(0, 3))
        if r.random() < .25:
            body.append(('give', self.obj(t, scope, 0)))
            return self.done(name, params, t, body)
        cs = []
        for op in OPS[t]:
            if op == 'wr':
                x = self.text_of(scope, 0) + [('block',)] \
                    + self.text_of(scope, 0) + [('block',)] * (
                        r.random() < .4)
                cs.append((op, [], x))
                continue
            inner, pre = scope + [('s', 'S', False)], []
            if t == 'Y':
                self.before(pre, inner, r.randint(0, 1))
                pre.append(('yield', self.text_of(inner, 0)))
            elif r.random() < .3:
                self.before(pre, inner, r.randint(1, 2))
            cs.append((op, pre, self.text_of(inner, 0)))
        return self.done(name, params, t, body + [('clauses', cs)])

    def before(self, body, scope, k):
        """Lines before a clause: a provider, or an object."""
        for _ in range(k):
            if self.r.random() < .55:
                body.append(self.install(scope))
            else:
                body.append(self.bind(scope, 'let'))

    def install(self, scope):
        e = self.r.choice(self.effects)
        return ('with', e, self.obj(e, scope, 0))

    def bind(self, scope, how):
        t = self.r.choice(self.effects + 'OO' + 'YY' * self.yields)
        n, x = self.name('v'), self.obj(t, scope, 0)
        scope.append((n, t, how == 'var'))
        return (how, n, t, x)

    def work(self, ret, top=False):
        """A function that gives a text, or yields texts (`G`)."""
        r = self.r
        self.start(not top and ret == 'S', ret == 'G' or
                   top and 'y' in self.shapes, top)
        params = [] if top else self.params([0, 1, 1])
        scope = [(n, t, False) for n, t in params]
        body = self.block(scope, r.randint(5, 9) if top
                          else r.randint(2, 5), 0)
        body.append(('out', self.text_of(scope, 0)))
        return self.done(self.name('g' if ret == 'G' else 'w'), params,
                         ret, body)

    def block(self, scope, k, deep):
        body = [self.line(scope, deep) for _ in range(k)]
        if not any(s[0] == 'out' for s in body):
            body.append(('out', self.text_of(scope, 0)))
        return body

    def line(self, scope, deep):
        r = self.r
        if self.yields and r.random() < .3:
            f = self.called(scope, 'G')
            if f and deep < 2 and r.random() < .7:
                x = self.name('x')
                return ('for', x, f[1], self.block(
                    scope + [(x, 'S', False)], r.randint(1, 2), deep + 1))
            if f and r.random() < .5:
                return ('do', f[1])
            if self.top and r.random() < .5:
                return ('collect', self.name('L'))
        k = r.random()
        if k < .22:
            return self.install(scope)
        if k < .4:
            return self.bind(scope, r.choice(['let', 'let', 'var']))
        if deep < 2:
            if k < .5:
                return ('under',) + self.install(scope)[1:] + (
                    self.block(list(scope), r.randint(1, 3), deep + 1),)
            if k < .57:
                x = self.name('x')
                return ('list', x, [self.obj('O', scope, 0)
                                    for _ in range(2)],
                        self.text_of(scope + [(x, 'O', False)], 0))
            if k < .64:
                return ('twice', self.block(list(scope), r.randint(1, 2),
                                            deep + 1))
            if k < .75:
                picks, f = self.called(scope, 'S') or (False, None)
                if picks:
                    return ('pick', f)
                if f:
                    e = r.choice('ABC')
                    # the clause runs in the scope of the `handle`
                    return ('handle', e, f, self.text_of(
                        scope + [('s', 'S', False)], 0))
        if k < .82:
            vs = [v for v in scope if v[2]]
            if vs:
                n, t, _ = r.choice(vs)
                return ('set', n, self.obj(t, scope, 0))
        if k < .88:
            n, x = self.name('bx'), self.obj('O', scope, 0)
            scope.append((n + '.o', 'O', False))
            return ('box', n, x)
        if k < .94 and self.top and deep == 0:
            keep, self.yields = self.yields, False
            still = [v for v in scope if not v[2] and v[1] != 'Y']
            s = ('par', self.name('b'), self.name('b'),
                 self.text_of(still, 0), self.text_of(still, 0))
            self.yields = keep
            return s
        return ('out', self.text_of(scope, 0))

    def called(self, scope, ret):
        """A call of a function that gives a text or yields, and
        whether it performs `pick`."""
        fs = [f for f in self.fns if f['ret'] == ret]
        if not fs:
            return None
        f = self.r.choice(fs)
        return f['picks'], self.call(f, scope, 1)

    def call(self, f, scope, deep):
        return ('call', f['name'],
                [self.obj(t, scope, deep) for _, t in f['params']])

    def obj(self, t, scope, deep):
        """An expression for an object of a type."""
        r, k = self.r, self.r.random()
        have = [n for n, u, _ in scope if u == t]
        if have and k < .35:
            return ('var', r.choice(have))
        if t == 'O' and 'k' in self.shapes and k < .5:
            keep = self.may_pick, self.yields
            self.may_pick = self.yields = False
            x = self.text_of([v for v in scope if not v[2] and v[1] != 'Y']
                             + [('z', 'S', False)], 1)
            self.may_pick, self.yields = keep
            return ('kept', x)
        if t in self.effects and k < .45:
            return ('now', t)
        if k < .52 and deep < 2:
            e = r.choice(self.effects)
            return ('made', e, self.obj(e, scope, deep + 1),
                    self.obj(t, scope, deep + 1))
        fs = [f for f in self.fns if f['ret'] == t
              and (not f['picks'] or self.may_pick)]
        # the first one takes no parameters
        f = fs[0] if deep > 1 else r.choice(fs)
        self.picks |= f['picks']
        x = self.call(f, scope, deep + 1)
        return ('same', x) if k > .93 else x

    def text_of(self, scope, deep):
        """An expression that gives a text: its parts."""
        r, out = self.r, [('lit', self.r.choice('klmn'))]
        for _ in range(r.randint(1, 2) if deep == 0 else 1):
            objs = [(n, t) for n, t, _ in scope if t in 'ABCO']
            ws = [n for n, t, _ in scope if t == 'W']
            ys = [n for n, t, _ in scope if t == 'Y']
            k = r.random()
            if 'b' in self.shapes and deep < 2 and r.random() < .25:
                on = ('var', r.choice(ws)) if ws and r.random() < .6 \
                    else None
                out.append(('wrap', on, self.text_of(scope, deep + 1)))
            elif ys and self.yields and r.random() < .5:
                out.append(('dot', ('var', r.choice(ys)), 'yo',
                            self.arg(scope, deep)))
            elif k < .5 or not objs and k < .85:
                e = r.choice('ABC')
                out.append(('op', e, OPS[e][0], self.arg(scope, deep)))
            elif k < .85:
                n, t = r.choice(objs)
                out.append(('dot', ('var', n), r.choice(OPS[t]),
                            self.arg(scope, deep)))
            elif k < .92 and self.may_pick:
                self.picks = True
                out.append(('pick',))
            else:
                out.append(('dot', self.obj('O', scope, 1),
                            r.choice(OPS['O']), self.arg(scope, deep)))
        return out

    def arg(self, scope, deep):
        if deep < 1 and self.r.random() < .4:
            return self.text_of(scope, deep + 1)
        s = [n for n, t, _ in scope if t == 'S']
        return [('var', s[-1]) if s else ('lit', '.')]

    # ---- the text. An object made under a provider of its own needs
    # lines before the expression: `lets`.

    def etext(self, x):
        if isinstance(x, list):
            return ' + '.join(self.etext(y) for y in x)
        k = x[0]
        if k == 'lit':
            return '"%s"' % x[1]
        if k in ('var', 'now'):
            return x[1]
        if k == 'call':
            return '%s_%d(%s)' % (x[1], self.seed, ', '.join(
                [self.etext(y) for y in x[2]]))
        if k == 'same':
            return 'same(() => %s)' % self.etext(x[1])
        if k == 'kept':
            return 'over(z => %s)' % self.etext(x[1])
        if k == 'op':
            return '%s(%s)' % (x[2], self.etext(x[3]))
        if k == 'dot':
            return '%s.%s(%s)' % (self.etext(x[1]), x[2], self.etext(x[3]))
        if k == 'wrap':
            on = self.etext(x[1]) + '.' if x[1] else ''
            return '%swr { %s }' % (on, self.etext(x[2]))
        if k == 'block':
            return 'f()'
        if k == 'pick':
            return '"{pick()}"'
        n, provider = self.name('t'), self.etext(x[2])
        at = len(self.lets)
        made = self.etext(x[3])
        inner = self.lets[at:]
        self.lets[at:] = ['let %s =' % n, '  with %s = %s' % (x[1], provider)
                          ] + ['    ' + y for y in inner + [made]]
        return n

    def put(self, form, *xs):
        """A line with expressions, after the lines they need."""
        self.lets = []
        ts = tuple(self.etext(x) for x in xs)
        return self.lets + [form % ts]

    def lines(self, body, out):
        """The text of some lines; `out` is what a text goes to."""
        r = []
        for s in body:
            k = s[0]
            if k == 'with':
                r += self.put('with ' + s[1] + ' = %s', s[2])
            elif k in ('let', 'var'):
                r += self.put('%s %s: %s = %%s' % s[:3], s[3])
            elif k == 'set':
                r += self.put(s[1] + ' = %s', s[2])
            elif k == 'out':
                r += self.put(out, s[1])
            elif k == 'yield':
                r += self.put('yield(%s)', s[1])
            elif k == 'collect':
                r.append('with Yield<Str> = coll("%s", log)' % s[1])
            elif k == 'do':
                r += self.put('%s', s[1])
            elif k == 'for':
                r += self.put('for ' + s[1] + ' in %s', s[2])
                r += ['  ' + y for y in self.lines(s[3], out)]
            elif k == 'under':
                r += self.put('with ' + s[1] + ' = %s', s[2])
                r += ['  ' + y for y in self.lines(s[3], out)]
            elif k == 'box':
                r += self.put('let ' + s[1] + ' = Box(%s, 1)', s[2])
            elif k == 'twice':
                r += ['for _ in 0..2'] \
                    + ['  ' + y for y in self.lines(s[1], out)]
            elif k == 'list':
                r += self.put('for ' + s[1] + ' in [%s, %s]', *s[2])
                r += ['  ' + y for y in self.put(out, s[3])]
            elif k == 'handle':
                n = self.name('h')
                r += self.put('let ' + n + ' = handle %s', s[2])
                r += ['  .%s(s) =>' % OPS[s[1]][0]]
                r += ['    ' + y for y in self.put('resume("h" + %s)', s[3])]
                r.append(out % n)
            elif k == 'pick':
                n = self.name('h')
                r += self.put('let ' + n + ' = handle %s', s[1])
                r += ['  .pick() => "<" + resume(1) + "," + resume(2) + ">"',
                      out % n]
            elif k == 'par':
                a = self.put('%s', s[3])
                b = self.put('%s', s[4])
                r += a[:-1] + b[:-1] + [
                    'par', '  %s = %s' % (s[1], a[-1]),
                    '  %s = %s' % (s[2], b[-1]),
                    out % ('%s + %s' % (s[1], s[2]))]
            elif k == 'give':
                r += self.put('%s', s[1])
            else:
                for op, pre, x in s[1]:
                    c = self.lines(pre, '') + self.put('%s', x)
                    head = '.%s(%s) =>' % (op, 'f' if op == 'wr' else 's')
                    r += [head + ' ' + c[0]] if len(c) == 1 \
                        else [head] + ['  ' + y for y in c]
        return r

    def text(self):
        r = []
        for f in self.fns:
            ps = ', '.join('%s: %s' % p for p in f['params'])
            ret = {'S': ': Str', 'G': ''}.get(f['ret'], ': ' + f['ret'])
            r.append('fn %s_%d(%s)%s =' % (f['name'], self.seed, ps, ret))
            body = self.lines(f['body'], 'yield(%s)' if f['ret'] == 'G'
                              else 'out += %s')
            if f['ret'] == 'S':
                body = ['var out = ""'] + body + ['out']
            r += ['  ' + x for x in body]
        body = ['with %s = %s_%d()' % (e, self.fns_plain(e), self.seed)
                for e in self.effects]
        if 'y' in self.shapes:
            body += ['let log: Shared<List<Str>> = Shared([])',
                     'with Yield<Str> = coll("L", log)']
        if self.seed % 2:
            body.append('with Async = threadPool(4)')
        body += ['var out = ""'] + self.lines(self.main['body'], 'out += %s')
        body.append('print("%d " + out%s)' % (
            self.seed, ' + " " + log.value.join(",")'
            if 'y' in self.shapes else ''))
        return r + ['fn run%d() =' % self.seed] + ['  ' + x for x in body]

    def fns_plain(self, t):
        return next(f['name'] for f in self.fns
                    if f['ret'] == t and not f['params'])

    # ---- the model. `env` has the provider of each effect.

    def want(self):
        """The line it prints, or None for a program left out."""
        self.steps, self.log = 0, []
        self.runs = []      # the blocks that are run again, by `picked`
        env = {}
        try:
            for e in self.effects:
                env[e] = self.enter(self.by[self.fns_plain(e)], [], env)
            env['Yield'] = self.collector('L')
            out = self.enter(self.main, [], env)
        except (Skip, RecursionError):
            return None
        more = ' ' + ','.join(self.log) if 'y' in self.shapes else ''
        return '%d %s%s' % (self.seed, out, more)

    def collector(self, name):
        o = Obj({}, {}, {})
        o.sink = lambda x: self.log.append(name + x)
        return o

    def tick(self, text=''):
        self.steps += 1
        if self.steps > 30000 or len(text) > 4000 or len(self.log) > 400:
            raise Skip
        return text

    def enter(self, f, args, env):
        self.tick()
        vs = {n: a for (n, _), a in zip(f['params'], args)}
        out = ['']

        def add(x, _):
            out[0] = self.tick(out[0] + x)

        env = dict(env)
        env.pop(BEFORE, None)
        r = self.run(f['body'], vs, env,
                     None if f['ret'] == 'G' else add)
        return out[0] if f['ret'] == 'S' else r

    def send(self, x, env):
        """A `yield`."""
        self.tick(x)
        to = env['Yield']
        if to is STALE:
            raise Skip
        if any(h.answers and to.made < h.made for h in self.runs):
            # sent already, when the block ran here the first time
            return
        to.sink(x)

    def run(self, body, vs, env, out):
        """Runs lines. A text goes to `out`, or is yielded."""
        for s in body:
            k = s[0]
            if k == 'with':
                env[s[1]] = self.value(s[2], vs, env)
            elif k in ('let', 'var'):
                vs[s[1]] = self.value(s[3], vs, env)
            elif k == 'set':
                vs[s[1]] = self.value(s[2], vs, env)
            elif k == 'box':
                vs[s[1] + '.o'] = self.value(s[2], vs, env)
            elif k == 'out':
                (out or self.send)(self.value(s[1], vs, env), env)
            elif k == 'yield':
                self.send(self.value(s[1], vs, env), env)
            elif k == 'plus':
                vs['z'] += '+'
            elif k == 'collect':
                env['Yield'] = self.collector(s[1])
            elif k == 'do':
                self.value(s[1], vs, env)
            elif k == 'for':
                to = Obj({}, {}, {}, True)
                to.sink = lambda x, s=s: self.run(
                    s[3], self.bound(vs, s[1], x), dict(env), out)
                self.value(s[2], vs, inside(env, Yield=to))
            elif k == 'under':
                p = self.value(s[2], vs, env)
                self.run(s[3], vs, dict(env, **{s[1]: p}), out)
            elif k == 'twice':
                for _ in range(2):
                    self.run(s[1], vs, dict(env), out)
            elif k == 'list':
                for o in [self.value(x, vs, env) for x in s[2]]:
                    self.run([('out', s[3])], self.bound(vs, s[1], o),
                             env, out)
            elif k == 'handle':
                h = Obj({OPS[s[1]][0]: ([], [('lit', 'h')] + s[3])}, vs, env,
                        True)
                x = self.value(s[2], vs, inside(env, **{s[1]: h}))
                self.run([('out', [('lit', x)])], vs, env, out)
            elif k == 'pick':
                x = self.picked(s[1], vs, env, [])
                self.run([('out', [('lit', x)])], vs, env, out)
            elif k == 'par':
                self.run([('out', s[3] + s[4])], vs, env, out)
            elif k == 'give':
                return self.value(s[1], vs, env)
            else:
                return Obj({op: (pre, x) for op, pre, x in s[1]}, vs, env)

    def bound(self, vs, name, x):
        """The same variables, with one more."""
        vs[name] = x
        return vs

    def picked(self, call, vs, env, answers):
        """A block that is resumed with 1, then with 2: it runs from its
        start again with the answers it had."""
        h = Obj({}, {}, {}, True)
        h.answers = list(answers)
        self.runs.append(h)
        try:
            return self.value(call, vs, inside(env, P=h))
        except Need as e:
            if e.args[0] is not h:
                raise
        finally:
            self.runs.pop()
        return '<%s,%s>' % tuple(self.picked(call, vs, env, answers + [a])
                                 for a in (1, 2))

    def perform(self, o, op, arg, env):
        """A clause runs with what its object has from its making."""
        self.tick()
        if o is STALE:
            raise Skip
        mine = dict(o.env)
        mine.pop(BEFORE, None)
        if not o.handler and 'h' not in self.shapes:
            for e, p in list(mine.items()):
                if p.handler and env.get(e) is not p:
                    mine[e] = STALE
        pre, x = o.clauses[op]
        vs = dict(o.vs, **{'f' if op == 'wr' else 's': arg, 'z': arg})
        self.run(pre, vs, mine, None)
        return self.tick(self.value(x, vs, mine))

    def value(self, x, vs, env):
        if isinstance(x, list):
            return ''.join([self.value(y, vs, env) for y in x])
        k = x[0]
        if k == 'lit':
            return x[1]
        if k == 'var':
            return vs[x[1]]
        if k == 'now':
            if env[x[1]].handler:
                # a `handle` is no value
                raise Skip
            return env[x[1]]
        if k == 'call':
            args = [self.value(a, vs, env) for a in x[2]]
            return self.enter(self.by[x[1]], args, env)
        if k == 'same':
            return self.value(x[1], vs, env)
        if k == 'kept':
            return Obj({'go': ([], x[1]),
                        'alt': ([('plus',)], x[1] + [('lit', '!')])},
                       vs, env)
        if k == 'op':
            return self.perform(env[x[1]], x[2],
                                self.value(x[3], vs, env), env)
        if k == 'dot':
            o = self.value(x[1], vs, env)
            return self.perform(o, x[2], self.value(x[3], vs, env), env)
        if k == 'wrap':
            o = self.value(x[1], vs, env) if x[1] else env['W']
            return self.perform(o, 'wr', lambda: self.value(x[2], vs, env),
                                env)
        if k == 'block':
            return vs['f']()
        if k == 'made':
            # its lines stand before the statement
            env = env.get(BEFORE, env)
            p = self.value(x[2], vs, env)
            return self.value(x[3], vs, dict(env, **{x[1]: p}))
        h = env['P']
        if h is STALE or h is not self.runs[-1]:
            # a block inside would ask again when it runs again
            raise Skip
        if not h.answers:
            raise Need(h)
        return str(h.answers.pop(0))


def program(cases):
    shapes = cases[0].shapes
    out = [HEAD.rstrip()]
    if 'b' in shapes:
        out.append(BLOCKS.rstrip())
    if 'k' in shapes:
        out.append(KEPT.rstrip())
    if 'y' in shapes:
        out.append(YIELDS.rstrip())
    for c in cases:
        out += c.text()
    out.append('fn main() =')
    out += ['  run%d()' % c.seed for c in cases]
    return '\n'.join(out) + '\n'


def compare(side, r, wants):
    got = r[1].rstrip('\n').split('\n')
    bad = []
    for g, w in zip(got, wants):
        if g != w:
            n = len(os.path.commonprefix([g, w]))
            a = max(0, n - 20)
            bad.append('%s: %s differs at %d: %r, the model %r' % (
                w.split(' ')[0], side, n, g[a:n + 40], w[a:n + 40]))
    if r[0] != 0:
        bad.append('%s: %s ends with %s' % (
            wants[min(len(got), len(wants) - 1)].split(' ')[0], side,
            tail(r[2], r[0])))
    elif len(got) != len(wants):
        bad.append('%s: %s prints %d lines of %d' % (
            wants[0].split(' ')[0], side, len(got), len(wants)))
    return bad


def batch(job):
    """The faults of the programs of some seeds, a line for each."""
    seeds, tmp, a, kind, write = job
    cases = [(c, c.want()) for c in [kind(s, a.shapes) for s in seeds]]
    cases = [(c, w) for c, w in cases if w is not None]
    if not cases:
        return 0, []
    wants = [w for _, w in cases]
    with tempfile.TemporaryDirectory(dir=tmp) as d:
        src, exe = os.path.join(d, 'objects.sndl'), os.path.join(d, 'x')
        with open(src, 'w') as f:
            f.write(write([c for c, _ in cases]))
        b = sh([SNDL, 'build'] + (['--target', a.target] if a.target else [])
               + ['-o', exe, src], {'SNDL_OUT': os.path.join(d, 'out')}, 300)
        if b[0] != 0:
            bad = ['%d: no build: %s' % (cases[0][0].seed,
                                         (b[1] + b[2])[:400])]
        else:
            bad = compare('native', sh(a.wrap.split() + [exe],
                                       {'SNDL_POISON': '1'}, 60), wants)
            live = sh(a.wrap.split() + [exe], {'SNDL_LIVE': '1'}, 60)
            m = re.search(r'live objects: (-?\d+)', live[2])
            if live[0] == 0 and (m is None or m.group(1) != '0'):
                bad.append('%d: leak: %s objects' % (
                    cases[0][0].seed, m.group(1) if m else 'no count of'))
            if a.eval:
                bad += compare('interpreter', sh([EVAL, 'run', src],
                                                 timeout=300), wants)
    if bad and len(cases) > 1:
        # each by itself, since one that stops hides the others
        each = [batch(([c.seed], tmp, a, kind, write)) for c, _ in cases]
        bad = [x for _, xs in each for x in xs] or bad
    return len(cases), bad


def command_line(doc, kind, write, shapes=None):
    """Runs the programs of a writer: `kind` draws one from a seed, and
    `write` puts several in one text."""
    p = argparse.ArgumentParser(
        description=doc,
        formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--seed', type=int, default=1)
    p.add_argument('--count', type=int, default=400)
    p.add_argument('--batch', type=int, default=20)
    p.add_argument('--jobs', type=int, default=os.cpu_count())
    p.set_defaults(shapes='')
    if shapes:
        p.add_argument('--shapes', default=shapes,
                       help='those a program may have, "" for none')
    p.add_argument('--eval', action='store_true',
                   help='the interpreter as well')
    p.add_argument('--target', help='build for it, such as linux-arm64')
    p.add_argument('--wrap', default='',
                   help='what runs a program, such as qemu-aarch64')
    p.add_argument('--show', type=int, help='prints the program of a seed')
    a = p.parse_args()
    if a.show is not None:
        c = kind(a.show, a.shapes)
        print(write([c]) + '// %s' % c.want())
        return
    tmp = os.path.join(ROOT, 'out/gen/tmp')
    os.makedirs(tmp, exist_ok=True)
    seeds = list(range(a.seed, a.seed + a.count))
    jobs = [(seeds[i:i + a.batch], tmp, a, kind, write)
            for i in range(0, len(seeds), a.batch)]
    n, k = 0, 0
    with ProcessPoolExecutor(a.jobs) as ex:
        for did, bad in ex.map(batch, jobs):
            n, k = n + did, k + len(bad)
            for x in bad:
                print(x, flush=True)
    print('%d programs, %d faults' % (n, k))
    sys.exit(1 if k else 0)


if __name__ == '__main__':
    command_line(__doc__, Case, program, 'bkyh')
