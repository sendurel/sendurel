"""What the reference says a unit prints, worked out in Python.

This is a third opinion beside the interpreter and the native code,
which share the parser, the checker and the lowering. Every function
that evaluates is a Python generator: an operation of an effect is a
`yield`, which the handler or the provider around it answers. A named
exit, a bug, a `return` and an abandoned block are Python exceptions,
so cleanups run on them as the reference says.
"""
import bisect
import collections
import heapq
import sys

from ir import walk

MAX, MIN = 2**63 - 1, -2**63


class Exit(BaseException):
    def __init__(self, name, v=None):
        self.name, self.v = name, v


class Bug(BaseException):
    def __init__(self, kind, msg=''):
        self.kind, self.msg = kind, msg


class Return(BaseException):
    def __init__(self, frame, v):
        self.frame, self.v = frame, v


class Break(BaseException):
    pass


class Continue(BaseException):
    pass


class Abort(BaseException):
    """The rest of a block is dropped: only its cleanups run."""


class Cancel(BaseException):
    """A task is told to stop where it waits."""


class Task:
    def __init__(self, gen, up):
        self.gen, self.up = gen, up
        self.fresh, self.over = True, False
        self.queued, self.waits = False, 0
        self.cancel, self.landed = False, False
        self.kids, self.joins = (), False
        self.v, self.err = None, None


class GiveUp(Exception):
    """The model cannot tell, or the run is too long."""


class Cell:
    __slots__ = ('v',)

    def __init__(self, v):
        self.v = v


class Shared(Cell):
    __slots__ = ()


class Sem:
    def __init__(self, free):
        self.most = self.free = free
        self.line = collections.deque()     # who waits, first come first


class Env:
    __slots__ = ('d', 'up', 'frame')

    def __init__(self, up=None, frame=None):
        self.d, self.up = {}, up
        self.frame = frame if frame is not None else up.frame

    def get(self, k):
        e = self
        while e is not None:
            if k in e.d:
                return e.d[k]
            e = e.up
        raise KeyError(k)


# ---- the text of a value ----

def show(v, t, top=True):
    if t == 'Str':
        return v if top else '"%s"' % v.replace('\\', '\\\\') \
            .replace('"', '\\"')
    if t == 'Bool':
        return 'true' if v else 'false'
    if t == 'Unit':
        return '()'
    if t == 'Float':
        if abs(v) >= 1e15 or v and abs(v) < 1e-4:
            raise GiveUp('the text of a large or small float')
        return repr(v)
    if t in SPAN:
        return str(v)
    k = t[0]
    if k == 'List':
        return '[%s]' % ', '.join(show(x, t[1], False) for x in v)
    if k == 'Opt':
        return 'None' if v[0] == 'None' else 'Some(%s)' % show(v[1], t[1], False)
    if k == 'Tup':
        return '(%s)' % ', '.join(show(x, y, False) for x, y in zip(v, t[1:]))
    if k == 'Map':
        if not v:
            return '[:]'
        return '[%s]' % ', '.join('%s: %s' % (show(a, t[1], False),
                                              show(b, t[2], False)) for a, b in v)
    if k == 'Set':
        return 'Set([%s])' % ', '.join(show(x, t[1], False) for x in v)
    if k == 'Dat':
        for cn, fs in show.datas[t[1]]:
            if cn == v[0]:
                n = cn.replace('@', show.tag)
                if not fs:
                    return n
                return '%s(%s)' % (n, ', '.join(
                    '%s: %s' % (f.replace('@', show.tag), show(x, ft, False))
                    for (f, ft), x in zip(fs, v[1:])))
    if k == 'Box':
        return 'Box(item: %s)' % show(v[1], t[1], False)
    raise GiveUp('show %r' % (t,))


SPAN = {'Int': (MIN, MAX), 'U8': (0, 2**8 - 1), 'U64': (0, 2**64 - 1),
        'I32': (-2**31, 2**31 - 1)}


def num(v, t='Int'):
    if t == 'Float':
        return v
    lo, hi = SPAN[t]
    if v > hi or v < lo:
        raise Bug('Overflow')
    return v


def wrap(v, t):
    lo, hi = SPAN[t]
    return (v - lo) % (hi - lo + 1) + lo


# ---- maps and sets: tuples in the order of their keys ----

def own_key(o):
    """The keys of a type with the `Ord` that `ir.ord_text` writes."""
    def less(a, b):
        x, y = a[1], b[1]
        if 'mark' in o:
            bad = o['mark'] in (x, y)
        else:
            bad = (x % o['mod'] == 1 or y % o['mod'] == 1) \
                and abs(x - y) < o['near']
        if bad:
            raise Bug('Raised', 'no order')
        return tuple(b) < tuple(a) if o['down'] else tuple(a) < tuple(b)
    return type('Own', (tuple,), {'__lt__': less})


def by_key(p):
    return p[0]


# what happened to maps and sets of more than 64 entries, for the counts
# of `run.py`, and the versions that a second place holds
SEEN, HELD = set(), {}


def held(v):
    if type(v) is tuple and len(v) > 64:
        HELD[id(v)] = v
    return v


def find(m, k, part=by_key, how='read'):
    """The place of a key, and whether it is there."""
    try:
        i = bisect.bisect_left(m, k, key=part)
        return i, i < len(m) and not k < part(m[i])
    except Bug:
        if len(m) > 64:
            SEEN.add('Ord bug, ' + how + (
                '' if how == 'read' else ' shared' if id(m) in HELD
                else ' one owner'))
        raise


def new(m, r):
    if len(m) > 64 and id(m) in HELD and r is not m:
        SEEN.add('shared')
    if len(r) > 64:
        SEEN.add('past 64')
    if len(r) > 1000:
        SEEN.add('past 1000')
    return r


def mput(m, k, v):
    i, there = find(m, k, how='put')
    return new(m, m[:i] + ((k, v),) + m[i + there:])


def mremove(m, k):
    i, there = find(m, k, how='remove')
    return new(m, m[:i] + m[i + 1:]) if there else m


def same(x):
    return x


def sadd(s, x):
    i, there = find(s, x, same, 'put')
    return s if there else new(s, s[:i] + (x,) + s[i:])


def sremove(s, x):
    i, there = find(s, x, same, 'remove')
    return new(s, s[:i] + s[i + 1:]) if there else s


