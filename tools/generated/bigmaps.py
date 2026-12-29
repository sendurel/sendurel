"""The shape "big maps": maps and sets of 65 to about 3,600 entries.

Core keeps a map of up to 64 entries as a sorted array and a larger one
as a tree, which becomes an array again at 32. The other shapes write
maps of two or three entries, so this one writes loops that grow a map
past 64, take most of it away and at times grow it again. Older
versions are kept beside it and read after it changed.

A key may be of a type of the program, whose `Ord` ends in a bug for
some pairs of keys. Which pairs a search compares is not specified, so
the pairs are chosen such that every search comes to the same end: see
`own`.
"""
from ir import N, Fn


def T(*a):
    return tuple(a)


def num(v):
    return N('lit', 'Int', v=v)


def text(v):
    return N('lit', 'Str', v=v)


def ref(n, t='Int'):
    return N('ref', t, n=n)


def bi(t, f, *c):
    return N('bi', t, list(c), f=f)


def op(o, a, b, t='Int'):
    return N('bin', t, [a, b], op=o)


def interp(*ps):
    """A text of parts: words and nodes."""
    c = [p for p in ps if not isinstance(p, str)]
    out, i = [], 0
    for p in ps:
        if isinstance(p, str):
            out.append(p)
        else:
            out.append(i)
            i += 1
    return N('interp', 'Str', c, ps=out)


def show(*ps):
    return N('print', 'Unit', [interp(*ps)])


def block(*xs, t='Unit'):
    return N('block', t, list(xs))


def let(nm, x, ty=None):
    return N('let', 'Unit', [x], n=nm, ty=ty)


def var(nm, x, ty):
    return N('var', 'Unit', [x], n=nm, ty=ty)


def upto(n):
    return bi(T('List', 'Int'), 'range', num(0), num(n) if isinstance(n, int)
              else n)


def loop(p, it, *xs):
    return N('for', 'Unit', [it, block(*xs)], p=p)


def when(cond, *xs):
    return N('ifs', 'Unit', [cond, block(*xs)])


def coprime(a, n):
    while n:
        a, n = n, a % n
    return a == 1


