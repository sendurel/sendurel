"""Writes random units: each is valid, ends, and prints what it did.

The writer goes by types: it is asked for an expression of a type in a
context, and picks among the ways to make one. The context says which
names, exits and effects the place may use, by the rules of the
reference. Everything is drawn from one seeded source.
"""
import random

import bigmaps
import ir
from ir import N, Fn, Obj, Unit, walk

BASE = ('Int', 'Int', 'Int', 'Str', 'Str', 'Bool')
# the other number types, drawn less often
NUMS = ('U8', 'I32', 'U64', 'Float', 'Float')
WRAPS = {'U8': (0, 2**8 - 1), 'I32': (-2**31, 2**31 - 1),
         'U64': (0, 2**64 - 1)}
# nodes that do nothing but give a value
PLAIN = ('lit', 'ref', 'list', 'tup', 'some', 'empty', 'boxed', 'con',
         'field', 'tupat', 'interp', 'not', 'num')
# cells and functions, which no search and no value may hold
CELLS = ('Sh', 'Fn', 'At', 'Sem')
ALPHA = 'abcdefghkmnpqrstuvwxyz'


def T(*a):
    return tuple(a)


def unify(p, t, b):
    """Whether the type t is an instance of p; b takes the variables."""
    if p == t and not isinstance(p, tuple):
        return True
    if not isinstance(p, tuple):
        return False
    if p[0] == 'Var':
        return b.setdefault(p[1], t) == t
    return isinstance(t, tuple) and len(p) == len(t) and p[0] == t[0] \
        and all(unify(x, y, b) for x, y in zip(p[1:], t[1:]))


def put(t, b):
    """The type with its variables replaced."""
    if not isinstance(t, tuple):
        return t
    if t and t[0] == 'Var':
        return b.get(t[1], t)
    return tuple(put(x, b) for x in t)


def renamed(p, names):
    """The pattern with other names for what it binds."""
    if isinstance(p, tuple):
        if p[:1] == ('v',):
            return 'v', names[p[1]]
        if p[:1] == ('as',):
            return 'as', renamed(p[1], names), names[p[2]]
        return tuple(renamed(x, names) for x in p)
    if isinstance(p, list):
        return [renamed(x, names) for x in p]
    return p


def has(n, kinds):
    """Whether a tree holds a node of one of the kinds."""
    return n.k in kinds or any(has(x, kinds) for x in n.c)


class Ctx:
    """What a place may use."""

    apart = False   # a task reads no `var` of the outside

    def __init__(self, **kw):
        self.vals = []     # (name, type): cannot change
        self.vars = []     # (name, type): a `var` or an in-out parameter
        self.objs = []     # (name, kind): unique objects, resources, lazies
        self.lfns = []     # local functions
        self.calls = frozenset()   # exits a call here may take
        self.direct = frozenset()  # exits an `exit` here may take
        self.prov = {}     # effects a provider answers here
        self.hand = {}     # effects a handler answers here
        self.yields = None  # the type `yield` takes here
        self.ret = False   # the type `return` takes, False where none may be
        self.loop = False  # `break` and `continue` may stand here
        self.write = True  # the vars may change
        self.multi = False  # inside a search: no cleanup, nothing outside
        self.resume = None  # (type it takes, type it gives) in a clause
        self.fuel = None   # name of the count of a recursive function
        self.task = True   # tasks may start here
        self.loud = True   # it may print
        self.shared = True  # Shared cells may be used
        self.__dict__.update(kw)

    def sub(self, **kw):
        c = Ctx()
        c.__dict__.update(self.__dict__)
        for k in ('vals', 'vars', 'objs', 'lfns'):
            setattr(c, k, list(getattr(self, k)))
        for k in ('prov', 'hand'):
            setattr(c, k, dict(getattr(self, k)))
        c.__dict__.update(kw)
        return c

    def kept(self):
        """A kept function: it captures plain values, and nothing leaves it."""
        return self.sub(vals=[v for v in self.vals if isinstance(v[1], str)
                              or v[1][0] not in ('At', 'Sem')], vars=[], objs=[], lfns=[], calls=frozenset(),
                        direct=frozenset(), prov={}, hand={}, yields=None,
                        ret=False, loop=False, resume=None, fuel=None,
                        task=False, loud=False)

    def inner(self):
        """The body of a borrowed lambda or a block."""
        return self.sub(loop=False, resume=self.resume)

    def forked(self):
        """A task: it reads a `var`, and no handler reaches it."""
        return self.sub(vars=[] if Ctx.apart else list(self.vars),
                        write=False, hand={}, yields=None, ret=False,
                        loop=False, objs=[], resume=None, lfns=[],
                        direct=self.direct & self.calls)

    def without(self, names):
        c = self.sub()
        c.vars = [v for v in c.vars if v[0] not in names]
        c.lfns = []
        return c