def near(m, k, part, after):
    """The item at a key, else the one before or after it."""
    i, there = find(m, k, part)
    if not there and not after:
        i -= 1
    if i < 0 or i >= len(m):
        raise Exit('none')
    return m[i]


def fold(f, xs, m=()):
    for x in xs:
        m = f(m, x)
    return m


def mbetween(m, lo, hi):
    return m[find(m, lo)[0]:find(m, hi)[0]]


class Model:
    def __init__(self, unit, tag='', limit=400000):
        self.u, self.out, self.mute, self.steps = unit, [], 0, limit
        show.tag = tag
        show.datas = {**unit.datas, **{
            d: [(d, o['fields'])] for d, o in unit.ords.items()}}
        self.own = {d: own_key(o) for d, o in unit.ords.items()}
        SEEN.clear()
        HELD.clear()
        self.cur = Task(None, None)
        self.ready, self.waits = collections.deque(), []
        self.now = self.seq = 0
        self.big = {}

    def run(self):
        """The lines the unit prints, and the kind of bug that ends it."""
        g = self.body(self.u.body, Env(None, object()))
        v = None
        try:
            while True:
                m = g.send(v)
                if m[0] != '!idle':
                    raise GiveUp('nothing answers %r' % (m[:3],))
                self.cur = self.next()
                v = ('run', self.cur)
        except StopIteration:
            return self.out, None
        except Bug as b:
            return self.out, b.kind

    def next(self):
        """The task that runs now: first in, first out, and when none is
        ready the clock goes on to the first that sleeps."""
        while True:
            if self.ready:
                t = self.ready.popleft()
                t.queued = False
                if not t.over:
                    return t
            elif self.waits:
                self.now = self.waits[0][0]
                while self.waits and self.waits[0][0] == self.now:
                    _, _, t, n = heapq.heappop(self.waits)
                    if t.waits == n:
                        self.wake(t)
            else:
                raise GiveUp('no task can go on')

    def print(self, s):
        if not self.mute:
            self.out.append(s)

    # ---- blocks ----

    def block(self, b, env):
        if b.k != 'block':
            return (yield from self.ev(b, env))
        return (yield from self.rest(b.c, 0, Env(env)))

    def rest(self, xs, i, env):
        v = None
        while i < len(xs):
            x = xs[i]
            k = x.k
            if k in ('defer', 'use'):
                if k == 'use':
                    r = yield from self.ev(x.c[0], env)
                    env.d[x.a['n']] = r

                    def clean(r=r):
                        yield from self.close(r)
                else:
                    def clean(x=x):
                        yield from self.block(x.c[0], env)
                return (yield from self.cleaned(
                    self.rest(xs, i + 1, env), clean))
            if k == 'with':
                p = yield from self.ev(x.c[0], env)
                return (yield from self.owned(p, self.under(
                    x.a['e'], p, self.rest(xs, i + 1, env))))
            v = yield from self.ev(x, env)
            i += 1
        return v

    def cleaned(self, g, clean):
        try:
            v = yield from g
        except GeneratorExit:
            raise
        except BaseException as e:
            if isinstance(e, GiveUp):
                raise
            try:
                yield from clean()
            except Bug as b:
                if isinstance(e, Bug):
                    raise e
                raise b
            raise e
        yield from clean()
        return v

    def owned(self, p, g):
        """Runs g and closes the resources that the provider p owns."""
        def clean():
            for r in reversed(p[3]):
                yield from self.close(r)
        return self.cleaned(g, clean) if p[3] else g

    def close(self, r):
        if r[0] == 'guard':
            self.print('close ' + r[1])
            return
        for x in reversed(r):
            yield from self.close(x)

    def step(self, g, v, ex=None):
        """Runs g to its next operation: (False, it), or (True, value)."""
        try:
            return False, (g.throw(ex) if ex is not None else g.send(v))
        except StopIteration as s:
            return True, s.value

    def pump(self, g, eff, v=None, ex=None):
        """Runs g to an operation of `eff` or its end, as `step` says.
        Every other operation goes to what is around."""
        while True:
            end, m = self.step(g, v, ex)
            ex = None
            if end or m[0] == eff:
                return end, m
            try:
                v = yield m
            except (GiveUp, GeneratorExit):
                raise
            except BaseException as e:
                ex = e

    def drop(self, g):
        """Leaves a block that waits at an operation: its cleanups run."""
        try:
            yield from self.pump(g, None, None, Abort())
        except Abort:
            pass

    def under(self, eff, prov, g):
        """Runs g with a provider of `eff` around it."""
        v, ex = None, None
        while True:
            end, m = yield from self.pump(g, eff, v, ex)
            if end:
                return m
            v, ex = None, None
            try:
                v = yield from self.method(prov, m[1], m[2])
            except (Exit, Bug) as e:
                ex = e

    def method(self, o, op, args):
        env = Env(o[1])
        env.frame = object()
        ps, b = o[2][op]
        for p, v in zip(ps, args):
            env.d[p] = v
        return (yield from self.body(b, env))

    def body(self, b, env):
        try:
            return (yield from self.block(b, env))
        except Return as r:
            if r.frame is env.frame:
                return r.v
            raise

    def call(self, f, args, env0=None, targs=None):
        """Calls a function of the unit, or a local one."""
        if f in self.u.objs:
            o = self.u.objs[f]
            env = Env(None, object())
            for (p, _, _), v in zip(o.params, args):
                env.d[p] = v
            own = [(g, ('guard', t, n)) for g, t, n in o.own or []]
            env.d.update(own)

            def make():
                if o.state:
                    env.d[o.state[0]] = Cell(
                        (yield from self.ev(o.state[2], env)))
                return env
            used = {n.a['n'] for _, b in o.clauses.values()
                    for n in walk(b) if n.k == 'meth'}

            def clean(gs):
                for _, r in reversed(gs):
                    yield from self.close(r)
            try:
                yield from make()
            except Bug:
                yield from clean(own)
                raise
            yield from clean([g for g in own if g[0] not in used])
            return ('obj', env, o.clauses,
                    [r for g, r in own if g in used])
        if f in self.u.fns:
            fn, env, b = self.u.fns[f], Env(None, object()), self.u.fns[f].body
        else:
            fn, up, b = env0.get(f)
            env = Env(up, object())
        env.d.update(targs or {})
        j = 0
        for (p, _, m) in fn.params:
            env.d[p] = held(args[j])
            j += 1
        return (yield from self.body(b, env))

    # ---- expressions and statements ----

    def ev(self, n, env):
        self.steps -= 1
        if self.steps < 0:
            raise GiveUp('steps')
        return (yield from getattr(self, 'e_' + n.k)(n, env))

    def evs(self, ns, env):
        out = []
        for x in ns:
            out.append((yield from self.ev(x, env)))
        return out

    def e_lit(self, n, env):
        return n.a['v']
        yield

    def e_empty(self, n, env):
        return ('None',) if n.t[0] == 'Opt' else ()
        yield

    def e_ref(self, n, env):
        v = env.get(n.a['n'])
        return v.v if type(v) is Cell else v
        yield

    def e_paren(self, n, env):
        return (yield from self.ev(n.c[0], env))

    def e_block(self, n, env):
        return (yield from self.block(n, env))

    def e_pass(self, n, env):
        return None
        yield

    def e_bin(self, n, env):
        o = n.a['op']
        a = yield from self.ev(n.c[0], env)
        if o == 'and':
            return (yield from self.ev(n.c[1], env)) if a else False
        if o == 'or':
            return True if a else (yield from self.ev(n.c[1], env))
        b = yield from self.ev(n.c[1], env)
        return self.arith(o, a, b, n.c[0].t)

    def arith(self, o, a, b, t):
        if o == '+':
            return num(a + b, t) if t in SPAN else a + b
        if o == '-':
            return num(a - b, t)
        if o == '*':
            return num(a * b, t)
        if o in ('+%', '-%', '*%'):
            return wrap({'+': a + b, '-': a - b, '*': a * b}[o[0]], t)
        if o == '/' and t == 'Float':
            return a / b
        if o in '/%':
            if b == 0:
                raise Bug('DivisionByZero')
            return num(a // b, t) if o == '/' else a % b
        if o == '::':
            return (a,) + b
        return {'==': lambda: a == b, '!=': lambda: a != b,
                '<': lambda: a < b, '<=': lambda: a <= b,
                '>': lambda: a > b, '>=': lambda: a >= b}[o]()

    def e_not(self, n, env):
        return not (yield from self.ev(n.c[0], env))

    def e_neg(self, n, env):
        return num(-(yield from self.ev(n.c[0], env)), n.t)

    def e_if(self, n, env):
        e = Env(env)
        c = yield from self.ev(n.c[0], e)
        if c:
            return (yield from self.block(n.c[1], e))
        if len(n.c) > 2:
            return (yield from self.block(n.c[2], env))

    e_ifs = e_if

    def e_list(self, n, env):
        return tuple((yield from self.evs(n.c, env)))

    e_tup = e_list

    def e_map(self, n, env):
        vs = yield from self.evs(n.c, env)
        return asmap(zip(vs[::2], vs[1::2]))

    def e_some(self, n, env):
        return ('Some', (yield from self.ev(n.c[0], env)))

    def e_boxed(self, n, env):
        return ('Box', (yield from self.ev(n.c[0], env)))

    def e_con(self, n, env):
        v = (n.a['case'],) + tuple((yield from self.evs(n.c, env)))
        own = self.own.get(n.a['case'])
        return own(v) if own else v

    def fidx(self, t, f):
        if t[0] == 'Box':
            return 1
        if t[1] in self.own:
            return 1 + [x for x, _ in self.u.ords[t[1]]['fields']].index(f)
        return 1 + [x for x, _ in self.u.datas[t[1]][0][1]].index(f)

    def e_field(self, n, env):
        v = yield from self.ev(n.c[0], env)
        return v[self.fidx(n.c[0].t, n.a['f'])]

    def e_tupat(self, n, env):
        return (yield from self.ev(n.c[0], env))[n.a['i']]

    def index(self, c, i, t):
        if t[0] == 'Map':
            j, there = find(c, i)
            if there:
                return c[j][1]
            raise Bug('KeyMissing')
        if i < 0 or i >= len(c):
            raise Bug('IndexOutOfRange')
        return c[i]

    def e_at(self, n, env):
        c = yield from self.ev(n.c[0], env)
        i = yield from self.ev(n.c[1], env)
        return self.index(c, i, n.c[0].t)

    def e_upd(self, n, env):
        vs = yield from self.evs(n.c, env)
        r = list(vs[0])
        for f, v in zip(n.a['fs'], vs[1:]):
            r[self.fidx(n.t, f)] = v
        return tuple(r)

    def store(self, c, i, v, t):
        if t[0] == 'Map':
            return mput(c, i, v)
        self.index(c, i, t)
        return c[:i] + (v,) + c[i + 1:]

    def e_updat(self, n, env):
        c, i, v = yield from self.evs(n.c, env)
        return self.store(c, i, v, n.t)

    def e_interp(self, n, env):
        out = ''
        for p in n.a['ps']:
            if isinstance(p, str):
                out += p
            else:
                out += show((yield from self.ev(n.c[p], env)),
                            self.inst(n.c[p].t, env))
        return out

    def e_call(self, n, env):
        a, args, j = n.a, [], 0
        for m in a['m']:
            if m:
                args.append(env.get(m))
            else:
                args.append((yield from self.ev(n.c[j], env)))
                j += 1
        if a['f'] == 'pop':
            xs = args[0].v
            x = first(xs)
            args[0].v = xs[1:]
            return x
        ts = {v: self.inst(t, env) for v, t in (a.get('targs') or {}).items()}
        return (yield from self.call(a['f'], args, env, targs=ts))

    def inst(self, t, env):
        """A type with the variables of the function around replaced."""
        if not isinstance(t, tuple):
            return t
        if t and t[0] == 'Var':
            return env.get(t[1])
        return tuple(self.inst(x, env) for x in t)

    def e_become(self, n, env):
        return (yield from self.ev(n.c[0], env))

    def e_weigh(self, n, env):
        v = yield from self.ev(n.c[0], env)
        return (yield from self.weigh(v, self.inst(n.c[0].t, env)))

    def weigh(self, v, t):
        if t in ('Int', 'U8', 'I32'):
            return v
        if isinstance(t, str):
            return {'Str': lambda: len(v.encode()), 'Bool': lambda: int(v),
                    'Float': lambda: 3, 'U64': lambda: 5}[t]()
        k = t[0]
        if k == 'Dat':
            p, b = self.u.weighs[t[1]]
            env = Env(None, object())
            env.d[p] = v
            return (yield from self.body(b, env))
        if k == 'Opt':
            return 0 if v[0] == 'None' \
                else num((yield from self.weigh(v[1], t[1])) + 1)
        if k == 'Box':
            return (yield from self.weigh(v[1], t[1]))
        if k == 'Tup':
            a = num((yield from self.weigh(v[0], t[1])) * 2)
            return num(a + (yield from self.weigh(v[1], t[2])))
        ws = []
        for x in v:
            ws.append((yield from self.weigh(
                x[1] if k == 'Map' else x, t[-1])))
        s = 0
        for w in ws:
            s = num(s + w)
        return s

    def e_num(self, n, env):
        return n.a['v']
        yield

    def e_conv(self, n, env):
        v = yield from self.ev(n.c[0], env)
        if n.t == 'Float':
            return float(v)
        if n.a['how'] == 'wrap':
            return wrap(v, n.t)
        if n.a['how'] == 'try' and not SPAN[n.t][0] <= v <= SPAN[n.t][1]:
            raise Exit('overflow')
        return num(v, n.t)

    def e_confn(self, n, env):
        def go(x):
            return (n.a['case'], x)
            yield
        return go
        yield

    def e_dotfn(self, n, env):
        def go(x):
            return x[1 + n.a.get('i', 0)]
            yield
        return go
        yield

    def e_fnref(self, n, env):
        f = n.a['f']

        def go(*args):
            return (yield from self.call(f, list(args), env))
        return go
        yield

    def e_callv(self, n, env):
        vs = yield from self.evs(n.c, env)
        return (yield from vs[0](*vs[1:]))

    def e_lam(self, n, env):
        ps, b = n.a['ps'], n.c[0]

        def go(*args):
            e = Env(env, object() if n.a.get('arrow') else None)
            for p, v in zip(ps, args):
                if isinstance(p, str):
                    e.d[p] = v
                else:
                    self.match(p, v, e.d)
            if n.a.get('arrow'):
                return (yield from self.body(b, e))
            return (yield from self.block(b, e))
        return go
        yield

    def e_perform(self, n, env):
        args = yield from self.evs(n.c, env)
        return (yield (n.a['e'], n.a['op'], args))

    def e_meth(self, n, env):
        o = env.get(n.a['n'])
        args = yield from self.evs(n.c, env)
        if o[0] == 'guard':
            return o[2]
        if o[0] == 'lazy':
            if o[1].v is None:
                o[1].v = [(yield from o[2]())]
            return o[1].v[0]
        return (yield from self.method(o, n.a['op'], args))

    def e_resume(self, n, env):
        vs = yield from self.evs(n.c, env)
        return (yield from env.get('$resume')(vs[0] if vs else None))

    def e_bi(self, n, env):
        vs = yield from self.evs(n.c, env)
        return (yield from BI[n.a['f']](self, *vs))

    def e_orelse(self, n, env):
        try:
            return (yield from self.ev(n.c[0], env))
        except Exit:
            pass
        return (yield from self.block(n.c[1], env))

    def on(self, e, cl, bodies, env):
        for (nm, v), b in zip(cl, bodies):
            if nm == e.name:
                x = Env(env)
                if v:
                    x.d[v] = e.v
                return (yield from self.block(b, x))
        raise e

    def e_on(self, n, env):
        try:
            return (yield from self.ev(n.c[0], env))
        except Exit as x:
            e = x
        return (yield from self.on(e, n.a['cl'], n.c[1:], env))

    e_lexit = e_on

    def e_exit(self, n, env):
        v = (yield from self.ev(n.c[0], env)) if n.c else None
        raise Exit(n.a['e'], v)

    def e_return(self, n, env):
        v = (yield from self.ev(n.c[0], env)) if n.c else None
        raise Return(env.frame, v)

    def e_break(self, n, env):
        raise Break()
        yield

    def e_continue(self, n, env):
        raise Continue()
        yield

    def e_bug(self, n, env):
        raise Bug('Raised', (yield from self.ev(n.c[0], env)))

    # ---- patterns ----

    def match(self, p, v, d):
        k = p[0]
        if k == '_':
            return True
        if k == 'v':
            d[p[1]] = v
            return True
        if k == 'lit':
            return v == p[1]
        if k == 'rng':
            return p[1] <= v <= p[2]
        if k == 'con':
            return v[0] == p[1] and all(
                self.match(q, x, d) for q, x in zip(p[2], v[1:]))
        if k == 'tup':
            return all(self.match(q, x, d) for q, x in zip(p[1], v))
        if k == 'cons':
            return len(v) > 0 and self.match(p[1], v[0], d) \
                and self.match(p[2], v[1:], d)
        if k == 'lst':
            return len(v) == len(p[1]) and all(
                self.match(q, x, d) for q, x in zip(p[1], v))
        if k == 'lstr':
            i, j = len(p[1]), len(v) - len(p[3])
            return i <= j and all(
                self.match(q, x, d) for q, x in zip(p[1], v)) and self.match(
                p[2], v[i:j], d) and all(
                self.match(q, x, d) for q, x in zip(p[3], v[j:]))
        if k == 'rec':
            return (not p[1] or v[0] == p[1]) and all(
                self.match(q, v[1 + i], d) for _, i, q in p[2])
        if k == 'or':
            return any(self.match(q, v, d) for q in p[1])
        if k == 'as':
            d[p[2]] = v
            return self.match(p[1], v, d)
        raise ValueError(p)

    def e_is(self, n, env):
        v = yield from self.ev(n.c[0], env)
        return self.match(n.a['p'], v, env.d)

    def e_match(self, n, env):
        v = yield from self.ev(n.c[0], env)
        j = 1
        for p, g in n.a['arms']:
            e = Env(env)
            ok = self.match(p, v, e.d)
            if g:
                if ok:
                    ok = yield from self.ev(n.c[j], e)
                j += 1
            if ok:
                return (yield from self.block(n.c[j], e))
            j += 1
        raise GiveUp('no arm')

    # ---- statements ----

    def e_blank(self, n, env):
        return ()
        yield

    def e_let(self, n, env):
        v = yield from self.ev(n.c[0], env)
        env.d[n.a['n']] = held(v) if n.c[0].k == 'ref' else v

    def e_var(self, n, env):
        v = yield from self.ev(n.c[0], env)
        env.d[n.a['n']] = Cell(held(v) if n.c[0].k == 'ref' else v)

    def e_letp(self, n, env):
        try:
            v = yield from self.ev(n.c[0], env)
            if self.match(n.a['p'], v, env.d):
                return
        except Exit:
            if len(n.c) < 2:
                raise
        yield from self.ev(n.c[1], env)
        raise GiveUp('letp')

    def get(self, v, path, idx, t):
        for s in path:
            if s is None:
                v = self.index(v, idx.pop(0), t)
                t = t[1] if t[0] == 'List' else t[2]
            else:
                j = self.fidx(t, s)
                v, t = v[j], self.ftype(t, s)
        return v

    def ftype(self, t, f):
        return dict(self.u.datas[t[1]][0][1])[f]

    def put(self, v, path, idx, t, x):
        if not path:
            return x
        s = path[0]
        if s is None:
            i = idx[0]
            et = t[1] if t[0] == 'List' else t[2]
            if len(path) == 1:
                return self.store(v, i, x, t)
            old = self.index(v, i, t)
            return self.store(v, i, self.put(old, path[1:], idx[1:], et, x), t)
        j = self.fidx(t, s)
        r = list(v)
        r[j] = self.put(v[j], path[1:], idx, self.ftype(t, s), x)
        return tuple(r)

    def e_asg(self, n, env):
        a, cell = n.a, env.get(n.a['n'])
        path = a['path']
        idx = yield from self.evs(n.c[:-1], env)
        # x .= f(y) holds the whole call, f(x, y)
        v = yield from self.ev(n.c[-1], env)
        if a['op'] not in ('=', '.='):
            old = self.get(cell.v, path, list(idx), a['ty'])
            t = a['vt']
            v = self.arith(a['op'][0], old, v, t)
        was = cell.v
        cell.v = self.put(was, path, idx, a['ty'], v)
        if a['ty'][0] in ('Map', 'Set') and len(was) != len(cell.v):
            self.sizes(cell, len(cell.v))

    def sizes(self, cell, n):
        """Counts when a large map gets small, and large again."""
        if n > 64:
            if self.big.get(cell) == 2:
                SEEN.add('past 64 again')
            self.big[cell] = 1
        elif n <= 32 and self.big.get(cell) == 1:
            SEEN.add('back at 32')
            self.big[cell] = 2

    def e_print(self, n, env):
        self.print((yield from self.ev(n.c[0], env)))

    def e_expr(self, n, env):
        yield from self.ev(n.c[0], env)

    e_drop = e_expr

    def e_lfn(self, n, env):
        f = n.a['fn']
        env.d[f.name] = (f, env, n.c[0])
        return
        yield

    def round(self, n, b, env):
        """One round of a loop: False when it is left."""
        try:
            yield from self.block(b, env)
        except Break:
            return False
        except Continue:
            pass
        return True

    def e_for(self, n, env):
        it = n.c[0]
        if it.k == 'gen':
            g = self.ev(it.c[0], env)
            while True:
                end, m = yield from self.pump(g, 'Yield')
                if end:
                    return
                e = Env(env)
                self.match(n.a['p'], m[2][0], e.d)
                try:
                    go = yield from self.round(n, n.c[1], e)
                except (GiveUp, GeneratorExit):
                    raise
                except BaseException:
                    yield from self.drop(g)
                    raise
                if not go:
                    yield from self.drop(g)
                    return
        for x in (yield from self.ev(it, env)):
            e = Env(env)
            self.match(n.a['p'], x, e.d)
            if not (yield from self.round(n, n.c[1], e)):
                return

    def e_loop(self, n, env):
        for i in range(1, n.a['max'] + 1):
            e = Env(env)
            e.d[n.a['n']] = i
            if not (yield from self.round(n, n.c[0], e)):
                return

    # ---- handlers ----

    def e_gen(self, n, env):
        return (yield from self.ev(n.c[0], env))

    def e_withb(self, n, env):
        p = yield from self.ev(n.c[0], env)
        return (yield from self.owned(p, self.under(
            n.a['e'], p, self.block(n.c[1], env))))

    def e_handle(self, n, env):
        a, nops = n.a, len(n.a['ops'])
        clauses = {}
        for i, (o, ps) in enumerate(a['ops']):
            clauses[o] = (ps, n.c[1 + i])
        rest = n.c[1 + nops:]
        done = rest.pop(0) if a['done'] is not None else None

        def end(v):
            if done is None:
                return v
            e = Env(env)
            if a['done']:
                e.d[a['done']] = v
            return (yield from self.block(done, e))

        def clause(m, resume, g):
            used = [False]

            def res(v):
                used[0] = True
                return (yield from resume(v))
            ps, b = clauses[m[1]]
            e = Env(env)
            e.d['$resume'] = res
            for p, v in zip(ps, m[2]):
                e.d[p] = v
            try:
                r = yield from self.block(b, e)
            except BaseException as x:
                if not used[0] and not isinstance(x, (GiveUp, GeneratorExit)):
                    yield from self.drop(g)
                raise
            if not used[0]:
                yield from self.drop(g)
            return r

        if a.get('multi'):
            # each resume runs the block again from its start, with the
            # answers so far, and prints only what comes after them
            def drive(answers):
                g, k = self.ev(n.c[0], env), 0
                muted, v = bool(answers), None
                self.mute += muted
                try:
                    while True:
                        end_, m = self.step(g, v)
                        if end_:
                            break
                        if m[0] != a['e']:
                            raise GiveUp('an outer operation in a search')
                        if k == len(answers):
                            break
                        v = answers[k]
                        k += 1
                        if k == len(answers):
                            self.mute -= 1
                            muted = False
                except Exit as x:
                    ex = x
                else:
                    ex = None
                finally:
                    self.mute -= muted
                if ex is not None:
                    return (yield from self.on(ex, a['ons'], rest, env))
                if end_:
                    return (yield from end(m))
                return (yield from clause(
                    m, lambda v: drive(answers + [v]), g))
            return (yield from drive([]))

        g = self.ev(n.c[0], env)

        def drive1(v):
            try:
                end_, m = yield from self.pump(g, a['e'], v)
            except Exit as x:
                ex = x
            else:
                if end_:
                    return (yield from end(m))
                return (yield from clause(m, drive1, g))
            return (yield from self.on(ex, a['ons'], rest, env))
        return (yield from drive1(None))

    # ---- std/search ----

    def e_choose(self, n, env):
        xs = yield from self.ev(n.c[0], env)
        return (yield ('Search', 'choose', [xs]))

    def e_require(self, n, env):
        if not (yield from self.ev(n.c[0], env)):
            yield ('Search', 'fail', [])

    def e_fail(self, n, env):
        yield ('Search', 'fail', [])

    def e_cost(self, n, env):
        yield ('Cost', 'cost', [(yield from self.ev(n.c[0], env))])

    def branch(self, b, picks):
        """One branch of a search, from the start with the picks so far.
        It prints only what comes after them. What it comes to, and its
        cost: ('open', the options), ('fail',) or ('done', the value)."""
        g, v, k, spent, muted = b(), None, 0, 0, bool(picks)
        self.mute += muted
        try:
            while True:
                end, m = self.step(g, v)
                v = None
                if end:
                    return ('done', m), spent
                if m[0] == 'Cost':
                    if m[2][0] < 0:
                        raise Bug('Raised')
                    spent = num(spent + m[2][0])
                elif m[0] != 'Search':
                    raise GiveUp('an outer operation in a search')
                elif m[1] == 'fail':
                    return ('fail',), spent
                elif k == len(picks):
                    return ('open', m[2][0]), spent
                else:
                    v = picks[k]
                    k += 1
                    if k == len(picks):
                        self.mute -= 1
                        muted = False
        finally:
            self.mute -= muted

    # ---- tasks ----

    def e_par(self, n, env):
        vs = yield from self.tasks([self.block(x, Env(env)) for x in n.c])
        for nm, v in zip(n.a['ns'], vs):
            if nm != '_':
                env.d[nm] = v

    def e_chan(self, n, env):
        raise GiveUp('a channel')
        yield

    def nap(self, ms):
        """The task waits. Its driver sends it on when its time comes."""
        self.seq += 1
        t = self.cur
        heapq.heappush(self.waits, (self.now + ms, self.seq, t, t.waits))
        yield ('!idle', None, None)

    def wake(self, t):
        """Puts a task that waits in the queue of those that can run."""
        if not t.queued and not t.over:
            t.queued = True
            t.waits += 1
            self.ready.append(t)

    def stop(self, t):
        """Tells a task to end: its own tasks first. It ends when its
        turn comes. One that has not run yet starts, and ends where it
        first waits; one that waits for its tasks waits on for them."""
        if t.over or t.cancel:
            return
        t.cancel = True
        for k in list(t.kids) if t.joins else ():
            self.stop(k)
        if not t.joins:
            self.wake(t)

    def tasks(self, gens, race=False):
        """Runs the branches as tasks. This task drives them: an
        operation of one goes on to what is around the `par`."""
        me = self.cur
        kids = [Task(g, me) for g in gens]
        for k in kids:
            k.cancel = me.cancel and not me.landed
            self.wake(k)
        left, won = list(kids), None
        me.kids, me.joins = left, True
        while True:
            try:
                r = yield ('!idle', None, None)
            except BaseException:
                me.joins = False
                raise
            if r[1] is me:
                break
            k = r[1]
            while k.up is not me:
                k = k.up
            if r[1] is k and k.cancel and not k.fresh and not k.landed:
                k.landed = True
                end = yield from self.turn(k, None, Cancel())
            else:
                v, k.fresh = None if k.fresh else r, False
                end = yield from self.turn(k, v)
            if not end and r[1] is k and not k.joins and k.cancel \
                    and not k.landed:
                k.landed = True
                end = yield from self.turn(k, None, Cancel())
            if not end:
                continue
            left.remove(k)
            if won is None and not isinstance(k.err, Cancel) and (
                    k.err is not None or race or not left):
                won = k
                for j in list(left):
                    self.stop(j)
            if not left:
                self.wake(me)
        me.joins = False
        if won.err is not None:
            raise won.err
        return won.v if race else [k.v for k in kids]

    def turn(self, k, v, ex=None):
        """Runs a task until it waits or ends, and says whether it ended."""
        while True:
            try:
                end, m = self.step(k.gen, v, ex)
            except (Exit, Bug, Cancel) as e:
                k.err, k.over = e, True
                return True
            v, ex = None, None
            if end:
                k.v, k.over = m, True
                return True
            if m[0] == '!idle':
                return False
            try:
                v = yield m
            except (Exit, Bug) as e:
                ex = e

    def e_race(self, n, env):
        return (yield from self.tasks(
            [self.block(x, Env(env)) for x in n.c], True))

    def e_supervise(self, n, env):
        try:
            return (yield from self.block(n.c[1], env))
        except Bug as b:
            bug = b
        e = Env(env)
        e.d[n.a['v']] = ('bug', bug.kind)
        return (yield from self.block(n.c[0], e))


# ---- the library and the prelude, by the names of ir.BI_TEXT ----

def pure(f):
    def go(m, *args):
        return f(*args)
        yield
    return go


def first(xs):
    if not xs:
        raise Exit('empty')
    return xs[0]


def at(xs, i):
    if i < 0 or i >= len(xs):
        raise Exit('none')
    return xs[i]


def some(o):
    if o[0] == 'None':
        raise Exit('none')
    return o[1]


def mget(m, k):
    i, there = find(m, k)
    if there:
        return m[i][1]
    raise Exit('none')


def asmap(ps):
    return fold(lambda m, p: mput(m, *p), ps)


def count(n):
    if n < 0:
        raise Bug('Raised')
    return n


def parse_int(s):
    t = s[1:] if s[:1] in '+-' else s
    if not t.isdigit():
        raise Exit('bad')
    return int(s)


def distinct(xs):
    out = []
    for x in xs:
        if x not in out:
            out.append(x)
    return tuple(out)


def total(xs):
    n = 0
    for x in xs:
        n = num(n + x)
    return n


def i_map(m, xs, f):
    out = []
    for x in xs:
        out.append((yield from f(x)))
    return tuple(out)


def i_filter(m, xs, f):
    out = []
    for x in xs:
        if (yield from f(x)):
            out.append(x)
    return tuple(out)


def i_flat(m, xs, f):
    out = ()
    for x in xs:
        out += yield from f(x)
    return out


def i_any(m, xs, f):
    for x in xs:
        if (yield from f(x)):
            return True
    return False


def i_all(m, xs, f):
    for x in xs:
        if not (yield from f(x)):
            return False
    return True


def i_find(m, xs, f):
    for x in xs:
        if (yield from f(x)):
            return x
    raise Exit('none')


def i_fold(m, xs, a, f):
    for x in xs:
        a = yield from f(a, x)
    return a


def i_mapvals(m, d, f):
    out = []
    for k, v in d:
        out.append((k, (yield from f(v))))
    return tuple(out)


def i_mapupd(m, d, k, v, f):
    i, there = find(d, k)
    x = yield from f(d[i][1] if there else v)
    return mput(d, k, x)


def i_run(m, b):
    return (yield from b())


def i_app(m, x, f):
    return (yield from f(x))


def i_twice(m, x, f):
    return (yield from f((yield from f(x))))


def deep(m, b, picks=()):
    """The solutions of a search, depth first, as they are found."""
    r, _ = m.branch(b, picks)
    if r[0] == 'done':
        yield r[1]
    elif r[0] == 'open':
        for x in r[1]:
            yield from deep(m, b, picks + (x,))


def i_search_all(m, b):
    return tuple(deep(m, b))
    yield


def i_search_count(m, b):
    return len(tuple(deep(m, b)))
    yield


def i_search_take(m, n, b):
    if n < 0:
        raise Bug('Raised')
    out = []
    if n > 0:
        for x in deep(m, b):
            out.append(x)
            if len(out) == n:
                break
    return tuple(out)
    yield


def i_search_first(m, b):
    for x in deep(m, b):
        return x
    raise Exit('none')
    yield


def i_search_breadth(m, b):
    # the open branches, in the order they were reached
    todo = []

    def go(picks):
        r, _ = m.branch(b, picks)
        if r[0] == 'open' and r[1]:
            todo.append((picks, r[1]))
        elif r[0] == 'done':
            yield ('Yield', 'yield', [r[1]])
    yield from go(())
    while todo:
        picks, xs = todo.pop(0)
        for x in xs:
            yield from go(picks + (x,))


def i_search_cheap(m, b):
    # by cost, then by the order in which they were reached
    todo, reached = [], 0

    def go(picks):
        r, spent = m.branch(b, picks)
        if r[0] == 'done' or r[0] == 'open' and r[1]:
            heapq.heappush(todo, (spent, reached, r, picks))
    go(())
    while todo:
        spent, _, r, picks = heapq.heappop(todo)
        if r[0] == 'done':
            yield ('Yield', 'yield', [(spent, r[1])])
            continue
        for x in r[1]:
            reached += 1
            go(picks + (x,))


def near_sum(x, y, parts):
    """Whether two sums of the parts differ by rounding only."""
    all_ = 0.0
    for p in parts:
        all_ += abs(p)
    if all_ != all_:
        return x != x and y != y
    if all_ > 1.7976931348623157e308:
        return True
    if x != x or y != y:
        return False
    return abs(y - x) <= all_ * 2.220446049250313e-16 * len(parts)


def i_guarded(m, tag, b):
    def clean():
        m.print('close ' + tag)
        return
        yield
    return (yield from m.cleaned(b(), clean))


def i_deferred(m, tag, b):
    def clean():
        m.print('defer ' + tag)
        return
        yield
    return (yield from m.cleaned(b(), clean))


def i_again(m, n, b):
    out = []
    for _ in range(n):
        out.append((yield from b()))
    return tuple(out)


def i_tooption(m, b):
    try:
        return ('Some', (yield from b()))
    except Exit as e:
        if e.name != 'none':
            raise
    return ('None',)


def collect(m, b):
    g, out = b(), []
    while True:
        end, x = yield from m.pump(g, 'Yield')
        if end:
            return out
        out.append(x[2][0])


def i_tolist(m, b):
    return tuple((yield from collect(m, b)))


def i_tomap(m, b):
    return asmap((yield from collect(m, b)))


def i_takegen(m, n, b):
    if n < 0:
        raise Bug('Raised')
    if n == 0:
        return ()
    g, out = b(), []
    while True:
        end, x = yield from m.pump(g, 'Yield')
        if end:
            return tuple(out)
        out.append(x[2][0])
        if len(out) == n:
            yield from m.drop(g)
            return tuple(out)


def i_keepfn(m, f):
    def go(x):
        return (yield from f(x))
    return go
    yield


def i_compose(m, f, g):
    def go(x):
        return (yield from g((yield from f(x))))
    return go
    yield


def i_bugof(m, b):
    try:
        yield from b()
    except Bug as e:
        return e.kind
    raise Bug('AssertFailed')


def i_boxmap(m, b, f):
    return ('Box', (yield from f(b[1])))


def i_sortby(m, xs, f):
    ks = []
    for x in xs:
        ks.append(((yield from f(x)), x))
    return tuple(x for _, x in sorted(ks, key=lambda p: p[0]))


def i_shared(m, v):
    return Shared(v)
    yield


BROKEN = object()


def held_value(c):
    if c.v is BROKEN:
        raise Bug('Raised')
    return c.v


def i_shupd(m, c, f):
    old = held_value(c)
    # a bug, a cancel or an abandoned block breaks the cell
    c.v = BROKEN
    try:
        c.v = yield from f(old)
    except (Exit, Return, Break, Continue):
        c.v = old
        raise


def i_shread(m, c, f):
    return (yield from f(held_value(c)))


def i_atswap(m, c, v):
    old, c.v = c.v, v
    return old
    yield


def i_atadd(m, c, d):
    old, c.v = c.v, wrap(c.v + d, 'Int')
    return old
    yield


def i_atcas(m, c, want, v):
    ok = c.v == want
    if ok:
        c.v = v
    return ok
    yield


def i_semaphore(m, n=1):
    if n < 1:
        raise Bug('Raised')
    return Sem(n)
    yield


def i_acquire(m, s):
    if s.free > 0:
        s.free -= 1
        return
    me = [m.cur, False]
    s.line.append(me)
    try:
        yield ('!idle', None, None)
    except BaseException:
        if me[1]:
            free(m, s)
        else:
            s.line.remove(me)
        raise


def free(m, s):
    if s.line:
        me = s.line.popleft()
        me[1] = True
        m.wake(me[0])
    else:
        s.free += 1


def i_release(m, s):
    if s.free == s.most:
        raise Bug('Raised')
    free(m, s)
    return
    yield


def i_hold(m, s, b):
    yield from i_acquire(m, s)

    def clean():
        free(m, s)
        return
        yield
    return (yield from m.cleaned(b(), clean))


def i_sum2(m, n, f):
    s = 0
    for i in range(n):
        s = num(s + (yield from f(i)))
    return s


def i_timeout(m, sec, b):
    return (yield from m.tasks([b()]))[0]


def i_after(m, ms, b):
    yield from m.nap(ms)
    return (yield from b())


def i_held(m, ms, tag, b):
    def go():
        yield from m.nap(ms)
        return (yield from b())

    def clean():
        m.print('left ' + tag)
        return
        yield
    return (yield from m.cleaned(go(), clean))


def i_lazy(m, b):
    return ('lazy', Cell(None), b)
    yield


BI = {
    'map': i_map, 'filter': i_filter, 'flatMap': i_flat, 'any': i_any,
    'all': i_all, 'find': i_find, 'fold': i_fold, 'mapValues': i_mapvals,
    'mapUpdate': i_mapupd, 'run': i_run, 'app': i_app, 'twice': i_twice,
    'guarded': i_guarded, 'deferred': i_deferred, 'again': i_again,
    'toOption': i_tooption, 'toList': i_tolist, 'toMap': i_tomap,
    'takeGen': i_takegen, 'keepFn': i_keepfn, 'compose': i_compose,
    'bugOf': i_bugof, 'boxMap': i_boxmap, 'sortBy': i_sortby,
    'shared': i_shared, 'shUpdate': i_shupd, 'shRead': i_shread,
    'sumOf': i_sum2, 'timeout': i_timeout, 'after': i_after,
    'held': i_held, 'lazy': i_lazy,
    'atomic': i_shared, 'atGet': pure(lambda c: c.v), 'atSwap': i_atswap,
    'atSet': i_atswap, 'atAdd': i_atadd, 'atCas': i_atcas,
    'semaphore': i_semaphore, 'lock': i_semaphore, 'hold': i_hold,
    'acquire': i_acquire, 'release': i_release,
    'shValue': pure(held_value),
    'size': pure(len), 'reverse': pure(lambda xs: xs[::-1]),
    'push': pure(lambda xs, x: xs + (held(x),)),
    'take': pure(lambda xs, n: xs[:count(n)]),
    'drop': pure(lambda xs, n: xs[count(n):]),
    'distinct': pure(distinct), 'sum': pure(total),
    'zip': pure(lambda a, b: tuple(zip(a, b))),
    'indexed': pure(lambda xs: tuple(enumerate(xs))),
    'listAt': pure(at), 'first': pure(first),
    'last': pure(lambda xs: first(xs[::-1])),
    'has': pure(lambda xs, x: x in xs), 'repeat': pure(lambda x, n: (x,) * count(n)),
    'get': pure(some), 'isSome': pure(lambda o: o[0] == 'Some'),
    'mapGet': pure(mget), 'mapHas': pure(lambda m, k: find(m, k)[1]),
    'mapSize': pure(len), 'keys': pure(lambda m: tuple(k for k, _ in m)),
    'values': pure(lambda m: tuple(v for _, v in m)),
    'merge': pure(lambda a, b: fold(lambda m, p: mput(m, *p), b, a)),
    'mapRemove': pure(mremove), 'entries': pure(same),
    'mapFirst': pure(first), 'mapLast': pure(lambda m: first(m[::-1])),
    'mapFloor': pure(lambda m, k: near(m, k, by_key, False)),
    'mapCeil': pure(lambda m, k: near(m, k, by_key, True)),
    'mapBetween': pure(mbetween),
    'setAdd': pure(sadd), 'setRemove': pure(sremove),
    'setHas': pure(lambda s, x: find(s, x, same)[1]), 'setList': pure(same),
    'setFirst': pure(first), 'setLast': pure(lambda s: first(s[::-1])),
    'setFloor': pure(lambda s, x: near(s, x, same, False)),
    'setCeil': pure(lambda s, x: near(s, x, same, True)),
    'union': pure(lambda a, b: fold(sadd, b, a)),
    'minus': pure(lambda a, b: tuple(x for x in a if x not in b)),
    'intersect': pure(lambda a, b: tuple(x for x in a if x in b)),
    'byteSize': pure(len), 'upper': pure(str.upper),
    'strHas': pure(lambda s, p: p in s),
    'join': pure(lambda xs, s: s.join(xs)),
    'parseInt': pure(parse_int),
    'padStart': pure(lambda s, n: s.rjust(n)),
    'range': pure(lambda a, b: tuple(range(a, b))),
    'rangeIn': pure(lambda a, b: tuple(range(a, b + 1))),
    'rangeBy': pure(lambda a, b, s: tuple(range(a, b, s))),
    'rangeInBy': pure(lambda a, b, s: tuple(range(a, b + 1, s))),
    'rangeRev': pure(lambda a, b: tuple(range(a, b))[::-1]),
    'rangeInRev': pure(lambda a, b: tuple(range(a, b + 1))[::-1]),
    'rangeRevBy': pure(lambda a, b, s: tuple(range(a, b))[::-1][::s]),
    'rangeByRev': pure(lambda a, b, s: tuple(range(a, b, s))[::-1]),
    'rangeInByRev': pure(lambda a, b, s: tuple(range(a, b + 1, s))[::-1]),
    'swap': pure(lambda p: (p[1], p[0])), 'same': pure(lambda x: x),
    'pair': pure(lambda a, b: (a, b)),
    'nearSum': pure(near_sum), 'searchAll': i_search_all,
    'searchFirst': i_search_first, 'searchTake': i_search_take,
    'searchCount': i_search_count, 'searchBreadth': i_search_breadth,
    'searchCheap': i_search_cheap,
    'min2': pure(min), 'max2': pure(max), 'abs': pure(lambda x: num(abs(x))),
    'kindIs': pure(lambda b: b[1]),
    'guard': pure(lambda t: ('guard', t, 0)),
    'res': pure(lambda t, n: ('guard', t, n)),
}


def run(unit, tag=''):
    sys.setrecursionlimit(200000)
    try:
        # a unit with large maps takes many rounds
        return Model(unit, tag, 2000000 if '+maps' in unit.shapes
                     else 400000).run()
    finally:
        unit.seen = sorted(SEEN)