class Big:
    """Writes one map or set and what is done with it."""

    def __init__(self, g, c, kind):
        self.g, self.c, self.r = g, c, g.r
        r = self.r
        self.set = kind == 'set'
        q = r.random()
        self.n = r.randint(2200, 3600) if q < 0.1 else \
            r.randint(65, 130) if q < 0.4 else r.randint(130, 400)
        self.step = r.randint(3, 6)
        self.base = r.choice([0, 0, 1, 40, -20]) * self.step
        self.ord = None
        q = r.random()
        if q < 0.24:
            self.k = 'Int'
        elif q < 0.48:
            self.k = 'Str'
            self.pre = r.choice(['k', 'k', 'key number ', 'u'])
        elif q < 0.54 or 'mapbug' in g.off:
            self.k = T('Tup', 'Int', 'Str')
        else:
            self.k = self.own()
        self.v = r.choice(('Int', 'Int', 'Str', 'Str', T('List', 'Int'),
                           T('List', 'Str'), T('Opt', 'Str')))
        self.t = T('Set', self.k) if self.set else T('Map', self.k, self.v)
        self.m = self.nm('v')
        self.dense = False
        self.olds, self.fns, self.lists = [], [], []
        self.dg = self.digest()
        self.work = None

    def nm(self, p):
        return self.g.name(p)

    # ---- keys and values ----

    def own(self):
        """A key type with an `Ord` that ends in a bug when one key of a
        pair is marked and the two are less than `near` apart (or at any
        distance). A search always compares its key with the two beside
        its place, so it meets such a pair if there is one: were a
        marked key stored, no other key would get in that near it."""
        r = self.r
        d = self.nm('Q')
        fs = [(self.nm('f'), 'Int')]
        if r.random() < 0.6:
            fs.append((self.nm('f'), 'Str'))
        self.ord = o = {'fields': fs, 'down': r.random() < 0.25}
        if r.random() < 0.3:
            o['mark'] = self.base + self.step * r.randint(1, self.n - 2) + 1
        else:
            o['mod'] = self.step * r.choice([1, 2, 3, 5, 8])
            o['near'] = r.randint(2, self.step)
        self.g.u.ords[d] = o
        return T('Dat', d)

    def key(self, e):
        """The key of a number; `e` makes the node, as it may stand twice."""
        if self.k == 'Int':
            return e()
        if self.k == 'Str':
            return interp(self.pre, e())
        if self.k[0] == 'Tup':
            return N('tup', self.k, [op('%', e(), num(10)), interp('t', e())])
        c = [e()]
        if len(self.ord['fields']) > 1:
            c.append(interp('t', e()))
        return N('con', self.k, c, case=self.k[1])

    def val(self, e, t=None):
        t = t or self.v
        if t == 'Int':
            return e()
        if t == 'Str':
            return interp('v', e())
        if t[0] == 'Opt':
            return N('some', t, [self.val(e, t[1])])
        return N('list', t, [self.val(e, t[1]) for _ in range(
            1 if t[1] == 'Str' else 2)])

    def any_key(self):
        """A key near those of the map, which is not marked."""
        q = self.base + self.step * self.r.randint(-1, self.n) \
            + self.r.choice([0, 0, 0, 2])
        return self.key(lambda: num(q))

    def marked(self):
        """A marked key with one in the range beside it."""
        if 'mark' in self.ord:
            q = self.ord['mark']
        else:
            m = self.ord['mod']
            lo = self.base // m + 1
            q = m * self.r.randint(lo, max(lo, (
                self.base + self.step * (self.n - 1)) // m)) + 1
        return self.key(lambda: num(q))

    def mixed(self):
        """The number of round i of a loop, spread over the keys."""
        a = self.r.choice([1, 1, -1, 7, 11, 13, 17, 19, 23, 37, 101])
        if self.n > 1000:
            # ascending keys fill the nodes, and 3,600 entries then
            # need no third level of the tree; these leave them half full
            a = self.r.choice([-1, -1, 37, 101, 211])
        while not coprime(abs(a), self.n):
            a = 1 if abs(a) == 1 else a + 2
        b = self.r.choice([0, 0, self.r.randint(0, self.n)])
        n, step, base = self.n, self.step, self.base

        def make(i):
            x = ref(i)
            if a < 0:
                x = op('-', num(n - 1), x)
            elif a > 1:
                x = op('*', x, num(a))
            if b:
                x = op('+', x, num(b))
            if b or a > 1:
                x = op('%', x, num(n))
            x = op('*', x, num(step))
            return op('+', x, num(base)) if base else x
        return make

    # ---- changes ----

    def asg(self, m, x, path=(), idx=(), o='=', vt=None):
        return N('asg', 'Unit', list(idx) + [x], n=m, path=list(path), op=o,
                 ty=self.t, vt=vt or self.t)

    def put(self, m, k, e):
        """One way to put a key in; k and e make their nodes."""
        if self.set:
            return self.asg(m, bi(self.t, 'setAdd', ref(m, self.t), k()),
                            o='.=')
        q = self.r.random()
        if q < 0.6:
            return self.asg(m, N('updat', self.t, [
                ref(m, self.t), k(), self.val(e)]))
        if q < 0.85:
            return self.asg(m, self.val(e), [None], [k()], vt=self.v)
        l = self.nm('l')
        x = ref(l, self.v)
        return self.asg(m, bi(self.t, 'mapUpdate', ref(m, self.t), k(),
                              self.val(e), N('lam', None, [x], ps=[l],
                                             arrow=True)), o='.=')

    def take(self, m, k):
        return self.asg(m, bi(self.t, 'setRemove' if self.set else 'mapRemove',
                              ref(m, self.t), k()), o='.=')

    def keep(self, i=None):
        """The version of now in a second place."""
        q = self.r.random()
        if q < 0.55 or i:
            if i:
                # some versions out of a loop, in a list
                if not self.lists:
                    return []
                return [when(op('==', op('%', ref(i), num(
                    max(20, self.n // self.r.randint(2, 5)))), num(7), 'Bool'),
                    N('asg', 'Unit', [bi(self.lists[0][1], 'push', ref(
                        *self.lists[0]), ref(self.m, self.t))],
                        n=self.lists[0][0], path=[], op='.=',
                        ty=self.lists[0][1], vt=self.lists[0][1]))]
            o = self.nm('x')
            self.olds.append(o)
            return [let(o, ref(self.m, self.t))]
        o, h, l = self.nm('x'), self.nm('h'), self.nm('l')
        ft = T('Fn', ('Int',), 'Int')
        self.fns.append((h, ft))
        # a function that is kept, and holds the version
        x = op('+', self.dig(ref(o, self.t)), ref(l))
        return [let(o, ref(self.m, self.t)),
                let(h, N('lam', ft, [x], ps=[l], kept=True), ft)]

    def grow(self):
        i, j = self.nm('i'), self.nm('x')
        make = self.mixed()

        def e():
            return ref(j)
        kept = self.keep(i) if self.r.random() < 0.6 else []
        self.dense = True
        return [loop(('v', i), upto(self.n), let(j, make(i)), *(
            kept + [self.put(self.m, lambda: self.key(e), e)]))]

    def fall(self):
        """Removes all but some of the entries, mostly less than 32."""
        i, j = self.nm('i'), self.nm('x')
        make = self.mixed()
        left = self.r.choice([0, 1, 20, 31, 32, 33, 40, self.n // 2])
        left = min(left, self.n)
        kept = self.keep(i) if self.r.random() < 0.6 else []
        self.dense = False
        return [loop(('v', i), upto(self.n - left), let(j, make(i)), *(
            kept + [self.take(self.m, lambda: self.key(lambda: ref(j)))]))]

    def swing(self):
        """Puts and removes in turn around the limits."""
        i, j = self.nm('i'), self.nm('x')
        make = self.mixed()

        def e():
            return ref(j)

        def k():
            return self.key(e)
        self.dense = False
        return [loop(('v', i), upto(min(self.n, 300)), let(j, make(i)), N(
            'ifs', 'Unit', [
                op('==', op('%', ref(i), num(self.r.randint(2, 4))), num(0),
                   'Bool'),
                block(self.put(self.m, k, e)), block(self.take(self.m, k))]))]

    def walk_change(self):
        """A walk over the map that changes the map."""
        a, k = self.nm('i'), self.nm('i')
        n = self.nm('v')
        self.dense = False
        x = self.asg(self.m, bi(
            self.t, 'setRemove' if self.set else 'mapRemove',
            ref(self.m, self.t), ref(k, self.k)), o='.=')
        p = ('v', k) if self.set else ('tup', [('v', k), ('v', a)])
        return [var(n, num(0), 'Int'), loop(
            p, ref(self.m, self.t),
            N('asg', 'Unit', [num(1)], n=n, path=[], op='+=', ty='Int',
              vt='Int'),
            when(op('==', op('%', ref(n), num(self.r.randint(2, 9))), num(0),
                    'Bool'), x)), show('walk ', ref(n))]

    def place(self):
        """A value in the map changed where it is."""
        if self.set or not self.dense or self.v not in (
                'Int', 'Str', T('List', 'Int')):
            return []
        q = self.base + self.step * self.r.randint(0, self.n - 1)

        def k():
            return self.key(lambda: num(q))
        if self.v == 'Int':
            x = self.asg(self.m, num(5), [None], [k()], '+=', 'Int')
        elif self.v == 'Str':
            x = self.asg(self.m, text('zz'), [None], [k()], '+=', 'Str')
        else:
            x = self.asg(self.m, bi(self.v, 'push', N(
                'at', self.v, [ref(self.m, self.t), k()]), num(9)), [None],
                [k()], '.=', self.v)
        return [x, show('at ', N('at', self.v, [ref(self.m, self.t), k()]))]

    # ---- bugs ----

    def caught(self, xs, end='at'):
        """Statements that may end in a bug, and what came of them."""
        r = self.r
        if r.random() < 0.7:
            last = N('drop', 'Unit', [N('at', 'Int', [
                N('list', T('List', 'Int'), [num(1)]), num(5)])]) \
                if end == 'at' else N('expr', 'Unit', [N(
                    'bug', 'Never', [text('end')])])
            x = self.nm('x')
            return [let(x, bi('Str', 'bugOf', N(
                'lam', None, [block(*xs, last)], ps=[]))),
                show('kind ', ref(x, 'Str'))]
        v, x = self.nm('y'), self.nm('x')
        a = block(show('bug ', bi('Str', 'kindIs', N('ref', 'Bug', n=v))),
                  num(0), t='Int')
        return [let(x, N('supervise', 'Int', [a, block(
            *xs, num(1), t='Int')], v=v)), show('went on ', ref(x))]

    def bug(self):
        """A bug in the middle of a change or a read."""
        r, m = self.r, self.m
        if self.set and not self.ord:
            return []
        out = []
        if r.random() < 0.5:
            out += self.keep()
        if not self.ord:
            # the new value ends in a bug, or its function does
            k, l = self.any_key(), self.nm('l')

            def bad(x):
                return N('at', self.v, [N('list', T('List', self.v), [x]),
                                        num(3)])
            if r.random() < 0.5:
                x = self.asg(m, bi(self.t, 'mapUpdate', ref(m, self.t), k,
                                   self.val(lambda: num(1)), N(
                                       'lam', None, [bad(ref(l, self.v))],
                                       ps=[l], arrow=True)), o='.=')
            else:
                x = self.asg(m, N('updat', self.t, [
                    ref(m, self.t), k, bad(self.val(lambda: num(2)))]))
            return out + self.caught([x], 'bug') + self.read()

        def e():
            return num(r.randint(0, 99))
        xs = []
        for _ in range(r.randint(1, 3)):
            q = r.random()
            if q < 0.45 and self.dense:
                x = self.put(m, self.marked, e)
            elif q < 0.8:
                x = self.take(m, self.marked)
            else:
                x = N('drop', 'Unit', [self.ask(m, self.marked())[0]])
            # an entry that goes in before the bug stays in
            ys = [self.put(m, self.any_key, e)] if r.random() < 0.3 else []
            xs += self.caught(ys + [x])
        return out + xs + self.read()

    def trial(self):
        """A second version that takes keys of every kind, each change
        with its bug caught: marked keys get in where none is near."""
        r = self.r
        t, i, j, n = self.nm('v'), self.nm('i'), self.nm('x'), self.nm('v')
        s = self.nm('x')
        wide = self.step * self.n

        def e():
            return ref(j)

        def k():
            return self.key(e)
        make = op('+', op('%', op('*', ref(i), num(r.choice(
            [7, 31, 97, 211]))), num(wide + r.choice([1, 50, 900]))),
            num(self.base))
        x = self.put(t, k, e)
        if r.random() < 0.6:
            x = N('ifs', 'Unit', [
                op('==', op('%', ref(i), num(3)), num(0), 'Bool'),
                block(x), block(self.take(t, k))])
        y = bi('Str', 'bugOf', N('lam', None, [block(x, N('drop', 'Unit', [
            N('at', 'Int', [N('list', T('List', 'Int'), [num(1)]),
                            num(5)])]))], ps=[]))
        return [var(t, ref(self.m, self.t), self.t), var(n, num(0), 'Int'),
                loop(('v', i), upto(r.randint(20, 150)), let(j, make), let(s, y), when(
                    op('==', ref(s, 'Str'), text('Raised'), 'Bool'), N(
                        'asg', 'Unit', [num(1)], n=n, path=[], op='+=',
                        ty='Int', vt='Int'))),
                show('raised ', ref(n), ' of ', self.size(t)),
                show('trial ', self.whole(t)), show('main ', self.whole(self.m))]

    # ---- reads ----

    def size(self, m):
        return bi('Int', 'mapSize', ref(m, self.t))

    def dig(self, x):
        return N('call', 'Int', [x], f=self.dg, m=[''])

    def whole(self, m):
        """All of a map in one line: its text, or a number made of it."""
        x = ref(m, self.t)
        return x if self.n <= 400 and self.r.random() < 0.5 else self.dig(x)

    def weigh(self, x):
        if x.t[0] == 'Dat':
            return N('field', 'Int', [x], f=self.ord['fields'][0][0])
        return N('weigh', 'Int', [x])

    def walk(self, m, s, *more):
        """A loop that puts the entries of m, in their order, in s."""
        k, v = self.nm('i'), self.nm('i')
        y = op('+', op('*', ref(s), num(31)), self.weigh(ref(k, self.k)))
        p = ('v', k)
        if not self.set:
            y = op('+', y, op('*', self.weigh(ref(v, self.v)), num(7)))
            p = ('tup', [('v', k), ('v', v)])
        return loop(p, m, *more, N('asg', 'Unit', [op('%', y, num(1000003))],
                                   n=s, path=[], op='=', ty='Int', vt='Int'))

    def digest(self):
        f, p, s = self.nm('fn'), self.nm('p'), self.nm('v')
        b = block(var(s, num(0), 'Int'), self.walk(ref(p, self.t), s), ref(s),
                  t='Int')
        self.g.late[f] = Fn(f, [(p, self.t, '')], 'Int', b)
        return f

    def ask(self, m, k):
        """A read by one key, whose result can be printed."""
        x, f = ref(m, self.t), self.r.random()
        zero = self.key(lambda: num(0))
        if self.set:
            e = self.k
            if f < 0.4:
                return bi('Bool', 'setHas', x, k), 'has '
            return N('orelse', e, [bi(e, 'setFloor' if f < 0.7 else 'setCeil',
                                      x, k), zero]), 'near '
        if f < 0.2:
            return bi('Bool', 'mapHas', x, k), 'has '
        if f < 0.5:
            return N('orelse', self.v, [bi(self.v, 'mapGet', x, k), self.val(
                lambda: num(-1))]), 'get '
        e = T('Tup', self.k, self.v)
        return N('orelse', e, [
            bi(e, 'mapFloor' if f < 0.75 else 'mapCeil', x, k),
            N('tup', e, [zero, self.val(lambda: num(-1))])]), 'near '

    def read(self, m=None):
        """Some reads of the map and of the versions kept beside it."""
        r = self.r
        m = m or self.m
        xs = []
        for _ in range(r.randint(1, 3)):
            q = r.random()
            if q < 0.4:
                x, s = self.ask(m, self.any_key())
                xs.append(show(s, x))
            elif q < 0.55:
                xs.append(show('ends ', self.end(m, 'First'), ' ',
                               self.end(m, 'Last')))
            elif q < 0.65 and not self.set:
                e = T('List', T('Tup', self.k, self.v))
                xs.append(show('part ', bi(e, 'mapBetween', ref(m, self.t),
                                           self.any_key(), self.any_key())))
            elif q < 0.72:
                f = r.choice(['keys', 'values', 'entries']) \
                    if not self.set else 'setList'
                e = {'keys': self.k, 'setList': self.k, 'values': self.v,
                     'entries': T('Tup', self.k, self.v)}[f]
                xs.append(show('all ', bi(T('List', e), f, ref(m, self.t))))
            elif q < 0.86:
                xs += self.early(m)
            else:
                xs.append(show('is ', self.whole(m)))
        xs.append(show('size ', self.size(m), ' ', self.dig(ref(m, self.t))))
        for o in self.olds[-2:]:
            xs.append(show('old ', self.whole(o), ' ', op(
                r.choice(['==', '!=']), ref(o, self.t), ref(m, self.t),
                'Bool')))
        for f, t in self.fns[-1:]:
            xs.append(show('held ', N('callv', 'Int', [ref(f, t), num(1)])))
        return xs

    def end(self, m, which):
        x = ref(m, self.t)
        zero = self.key(lambda: num(0))
        if self.set:
            return N('orelse', self.k, [bi(self.k, 'set' + which, x), zero])
        e = T('Tup', self.k, self.v)
        return N('orelse', e, [bi(e, 'map' + which, x), N(
            'tup', e, [zero, self.val(lambda: num(-1))])])

    def early(self, m):
        """A walk that leaves early: a `break` or an exit of its own."""
        s, n = self.nm('v'), self.nm('v')
        many = op('>', ref(n), num(self.r.choice([0, 5, 63, 64, 100])), 'Bool')
        one = N('asg', 'Unit', [num(1)], n=n, path=[], op='+=', ty='Int',
                vt='Int')
        head = [var(s, num(0), 'Int'), var(n, num(0), 'Int')]
        if self.r.random() < 0.5:
            return head + [self.walk(ref(m, self.t), s, one, when(
                many, N('break', 'Never'))), show('early ', ref(s))]
        e, y = self.nm('le'), self.nm('y')
        self.g.u.exits[e] = 'Int'
        w = self.walk(ref(m, self.t), s, one, when(
            many, N('exit', 'Never', [ref(s)], e=e)))
        return head + [N('lexit', 'Unit', [w, block(show('left ', ref(y)))],
                         cl=[(e, y)], ty=None), show('early ', ref(s))]

    def again(self):
        """The same content put together in another order is equal."""
        t, k, v = self.nm('v'), self.nm('i'), self.nm('i')
        s = T('List', self.k if self.set else T('Tup', self.k, self.v))
        it = bi(s, 'reverse', bi(s, 'setList' if self.set else 'entries',
                                 ref(self.m, self.t)))
        if self.set:
            x = self.asg(t, bi(self.t, 'setAdd', ref(t, self.t), ref(
                k, self.k)), o='.=')
        else:
            x = self.asg(t, N('updat', self.t, [
                ref(t, self.t), ref(k, self.k), ref(v, self.v)]))
        p = ('v', k) if self.set else ('tup', [('v', k), ('v', v)])
        return [var(t, self.blank(), self.t), loop(p, it, x), show(
            'same ', op('==', ref(t, self.t), ref(self.m, self.t), 'Bool'))]

    def joined(self):
        """Library functions that make one map of others."""
        if not self.olds:
            return []
        a, b = ref(self.m, self.t), ref(self.r.choice(self.olds), self.t)
        x = self.nm('x')
        if self.set:
            y = bi(self.t, self.r.choice(['union', 'minus', 'intersect']), a, b)
        elif self.r.random() < 0.5:
            y = bi(self.t, 'merge', a, b)
        else:
            l = self.nm('l')
            y = bi(T('Map', self.k, 'Int'), 'mapValues', a, N('lam', None, [
                N('weigh', 'Int', [ref(l, self.v)])], ps=[l], arrow=True))
            return [let(x, y), show('made ', ref(x, y.t))]
        self.olds.append(x)
        return [let(x, y), show('made ', self.whole(x))]

    # ---- functions ----

    def worker(self):
        """A function that is given a version and changes its own."""
        if self.work:
            return self.work
        f, p, q = self.nm('fn'), self.nm('p'), self.nm('p')
        v, i, j = self.nm('v'), self.nm('i'), self.nm('x')
        make = self.mixed()

        def e():
            return ref(j)

        def k():
            return self.key(e)
        y = self.take(v, k) if self.r.random() < 0.6 else self.put(v, k, e)
        self.g.late[f] = Fn(f, [(p, self.t, ''), (q, 'Int', '')], self.t, block(
            var(v, ref(p, self.t), self.t),
            loop(('v', i), upto(ref(q)), let(j, make(i)), y),
            show('given ', self.dig(ref(p, self.t))), ref(v, self.t), t=self.t))
        self.work = f
        return f

    def call(self):
        """A version passed on, and changed there."""
        f = self.worker()

        def go():
            return N('call', self.t, [ref(self.m, self.t), num(
                self.r.randint(1, min(self.n, 400)))], f=f, m=['', ''])
        if self.r.random() < 0.3:
            # two tasks change one version, each for itself
            a, b, x = self.nm('b'), self.nm('b'), self.nm('x')
            self.olds.append(x)
            y = go()
            y.c[0] = ref(x, self.t)
            z = go()
            z.c[0] = ref(x, self.t)
            return [let(x, ref(self.m, self.t)),
                    N('par', 'Unit', [y, z], ns=[a, b]),
                    show('both ', self.whole(a), ' ', self.whole(b))]
        if self.r.random() < 0.3:
            self.dense = False
            return [self.asg(self.m, go())]
        x = self.nm('x')
        self.olds.append(x)
        return [let(x, go())]

    def inout(self):
        """The map lent to a function that changes it."""
        f, p, q = self.nm('fn'), self.nm('p'), self.nm('p')

        def e():
            return ref(q)

        def k():
            return self.key(e)
        add = self.r.random() < 0.5
        self.g.late[f] = Fn(f, [(p, self.t, '!'), (q, 'Int', '')], 'Unit', block(
            self.put(p, k, e) if add else self.take(p, k)))
        self.dense = self.dense and add
        i = self.nm('i')
        make = self.mixed()
        return [loop(('v', i), upto(self.r.randint(1, 60)), N(
            'expr', 'Unit', [N('call', 'Unit', [make(i)], f=f,
                               m=[self.m, ''])]))]

    # ---- the whole ----

    def blank(self):
        if self.ord or self.set or self.r.random() < 0.5:
            return N('blank', self.t)
        return N('empty', self.t)

    def steps(self):
        r = self.r
        xs = [var(self.m, self.blank(), self.t)]
        if r.random() < 0.5:
            t = T('List', self.t)
            v = self.nm('v')
            self.lists.append((v, t))
            xs.append(var(v, N('empty', t), t))
        xs += self.grow()
        ways = [(4, self.bug), (3, self.read), (2, self.keep), (3, self.fall),
                (2, self.grow), (2, self.swing), (1, self.walk_change),
                (1.5, self.place), (1, self.again), (1, self.joined),
                (1.5, self.call), (1, self.inout)]
        if self.ord:
            ways.append((2, self.trial))
        fell = False
        for _ in range(r.randint(3, 7) if self.n < 1000 else 3):
            f = r.choices([w for _, w in ways], [w for w, _ in ways])[0]
            if f == self.fall and fell:
                f = self.grow
            if f == self.fall and r.random() < 0.6:
                xs += self.keep()
            fell = f == self.fall or fell and f != self.grow
            xs += f()
            if r.random() < 0.6:
                xs += self.read()
        if not fell and r.random() < 0.6:
            xs += self.keep() + self.fall()
            if r.random() < 0.3:
                xs += self.read() + self.grow()
        xs += self.read()
        for v, t in self.lists:
            i = self.nm('i')
            xs.append(loop(('v', i), ref(v, t), show(
                'then ', self.size(i), ' ', self.dig(ref(i, self.t)), ' ', op(
                    '==', ref(i, self.t), ref(self.m, self.t), 'Bool'))))
        if self.ord and r.random() < 0.06:
            # nothing catches this one: it ends the program
            xs.append(self.take(self.m, self.marked))
        return xs


def shape(g, c):
    """The statements of the shape. What it leaves in scope the rest of
    the unit may use, when the key is of a type all shapes know."""
    b = Big(g, c, 'set' if g.r.random() < 0.25 else 'map')
    xs = b.steps()
    if g.r.random() < 0.25:
        # in a function of its own, so all of it ends there
        f = g.name('lf')
        return [N('lfn', 'Unit', [N('block', 'Unit', xs)],
                  fn=Fn(f, [], 'Unit', None)),
                N('expr', 'Unit', [N('call', 'Unit', [], f=f, m=[])])]
    if not b.set and b.k in ('Int', 'Str') and b.n <= 200 \
            and g.r.random() < 0.6:
        c.vars.append((b.m, b.t))
        c.vals += [(o, b.t) for o in b.olds[:1]]
    return xs