class Gen:
    def __init__(self, seed, size=60, off=()):
        self.r = random.Random(seed)
        self.u = Unit(seed)
        self.count = 0
        self.budget = size
        self.size = size
        self.off = set(off)
        Ctx.apart = 'taskvars' in self.off
        self.flat = False   # in a given, which may not call itself
        self.tvars = []  # the type variables of the function being written
        self.sigs = {}  # function -> what a caller must know
        self.late = {}  # functions that only the big maps call
        self.make()

    # ---- small helpers ----

    def name(self, p):
        self.count += 1
        return '%s@_%d' % (p, self.count)

    def chance(self, p):
        return self.r.random() < p

    def pick(self, ways):
        """Calls one of the weighted ways; a way may refuse with None."""
        ways = [(w, f) for w, f in ways if w > 0]
        while ways:
            i = self.r.choices(range(len(ways)), [w for w, _ in ways])[0]
            x = ways.pop(i)[1]()
            if x is not None:
                return x
        raise RuntimeError('no way')

    # ---- types ----

    def type(self, d=2, eq=True):
        r = self.r.random()
        if 'nested' in self.off:
            d = min(d, 1)
        if self.tvars and r < 0.25:
            return T('Var', self.r.choice(self.tvars))
        if d == 0 or r < 0.45:
            if 'numbers' not in self.off and self.chance(0.2):
                return self.r.choice(NUMS)
            return self.r.choice(BASE)
        if r < 0.62:
            return T('List', self.type(d - 1))
        if r < 0.72:
            return T('Opt', self.type(d - 1))
        if r < 0.80:
            return T('Tup', self.type(d - 1), self.type(d - 1))
        if r < 0.86:
            return T('Map', self.r.choice(('Int', 'Str')), self.type(d - 1))
        if r < 0.90:
            return T('Box', self.type(d - 1))
        if self.u.datas:
            return T('Dat', self.r.choice(list(self.u.datas)))
        return 'Int'

    def make_types(self):
        for _ in range(self.r.randint(1, 3)):
            if self.chance(0.5):
                d = self.name('R')
                fs = [(self.name('f'), self.type(1))
                      for _ in range(self.r.randint(1, 4))]
                self.u.datas[d] = [(d, fs)]
            else:
                d = self.name('U')
                self.u.datas[d] = [
                    (self.name('C'), [(self.name('f'), self.type(1))
                                      for _ in range(self.r.randint(0, 3))])
                    for _ in range(self.r.randint(2, 4))]
        for _ in range(self.r.randint(1, 4)):
            self.u.exits[self.name('e')] = \
                None if self.chance(0.3) else self.type(2)

    # ---- a whole unit ----

    def make(self):
        u, r = self.u, self.r
        self.make_types()
        for d in u.datas:
            # what `weigh` is for each data type: a given of its own
            p = self.name('p')
            self.budget = 12
            c = Ctx(vals=[(p, T('Dat', d))], ret='Int').kept()
            c.vals = [(p, T('Dat', d))]
            c.multi = True
            self.flat = True
            u.weighs[d] = (p, self.expr(
                'Int', c, 1 if 'givenlit' in self.off else 3))
            self.flat = False
        for _ in range(r.randint(0, 3)):
            e = self.name('E')
            multi = self.chance(0.2)
            ops = {}
            for _ in range(r.randint(1, 2)):
                ops[self.name('op')] = (
                    [self.type(1) for _ in range(r.randint(0, 2))],
                    self.type(1) if self.chance(0.85) else 'Unit',
                    r.choice(list(u.exits))
                    if not multi and self.chance(0.25) else None)
            u.effects[e] = {'multi': multi, 'ops': ops}
        for _ in range(r.randint(0, 2)):
            i = self.name('K')
            u.ifaces[i] = {
                self.name('m'): ([self.type(1) for _ in range(r.randint(0, 2))],
                                 self.type(1), None)
                for _ in range(r.randint(1, 2))}
        for _ in range(r.randint(2, 6)):
            self.budget = self.size // 3
            r.choice([self.make_fn, self.make_fn, self.make_fn,
                      self.make_gen, self.make_obj])()
        for e in u.effects:
            if not u.effects[e]['multi']:
                self.budget = self.size // 3
                self.make_obj(e, 'effect')
        self.budget = self.size
        c = Ctx(ret='Unit')
        xs, n = [], r.randint(3, 7)
        # `+maps` is the option --maps: every unit has the shape
        if 'bigmaps' not in self.off and (
                self.chance(0.2) or '+maps' in self.off):
            u.shapes.add('+maps')
            xs = bigmaps.shape(self, c)
            n = r.randint(0, 2)
        xs += self.stmts(c, n)
        xs += self.report(c)
        u.body = N('block', 'Unit', xs)
        u.fns.update(self.late)
        if any(n.k in ('par', 'race', 'supervise', 'chan') or n.k == 'bi'
               and n.a['f'] in (
                   'timeout', 'after', 'held', 'hold', 'acquire')
               for _, _, t in u.roots() for n in walk(t)):
            u.tasks = True

    def report(self, c):
        """Prints every name in scope, so a wrong value shows."""
        xs = []
        for nm, t in c.vals + c.vars:
            if self.can_show(t):
                xs.append(N('print', 'Unit', [
                    N('interp', 'Str', [N('ref', t, n=nm)],
                      ps=[nm.split('@')[0] + nm.split('_')[1] + ' ', 0])]))
        return xs[-8:] or [self.trace()]

    def can_show(self, t):
        return isinstance(t, str) or t[0] not in CELLS and all(
            self.can_show(x) for x in t[1:] if t[0] != 'Dat')

    def trace(self):
        return N('print', 'Unit', [N('lit', 'Str', v=self.word())])

    def word(self):
        return ''.join(self.r.choice(ALPHA) for _ in range(self.r.randint(1, 3)))

    def params(self, inout=True):
        ps = []
        for _ in range(self.r.randint(0, 3)):
            m = '!' if inout and self.chance(0.25) else ''
            t = self.type(2)
            if not m and self.chance(0.1):
                t = T('Fn', (self.r.choice(BASE),), self.type(1))
            ps.append((self.name('p'), t, m))
        return ps

    def fn_ctx(self, ps, exits, prov, ret):
        c = Ctx(calls=exits, direct=exits, prov=prov, ret=ret)
        for p, t, m in ps:
            (c.vars if m else c.vals).append((p, t))
        return c

    def some_effects(self):
        """Effects a function asks of its caller."""
        es = {e: 1 for e, d in self.u.effects.items() if self.chance(0.4)}
        if self.chance(0.12):
            es['Search'] = 1
            if self.chance(0.4):
                es['Cost'] = 1
        return es

    def make_fn(self):
        r = self.r
        tv = [self.name('T') for _ in range(r.randint(1, 2))] \
            if self.chance(0.35) else []
        self.tvars = tv
        ps, ret = self.params(), self.type(2)
        for v in tv:
            # a value of each, which `least` gives
            self.u.wit[v] = self.name('p')
            ps.append((self.u.wit[v], T('Var', v), ''))
        exits = frozenset(e for e in self.u.exits if self.chance(0.45))
        effs = self.some_effects()
        f = self.name('fn')
        multi = 'Search' in effs or any(self.u.effects[e]['multi'] for e in effs)
        c = self.fn_ctx(ps, exits, effs, ret)
        c.hand, c.prov = c.prov, {}
        c.multi = multi
        rec = None
        head = []
        if self.chance(0.25):
            # recursive: a count goes down, and stops it
            rec = self.name('n')
            ps = [(rec, 'Int', '')] + ps
            c.fuel = rec
            c.self_ = (f, ps, ret, exits, effs)
            head = [N('ifs', 'Unit', [
                N('bin', 'Bool', [N('ref', 'Int', n=rec),
                                  N('lit', 'Int', v=0)], op='<='),
                N('block', 'Unit', [N('return', 'Never',
                                      [self.expr(ret, c.sub(fuel=None),
                                                 1)])])])]
        body = self.block(ret, c, r.randint(0, 3), 3, head)
        self.tvars = []
        last = body.c[-1]
        if last.k == 'call' and last.a['f'] in self.u.fns and not any(
                last.a['m']) and not any(
                n.k in ('defer', 'use', 'with') for n in body.c):
            body.c[-1] = N('become', ret, [last])
        fn = Fn(f, ps, ret, body, rec=rec)
        fn.tvars = tv
        d, k, needs = self.scan(body)
        fn.exits = set(d | k) - {'none', 'empty', 'bad', 'overflow'}
        fn.effs = set(needs)
        if rec:
            # a clause names it for the call of the function itself
            fn.exits |= {x for n in walk(body) if n.k in ('on', 'handle')
                         for x, _ in n.a.get('cl') or n.a.get('ons')
                         if x in exits}
        self.u.fns[f] = fn

    def make_gen(self):
        """A generator: a function that yields."""
        t = self.type(1)
        ps = self.params(inout=False)
        exits = frozenset(e for e in self.u.exits if self.chance(0.3))
        f = self.name('gen')
        c = self.fn_ctx(ps, exits, {}, 'Unit')
        c.yields = t
        n = self.r.randint(1, 3)
        xs = []
        for _ in range(n):
            xs += self.stmts(c, 1)
            xs.append(self.yield_(c))
        if self.chance(0.4):
            xs.append(self.stmt(c))
        body = N('block', 'Unit', xs)
        fn = Fn(f, ps, 'Unit', body, gen=t)
        d, k, needs = self.scan(body)
        fn.exits, fn.effs = set(d | k), set(needs) - {'Yield'}
        self.u.fns[f] = fn

    def yield_(self, c):
        return N('expr', 'Unit', [N('perform', 'Unit', [
            self.expr(c.yields, c, 2)], e='Yield', op='yield')])

    def make_obj(self, iface=None, kind=None):
        u, r = self.u, self.r
        if iface is None:
            if not u.ifaces:
                return self.make_fn()
            iface, kind = r.choice(list(u.ifaces)), 'iface'
        ops = u.ifaces[iface] if kind == 'iface' else u.effects[iface]['ops']
        ps = [(self.name('p'), self.type(1), '') for _ in range(r.randint(0, 2))]
        st = None
        c0 = Ctx(task=False)
        for p, t, _ in ps:
            c0.vals.append((p, t))
        if self.chance(0.7) and not (
                kind == 'effect' and 'taskvars' in self.off):
            t = self.type(1)
            st = (self.name('st'), t, self.expr(t, c0, 1))
        own = None
        if kind == 'effect' and 'ownprov' not in self.off \
                and self.chance(0.4):
            own = [(self.name('g'), self.word(), r.randint(0, 9))
                   for _ in range(r.randint(0, 3))]
            c0.objs += [(g, 'res') for g, _, _ in own]
        cl = {}
        for o, (ats, ret, e) in ops.items():
            ex = frozenset([e] if e else [])
            c = c0.sub(calls=ex, direct=ex, ret=False, task=False)
            if st:
                c.vars.append(st[:2])
            pn = [self.name('a') for _ in ats]
            c.vals += list(zip(pn, ats))
            cl[o] = (pn, self.block(ret, c, r.randint(0, 2), 2))
        f = self.name('mk')
        u.objs[f] = Obj(f, iface, ps, st, cl, own)

    # ---- what a tree may do ----

    def scan(self, n):
        """Exits an `exit` in it takes, exits its calls take, its effects."""
        u, k = self.u, n.k
        d, c, e = set(), set(), set()
        subs = [self.scan(x) for x in n.c]
        if k == 'lfn':
            return d, c, e
        if k == 'orelse':
            subs[0] = (subs[0][0], set(), subs[0][2])
        elif k in ('on', 'lexit'):
            nm = {x for x, _ in n.a['cl']}
            a = subs[0]
            subs[0] = (a[0] - nm if k == 'lexit' else a[0], a[1] - nm, a[2])
        elif k == 'letp' and len(n.c) > 1:
            subs[0] = (subs[0][0], set(), subs[0][2])
        elif k == 'handle':
            a = subs[0]
            subs[0] = (a[0], a[1] - {x for x, _ in n.a['ons']},
                       a[2] - {n.a['e']})
        elif k == 'withb':
            a = subs[1]
            subs[1] = (a[0], a[1], a[2] - {n.a['e']})
        elif k == 'bi':
            f = n.a['f']
            a = subs[-1] if subs else None
            if f == 'toOption':
                subs[-1] = (a[0], a[1] - {'none'}, a[2])
            elif f in ('toList', 'toMap', 'takeGen'):
                subs[-1] = (a[0], a[1], a[2] - {'Yield'})
            elif f in SEARCHES:
                subs[-1] = (a[0], a[1], a[2] - {'Search', 'Cost'})
                if f in ('searchBreadth', 'searchCheap'):
                    e.add('Yield')
            c |= BI_EXITS.get(f, set())
        elif k == 'conv' and n.a['how'] == 'try':
            c.add('overflow')
        elif k == 'for' and n.c[0].k == 'gen':
            a = subs[0]
            subs[0] = (a[0], a[1], a[2] - {'Yield'})
        elif k == 'block':
            # a `with` answers for the statements after it
            for i in range(len(n.c) - 1, -1, -1):
                if n.c[i].k == 'with':
                    for j in range(i + 1, len(n.c)):
                        a = subs[j]
                        subs[j] = (a[0], a[1], a[2] - {n.c[i].a['e']})
        elif k == 'lam' and n.a.get('kept'):
            return d, c, e
        for a in subs:
            d |= a[0]
            c |= a[1]
            e |= a[2]
        if k in ('par', 'race', 'supervise', 'chan') or k == 'bi' and \
                n.a['f'] in ('hold', 'acquire'):
            e.add('Async')
        if k == 'print' or k == 'bi' and n.a['f'] in (
                'guarded', 'deferred', 'held') or k == 'use' or \
                k == 'call' and n.a['f'] in self.u.objs and \
                self.loud(self.u.objs[n.a['f']]):
            e.add('Console')
        if k == 'exit':
            d.add(n.a['e'])
        elif k in ('choose', 'require', 'fail', 'cost'):
            e.add('Cost' if k == 'cost' else 'Search')
        elif k == 'perform':
            e.add(n.a['e'])
            if n.a['e'] != 'Yield':
                x = u.effects[n.a['e']]['ops'][n.a['op']][2]
                if x:
                    c.add(x)
        elif k in ('call', 'fnref'):
            s = self.sig(n.a['f'])
            if s:
                c |= s[0]
                e |= s[1]
        return d, c, e

    def sig(self, f):
        if f in self.u.fns:
            x = self.u.fns[f]
            return x.exits, x.effs | ({'Yield'} if x.gen else set())
        if f in self.sigs:
            return self.sigs[f]
        return None

    def fits(self, n, c):
        """Whether a tree may stand where the context is c."""
        d, k, e = self.scan(n)
        return k <= c.calls and d <= c.direct and all(
            self.served(x, c) for x in e)

    def served(self, e, c):
        """Whether something answers the effect in this context."""
        return e in c.prov or e in c.hand or e == 'Yield' and c.yields \
            or e == 'Async' and c.task or e == 'Console' and c.loud

    # ---- blocks and statements ----

    def block(self, t, c, n, d, head=()):
        c = c.sub()
        xs = list(head) + self.stmts(c, n)
        if t == 'Unit':
            xs.append(self.stmt(c, d))
        else:
            xs.append(self.expr(t, c, d, big=True))
        return N('block', t, xs)

    def unit_block(self, c, n, d=2):
        c = c.sub()
        return N('block', 'Unit', self.stmts(c, n, d) or [self.trace()])

    def stmts(self, c, n, d=3):
        xs = []
        for _ in range(n):
            x = self.stmt(c, d)
            xs.append(x)
            if x.k == 'let' and x.c[0].k == 'bi' and x.c[0].a['f'] in (
                    'shared', 'atomic', 'semaphore', 'lock'):
                # a cell is of use only with some uses after it
                f = self.s_shared if x.c[0].a['f'] == 'shared' else self.s_sync
                for _ in range(self.r.randint(0, 3)):
                    xs.append(self.rounds(f, c, d) if self.chance(0.4)
                              else f(c, d))
        return [x for x in xs if x is not None]

    def rounds(self, f, c, d):
        """A statement in a loop, which it may leave."""
        inner, nm = c.sub(loop=True), self.name('i')
        inner.vals.append((nm, 'Int'))
        xs = [x for x in (f(inner, d), self.stmt(inner, 1)) if x is not None]
        it = N('bi', T('List', 'Int'), [N('lit', 'Int', v=0), N(
            'lit', 'Int', v=self.r.randint(1, 4))], f='range')
        return N('for', 'Unit', [it, N('block', 'Unit', xs)], p=('v', nm))

    def stmt(self, c, d=3):
        self.budget -= 1
        if self.budget < 0 or d <= 0:
            return self.pick([(2, lambda: self.s_print(c, 1)),
                              (2, lambda: self.s_let(c, 1)),
                              (1, lambda: self.s_assign(c, 1))])
        ways = [
            (6, lambda: self.s_let(c, d)), (4, lambda: self.s_var(c, d)),
            (6, lambda: self.s_assign(c, d)), (3, lambda: self.s_print(c, d)),
            (3, lambda: self.s_if(c, d)), (4, lambda: self.s_for(c, d)),
            (1, lambda: self.s_loop(c, d)), (2, lambda: self.s_defer(c, d)),
            (3, lambda: self.s_use(c, d)), (3, lambda: self.s_lfn(c, d)),
            (3, lambda: self.s_with(c, d)), (2, lambda: self.s_letp(c, d)),
            (3, lambda: self.s_par(c, d)), (3, lambda: self.s_obj(c, d)),
            (2.5, lambda: self.s_shared(c, d)), (4, lambda: self.s_sync(c, d)),
            (2, lambda: self.s_lazy(c, d)),
            (2, lambda: self.s_leave(c, d)), (2, lambda: self.s_op(c, d)),
            (2, lambda: self.s_pop(c, d)), (1, lambda: self.s_fnval(c, d)),
            (2 if c.yields else 0, lambda: self.yield_(c)),
            (1, lambda: self.s_big_unit(c, d)),
            (2.5, lambda: self.s_explore(c, d)),
            (3 if 'Search' in c.hand else 0, lambda: N(
                'require', 'Unit', [self.expr('Bool', c, 2)])),
            (9 if 'Cost' in c.hand else 0, lambda: N(
                'cost', 'Unit', [self.price(c)])),
            (0.7, lambda: self.s_chan(c, d)),
        ]
        return self.pick(ways)

    def s_print(self, c, d):
        t = self.type(1)
        x = self.expr(t, c, min(d, 2))
        return N('print', 'Unit', [N('interp', 'Str', [x],
                                     ps=[self.word() + ' ', 0])])

    def bind(self, c, nm, t, var=False):
        (c.vars if var else c.vals).append((nm, t))

    def s_let(self, c, d):
        t = self.type(2)
        x = self.expr(t, c, d, big=True)
        nm = self.name('x')
        self.bind(c, nm, t)
        return N('let', 'Unit', [x], n=nm,
                 ty=t if self.chance(0.4) else None)

    def s_var(self, c, d):
        t = self.type(2)
        x = self.expr(t, c, d, big=True)
        nm = self.name('v')
        self.bind(c, nm, t, True)
        return N('var', 'Unit', [x], n=nm, ty=t)

    def s_explore(self, c, d):
        q = self.type(1)
        t = T('List', T('Tup', 'Int', q) if self.chance(0.4) else q)
        x = None if c.multi or d <= 1 else self.explore(t, c, d)
        if x is None:
            return None
        nm = self.name('x')
        self.bind(c, nm, t)
        return N('let', 'Unit', [x], n=nm, ty=None)

    def s_fnval(self, c, d):
        t = T('Fn', (self.r.choice(BASE),), self.type(1))
        x = self.expr(t, c, d)
        nm = self.name('h')
        self.bind(c, nm, t)
        return N('let', 'Unit', [x], n=nm, ty=t)

    def place(self, c, nm, t, d):
        """A place under a var: fields and indexes, and its type."""
        path, idx, cur = [], [], t
        while self.chance(0.55):
            if isinstance(cur, str):
                break
            if cur[0] == 'List':
                path.append(None)
                idx.append(N('lit', 'Int', v=self.r.choice([0, 0, 0, 1])))
                cur = cur[1]
            elif cur[0] == 'Map' and not path:
                path.append(None)
                idx.append(self.lit(cur[1]))
                cur = cur[2]
                break
            elif cur[0] == 'Dat' and len(self.u.datas[cur[1]]) == 1:
                f, ft = self.r.choice(self.u.datas[cur[1]][0][1])
                path.append(f)
                cur = ft
            else:
                break
        return path, idx, cur

    def s_assign(self, c, d):
        if not c.vars or not c.write:
            return None
        nm, t = self.r.choice(c.vars)
        path, idx, vt = self.place(c, nm, t, d)
        op = '='
        if vt in ('Int', 'Str') or not isinstance(vt, str) and vt[0] == 'List':
            if self.chance(0.6):
                op = '+='
                if vt == 'Int':
                    op = self.r.choice(['+=', '+=', '-=', '*='])
            elif not isinstance(vt, str) and self.chance(0.5):
                p = N('ref', t, n=nm)
                if path:
                    return None
                f = self.r.choice(['push', 'reverse', 'drop', 'take', 'filter'])
                x = {'push': lambda: [self.expr(vt[1], c, d - 1)],
                     'reverse': lambda: [],
                     'drop': lambda: [self.small_int()],
                     'take': lambda: [self.small_int()],
                     'filter': lambda: [self.lam([vt[1]], 'Bool',
                                                 c.without([nm]), 1)]}[f]()
                return N('asg', 'Unit', [N('bi', t, [p] + x, f=f)],
                         n=nm, path=[], op='.=', ty=t, vt=vt)
        x = self.expr(vt, c, d, big=op == '=')
        if op != '=' and 'compound' in self.off and any(
                n.k not in PLAIN for n in walk(x)):
            # known: a compound assignment reads its place too early
            return None
        return N('asg', 'Unit', idx + [x], n=nm, path=path, op=op, ty=t, vt=vt)

    def s_if(self, c, d):
        cc = c.sub()
        cond = self.cond(cc, 2)
        kids = [cond, self.unit_block(cc, self.r.randint(1, 2), d - 1)]
        if self.chance(0.4):
            kids.append(self.unit_block(c, self.r.randint(1, 2), d - 1))
        return self.maybe_lexit(c, N('ifs', 'Unit', kids)) \
            if False else N('ifs', 'Unit', kids)

    def s_for(self, c, d):
        """A loop over a list, a range, a map or a generator, which may
        take a local exit that an `on` after it answers."""
        e = None
        inner = c.sub(loop=True)
        if self.chance(0.3) and not c.multi:
            e = self.name('le')
            et = self.type(1) if self.chance(0.7) else None
            self.u.exits[e] = et
            inner.direct = inner.direct | {e}
        kind = self.r.random()
        p, vt = None, None
        if kind < 0.35:
            it = self.gen_call(c, d)
            # a choice may not run while a cleanup is pending
            if it is not None and not (
                    'Search' in c.hand and self.cleans(it)):
                vt = it.a['yt']
        if vt is None:
            q = self.r.random()
            if q < 0.35:
                vt = 'Int'
                it = self.counting()
            elif q < 0.5:
                kt = self.r.choice(('Int', 'Str'))
                mt = T('Map', kt, self.type(1))
                it = self.expr(mt, c, d - 1)
                vt = T('Tup', kt, mt[2])
            elif q < 0.65:
                et_ = self.type(1)
                it = N('bi', T('List', T('Tup', 'Int', et_)),
                       [self.expr(T('List', et_), c, d - 1)], f='indexed')
                vt = T('Tup', 'Int', et_)
            else:
                vt = self.type(1)
                it = self.expr(T('List', vt), c, d - 1)
        nm = self.name('i')
        if not isinstance(vt, str) and vt[0] == 'Tup':
            a, b = self.name('i'), self.name('i')
            p = ('tup', [('v', a), ('v', b)])
            inner.vals += [(a, vt[1]), (b, vt[2])]
        else:
            p = ('v', nm)
            inner.vals.append((nm, vt))
        xs = self.stmts(inner, self.r.randint(1, 3), d - 1)
        if p[0] == 'v' and c.yields == vt and self.chance(0.4):
            # it only passes each value on
            xs = [N('expr', 'Unit', [N('perform', 'Unit', [
                N('ref', vt, n=nm)], e='Yield', op='yield')])]
        if e:
            v = [self.expr(self.u.exits[e], inner, 1)] if self.u.exits[e] else []
            xs.insert(self.r.randint(0, len(xs)) if False else len(xs),
                      N('ifs', 'Unit', [
                          self.cond(inner, 1),
                          N('block', 'Unit', [N('exit', 'Never', v, e=e)])]))
        loop = N('for', 'Unit', [it, N('block', 'Unit', xs)], p=p)
        if not e:
            return loop
        cc, v = c.sub(), None
        if self.u.exits[e]:
            v = self.name('y')
            cc.vals.append((v, self.u.exits[e]))
        return N('lexit', 'Unit', [loop, self.unit_block(cc, 1, d - 1)],
                 cl=[(e, v)], ty=self.u.exits[e]
                 if 'localexit' in self.off else None)

    def s_loop(self, c, d):
        if c.multi:
            return None
        nm = self.name('w')
        inner = c.sub(loop=True)
        inner.vals.append((nm, 'Int'))
        return N('loop', 'Unit', [self.unit_block(
            inner, self.r.randint(1, 3), d - 1)], n=nm,
            max=self.r.randint(1, 4))

    def cleanup_ctx(self, c):
        return c.sub(calls=frozenset(), direct=frozenset(), hand={},
                     yields=None, ret=False, loop=False, resume=None,
                     task=False, lfns=[])

    def s_defer(self, c, d):
        if c.multi:
            return None
        return N('defer', 'Unit', [self.unit_block(
            self.cleanup_ctx(c), self.r.randint(1, 2), 1)])

    def s_use(self, c, d):
        if c.multi:
            return None
        nm = self.name('g')
        if self.chance(0.2):
            return N('use', 'Unit', [N('list', 'Guards', [
                self.guard() for _ in range(self.r.randint(1, 3))])], n=nm)
        x = self.guard(c)
        c.objs.append((nm, 'res'))
        return N('use', 'Unit', [x], n=nm)

    def guard(self, c=None):
        n = self.expr('Int', c, 1) if c else N('lit', 'Int', v=0)
        return N('bi', 'Guard', [N('lit', 'Str', v=self.word()), n], f='res')

    def s_lfn(self, c, d):
        if c.multi:
            return None
        ps, ret = self.params(), self.type(2)
        ex = frozenset(e for e in self.u.exits
                       if e.startswith('e') and self.chance(0.4))
        f = self.name('lf')
        cc = c.sub(calls=ex, direct=ex, ret=ret, loop=False, resume=None,
                   fuel=None)
        for p, t, m in ps:
            (cc.vars if m else cc.vals).append((p, t))
        body = self.block(ret, cc, self.r.randint(0, 2), d - 1)
        fn = Fn(f, ps, ret, None)
        a, k, needs = self.scan(body)
        fn.exits, fn.effs = set(a | k) - {'none', 'empty', 'bad', 'overflow'}, set(needs)
        self.sigs[f] = (fn.exits, fn.effs)
        reads = {n.a['n'] for n in walk(body) if n.k in ('ref', 'asg', 'meth')}
        reads |= {m for n in walk(body) if n.k == 'call' for m in n.a['m'] if m}
        c.lfns.append((fn, reads))
        return N('lfn', 'Unit', [body], fn=fn)

    def provider(self, c, e):
        os_ = [o for o in self.u.objs.values() if o.iface == e]
        if not os_:
            return None
        o = self.r.choice(os_)
        return N('call', T('Prov', e), [self.expr(t, c, 1)
                                        for _, t, _ in o.params],
                 f=o.name, m=[''] * len(o.params))

    def s_with(self, c, d):
        es = [e for e, x in self.u.effects.items() if not x['multi']]
        if not es or c.multi:
            return None
        e = self.r.choice(es)
        p = self.provider(c, e)
        if p is None:
            return None
        c.prov[e] = 1
        c.hand.pop(e, None)
        return N('with', 'Unit', [p], e=e)

    def s_letp(self, c, d):
        t = T('Tup', self.type(1), self.type(1)) if self.chance(0.4) \
            else T('Opt', self.type(1))
        x = self.expr(t, c, d - 1)
        a = self.name('q')
        if t[0] == 'Tup':
            b = self.name('q')
            c.vals += [(a, t[1]), (b, t[2])]
            return N('letp', 'Unit', [x], p=('tup', [('v', a), ('v', b)]))
        lv = self.leave(c, 1)
        if lv is None:
            return None
        c.vals.append((a, t[1]))
        return N('letp', 'Unit', [x, lv], p=('con', 'Some', [('v', a)]))

    def leave(self, c, d):
        """An expression that leaves: `return`, `exit`, `break`."""
        ways = []
        if c.ret is not False:
            if c.ret == 'Unit':
                ways.append((1, lambda: N('return', 'Never')))
            else:
                ways.append((2, lambda: N('return', 'Never',
                                          [self.expr(c.ret, c, d)])))
        if c.loop:
            ways.append((2, lambda: N(self.r.choice(['break', 'continue']),
                                      'Never')))
        if 'Search' in c.hand:
            ways.append((2, lambda: N('fail', 'Never')))
        for e in sorted(c.direct):
            t = self.u.exits[e]
            ways.append((2, lambda e=e, t=t: N(
                'exit', 'Never', [self.expr(t, c, d)] if t else [], e=e)))
        return self.pick(ways) if ways else None

    def s_leave(self, c, d):
        cc = c.sub()
        cond = self.cond(cc, 2)
        x = self.leave(cc, 2)
        if x is None:
            return None
        return N('ifs', 'Unit', [cond, N('block', 'Unit', [x])])

    def s_op(self, c, d):
        """An operation or a call for its effect alone."""
        t = self.type(1)
        x = self.perform(t, c, d) or self.call(t, c, d)
        if x is None:
            return None
        return N('drop', 'Unit', [x])

    def s_pop(self, c, d):
        ls = [(n, t) for n, t in c.vars
              if not isinstance(t, str) and t[0] == 'List']
        if not ls or not c.write:
            return None
        nm, t = self.r.choice(ls)
        x = N('call', t[1], [], f='pop', m=[nm], dot=self.chance(0.5))
        self.sigs['pop'] = ({'empty'}, set())
        a = self.name('x')
        o = N('orelse', t[1], [x, self.expr(t[1], c.without([nm]), 1)])
        c.vals.append((a, t[1]))
        return N('let', 'Unit', [o], n=a, ty=None)

    def s_par(self, c, d):
        if c.multi or not c.task:
            return None
        ns, xs = [], []
        times = self.r.sample(range(1, 9), 3)
        cc = c.forked()
        for i in range(self.r.randint(2, 3)):
            t = self.type(1)
            q = self.r.random()
            if q < 0.35:
                x = self.expr(t, cc, d - 1)
            else:
                y = self.held_block(t, cc, d - 1, True) \
                    if self.chance(0.6) else None
                b = N('lam', None, [y or self.block(
                    t, cc, self.r.randint(0, 1), d - 1)], ps=[])
                ms = N('lit', 'Int', v=times[i])
                x = N('bi', t, [ms, b], f='after') if q < 0.6 else N(
                    'bi', t, [ms, N('lit', 'Str', v=self.word()), b], f='held')
            ns.append((self.name('b'), t))
            xs.append(x)
        c.vals += ns
        return N('par', 'Unit', xs, ns=[n for n, _ in ns])

    def s_chan(self, c, d):
        """Two tasks with a channel between them. The model has no
        channels, so only the two sides are compared."""
        if c.multi or not c.task or 'channels' in self.off:
            return None
        t = self.type(1)
        ch, i, x, b = [self.name(p) for p in ('h', 'i', 'm', 'b')]
        one, two = c.forked(), c.forked()
        one.vals.append((i, 'Int'))
        two.vals.append((x, t))
        r = self.r
        kids = [self.unit_block(one, r.randint(0, 1), d - 1),
                self.expr(t, one, d - 1),
                self.unit_block(two, r.randint(0, 1), d - 1)]
        c.vals.append((b, T('List', t)))
        return N('chan', 'Unit', kids, ns=(ch, i, x, b), of=t,
                 room=r.randint(1, 3), n=r.randint(0, 4),
                 ms=(r.randint(0, 2), r.randint(0, 2)))

    def s_obj(self, c, d):
        os_ = [o for o in self.u.objs.values() if o.iface in self.u.ifaces]
        if not os_ or c.multi:
            return None
        o = self.r.choice(os_)
        nm = self.name('o')
        x = N('call', T('Obj', o.iface), [self.expr(t, c, 1)
                                          for _, t, _ in o.params],
              f=o.name, m=[''] * len(o.params))
        c.objs.append((nm, o.iface))
        return N('let', 'Unit', [x], n=nm, ty=None)

    def s_shared(self, c, d):
        if not c.shared or c.multi:
            return None
        sh = [v for v in c.vals if not isinstance(v[1], str) and v[1][0] == 'Sh']
        if sh and self.chance(0.7):
            nm, t = self.r.choice(sh)
            cc = c.sub(shared=False, hand={}, resume=None, yields=None,
                       task=False, lfns=[], fuel=None)
            cc.vals = [v for v in cc.vals if isinstance(v[1], str)
                       or v[1][0] not in CELLS]
            # the function may take an exit: the cell keeps its value
            f = self.lam([t[1]], t[1], cc, 2, big=d > 1)
            if d > 1 and self.chance(0.5):
                # it leaves in the middle, also out of a loop around it
                p = self.name('l')
                cc.vals.append((p, t[1]))
                cc.loop, cc.ret = c.loop, t[1]
                xs = self.stmts(cc, self.r.randint(0, 1), 1)
                x = self.s_leave(cc, 2)
                bug = N('ifs', 'Unit', [self.cond(cc, 1), N(
                    'block', 'Unit', [N('expr', 'Unit', [N('bug', 'Never', [
                        N('lit', 'Str', v=self.word())])])])])
                xs.append(bug if self.chance(0.15) else x)
                f = N('lam', f.t, [N('block', t[1], xs + [
                    self.expr(t[1], cc, 2)])], ps=[p], arrow=True)
            return N('expr', 'Unit', [N('bi', 'Unit', [
                N('ref', t, n=nm), f], f='shUpdate')])
        t = self.type(1)
        nm = self.name('s')
        x = self.expr(t, c, 1)
        c.vals.append((nm, T('Sh', t)))
        return N('let', 'Unit', [N('bi', T('Sh', t), [x], f='shared')],
                 n=nm, ty=T('Sh', t))

    def cells(self, c, kind):
        return [v for v in c.vals if not isinstance(v[1], str)
                and v[1][0] == kind]

    def s_sync(self, c, d):
        """An atomic value, a semaphore or a lock, or a use of one."""
        if not c.shared or c.multi or 'sync' in self.off:
            return None
        ats = self.cells(c, 'At')
        if self.cells(c, 'Sem') and self.chance(0.5):
            t = self.type(1)
            x = self.held_block(t, c, d, d > 1)
            if x is not None:
                return N('drop', 'Unit', [x])
        if ats and self.chance(0.75):
            nm, t = self.r.choice(ats)
            f = self.r.choice(['atSet', 'atSwap', 'atAdd'][
                :3 if t[1] == 'Int' else 2])
            x = N('bi', 'Unit' if f == 'atSet' else t[1], [
                N('ref', t, n=nm), self.expr(t[1], c, 2)], f=f)
            return N('expr' if f == 'atSet' else 'drop', 'Unit', [x])
        if self.chance(0.4 if ats else 0.6):
            t, nm = T('At', self.r.choice(('Int', 'Int', 'Bool'))), 'k'
            x = N('bi', t, [self.expr(t[1], c, 1)], f='atomic')
        elif self.chance(0.7):
            t, nm = T('Sem', 'Semaphore'), 'j'
            x = N('bi', t, [N('lit', 'Int', v=self.r.choice([1, 1, 2]))],
                  f='semaphore')
        else:
            t, nm = T('Sem', 'Lock'), 'j'
            x = N('bi', t, [], f='lock')
        nm = self.name(nm)
        c.vals.append((nm, t))
        return N('let', 'Unit', [x], n=nm, ty=None)

    def atomic(self, t, c, d):
        """An atomic value read, and changed in the same step."""
        ways = []
        for n, x in self.cells(c, 'At') if c.shared else ():
            v = N('ref', x, n=n)
            if x[1] == t:
                f = self.r.choice(['atGet', 'atSwap'] + ['atAdd'] * 2 * (
                    t == 'Int'))
                ways.append(N('bi', t, [v] + ([] if f == 'atGet' else [
                    self.expr(t, c, d - 1)]), f=f))
            if t == 'Bool':
                ways.append(N('bi', t, [v, self.expr(x[1], c, 1), self.expr(
                    x[1], c, 1)], f='atCas'))
        return self.r.choice(ways) if ways else None

    def held_block(self, t, c, d, big):
        """A block that holds a permit. Nothing in it may ask for one
        again, so nothing it runs reaches a semaphore."""
        sems = self.cells(c, 'Sem')
        if not sems or not c.task or c.multi or not c.shared:
            return None
        nm, st = self.r.choice(sems)
        cc = c.inner()
        cc.vals = [v for v in cc.vals if v not in sems]
        cc.lfns, cc.hand, cc.resume, cc.yields = [], {}, None, None
        s = N('ref', st, n=nm)
        if big and st[1] == 'Semaphore' and self.chance(0.4):
            give = N('expr', 'Unit', [N('bi', 'Unit', [s], f='release')])
            return N('bi', t, [N('lam', None, [self.block(
                t, cc, self.r.randint(0, 2), d - 1, [
                    N('expr', 'Unit', [N('bi', 'Unit', [s], f='acquire')]),
                    N('defer', 'Unit', [N('block', 'Unit', [give])])])],
                ps=[])], f='run')
        b = self.block(t, cc, self.r.randint(0, 2), d - 1) if big \
            else self.expr(t, cc, d - 1)
        return N('bi', t, [s, N('lam', None, [b], ps=[])], f='hold')

    def s_lazy(self, c, d):
        if c.multi:
            return None
        t = self.type(1)
        if 'lazypair' in self.off and (t[0] == 'Tup' or t[0] == 'Dat' and [
                len(fs) for _, fs in self.u.datas[t[1]]] == [2]):
            t = 'Int'
        nm = self.name('z')
        cc = c.kept()
        cc.loud = True      # `lazy` passes the effects of its block on
        b = N('lam', None, [self.block(t, cc, self.r.randint(0, 1), 2)],
              ps=[], kept=True)
        c.objs.append((nm, T('Lazy', t)))
        return N('let', 'Unit', [N('bi', T('Lazy', t), [b], f='lazy')],
                 n=nm, ty=None)

    def s_big_unit(self, c, d):
        """A handler or a provider around statements."""
        t = self.type(1)
        x = self.big(t, c, d)
        return N('drop', 'Unit', [x]) if x is not None else None

    # ---- expressions ----

    def small_int(self):
        return N('lit', 'Int', v=self.r.choice([0, 1, 1, 2, 2, 3, 4, 7, 10]))

    def lit(self, t):
        if t == 'Int':
            x = self.small_int()
            if self.chance(0.15):
                x.a['v'] = -x.a['v'] - 1
            return x
        if t == 'Str':
            return N('lit', 'Str', v=self.word() if self.chance(0.9) else '')
        if t == 'Bool':
            return N('lit', 'Bool', v=self.chance(0.5))
        if t == 'Unit':
            return N('lit', 'Unit', v=None)
        if t == 'Float':
            return N('num', t, v=self.r.randint(-20, 40) / 4)
        if t in WRAPS:
            lo, hi = WRAPS[t]
            if t == 'U64' and 'bigu64' in self.off:
                hi = 100
            q = self.r.random()
            return N('num', t, v=lo if q < 0.05 else hi if q < 0.12 else
                     self.r.randint(max(lo, -20), 100))
        return None

    def least(self, t):
        """The least value of a type."""
        if t in NUMS:
            return N('num', t, v=1.5 if t == 'Float' else 1)
        if isinstance(t, str):
            return N('lit', t, v={'Int': 1, 'Str': 'a', 'Bool': True,
                                  'Unit': None}[t])
        k = t[0]
        if k == 'Var':
            return N('ref', t, n=self.u.wit[t[1]])
        if k == 'Set' or k == 'Map' and t[1][0] == 'Dat':
            return N('blank', t)
        if k in ('List', 'Opt', 'Map'):
            return N('empty', t)
        if k == 'Dat' and t[1] in self.u.ords:
            return N('con', t, [self.least(x) for _, x in
                                self.u.ords[t[1]]['fields']], case=t[1])
        if k == 'Tup':
            return N('tup', t, [self.least(x) for x in t[1:]])
        if k == 'Box':
            return N('boxed', t, [self.least(t[1])])
        if k == 'Dat':
            cs = min(self.u.datas[t[1]], key=lambda c: len(c[1]))
            return N('con', t, [self.least(x) for _, x in cs[1]], case=cs[0])
        if k == 'Fn':
            return N('lam', t, [self.least(t[2])],
                     ps=[self.name('u') for _ in t[1]], kept=True)
        return None

    def build(self, t, c, d):
        """A value of the type from its parts."""
        x = self.lit(t)
        if x is not None:
            return x
        k, e = t[0], lambda y: self.expr(y, c, d - 1)
        if k == 'Var':
            return self.least(t)
        if k == 'List':
            n = self.r.choice([0, 1, 2, 2, 3])
            return N('list', t, [e(t[1]) for _ in range(n)]) if n \
                else N('empty', t)
        if k == 'Opt':
            return N('some', t, [e(t[1])]) if self.chance(0.75) \
                else N('empty', t)
        if k == 'Tup':
            return N('tup', t, [e(x) for x in t[1:]])
        if k == 'Box':
            return N('boxed', t, [e(t[1])])
        if k == 'Map':
            n = self.r.choice([0, 1, 2, 2])
            ks, kids = set(), []
            for _ in range(n):
                q = self.lit(t[1])
                if q.a['v'] not in ks:
                    ks.add(q.a['v'])
                    kids += [q, e(t[2])]
            return N('map', t, kids) if kids else N('empty', t)
        if k == 'Dat':
            cn, fs = self.r.choice(self.u.datas[t[1]])
            return N('con', t, [e(x) for _, x in fs], case=cn)
        if k == 'Fn':
            return self.fnval(t, c, d)
        raise ValueError(t)

    def fnval(self, t, c, d):
        """A kept function."""
        q = self.r.random()
        if q < 0.2 and d > 0:
            m = self.type(1)
            return N('bi', t, [self.fnval(T('Fn', t[1], m), c, d - 1),
                               self.fnval(T('Fn', (m,), t[2]), c, d - 1)],
                     f='compose')
        if q < 0.35 and d > 0:
            return N('bi', t, [self.fnval(t, c, d - 1)], f='keepFn')
        if q < 0.5:
            for f in self.u.fns.values():
                if f.gen is None and not f.tvars and not f.exits and not f.effs \
                        and [p[1:] for p in f.params] == [(t[1][0], '')] \
                        and f.ret == t[2]:
                    return N('fnref', t, f=f.name)
        x = self.lam(t[1], t[2], c.kept(), min(d, 2))
        x.a['kept'] = True
        return x

    def lam(self, ats, r, c, d, big=False):
        c = c.inner() if c.write or c.ret is not False else c.sub()
        x = self.small_fn(ats, r)
        if x is not None:
            return x
        c.ret = r       # `return` in a lambda with an arrow ends the lambda
        ps = []
        for a in ats:
            nm = self.name('l')
            ps.append(nm)
            c.vals.append((nm, a))
        b = self.block(r, c, self.r.randint(0, 2), d) if big and d > 0 \
            else self.expr(r, c, d - 1)
        return N('lam', T('Lam', tuple(ats), r), [b], ps=ps, arrow=True)

    def small_fn(self, ats, r):
        """A constructor as a function, or a field with a dot."""
        if len(ats) != 1 or self.chance(0.6):
            return None
        a, ways = ats[0], []
        if 'confn' not in self.off:
            if r == T('Opt', a):
                ways.append(N('confn', None, case='Some'))
            if r == T('Box', a):
                ways.append(N('confn', None, case='Box'))
            if r[0] == 'Dat':
                ways += [N('confn', None, case=cn)
                         for cn, fs in self.u.datas[r[1]]
                         if len(fs) == 1 and fs[0][1] == a]
        if a[0] == 'Box' and a[1] == r:
            ways.append(N('dotfn', None, f='item'))
        if a[0] == 'Dat' and len(self.u.datas[a[1]]) == 1:
            ways += [N('dotfn', None, f=f, i=i) for i, (f, ft)
                     in enumerate(self.u.datas[a[1]][0][1]) if ft == r]
        return self.r.choice(ways) if ways else None

    def cond(self, c, d):
        return self.expr('Bool', c, d)

    def expr(self, t, c, d, big=False):
        """An expression of type t; `big` where it may take many lines."""
        self.budget -= 1
        if self.budget < 0:
            d = min(d, 1)
        if d <= 0:
            return self.pick([(3, lambda: self.ref(t, c)),
                              (1, lambda: self.build(t, c, 0)
                               if isinstance(t, str) else None),
                              (0.01, lambda: self.least(t))])
        fn = not isinstance(t, str) and t[0] == 'Fn'
        ways = [
            (5, lambda: self.ref(t, c)), (3, lambda: self.build(t, c, d)),
            (0.01, lambda: self.least(t)),
        ]
        if not fn:
            ways += [
                (5, lambda: self.ops(t, c, d)),
                (5, lambda: self.call(t, c, d)),
                (3, lambda: self.perform(t, c, d)),
                (6 if 'Search' in c.hand else 0, lambda: N(
                    'choose', t, [self.options(t, c, d)])),
                (2, lambda: self.method(t, c, d)),
                (1, lambda: self.callv(t, c, d)),
                (1.5, lambda: self.ifx(t, c, d)),
                (3, lambda: self.handled(t, c, d, big)),
                (3, lambda: self.generic(t, c, d, big)),
                (2, lambda: self.part(t, c, d)),
                (5 if t in ('Int', 'Bool') and self.cells(c, 'At') else 0,
                 lambda: self.atomic(t, c, d)),
                (5 if self.cells(c, 'Sem') else 0,
                 lambda: self.held_block(t, c, d, big and d > 1)),
                (2 if c.resume and c.resume[1] == t else 0,
                 lambda: self.resume(c, d)),
                (1 if c.fuel else 0, lambda: self.recur(t, c, d)),
            ]
            if big:
                ways.append((6, lambda: self.big(t, c, d)))
        return self.pick(ways)

    def ref(self, t, c):
        xs = [n for n, x in c.vals + c.vars if x == t]
        return N('ref', t, n=self.r.choice(xs)) if xs else None

    def part(self, t, c, d):
        """A part of a value in scope: a field, an item, a key."""
        ways = []
        for n, x in c.vals + c.vars:
            if isinstance(x, str):
                continue
            v = N('ref', x, n=n)
            if x[0] == 'Tup':
                for i, y in enumerate(x[1:]):
                    if y == t:
                        ways.append(N('tupat', t, [v], i=i))
            elif x[0] == 'Box' and x[1] == t:
                ways.append(N('field', t, [v], f='item'))
            elif x[0] == 'Dat' and len(self.u.datas[x[1]]) == 1:
                for f, y in self.u.datas[x[1]][0][1]:
                    if y == t:
                        ways.append(N('field', t, [v], f=f))
            elif x[0] == 'List' and x[1] == t:
                ways.append(N('at', t, [v, N('lit', 'Int', v=0)]) if
                            self.chance(0.3) else N('orelse', t, [
                                N('bi', t, [v, self.expr('Int', c, 1)],
                                  f='listAt'), self.expr(t, c, d - 1)]))
            elif x[0] == 'Map' and x[2] == t:
                ways.append(N('orelse', t, [
                    N('bi', t, [v, self.expr(x[1], c, 1)], f='mapGet'),
                    self.expr(t, c, d - 1)]))
            elif x[0] == 'Opt' and x[1] == t:
                ways.append(N('orelse', t, [N('bi', t, [v], f='get'),
                                            self.expr(t, c, d - 1)]))
            elif x[0] == 'Sh' and x[1] == t and c.shared:
                ways.append(N('bi', t, [v], f='shValue'))
        return self.r.choice(ways) if ways else None

    def ops(self, t, c, d):
        r, e = self.r, lambda y, k=1: self.expr(y, c, d - k)
        if t == 'Int':
            return self.pick([
                (6, lambda: N('bin', t, [e(t), e(t)], op=r.choice('++-'))),
                (1, lambda: N('bin', t, [e(t), self.small_int()], op='*')),
                (1, lambda: N('bin', t, [e(t), self.small_int()],
                              op=r.choice('/%'))),
                (0.5, lambda: N('neg', t, [e(t)])),
                (1, lambda: self.weigh(e)),
                (0 if 'numbers' in self.off else 1, lambda: N(
                    'conv', t, [e(r.choice(['U8', 'I32', 'U64']))],
                    how=r.choice(['wrap', 'to']))),
                (1, lambda: N('bi', t, [e(T('List', self.type(1)))],
                              f='size')),
                (1, lambda: N('bi', t, [e('Str')], f='byteSize')),
                (1, lambda: N('bi', t, [e(T('List', 'Int'))], f='sum')),
                (0.5, lambda: N('bi', t, [e(t)], f='abs'))])
        if t in NUMS:
            ways = [
                (6, lambda: N('bin', t, [e(t), e(t)], op=r.choice('+-*'))),
                (1, lambda: N('bi', t, [e(t), e(t)], f=r.choice(
                    ['min2', 'max2'])))]
            if t == 'Float':
                ways += [
                    (0 if 'negzero' in self.off else 1,
                     lambda: N('neg', t, [e(t)])),
                    (1, lambda: N('bin', t, [e(t), N(
                        'num', t, v=r.choice([2.0, 4.0, -0.5]))], op='/')),
                    (2, lambda: N('conv', t, [e('Int')], how='to'))]
            else:
                q = r.choice([x for x in ('Int', 'U8', 'I32', 'U64')
                              if x != t])
                big = t == 'U64' and 'bigu64' in self.off
                ways += [
                    (0 if big else 2, lambda: N(
                        'bin', t, [e(t), e(t)],
                        op=r.choice(['+%', '-%', '*%']))),
                    (1, lambda: N('bin', t, [e(t), self.lit(t)],
                                  op=r.choice('/%'))),
                    (0 if big else 2, lambda: N(
                        'conv', t, [e(q)], how='wrap')),
                    (1, lambda: N('conv', t, [e(q)], how='to')),
                    (1, lambda: N('orelse', t, [
                        N('conv', t, [e(q)], how='try'), e(t)]))]
            return self.pick(ways)
        if t == 'Str':
            q = self.type(1)
            return self.pick([
                (3, lambda: N('bin', t, [e(t), e(t)], op='+')),
                (4, lambda: N('interp', t, [e(q), e('Int')],
                              ps=[self.word(), 0, '.', 1])),
                (1, lambda: N('bi', t, [e(T('List', 'Str')),
                                        self.lit('Str')], f='join')),
                (0.5, lambda: N('bi', t, [e(t)], f='upper'))])
        if t == 'Bool':
            q = self.type(1)
            return self.pick([
                (3, lambda: self.compare(e)),
                (2, lambda: N('bin', t, [e(q), e(q)],
                              op=r.choice(['==', '!=']))),
                (2, lambda: N('bin', t, [e(t), e(t)],
                              op=r.choice(['and', 'or']))),
                (1, lambda: N('not', t, [e(t)])),
                (1, lambda: self.isx(c, d)),
                (0.7, lambda: N('bi', t, [
                    e('Float'), e('Float'), e(T('List', 'Float'))],
                    f='nearSum')),
                (1, lambda: N('bi', t, [e(T('List', q)), e(q)], f='has')),
                (1, lambda: N('bi', t, [e(T('List', q)), self.lam(
                    [q], 'Bool', c, d)], f=r.choice(['any', 'all'])))])
        if isinstance(t, str):
            return None
        if t[0] == 'List':
            q = self.type(1)
            return self.pick([
                (2, lambda: N('bin', t, [e(t), e(t)], op='+')),
                (1, lambda: N('bin', t, [e(t[1]), e(t)], op='::')),
                (4, lambda: N('bi', t, [e(T('List', q)), self.lam(
                    [q], t[1], c, d)], f='map')),
                (2, lambda: N('bi', t, [e(t), self.lam([t[1]], 'Bool', c, d)],
                              f='filter')),
                (1, lambda: N('bi', t, [e(T('List', q)), self.lam(
                    [q], t, c, d)], f='flatMap')),
                # how often `sortBy` asks for a key is not specified
                (1, lambda: N('bi', t, [e(t), self.lam(
                    [t[1]], 'Int', c.kept(), d)], f='sortBy')),
                (1, lambda: N('bi', t, [e(t)], f='reverse')),
                (1, lambda: N('bi', t, [e(t), self.small_int()],
                              f=r.choice(['take', 'drop']))),
                (1, lambda: N('bi', t, [e(t[1]), self.small_int()],
                              f='repeat')),
                (1, lambda: N('bi', t, [e(t), e(t[1])], f='push')),
                (1, lambda: N('updat', t, [
                    N('list', t, [e(t[1])]), N('lit', 'Int', v=0), e(t[1])]))])
        if t[0] == 'Map':
            return self.pick([
                (2, lambda: N('updat', t, [e(t), self.lit(t[1]), e(t[2])])),
                (1, lambda: N('bi', t, [e(t), e(t)], f='merge')),
                (1, lambda: N('bi', t, [e(t), e(t[1])], f='mapRemove')),
                (1, lambda: N('bi', t, [e(t), self.lam([t[2]], t[2], c, d)],
                              f='mapValues')),
                (1, lambda: N('bi', t, [e(t), self.lit(t[1]), e(t[2]),
                                        self.lam([t[2]], t[2], c, d)],
                              f='mapUpdate'))])
        if t[0] == 'Tup':
            return self.pick([
                (1, lambda: N('bi', t, [e(t[1]), e(t[2])], f='pair')),
                (1, lambda: N('bi', t, [e(T('Tup', t[2], t[1]))], f='swap'))])
        if t[0] == 'Box':
            q = self.type(1)
            return N('bi', t, [e(T('Box', q)), self.lam([q], t[1], c, d)],
                     f='boxMap')
        if t[0] == 'Dat' and len(self.u.datas[t[1]]) == 1:
            fs = self.u.datas[t[1]][0][1]
            f, ft = r.choice(fs)
            return N('upd', t, [e(t), e(ft)], fs=[f])
        if t[0] == 'Opt':
            # an exit `none` becomes None
            x = self.expr(t[1], c.sub(calls=c.calls | {'none'}), d - 1)
            if 'none' not in self.scan(x)[1]:
                x = N('bi', t[1], [e(T('List', t[1])), self.small_int()],
                      f='listAt')
            return N('bi', t, [N('lam', None, [x], ps=[])], f='toOption')
        return None

    def weigh(self, e):
        t = self.type(2)
        if 'Dat' in repr(t) and self.flat:
            t = 'Str'
        return N('weigh', 'Int', [e(t)])

    def compare(self, e):
        t = 'Int' if 'numbers' in self.off or self.chance(0.7) \
            else self.r.choice(NUMS + ('Str',))
        return N('bin', 'Bool', [e(t), e(t)],
                 op=self.r.choice(['<', '<=', '>', '>=', '==']))

    def isx(self, c, d):
        t = self.r.choice([v[1] for v in c.vals + c.vars
                           if not isinstance(v[1], str)
                           and v[1][0] in ('Opt', 'List', 'Dat')]
                          or [T('Opt', 'Int')])
        if t[0] == 'Dat' and len(self.u.datas[t[1]]) == 1:
            return None
        x = self.expr(t, c, d - 1)
        p, _ = self.pattern(t, 1, bind=False)
        return N('is', 'Bool', [x], p=p)

    def pattern(self, t, d, bind=True):
        """A pattern of the type that may fail, and what it binds."""
        p, bs = self.pattern1(t, d, bind)
        if d > 0 and p[0] not in ('v', '_') and self.chance(0.15):
            # a second way to match, which binds the same names
            for _ in range(6):
                q, cs = self.pattern1(t, d, bind)
                if q[0] in ('v', '_') or [x for _, x in cs] != [
                        x for _, x in bs]:
                    continue
                q = renamed(q, {a: b for (a, _), (b, _) in zip(cs, bs)})
                p = ('or', [p, q])
                break
        if bind and p[0] not in ('v', '_') and self.chance(0.1):
            nm = self.name('m')
            return ('as', p, nm), bs + [(nm, t)]
        return p, bs

    def pattern1(self, t, d, bind):
        r = self.r
        if d <= 0 or r.random() < 0.2:
            if bind and self.chance(0.75):
                nm = self.name('m')
                return ('v', nm), [(nm, t)]
            return ('_',), []
        if t == 'Int':
            q = r.random()
            if q < 0.5:
                return ('lit', r.randint(0, 3)), []
            return ('rng', r.randint(-1, 2), r.randint(3, 8)), []
        if t == 'Str':
            return ('lit', self.word()), []
        if t == 'Bool':
            return ('lit', self.chance(0.5)), []
        if t in WRAPS:
            return ('lit', r.choice([0, 1, WRAPS[t][1]])), []
        k = t[0]

        def many(ts):
            ps, bs = [], []
            for x in ts:
                p, b = self.pattern(x, d - 1, bind)
                ps.append(p)
                bs += b
            return ps, bs
        if k == 'Tup':
            ps, bs = many(t[1:])
            return ('tup', ps), bs
        if k == 'Opt':
            if self.chance(0.3):
                return ('con', 'None', []), []
            ps, bs = many([t[1]])
            return ('con', 'Some', ps), bs
        if k == 'Dat':
            cn, fs = r.choice(self.u.datas[t[1]])
            if fs and self.chance(0.3):
                # some of the fields, by their names
                ns = sorted(r.sample(range(len(fs)), r.randint(1, len(fs))))
                ps, bs = many([fs[i][1] for i in ns])
                return ('rec', cn if cn != t[1] or self.chance(0.5) else '',
                        [(fs[i][0], i, p) for i, p in zip(ns, ps)]), bs
            ps, bs = many([x for _, x in fs])
            return ('con', cn, ps), bs
        if k == 'Box':
            ps, bs = many([t[1]])
            return ('con', 'Box', ps), bs
        if k == 'List':
            q = r.random()
            if q < 0.2:
                return ('lst', []), []
            if q < 0.5:
                ps, bs = many([t[1]] * r.randint(1, 2))
                if 'listrange' in self.off:
                    ps = [('_',) if 'rng' in repr(p) else p for p in ps]
                if self.chance(0.6):
                    # `..` at any place, and at times named
                    i = r.randint(0, len(ps))
                    gap = ('_',)
                    if bind and self.chance(0.5):
                        gap = ('v', self.name('m'))
                        bs = bs + [(gap[1], t)]
                    return ('lstr', ps[:i], gap, ps[i:]), bs
                return ('lst', ps), bs
            ps, bs = many([t[1]])
            if bind:
                nm = self.name('m')
                return ('cons', ps[0], ('v', nm)), bs + [(nm, t)]
            return ('cons', ps[0], ('_',)), bs
        if bind:
            nm = self.name('m')
            return ('v', nm), [(nm, t)]
        return ('_',), []

    def match(self, t, c, d):
        cs = [v[1] for v in c.vals + c.vars if not isinstance(v[1], str)
              and v[1][0] in ('Opt', 'List', 'Dat', 'Tup')]
        st = self.r.choice(cs) if cs and self.chance(0.7) else self.type(2)
        if not isinstance(st, str) and st[0] in CELLS:
            return None
        x = self.expr(st, c, d - 1)
        arms, kids = [], [x]
        for _ in range(self.r.randint(1, 3)):
            p, bs = self.pattern(st, 2)
            if p[0] in ('_', 'v'):
                continue
            if self.chance(0.15):
                nm = self.name('m')
                p, bs = ('as', p, nm), bs + [(nm, st)]
            cc = c.sub()
            cc.vals += bs
            g = self.chance(0.25)
            if g:
                kids.append(self.expr('Bool', cc.sub(
                    calls=frozenset(), direct=frozenset(), hand={}, prov={},
                    yields=None, ret=False, loop=False, write=False,
                    objs=[], lfns=[], resume=None, fuel=None), 1))
            arms.append((p, g))
            kids.append(self.block(t, cc, self.r.randint(0, 1), d - 1))
        p, bs = self.pattern(st, 0)
        cc = c.sub()
        cc.vals += bs
        arms.append((p, False))
        kids.append(self.block(t, cc, self.r.randint(0, 1), d - 1))
        return N('match', t, kids, arms=arms)

    def ifx(self, t, c, d):
        if not c.write and False:
            return None
        return N('if', t, [self.cond(c, d - 1), self.expr(t, c, d - 1),
                           self.expr(t, c, d - 1)])

    # ---- calls ----

    def call(self, t, c, d):
        fs = []
        for f in self.u.fns.values():
            b = {}
            if f.gen is None and unify(f.ret, t, b):
                fs.append((f if not f.tvars else self.at_types(f, b), None))
        fs += [(f, reads) for f, reads in c.lfns if f.ret == t]
        self.r.shuffle(fs)
        for f, reads in fs[:4]:
            if not f.exits <= c.calls:
                continue
            if not all(self.served(e, c) for e in f.effs):
                continue
            if c.multi and reads is not None:
                continue
            x = self.apply(f, c, d, reads or set())
            if x is not None:
                return x
        return None

    def at_types(self, f, b):
        """A generic function at types of the caller's."""
        b = {v: b[v] if v in b else self.type(1) for v in f.tvars}
        g = Fn(f.name, [(p, put(t, b), m) for p, t, m in f.params],
               put(f.ret, b), None, rec=f.rec)
        g.exits, g.effs = f.exits, f.effs
        g.tvars, g.targs = f.tvars, b
        g.free = any(t[0] == 'Fn' for _, t, _ in f.params)
        return g

    def apply(self, f, c, d, reads=frozenset()):
        """A call, with a different var for each in-out parameter."""
        lent, ms = set(), []
        for p, t, m in f.params:
            if m:
                vs = [n for n, x in c.vars
                      if x == t and n not in lent and n not in reads]
                if not vs or not c.write:
                    return None
                v = self.r.choice(vs)
                lent.add(v)
                ms.append(v)
            else:
                ms.append('')
        cc = c.without(lent) if lent else c
        kids = []
        for i, (p, t, m) in enumerate(f.params):
            if m:
                continue
            if f.rec and i == 0:
                kids.append(N('lit', 'Int', v=self.r.randint(0, 4)))
            else:
                kids.append(self.expr(t, cc, d - 1))
        return N('call', f.ret, kids, f=f.name, m=ms, targs=f.targs)

    def recur(self, t, c, d):
        f, ps, ret, exits, effs = c.self_
        if ret != t or not exits <= c.calls or self.chance(0.4):
            return None
        fake = Fn(f, ps, ret, None)
        if self.tvars:
            fake.targs = {v: T('Var', v) for v in self.tvars}
        self.sigs[f] = (set(exits), set(effs))
        if not all(self.served(e, c) for e in effs):
            return None
        lim = c.sub(fuel=None)
        fake.rec = None
        x = self.apply(fake, lim, d)
        if x is None:
            return None
        x.c[0] = N('bin', 'Int', [N('ref', 'Int', n=c.fuel),
                                  N('lit', 'Int', v=self.r.choice([1, 1, 2]))],
                   op='-')
        return x

    def callv(self, t, c, d):
        fs = [(n, x) for n, x in c.vals + c.vars
              if not isinstance(x, str) and x[0] == 'Fn' and x[2] == t]
        if not fs:
            return None
        n, x = self.r.choice(fs)
        return N('callv', t, [N('ref', x, n=n)]
                 + [self.expr(a, c, d - 1) for a in x[1]])

    def perform(self, t, c, d):
        ws = []
        for e in list(c.prov) + list(c.hand):
            if e in ('Search', 'Cost'):
                continue
            for o, (ats, r, ex) in self.u.effects[e]['ops'].items():
                if r == t and (not ex or ex in c.calls):
                    ws.append((e, o, ats))
        if not ws:
            return None
        e, o, ats = self.r.choice(ws)
        return N('perform', t, [self.expr(a, c, d - 1) for a in ats],
                 e=e, op=o, full=self.chance(0.1))

    def method(self, t, c, d):
        ws = []
        for n, k in c.objs:
            if k == 'res':
                if t == 'Int':
                    ws.append((n, 'val', []))
            elif k in self.u.ifaces:
                for o, (ats, r, _) in self.u.ifaces[k].items():
                    if r == t:
                        ws.append((n, o, ats))
            elif k == T('Lazy', t):
                ws.append((n, 'get', []))
        if not ws:
            return None
        n, o, ats = self.r.choice(ws)
        cc = c.sub()
        cc.objs = [x for x in c.objs if x[0] != n]
        cc.lfns = []
        return N('meth', t, [self.expr(a, cc, d - 1) for a in ats], n=n, op=o)

    def resume(self, c, d):
        a, r = c.resume
        return N('resume', r, [] if a == 'Unit' else [
            self.expr(a, c.sub(resume=None), d - 1)])

    def loud(self, o):
        """Whether an object prints, in a clause or when it closes."""
        return bool(o.own) or any('Console' in self.scan(b)[2]
                                  for _, b in o.clauses.values())

    def cleans(self, x):
        """Whether a cleanup may be pending at a `yield` of the generator."""
        b = self.u.fns[x.c[0].a['f']].body
        return has(b, ('use', 'defer', 'with', 'withb')) or any(
            self.cleans(n) for n in walk(b) if n.k == 'gen')

    def gen_call(self, c, d):
        fs = [f for f in self.u.fns.values() if f.gen is not None
              and f.exits <= c.calls and all(
                  self.served(e, c) for e in f.effs)]
        if not fs:
            return None
        f = self.r.choice(fs)
        x = self.apply(f, c, min(d, 2))
        if x is None:
            return None
        return N('gen', 'Unit', [x], yt=f.gen)

    def handled(self, t, c, d, big):
        """An expression whose exits are answered on the spot."""
        cc = c.sub(calls=c.calls | {e for e in self.u.exits
                                    if e.startswith('e')})
        x = self.pick([(4, lambda: self.call(t, cc, d)),
                       (2, lambda: self.perform(t, cc, d)),
                       (1, lambda: self.generic(t, cc, d, big)),
                       (1, lambda: self.expr(t, cc, d - 1)),
                       (0.01, lambda: self.least(t))])
        ex = sorted(self.scan(x)[1])
        if not ex:
            return x if self.fits(x, c) else None
        if big and self.chance(0.6):
            cl, kids = [], [x]
            for e in ex:
                if e in c.calls and self.chance(0.3):
                    continue
                v, c2 = None, c.sub()
                et = self.u.exits.get(e)
                if et and self.chance(0.8):
                    v = self.name('y')
                    c2.vals.append((v, et))
                elif et:
                    v = '_'
                cl.append((e, v))
                kids.append(self.answer(t, c2, d))
            if cl:
                return N('on', t, kids, cl=cl)
        if big and self.chance(0.3):
            return N('orelse', t, [x, self.block(
                t, c, self.r.randint(1, 2), d - 1)])
        a = self.answer(t, c, d, one=True)
        return N('orelse', t, [x, a])

    def answer(self, t, c, d, one=False):
        if self.chance(0.25):
            x = self.leave(c, 1)
            if x is not None:
                return x
        if one or self.chance(0.5):
            return self.expr(t, c, d - 1)
        return self.block(t, c, self.r.randint(0, 2), d - 1)

    def generic(self, t, c, d, big):
        """A call of a generic function with a lambda or a block."""
        r = self.r
        big = big and d > 1

        def blk(cc=None, y=t):
            cc = (cc or c).inner()
            return N('lam', None, [
                self.block(y, cc, r.randint(0, 2), d - 1) if big
                else self.expr(y, cc, d - 1)], ps=[])
        q = self.type(1)
        ways = [
            (2, lambda: N('bi', t, [blk()], f='run')),
            (2, lambda: N('bi', t, [self.expr(t, c, d - 1), self.lam(
                [t], t, c, d, big)], f='twice')),
            (2, lambda: N('bi', t, [self.expr(q, c, d - 1), self.lam(
                [q], t, c, d, big)], f='app')),
            (1, lambda: N('bi', t, [self.expr(t, c, d - 1)], f='same')),
            (2, lambda: N('bi', t, [
                self.expr(T('List', q), c, d - 1), self.expr(t, c, d - 1),
                self.lam([t, q], t, c, d, big)], f='fold')),
        ]
        if not c.multi and c.loud:
            ways += [
                (2, lambda: N('bi', t, [N('lit', 'Str', v=self.word()), blk()],
                              f='guarded')),
                (1, lambda: N('bi', t, [N('lit', 'Str', v=self.word()), blk()],
                              f='deferred')),
            ]
            if c.task:
                ways.append((0.7, lambda: N('bi', t, [
                    self.small_time(), blk(c.forked())], f='timeout')
                    if False else None))
        if self.cells(c, 'Sem'):
            ways.append((6, lambda: self.held_block(t, c, d, big)))
        if t == 'Int':
            ways.append((2, lambda: N('bi', t, [
                N('lit', 'Int', v=r.randint(0, 3)),
                self.lam(['Int'], 'Int', c, d, big)], f='sumOf')))
        if t == 'Str' and big and not c.multi:
            ways.append((2, lambda: self.bug_of(c, d)))
        if not isinstance(t, str) and t[0] == 'List':
            ways += [
                (2, lambda: N('bi', t, [N('lit', 'Int', v=r.randint(0, 3)),
                                        blk(None, t[1])], f='again')),
                (4, lambda: self.collect(t, c, d, big)),
            ]
        if not isinstance(t, str) and t[0] == 'Map':
            ways.append((2, lambda: self.collect(t, c, d, big)))
        return self.pick(ways)

    def bug_of(self, c, d):
        """A block that ends in a bug, and the kind of the bug."""
        cc = c.inner()
        xs = self.stmts(cc, self.r.randint(0, 2), d - 1)
        xs.append(self.pick([
            (2, lambda: N('expr', 'Unit', [N('bug', 'Never', [
                N('lit', 'Str', v=self.word())])])),
            (1, lambda: N('drop', 'Unit', [N('at', 'Int', [
                N('list', T('List', 'Int'), [self.expr('Int', cc, 1)]),
                N('lit', 'Int', v=5)])])),
            (1, lambda: N('drop', 'Unit', [N('bin', 'Int', [
                self.expr('Int', cc, 1), N('bin', 'Int', [
                    N('ref', 'Int', n='zero'), N('lit', 'Int', v=0)],
                    op='*')], op='/')]) if False else None)]))
        return N('bi', 'Str', [N('lam', None, [N('block', 'Unit', xs)],
                                 ps=[])], f='bugOf')

    def collect(self, t, c, d, big):
        """`toList`, `toMap` or `take` over a block that yields."""
        y = t[1] if t[0] == 'List' else T('Tup', t[1], t[2])
        f = 'toMap' if t[0] == 'Map' else self.r.choice(
            ['toList', 'toList', 'takeGen'])
        cc = c.inner()
        cc.yields = y
        gs = [g for g in self.u.fns.values() if g.gen == y]
        x = None
        if gs and self.chance(0.6):
            g = self.gen_call(c, d)
            if g is not None and g.a['yt'] == y:
                x = g.c[0]
        if x is None:
            xs = []
            if big:
                xs = self.stmts(cc, self.r.randint(0, 2), d - 1)
            xs.append(self.yield_(cc))
            if not big:
                x = xs[0]
            else:
                x = N('block', 'Unit', xs)
        b = N('lam', None, [x], ps=[])
        # the type of what is yielded, where the call writes it
        of = t[1:] if f == 'toMap' else (y,)
        if 'openyield' not in self.off:
            of = None
        if f == 'takeGen':
            return N('bi', t, [self.small_int(), b], f=f, of=of)
        return N('bi', t, [b], f=f, of=of)

    # ---- what takes many lines ----

    def big(self, t, c, d):
        if d <= 1 or self.budget < 0:
            return None
        return self.pick([
            (3, lambda: self.big_if(t, c, d)),
            (5, lambda: self.match(t, c, d)),
            (6, lambda: self.handle(t, c, d)),
            (3, lambda: self.withb(t, c, d)),
            (2, lambda: self.supervise(t, c, d)),
            (1, lambda: self.race(t, c, d)),
            (3, lambda: self.search(t, c, d)),
            (3, lambda: self.explore(t, c, d)),
            (0.01, lambda: self.least(t)),
        ])

    def big_if(self, t, c, d):
        cc = c.sub()
        return N('if', t, [self.cond(cc, 2),
                           self.block(t, cc, self.r.randint(0, 2), d - 1),
                           self.block(t, c, self.r.randint(0, 2), d - 1)])

    def withb(self, t, c, d):
        es = [e for e, x in self.u.effects.items() if not x['multi']]
        if not es or c.multi:
            return None
        e = self.r.choice(es)
        p = self.provider(c, e)
        if p is None:
            return None
        cc = c.sub()
        cc.prov[e] = 1
        cc.hand.pop(e, None)
        return N('withb', t, [p, self.block(t, cc, self.r.randint(0, 2),
                                            d - 1)], e=e)

    def bare(self, bt, bc, c, d):
        """What a `handle` answers, as an expression of one line."""
        x = self.expr(bt, bc, min(d - 1, 2))
        if 'leavehandle' not in self.off and self.chance(0.4):
            ways = [N('return', 'Never')] if c.ret == 'Unit' else []
            if c.loop:
                ways += [N('break', 'Never'), N('continue', 'Never')]
            if ways:
                x = N('if', bt, [self.expr('Bool', bc, 1),
                                 self.r.choice(ways), x])
        if 'leavehandle' in self.off and has(
                x, ('return', 'break', 'continue')):
            return None
        x = N('paren', bt, [x])
        try:
            ir.small(x)
        except ir.Big:
            return None
        return x

    def handle(self, t, c, d):
        """A handler. A clause resumes once, last or not, or never."""
        if c.multi:
            return None
        es = [e for e, x in self.u.effects.items() if not x['multi']]
        gens = [f for f in self.u.fns.values() if f.gen is not None]
        if gens and self.chance(0.3):
            es = ['Yield']
        if not es:
            return None
        out = [x for x in es if self.served(x, c)]
        e = self.r.choice(out if out and self.chance(0.5) else es)
        bt = t if self.chance(0.2) else self.type(1)
        ex = {x for x in self.u.exits if x.startswith('e')
              and self.chance(0.4)}
        bc = c.sub(calls=c.calls | ex, loop=False, resume=None,
                   direct=frozenset())
        if e == 'Yield':
            g = self.r.choice(gens)
            bc.yields = g.gen
            ops = {'yield': ([g.gen], 'Unit', None)}
            bt = 'Unit'
            block = None
            if g.exits <= bc.calls and all(
                    self.served(x, bc) for x in g.effs):
                block = self.apply(g, bc, 2)
            if block is None or 'inneryield' in self.off \
                    and has(block, ('perform', 'gen')):
                return None
        else:
            ops = self.u.effects[e]['ops']
            bc.prov.pop(e, None)
            bc.hand[e] = 1
            block = N('bi', bt, [N('lam', None, [self.block(
                bt, bc, self.r.randint(1, 3), d - 1)], ps=[])], f='run')
            if self.chance(0.3):
                block = self.bare(bt, bc, c, d) or block
        kids, hops, on = [block], [], True
        cc = c.sub(resume=None)
        for o, (ats, r, x) in ops.items():
            ps = [self.name('a') for _ in ats]
            c2 = cc.sub()
            c2.vals += list(zip(ps, ats))
            hops.append((o, ps))
            y = self.passes(e, o, ps, ats, r, x, c, t)
            on = on and y is not None
            kids.append(y or self.clause(t, c2, d, r))
        done = self.name('d') if bt != 'Unit' else ''
        if t == bt and self.chance(0.7 if on else 0.1):
            done = None
        c2 = cc.sub()
        if done:
            c2.vals.append((done, bt))
        if done is not None:
            kids.append(self.block(t, c2, self.r.randint(0, 1), d - 1))
        ons = []
        for x in sorted(self.scan(block)[1]):
            if x in c.calls and self.chance(0.4) or x not in self.u.exits:
                continue
            v, c2 = None, cc.sub()
            if self.u.exits[x]:
                v = self.name('y')
                c2.vals.append((v, self.u.exits[x]))
            ons.append((x, v))
            kids.append(self.block(t, c2, self.r.randint(0, 1), d - 1))
        return N('handle', t, kids, e=e, ops=hops, done=done, ons=ons)

    def passes(self, e, o, ps, ats, r, x, c, t):
        """A clause that only passes its operation on, or None."""
        if 'passon' in self.off or self.chance(0.4) or x and \
                x not in c.calls or not self.served(e, c) or \
                e == 'Yield' and c.yields != ats[0]:
            return None
        ask = N('perform', r, [N('ref', a, n=p) for p, a in zip(ps, ats)],
                e=e, op=o, full=e != 'Yield')
        if r == 'Unit':
            return N('block', t, [N('expr', 'Unit', [ask]),
                                  N('resume', t, [])])
        if self.chance(0.5):
            return N('block', t, [N('resume', t, [ask])])
        nm = self.name('x')
        return N('block', t, [N('let', 'Unit', [ask], n=nm, ty=None),
                              N('resume', t, [N('ref', r, n=nm)])])

    def clause(self, t, c, d, r):
        """The body of an operation's clause."""
        n = self.r.random()
        xs = self.stmts(c, self.r.randint(0, 1), 2)
        res = N('resume', t, [] if r == 'Unit' else [self.expr(r, c, 2)])
        if n < 0.4:
            xs.append(res)          # last
        elif n < 0.7:
            nm = self.name('x')     # and then goes on
            xs.append(N('let', 'Unit', [res], n=nm, ty=None))
            c.vals.append((nm, t))
            xs += self.stmts(c, self.r.randint(0, 1), 2)
            xs.append(self.expr(t, c, 2))
        elif n < 0.88:
            cc = c.sub()            # on a condition
            cond = self.cond(cc, 2)
            other = self.leave(c, 1) if self.chance(0.4) else None
            xs.append(N('if', t, [
                cond, N('block', t, [res]),
                N('block', t, [other or self.expr(t, c, 1)])]))
        else:
            xs.append(self.expr(t, c, 2))   # never
        return N('block', t, xs)

    def search(self, t, c, d):
        """A handler that resumes many times."""
        es = [e for e, x in self.u.effects.items() if x['multi']]
        if not es or c.multi or isinstance(t, str) or t[0] != 'List':
            return None
        e = self.r.choice(es)
        ex = {x for x in self.u.exits if x.startswith('e')
              and self.chance(0.3)}
        bc = c.sub(calls=frozenset(ex), direct=frozenset(), loop=False,
                   resume=None, multi=True, prov={}, hand={e: 1},
                   vars=[], objs=[], lfns=[], ret=False, yields=None,
                   task=False, shared=False)
        bc.vals = [v for v in bc.vals if isinstance(v[1], str)
                   or v[1][0] not in CELLS]
        bt = self.type(1)
        block = N('bi', bt, [N('lam', None, [self.block(
            bt, bc, self.r.randint(1, 3), d - 1)], ps=[])], f='run')
        kids, ops = [block], []
        cc = c.sub(resume=None)
        for o, (ats, r, _) in self.u.effects[e]['ops'].items():
            ps = [self.name('a') for _ in ats]
            c2 = cc.sub()
            c2.vals += list(zip(ps, ats))
            ops.append((o, ps))

            def again():
                return N('resume', t, [] if r == 'Unit'
                         else [self.expr(r, c2, 1)])
            q = self.r.random()
            if q < 0.5:
                b = N('bin', t, [again(), again()], op='+')
            elif q < 0.8 and r != 'Unit':
                nm = self.name('l')
                b = N('bi', t, [
                    self.expr(T('List', r), c2, 2),
                    N('lam', None, [N('resume', t, [N('ref', r, n=nm)])],
                      ps=[nm])], f='flatMap')
            else:
                b = again()
            kids.append(N('block', t, self.stmts(c2, self.r.randint(0, 1), 1)
                          + [b]))
        dn = self.name('d')
        c2 = cc.sub()
        c2.vals.append((dn, bt))
        kids.append(self.block(t, c2, 0, d - 1))
        ons = []
        for x in sorted(self.scan(block)[1]):
            v, c2 = None, cc.sub()
            if self.u.exits.get(x):
                v = self.name('y')
                c2.vals.append((v, self.u.exits[x]))
            ons.append((x, v))
            kids.append(self.block(t, c2, 0, 1))
        return N('handle', t, kids, e=e, ops=ops, done=dn, ons=ons,
                 multi=True)

    def counting(self):
        """A range written in its loop: both forms, with a step,
        reversed, and both. The pass `loops` makes each a plain loop."""
        r = self.r
        a = r.randint(-2, 3)
        ends = [N('lit', 'Int', v=a), N('lit', 'Int', v=a + r.randint(-1, 5))]
        f = r.choice(('range', 'range', 'range', 'rangeIn', 'rangeBy',
                      'rangeInBy', 'rangeRev', 'rangeInRev', 'rangeRevBy',
                      'rangeByRev', 'rangeInByRev'))
        if 'By' in f:
            ends.append(N('lit', 'Int', v=r.randint(1, 3)))
        return N('bi', T('List', 'Int'), ends, f=f)

    def options(self, t, c, d):
        """What a `choose` picks from. It is short: the branches of
        choices in a row multiply."""
        if t == 'Int' and self.chance(0.3):
            a = self.r.randint(-1, 3)
            return N('bi', T('List', t), [
                N('lit', t, v=a), N('lit', t, v=a + self.r.randint(0, 3))],
                f='range')
        cc = c.sub(hand={}, resume=None)
        n = self.r.choice([0, 1, 2, 2, 2, 3])
        return N('list', T('List', t), [
            self.expr(t, cc, min(d - 1, 1)) for _ in range(n)]) if n \
            else N('empty', T('List', t))

    def price(self, c):
        x = N('lit', 'Int', v=self.r.randint(0, 5))
        return N('if', 'Int', [self.expr('Bool', c.sub(hand={}), 1), x, N(
            'lit', 'Int', v=self.r.randint(0, 5))]) if self.chance(0.4) else x

    def explore(self, t, c, d):
        """A search with `std/search`, depth first or in another order."""
        if c.multi and self.chance(0.7):
            return None
        ways = ['searchFirst']
        if t == 'Int':
            ways += ['searchCount']
        y = None
        if not isinstance(t, str) and t[0] == 'List':
            y = t[1]
            ways += ['searchAll', 'searchTake', 'searchBreadth'] * 2
            if not isinstance(y, str) and y[0] == 'Tup' and y[1] == 'Int' \
                    and len(y) == 3:
                ways += ['searchCheap'] * 6
        if 'breadth' in self.off:
            ways = [w for w in ways
                    if w not in ('searchBreadth', 'searchCheap')]
        f = self.r.choice(ways)
        bt = {'searchFirst': t, 'searchCount': 'Int',
              'searchCheap': y and y[-1]}.get(f, y)
        ex = {x for x in self.u.exits if x.startswith('e')
              and x in c.calls and self.chance(0.4)}
        hand = {'Search': 1}
        if f == 'searchCheap':
            hand['Cost'] = 1
        bc = c.sub(calls=frozenset(ex), direct=frozenset(), loop=False,
                   resume=None, multi=True, prov={}, hand=hand,
                   vars=[], objs=[], lfns=[], ret=False, yields=None,
                   task=False, shared=False)
        bc.vals = [v for v in bc.vals if isinstance(v[1], str)
                   or v[1][0] not in CELLS]
        xs = [N('let', 'Unit', [N('choose', q, [self.options(q, bc, 2)])],
                n=nm, ty=q if self.chance(0.3) else None)
              for q, nm in [(self.type(1), self.name('x'))]]
        bc.vals.append((xs[0].a['n'], xs[0].c[0].t))
        b = N('lam', None, [self.block(
            bt, bc, self.r.randint(0, 3), d - 1, xs)], ps=[])
        if f == 'searchTake':
            return N('bi', t, [self.small_int(), b], f=f)
        if f == 'searchFirst':
            return N('orelse', t, [N('bi', t, [b], f=f), self.expr(t, c, 1)])
        if f in ('searchBreadth', 'searchCheap'):
            b = N('lam', None, [N('bi', 'Unit', [b], f=f)], ps=[])
            if self.chance(0.3):
                return N('bi', t, [self.small_int(), b], f='takeGen',
                         of=(y,))
            return N('bi', t, [b], f='toList', of=(y,))
        return N('bi', t, [b], f=f)

    def supervise(self, t, c, d):
        if c.multi or not c.task:
            return None
        v = self.name('y')
        cc = c.forked()
        cc.write = c.write
        b = self.block(t, cc, self.r.randint(1, 3), d - 1)
        if self.chance(0.4):
            b.c.insert(len(b.c) - 1, N('ifs', 'Unit', [
                self.cond(cc.sub(), 1), N('block', 'Unit', [N(
                    'expr', 'Unit', [N('bug', 'Never', [
                        N('lit', 'Str', v=self.word())])])])]))
        a = self.block(t, c.sub(), 1, 1)
        a.c.insert(0, N('print', 'Unit', [N('interp', 'Str', [
            N('bi', 'Str', [N('ref', 'Bug', n=v)], f='kindIs')],
            ps=['bug ', 0])]))
        return N('supervise', t, [a, b], v=v)

    def race(self, t, c, d):
        if c.multi or not c.task:
            return None
        cc, xs = c.forked(), []
        for ms in self.r.sample(range(1, 9), 2):
            y = self.held_block(t, cc, d - 1, True) \
                if self.chance(0.5) else None
            b = N('lam', None, [y or self.block(
                t, cc, self.r.randint(0, 1), d - 1)], ps=[])
            xs.append(N('bi', t, [N('lit', 'Int', v=ms),
                                  N('lit', 'Str', v=self.word()), b],
                        f='held'))
        return N('race', t, xs)


# the searches of `std/search`, by their names in ir.BI_TEXT
SEARCHES = ('searchAll', 'searchFirst', 'searchTake', 'searchCount',
            'searchBreadth', 'searchCheap')

BI_EXITS = {'searchFirst': {'none'}, 'listAt': {'none'}, 'get': {'none'}, 'mapGet': {'none'},
            'find': {'none'}, 'first': {'empty'}, 'last': {'empty'},
            'parseInt': {'bad'}, 'mapFirst': {'empty'},
            'mapLast': {'empty'}, 'mapFloor': {'none'}, 'mapCeil': {'none'},
            'setFirst': {'empty'}, 'setLast': {'empty'},
            'setFloor': {'none'}, 'setCeil': {'none'}}
