"""The tree of a generated program, and its text.

A program is a list of units. A unit has its own types, effects,
functions and a body, and shares nothing with the others. Every name
of a unit holds an `@`, which the text replaces by the unit's tag, so
one unit can stand in a file many times.

A type is a word ('Int', 'Bool', 'Str', 'Unit', 'Never') or a tuple:
('List', t), ('Opt', t), ('Tup', a, b..), ('Map', k, v), ('Dat', name),
('Set', t), ('Box', t), ('Tree', t), ('Fn', (args..), result), ('Sh', t),
('At', t), ('Sem', 'Semaphore' or 'Lock').
"""
import copy
import re

# the provider of `Async` in the programs that have tasks
ASYNC = 'deterministic()'


class N:
    """A node: its kind, its type, its children, its other parts."""
    __slots__ = ('k', 't', 'c', 'a')

    def __init__(self, k, t, c=(), **a):
        self.k, self.t, self.c, self.a = k, t, list(c), a

    def __repr__(self):
        return '%s:%s%r%r' % (self.k, self.t, self.a, self.c)


class Fn:
    """A function. `params` holds (name, type, mode); mode is '' or '!'."""

    def __init__(self, name, params, ret, body, gen=None, rec=None):
        self.name, self.params, self.ret = name, params, ret
        self.body, self.gen, self.rec = body, gen, rec
        self.exits, self.effs = set(), set()
        self.tvars = []     # its type variables
        self.targs = None   # what a call puts in their places


class Obj:
    """A function that makes a provider of an effect or a unique object."""

    def __init__(self, name, iface, params, state, clauses, own=None):
        self.name, self.iface, self.params = name, iface, params
        self.state, self.clauses = state, clauses
        self.own = own
        # state: (name, type, init) or None
        # own: the resources a provider owns, (name, text, number), or None
        # clauses: op -> (parameter names, body)


class Unit:
    def __init__(self, seed):
        self.seed = seed
        self.datas = {}   # name -> [(case, [(field, type)])]
        self.ords = {}    # key type of the big maps -> its fields and `Ord`
        self.exits = {}   # name -> type or None
        self.effects = {}  # name -> {'multi', 'ops': {op: (args, ret, exit)}}
        self.ifaces = {}  # unique codata: name -> ops
        self.fns = {}
        self.objs = {}
        self.weighs = {}  # data -> (a name, the body of `weigh` for it)
        self.wit = {}   # type variable -> a parameter of that type
        self.body = None
        self.tasks = False
        self.shapes = set()   # the shapes of `gen.py` that a run counts
        self.seen = []      # what `model.py` saw of its large maps

    def copy(self):
        return copy.deepcopy(self)

    def roots(self):
        """(holder, key, node) of every tree of the unit."""
        yield (self, 'body', self.body)
        for f in self.fns.values():
            yield (f, 'body', f.body)
        for o in self.objs.values():
            if o.state:
                yield (o, 'state', o.state[2])
            for op, (ps, b) in o.clauses.items():
                yield (o, op, b)


def walk(n):
    yield n
    for c in n.c:
        if c is not None:
            yield from walk(c)


class Big(Exception):
    """A tree of many lines stands where one line is needed."""


# ---- types ----

def ty(t):
    if isinstance(t, str):
        return '()' if t == 'Unit' else t
    k = t[0]
    if k == 'List':
        return 'List<%s>' % ty(t[1])
    if k == 'Opt':
        return 'Option<%s>' % ty(t[1])
    if k == 'Tup':
        return '(%s)' % ', '.join(ty(x) for x in t[1:])
    if k == 'Map':
        return 'Map<%s, %s>' % (ty(t[1]), ty(t[2]))
    if k in ('Dat', 'Var'):
        return t[1]
    if k in ('Box', 'Tree', 'Set'):
        return '%s<%s>' % (k, ty(t[1]))
    if k in ('Sh', 'At'):
        return '%s<%s>' % ('Shared' if k == 'Sh' else 'Atomic', ty(t[1]))
    if k == 'Sem':
        return t[1]
    if k == 'Fn':
        a = t[1]
        one = ty(a[0]) if len(a) == 1 else ''
        if len(a) == 1 and isinstance(a[0], tuple) and a[0][0] == 'Tup':
            one = '(%s)' % one
        if len(a) == 1 and isinstance(a[0], tuple) and a[0][0] == 'Fn':
            one = '(%s)' % one
        s = one if len(a) == 1 else '(%s)' % ', '.join(ty(x) for x in a)
        r = ty(t[2])
        if isinstance(t[2], tuple) and t[2][0] == 'Fn':
            r = '(%s)' % r
        return 'keep %s -> %s' % (s, r)
    raise ValueError(t)


def pat(p):
    k = p[0]
    if k == '_':
        return '_'
    if k == 'v':
        return p[1]
    if k == 'lit':
        return lit(p[1])
    if k == 'rng':
        return '%d..=%d' % (p[1], p[2])
    if k == 'con':
        if not p[2]:
            return p[1]
        return '%s(%s)' % (p[1], ', '.join(pat(q) for q in p[2]))
    if k == 'tup':
        return '(%s)' % ', '.join(pat(q) for q in p[1])
    if k == 'cons':
        return '%s :: %s' % (patp(p[1]), patp(p[2]) if p[2][0] in ('as', 'or')
                             else pat(p[2]))
    if k == 'lst':
        return '[%s]' % ', '.join(pat(q) for q in p[1])
    if k == 'lstr':
        # `..` at any place, with a name for what it stands for or not
        gap = '..' + (p[2][1] if p[2][0] == 'v' else '')
        return '[%s]' % ', '.join([pat(q) for q in p[1]] + [gap]
                                  + [pat(q) for q in p[3]])
    if k == 'rec':
        return '%s(%s, ..)' % (p[1], ', '.join(
            '%s: %s' % (f, pat(q)) for f, _, q in p[2]))
    if k == 'or':
        return ' | '.join(patp(q) for q in p[1])
    if k == 'as':
        return '%s as %s' % (patp(p[1]), p[2])
    raise ValueError(p)


def patp(p):
    s = pat(p)
    return '(%s)' % s if p[0] in ('as', 'cons', 'or') else s


def lit(v):
    if v is True:
        return 'true'
    if v is False:
        return 'false'
    if v is None:
        return '()'
    if isinstance(v, int):
        return str(v)
    return '"%s"' % v


# ---- one line ----

CMP = {'==', '!=', '<', '<=', '>', '>='}


def op(n):
    """An operand: in parentheses unless it is closed."""
    s = small(n)
    if n.k in ('lit', 'ref', 'call', 'callv', 'list', 'tup', 'con', 'field',
               'at', 'interp', 'perform', 'meth', 'tupat', 'some', 'map',
               'paren', 'empty', 'boxed', 'resume', 'num', 'conv', 'weigh',
               'choose', 'blank'):
        if n.k == 'lit' and isinstance(n.a['v'], int) and n.a['v'] is not True \
                and n.a['v'] is not False and n.a['v'] < 0:
            return '(%s)' % s
        return s
    if n.k == 'bi' and not BI_TEXT[n.a['f']].endswith('{'):
        return s
    return '(%s)' % s


def args(n):
    return ', '.join(small(c) for c in n.c)


def one_line_block(b):
    """A block that is one expression, as text on one line."""
    if b.k == 'block' and len(b.c) != 1:
        raise Big()
    x = b.c[0] if b.k == 'block' else b
    if x.k in STMT:
        s = stmt(x, 0)
        if len(s) != 1:
            raise Big()
        return s[0]
    return small(x)


def lam_head(n):
    ps = n.a['ps']
    if n.a.get('kept') and ps:
        return '(%s)' % ', '.join(
            '%s: %s' % (p, ty(t)) for p, t in zip(ps, n.t[1]))
    if len(ps) == 1:
        p = ps[0]
        return ('(%s)' % pat(p)) if not isinstance(p, str) else p
    return '(%s)' % ', '.join(ps)


def small(n):
    k, a, c = n.k, n.a, n.c
    if k == 'lit':
        return lit(a['v'])
    if k == 'ref':
        return a['n']
    if k == 'gen':
        return small(c[0])
    if k == 'empty':
        return {'List': 'nil<%s>()', 'Opt': 'non<%s>()'}[n.t[0]] % ty(n.t[1]) \
            if n.t[0] != 'Map' else 'noMap<%s, %s>()' % (ty(n.t[1]), ty(n.t[2]))
    if k == 'blank':
        # one that takes the `Ord` of its key where it is made
        return '%s.empty%s()' % (n.t[0], ty(n.t)[len(n.t[0]):])
    if k == 'paren':
        return '(%s)' % small(c[0])
    if k == 'choose':
        return 'choose(%s)' % small(c[0])
    if k == 'bin':
        return '%s %s %s' % (op(c[0]), a['op'], op(c[1]))
    if k == 'not':
        return 'not %s' % op(c[0])
    if k == 'neg':
        return '-%s' % op(c[0])
    if k == 'if':
        if len(c) < 3:
            raise Big()
        return 'if %s then %s else %s' % (
            small(c[0]), opb(c[1]), opb(c[2]))
    if k == 'list':
        return '[%s]' % args(n)
    if k == 'map':
        return '[%s]' % ', '.join(
            '%s: %s' % (small(c[i]), small(c[i + 1]))
            for i in range(0, len(c), 2))
    if k == 'tup':
        return '(%s)' % args(n)
    if k == 'some':
        return 'Some(%s)' % args(n)
    if k == 'boxed':
        return 'Box(%s)' % args(n)
    if k == 'con':
        return '%s(%s)' % (a['case'], args(n)) if c else a['case']
    if k == 'field':
        return '%s.%s' % (op(c[0]), a['f'])
    if k == 'tupat':
        return '%s.%d' % (op(c[0]), a['i'])
    if k == 'at':
        return '%s[%s]' % (op(c[0]), small(c[1]))
    if k == 'upd':
        return '%s with (%s)' % (op(c[0]), ', '.join(
            '%s: %s' % (f, small(x)) for f, x in zip(a['fs'], c[1:])))
    if k == 'updat':
        return '%s with [%s: %s]' % (op(c[0]), small(c[1]), small(c[2]))
    if k == 'interp':
        out = '"'
        for p in a['ps']:
            if isinstance(p, str):
                out += p
                continue
            t = small(c[p])
            # an insertion of only a string is refused: its text goes in
            text = c[p].k in ('lit', 'interp') and t[0] == '"'
            out += t[1:-1] if text else '{%s}' % t
        return out + '"'
    if k == 'call':
        parts, i = [], 0
        for m in a['m']:
            if m:
                parts.append('!' + m)
            else:
                parts.append(small(c[i]))
                i += 1
        if a.get('dot') and parts:
            f = parts[0][1:] if parts[0][0] == '!' else op(c[0])
            return '%s.%s(%s)' % (f, a['f'], ', '.join(parts[1:]))
        return '%s(%s)' % (a['f'], ', '.join(parts))
    if k == 'callv':
        return '%s(%s)' % (op(c[0]), ', '.join(small(x) for x in c[1:]))
    if k == 'perform':
        full = a['e'] + '.' if a.get('full') and a['e'] != 'Yield' else ''
        return '%s%s(%s)' % (full, a['op'], args(n))
    if k == 'meth':
        return '%s.%s(%s)' % (a['n'], a['op'], args(n))
    if k == 'resume':
        return 'resume(%s)' % args(n)
    if k == 'fnref':
        return a['f']
    if k == 'weigh':
        return op(c[0]) + '.weigh'
    if k == 'num':
        return '%s(%s)' % (n.t.lower(), a['v'])
    if k == 'conv':
        return '%s.%s%s' % (op(c[0]), a['how'],
                           'I64' if n.t == 'Int' and a['how'] == 'wrap' else n.t)
    if k == 'confn':
        return a['case']
    if k == 'dotfn':
        return '.' + a['f']
    if k == 'become':
        return 'become ' + small(c[0])
    if k == 'lam':
        b = one_line_block(c[0])
        return '%s => %s' % (lam_head(n), b)
    if k == 'bi':
        return bi_text(n)
    if k == 'orelse':
        return '%s orelse %s' % (op(c[0]), op(c[1]))
    if k == 'on':
        if len(a['cl']) != 1:
            raise Big()
        e, v = a['cl'][0]
        return '%s on %s => %s' % (op(c[0]), clause(e, v), one_line_block(c[1]))
    if k == 'exit':
        return 'exit %s%s' % (a['e'], '(%s)' % args(n) if c else '')
    if k == 'return':
        return 'return %s' % small(c[0]) if c else 'return'
    if k in ('break', 'continue'):
        return k
    if k == 'fail':
        return 'fail()'
    if k == 'bug':
        return 'bug(%s)' % args(n)
    if k == 'is':
        return '%s is %s' % (op(c[0]), pat(a['p']))
    if k == 'block' and len(c) == 1:
        return one_line_block(n)
    raise Big()


def opb(b):
    if b.k == 'block':
        if len(b.c) != 1 or b.c[0].k in STMT:
            raise Big()
        b = b.c[0]
    return op(b)


def clause(e, v):
    return '%s(%s)' % (e, v) if v else e


# Library functions and those of the prelude: the text of a call. A
# text that ends in `{` takes its last argument as a block in braces.
BI_TEXT = {
    'map': '{0}.map({1})', 'filter': '{0}.filter({1})',
    'flatMap': '{0}.flatMap({1})', 'any': '{0}.any({1})',
    'all': '{0}.all({1})', 'find': '{0}.find({1})',
    'fold': '{0}.fold({1}, {2})', 'mapValues': '{0}.mapValues({1})',
    'mapUpdate': '{0}.update({1}, {2}, {3})',
    'run': 'run {', 'app': 'app({0}, {1})', 'twice': 'twice({0}, {1})',
    'guarded': 'guarded({0}) {', 'deferred': 'deferred({0}) {',
    'again': 'again({0}) {', 'toOption': 'toOption {',
    'toList': 'toList {', 'toMap': 'toMap {', 'takeGen': 'take({0}) {',
    'keepFn': 'keepFn({0})', 'compose': 'compose({0}, {1})',
    'bugOf': 'bugOf {', 'boxMap': 'boxMap({0}, {1})',
    'sortBy': '{0}.sortBy({1})', 'shared': 'Shared({0})',
    'shUpdate': '{0}.update({1})', 'shRead': '{0}.read({1})',
    'atomic': 'atomic({0})', 'atGet': '{0}.get()', 'atSet': '{0}.set({1})',
    'atSwap': '{0}.swap({1})', 'atAdd': '{0}.add({1})',
    'atCas': '{0}.compareAndSet({1}, {2})',
    'semaphore': 'semaphore({0})', 'lock': 'lock()',
    'hold': '{0}.hold {', 'acquire': '{0}.acquire()',
    'release': '{0}.release()',
    'shValue': '{0}.value', 'sumOf': 'sumOf({0}, {1})',
    'timeout': 'timeout({0}.sec) {', 'after': 'after({0}) {',
    'held': 'held({0}, {1}) {', 'lazy': 'lazy {',
    'size': '{0}.size', 'reverse': '{0}.reverse', 'push': '{0}.push({1})',
    'take': '{0}.take({1})', 'drop': '{0}.drop({1})',
    'distinct': '{0}.distinct', 'sum': '{0}.sum', 'zip': '{0}.zip({1})',
    'indexed': '{0}.indexed', 'listAt': '{0}.at({1})',
    'first': '{0}.first', 'last': '{0}.last', 'has': '{0}.has({1})',
    'repeat': 'List.repeat({0}, {1})', 'get': '{0}.get',
    'isSome': '{0}.isSome', 'mapGet': '{0}.get({1})',
    'mapHas': '{0}.has({1})', 'mapSize': '{0}.size',
    'keys': '{0}.keys', 'values': '{0}.values', 'merge': '{0}.merge({1})',
    'mapRemove': '{0}.remove({1})', 'entries': '{0}.entries',
    'mapFirst': '{0}.first()', 'mapLast': '{0}.last()',
    'mapFloor': '{0}.floor({1})', 'mapCeil': '{0}.ceiling({1})',
    'mapBetween': '{0}.between({1}, {2})',
    'setAdd': '{0}.add({1})', 'setRemove': '{0}.remove({1})',
    'setHas': '{0}.has({1})', 'setList': '{0}.toList',
    'setFirst': '{0}.first()', 'setLast': '{0}.last()',
    'setFloor': '{0}.floor({1})', 'setCeil': '{0}.ceiling({1})',
    'union': '{0}.union({1})', 'minus': '{0}.minus({1})',
    'intersect': '{0}.intersect({1})',
    'byteSize': '{0}.byteSize',
    'upper': '{0}.upper', 'strHas': '{0}.contains({1})',
    'join': '{0}.join({1})', 'parseInt': '{0}.parseInt',
    'padStart': '{0}.padStart({1})', 'range': '({0}..{1})',
    'rangeIn': '({0}..={1})', 'rangeBy': '({0}..{1}).by({2})',
    'rangeInBy': '({0}..={1}).by({2})', 'rangeRev': '({0}..{1}).reverse',
    'rangeInRev': '({0}..={1}).reverse',
    'rangeRevBy': '({0}..{1}).reverse.by({2})',
    'rangeByRev': '({0}..{1}).by({2}).reverse',
    'rangeInByRev': '({0}..={1}).by({2}).reverse',
    'swap': 'swap({0})', 'same': 'same({0})', 'pair': 'pair({0}, {1})',
    'abs': '{0}.abs', 'min2': 'lower({0}, {1})',
    'max2': 'higher({0}, {1})', 'nearSum': 'nearSum({0}, {1}, {2})',
    'searchAll': 'search.all {', 'searchFirst': 'search.first {',
    'searchTake': 'search.take({0}) {', 'searchCount': 'search.count {',
    'searchBreadth': 'search.breadthFirst {',
    'searchCheap': 'search.cheapestFirst {',
    'kindIs': 'kindName({0})', 'guard': 'guard({0})',
    'res': 'res({0}, {1})',
}

# What every program has at its top.
PRELUDE = '''\
import std/test { expectBug }
import std/time { sleep }
import std/sync { channel, atomic, Atomic, semaphore, Semaphore, lock, Lock }
import std/search
import std/search { * }

fn nil<T>(): List<T> = []
fn non<T>(): Option<T> = None
fn noMap<K, V>(): Map<K, V> = [:]
fn lower<T>(a: T, b: T): T needs Ord<T> = if b < a then b else a
fn higher<T>(a: T, b: T): T needs Ord<T> = if b > a then b else a
fn u8(x: U8): U8 = x
fn i32(x: I32): I32 = x
fn u64(x: U64): U64 = x
fn float(x: Float): Float = x

data Box<T> = (item: T)
  derives Eq, Show

fn boxMap<A, B, ..R>(b: Box<A>, f: A -> B ..R): Box<B> ..R =
  Box(f(b.item))

fn run<T, ..R>(b: {T ..R}): T ..R = b()
fn app<A, B, ..R>(x: A, f: A -> B ..R): B ..R = f(x)
fn twice<T, ..R>(x: T, f: T -> T ..R): T ..R = f(f(x))
fn same<T>(x: T): T = x
fn pair<A, B>(a: A, b: B): (A, B) = (a, b)
fn swap<A, B>(p: (A, B)): (B, A) = (p.1, p.0)
fn keepFn<A, B>(f: keep A -> B): keep A -> B = x => f(x)
fn compose<A, B, C>(f: keep A -> B, g: keep B -> C): keep A -> C =
  x => g(f(x))

fn again<T, ..R>(n: Int, b: {T ..R}): List<T> ..R =
  var out: List<T> = []
  for _ in 0..n
    out .= push(b())
  out

fn sumOf<..R>(n: Int, f: Int -> Int ..R): Int ..R =
  var total = 0
  for i in 0..n
    total += f(i)
  total

codata Weigh<T> =
  .weigh(x: T): Int
given Weigh<Int> =
  .weigh(x) => x
given Weigh<Str> =
  .weigh(x) => x.byteSize
given Weigh<Bool> =
  .weigh(x) => if x then 1 else 0
given Weigh<Float> =
  .weigh(x) => 3
given Weigh<U8> =
  .weigh(x) => x.toInt
given Weigh<I32> =
  .weigh(x) => x.toInt
given Weigh<U64> =
  .weigh(x) => 5
given<T> Weigh<List<T>> needs Weigh<T> =
  .weigh(xs) => xs.map(x => x.weigh).sum
given<T> Weigh<Option<T>> needs Weigh<T> =
  .weigh(o) =>
    match o
      Some(x) => x.weigh + 1
      None => 0
given<A, B> Weigh<(A, B)> needs Weigh<A>, Weigh<B> =
  .weigh(p) => p.0.weigh * 2 + p.1.weigh
given<T> Weigh<Box<T>> needs Weigh<T> =
  .weigh(b) => b.item.weigh
given<K, V> Weigh<Map<K, V>> needs Weigh<V> =
  .weigh(m) => m.values.weigh

resource codata Guard =
  .val(): Int
  .close()

fn res(tag: Str, n: Int): Guard =
  .val() => n
  .close() => print("close {tag}")

fn guard(tag: Str): Guard = res(tag, 0)

fn guarded<T, ..R>(tag: Str, b: {T ..R}): T ..R =
  use g = guard(tag)
  b()

fn deferred<T, ..R>(tag: Str, b: {T ..R}): T ..R =
  defer { print("defer {tag}") }
  b()

fn after<T, ..R>(ms: Int, b: {T ..R}): T ..R =
  sleep(ms.ms)
  b()

fn held<T, ..R>(ms: Int, tag: Str, b: {T ..R}): T ..R =
  defer { print("left {tag}") }
  sleep(ms.ms)
  b()

fn kindName(b: Bug): Str =
  match b.kind
    Raised => "Raised"
    DivisionByZero => "DivisionByZero"
    Overflow => "Overflow"
    IndexOutOfRange => "IndexOutOfRange"
    KeyMissing => "KeyMissing"
    AssertFailed => "AssertFailed"
    ExitInCleanup => "ExitInCleanup"
    Deadlock => "Deadlock"
    NotImplemented => "NotImplemented"
    StackOverflow => "StackOverflow"
    NoProvider => "NoProvider"

fn bugOf<..R>(b: {() ..R}): Str ..R = kindName(expectBug { b() })
'''


def bi_form(n):
    t = BI_TEXT[n.a['f']]
    if n.a.get('of'):
        w = re.match('[A-Za-z]+', t).end()
        t = '%s<%s>%s' % (t[:w], ', '.join(ty(x) for x in n.a['of']), t[w:])
    return t


def bi_text(n):
    t = bi_form(n)
    c = n.c
    if t.endswith('{'):
        head = t[:-1].format(*[small(x) for x in c[:-1]])
        b = c[-1]
        if b.k != 'lam':
            raise Big()
        inner = one_line_block(b.c[0])
        if b.a['ps']:
            inner = '%s => %s' % (lam_head(b), inner)
        return head + '{ ' + inner + ' }'
    return t.format(*[op(x) if i == 0 and t.startswith('{0}') else small(x)
                      for i, x in enumerate(c)])


# ---- many lines ----

STMT = {'let', 'letp', 'var', 'asg', 'print', 'ifs', 'for', 'lexit', 'defer',
        'use', 'lfn', 'with', 'drop', 'chan', 'expr', 'par', 'loop', 'pass',
        'require', 'cost'}


def ind(k):
    return '  ' * k


def block(b, i):
    """The lines of a block, each indented by i."""
    out = []
    xs = b.c if b.k == 'block' else [b]
    if not xs:
        return [ind(i) + '()']
    for x in xs:
        if x.k in STMT:
            out += stmt_lines(x, i)
        else:
            out += expr_at('', x, i)
    return out


def expr_at(prefix, n, i, after=''):
    """The lines of `prefix` and the expression, at indentation i."""
    try:
        return [ind(i) + prefix + small(n) + after]
    except Big:
        pass
    k, a, c = n.k, n.a, n.c
    if k == 'bi' and (BI_TEXT[a['f']].endswith('{') or c and c[-1].k == 'lam'):
        t = bi_form(n)
        b = c[-1]
        if t.endswith('{'):
            head = t[:-1].format(*[small(x) for x in c[:-1]])
            if b.a['ps']:
                first = head + '{ ' + lam_head(b) + ' =>'
            else:
                first = head + '{'
            return [ind(i) + prefix + first] + block(b.c[0], i + 1) \
                + [ind(i) + '}' + after]
        # the lambda goes last, over several lines
        mark = '\0'
        s = t.format(*[op(x) if j == 0 and t.startswith('{0}') else small(x)
                       for j, x in enumerate(c[:-1])], *[mark])
        head, tail = s.split(mark)
        ls = block(b.c[0], i + 1)
        ls[-1] += tail + after
        return [ind(i) + prefix + head + lam_head(b) + ' =>'] + ls
    if k == 'lam':
        ls = block(c[0], i + 1)
        if after:
            raise Big()
        return [ind(i) + prefix + lam_head(n) + ' =>'] + ls
    if after:
        raise Big()
    if k == 'orelse':
        x = c[0]
        if x.k in ('if', 'on', 'orelse'):
            # `orelse` after it would belong to its last part
            x = N('paren', x.t, [x])
        ls = expr_at(prefix, x, i, ' orelse')
        if c[1].k == 'block':
            return ls + block(c[1], i + 1)
        ls[-1] += ' ' + op(c[1])
        return ls
    if k == 'on':
        ls = expr_at(prefix, c[0], i)
        for (e, v), b in zip(a['cl'], c[1:]):
            ls += body('on %s =>' % clause(e, v), b, i + 1)
        return ls
    if k in ('return', 'exit') and c:
        if k == 'return' and prefix == '':
            return expr_at('return ', c[0], i)
        raise Big()
    # the rest is laid out by lines of its own
    if prefix:
        return [ind(i) + prefix.rstrip()] + expr_at('', n, i + 1)
    if k == 'block':
        return block(n, i)
    if k == 'if':
        ls = [ind(i) + 'if %s then' % small(c[0])] + block(c[1], i + 1)
        if len(c) > 2:
            ls += [ind(i) + 'else'] + block(c[2], i + 1)
        return ls
    if k == 'match':
        ls = [ind(i) + 'match %s' % small(c[0])]
        j = 1
        for p, g in a['arms']:
            h = pat(p)
            if g:
                h += ' if ' + small(c[j])
                j += 1
            ls += body(h + ' =>', c[j], i + 1)
            j += 1
        return ls
    if k == 'handle':
        ls = expr_at('handle ', c[0], i)
        j = 1
        if len(ls) > 1:
            ls[1:] = ['  ' + s for s in ls[1:]]
        for o, ps in a['ops']:
            ls += body('.%s(%s) =>' % (o, ', '.join(ps)), c[j], i + 1)
            j += 1
        if a['done'] is not None:
            d = 'done(%s)' % a['done'] if a['done'] else 'done'
            ls += body(d + ' =>', c[j], i + 1)
            j += 1
        for e, v in a['ons']:
            ls += body('on %s =>' % clause(e, v), c[j], i + 1)
            j += 1
        return ls
    if k == 'withb':
        ls = block(c[1], i + 1)
        if ls[0].lstrip()[0] == '-':
            raise Big()     # it would go on with the line above
        return [ind(i) + 'with %s = %s' % (a['e'], small(c[0]))] + ls
    if k == 'supervise':
        return [ind(i) + 'supervise'] \
            + body('on bug(%s) =>' % a['v'], c[0], i + 1) + block(c[1], i + 1)
    if k == 'race':
        ls = [ind(i) + 'race']
        for x in c:
            ls += expr_at('', x, i + 1)
        return ls
    raise Big()


def body(head, b, i):
    """A clause: its head, and its body on the line or below."""
    try:
        if b.k != 'block' or len(b.c) == 1:
            return [ind(i) + head + ' ' + one_line_block(b)]
    except Big:
        pass
    return [ind(i) + head] + block(b, i + 1)


def stmt(n, i):
    """A statement of one line."""
    ls = stmt_lines(n, i)
    if len(ls) != 1:
        raise Big()
    return [ls[0].strip()]


def stmt_lines(n, i):
    k, a, c = n.k, n.a, n.c
    if k == 'let':
        t = ': ' + ty(a['ty']) if a.get('ty') else ''
        return expr_at('let %s%s = ' % (a['n'], t), c[0], i)
    if k == 'var':
        return expr_at('var %s: %s = ' % (a['n'], ty(a['ty'])), c[0], i)
    if k == 'letp':
        if len(c) == 1:
            return expr_at('let %s = ' % pat(a['p']), c[0], i)
        return [ind(i) + 'let %s = %s orelse %s'
                % (pat(a['p']), op(c[0]), op(c[1]))]
    if k == 'asg':
        p, j = a['n'], 0
        for s in a['path']:
            if s is None:
                p += '[%s]' % small(c[j])
                j += 1
            elif isinstance(s, str):
                p += '.' + s
        if a['op'] == '.=':
            # the tree holds the whole call, with the place first
            f = BI_TEXT[c[j].a['f']]
            return [ind(i) + '%s .= ' % p + f[4:].format(
                None, *[small(x) for x in c[j].c[1:]])]
        return expr_at('%s %s ' % (p, a['op']), c[j], i)
    if k == 'print':
        return [ind(i) + 'print(%s)' % small(c[0])]
    if k == 'expr':
        return expr_at('', c[0], i)
    if k in ('require', 'cost'):
        # an `orelse` after `require` would handle the call of `require`
        x = small(c[0])
        bare = k == 'require' and c[0].k not in ('orelse', 'on')
        return [ind(i) + ('require %s' if bare else k + '(%s)'
                          if k == 'cost' else k + ' (%s)') % x]
    if k == 'pass':
        return [ind(i) + '()']
    if k == 'drop':
        return expr_at('let _ = ', c[0], i)
    if k == 'ifs':
        ls = [ind(i) + 'if %s then' % small(c[0])] + block(c[1], i + 1)
        if len(c) > 2:
            ls += [ind(i) + 'else'] + block(c[2], i + 1)
        return ls
    if k == 'for':
        return [ind(i) + 'for %s in %s' % (pat(a['p']), small(c[0]))] \
            + block(c[1], i + 1)
    if k == 'loop':
        # a loop that a count ends, so it always ends
        v = 'c' + a['n']
        return [ind(i) + 'var %s = 0' % v, ind(i) + 'while %s < %d'
                % (v, a['max']), ind(i + 1) + '%s += 1' % v,
                ind(i + 1) + 'let %s = %s' % (a['n'], v)] \
            + block(c[0], i + 1)
    if k == 'lexit':
        ls = stmt_lines(c[0], i)
        for (e, v), b in zip(a['cl'], c[1:]):
            if v and a.get('ty'):
                ls += [ind(i) + 'on %s =>' % clause(e, v + 'x'),
                       ind(i + 1) + 'let %s: %s = %sx' % (v, ty(a['ty']), v)] \
                    + block(b, i + 1)
            else:
                ls += body('on %s =>' % clause(e, v), b, i)
        return ls
    if k == 'defer':
        try:
            return [ind(i) + 'defer { %s }' % one_line_block(c[0])]
        except Big:
            return [ind(i) + 'defer'] + block(c[0], i + 1)
    if k == 'use':
        return expr_at('use %s = ' % a['n'], c[0], i)
    if k == 'with':
        return [ind(i) + 'with %s = %s' % (a['e'], small(c[0]))]
    if k == 'lfn':
        f = a['fn']
        return fn_lines(f, i, c[0])
    if k == 'chan':
        ch, one, x, b = a['ns']
        t = ty(a['of'])

        def nap(ms):
            return ['sleep(%d.ms)' % ms] if ms else []
        ls = [(0, 'let %s = channel<%s>(%d)' % (ch, t, a['room'])),
              (0, 'par'), (1, '%sa =' % b),
              (2, 'for %s in 0..%d' % (one, a['n']))]
        ls = [ind(i + j) + s for j, s in ls]
        ls += [ind(i + 3) + s for s in nap(a['ms'][0])]
        ls += block(c[0], i + 3)
        ls += expr_at('let %sv: %s = ' % (one, t), c[1], i + 3)
        ls += [ind(i + 3) + '%s.send(%sv) orelse ()' % (ch, one),
               ind(i + 2) + '%s.close()' % ch, ind(i + 2) + '1',
               ind(i + 1) + '%s =' % b,
               ind(i + 2) + 'var %sl: List<%s> = []' % (b, t),
               ind(i + 2) + 'for %s in %s' % (x, ch)]
        ls += [ind(i + 3) + s for s in nap(a['ms'][1])]
        return ls + block(c[2], i + 3) + [
            ind(i + 3) + '%sl .= push(%s)' % (b, x), ind(i + 2) + b + 'l']
    if k == 'par':
        ls = [ind(i) + 'par']
        for nm, x in zip(a['ns'], c):
            ls += expr_at('%s = ' % nm, x, i + 1)
        return ls
    raise ValueError(k)


def fn_lines(f, i, b, show_exits=True, exits=None):
    ps = ', '.join('%s: %s%s' % (p, m, ty(t)) for p, t, m in f.params)
    r = '' if f.ret == 'Unit' else ': ' + ty(f.ret)
    if show_exits:
        for e in sorted(f.exits):
            t = (exits or {}).get(e)
            if f.ret == 'Unit' and r == '':
                r = ''
            r += ' | %s%s' % (e, ': ' + ty(t) if t else '')
    tv = ''
    if f.tvars:
        tv = '<%s>' % ', '.join(f.tvars)
        r += ' needs ' + ', '.join(
            '%s<%s>' % (g, v) for v in f.tvars for g in ('Eq', 'Show', 'Weigh'))
    ls = [ind(i) + 'fn %s%s(%s)%s =' % (f.name, tv, ps, r)]
    return ls + block(b, i + 1)


def fn_exits(u):
    """The types of the exits, which `fn_lines` reads for local functions."""
    return dict(u.exits)


# ---- a whole program ----

def used(u):
    """The names of functions and objects the unit's body reaches."""
    seen, todo = set(), [u.body]
    while todo:
        for n in walk(todo.pop()):
            f = n.a.get('f') if n.k in ('call', 'fnref', 'make') else None
            if n.k == 'call' and f in u.objs and f not in seen:
                seen.add(f)
                o = u.objs[f]
                if o.state:
                    todo.append(o.state[2])
                todo += [b for _, b in o.clauses.values()]
            elif f in u.fns and f not in seen:
                seen.add(f)
                todo.append(u.fns[f].body)
    return seen


def unit_text(u, tag):
    names = used(u)
    local = {}
    for h, key, root in u.roots():
        for n in walk(root):
            if n.k == 'lfn':
                local[n.a['fn'].name] = n
    body_ls = []
    ex = fn_exits(u)
    # local functions read the types of exits through this table
    global fn_lines
    keep = fn_lines

    def with_types(f, i, b, show_exits=True, exits=None):
        return keep(f, i, b, show_exits, ex)
    fn_lines = with_types
    try:
        for f in u.fns.values():
            if f.name in names:
                body_ls += [''] + fn_lines(f, 0, f.body)
        for o in u.objs.values():
            if o.name in names:
                body_ls += [''] + obj_lines(o, u.effects)
        body_ls += ['', 'fn unit@() =']
        if u.tasks:
            body_ls.append('  with Async = ' + ASYNC)
        body_ls += block(u.body, 1)
    finally:
        fn_lines = keep
    text = '\n'.join(body_ls)
    # the types, effects and interfaces the text names
    decls, prev = [], None
    while prev != decls:
        prev = list(decls)
        decls = []
        hay = text + '\n' + '\n'.join(prev)
        for d, cases in u.datas.items():
            if has(hay, d) or any(has(hay, cn) for cn, _ in cases):
                decls.append(data_text(d, cases))
                if d in u.weighs:
                    p, b = u.weighs[d]
                    decls[-1] += '\n\n' + '\n'.join(
                        ['given Weigh<%s> =' % d]
                        + body('.weigh(%s) =>' % p, b, 1))
        for d, o in u.ords.items():
            if has(hay, d):
                decls.append(ord_text(d, o))
        for e, d in u.effects.items():
            if has(hay, e) or any(has(hay, o) for o in d['ops']):
                decls.append(iface_text('effect ' + e, d['ops'], d['multi'], ex))
        for e, ops in u.ifaces.items():
            if has(hay, e):
                decls.append(iface_text('unique codata ' + e, ops, False, ex))
    return ('\n'.join(decls) + '\n' + text + '\n').replace('@', tag) \
        .replace('\1', '@')


def program(units):
    """A program that runs the units its arguments name, the names by
    which it knows them, and the first line of each."""
    text, lines = PRELUDE, []
    for tag, u in units:
        lines.append((text.count('\n') + 1, tag))
        text += unit_text(u, tag)
    text += '\nfn main(args: List<Str>) =\n  for a in args\n' \
        '    print("# {a}")\n    match a\n'
    for tag, _ in units:
        text += '      "%s" => unit%s()\n' % (tag, tag)
    return text + '      _ => ()\n', lines


def single(u):
    """A unit as a program of its own, with what it uses of the prelude."""
    text = unit_text(u, '').replace('fn unit()', 'fn main()').strip('\n')
    parts, keep = [], []
    for p in PRELUDE.strip('\n').split('\n\n'):
        # one-line functions stand together
        parts += p.split('\n') if p.startswith('fn ') \
            and '\n  ' not in p else [p]
    parts = [q for p in parts for q in
             (re.split(r'\n(?=\S)', p)
              if p.startswith(('fn ', 'codata ')) else [p])]
    grew = True
    while grew:
        grew = False
        hay = text + '\n'.join(keep)
        for p in parts:
            m = re.match(r'(?:resource codata|codata|data|fn|import \S+ \{) *(\w+)', p)
            if m and p not in keep and not p.startswith('import') \
                    and has(hay, m.group(1)):
                keep.append(p)
                grew = True
    hay = text + '\n'.join(keep)
    if has(hay, 'Weigh'):
        keep += [p for p in parts if p.startswith('given')
                 and p not in keep]
        hay += '\n'.join(keep)
        keep += [p for p in parts if p.startswith('data Box')
                 and p not in keep]
    imports = [p for p in PRELUDE.split('\n') if p.startswith('import')
               and (any(has(hay, w) for w in SEARCH) if 'std/search' in p
                    else has(hay, p.split('{ ')[1].split(' }')[0]))]
    return '\n\n'.join((['\n'.join(imports)] if imports else [])
                       + [p for p in parts if p in keep] + [text]) + '\n'


SEARCH = ('search', 'choose', 'require', 'cost', 'fail')


def has(hay, name):
    i = hay.find(name)
    while i >= 0:
        j = i + len(name)
        if (j >= len(hay) or not (hay[j].isalnum() or hay[j] == '_')) \
                and (i == 0 or not hay[i - 1].isalnum()):
            return True
        i = hay.find(name, i + 1)
    return False


def data_text(d, cases):
    def fields(fs):
        return ', '.join('%s: %s' % (f, ty(t)) for f, t in fs)
    if len(cases) == 1 and cases[0][0] == d:
        return '\ndata %s = (%s)\n  derives Eq, Show' % (d, fields(cases[0][1]))
    ls = ['', 'data %s =' % d]
    for cn, fs in cases:
        ls.append('  | %s%s' % (cn, '(%s)' % fields(fs) if fs else ''))
    return '\n'.join(ls + ['  derives Eq, Show'])


def ord_text(d, o):
    """A key type, and its `Ord`, which ends in a bug for some pairs."""
    fs = [f for f, _ in o['fields']]
    n = fs[0]
    if 'mark' in o:
        bad = 'a.%s == %d or b.%s == %d' % (n, o['mark'], n, o['mark'])
    else:
        bad = '(a.%s %% %d == 1 or b.%s %% %d == 1) and (a.%s - b.%s).abs < %d' \
            % (n, o['mod'], n, o['mod'], n, n, o['near'])
    a, b = 'ba' if o['down'] else 'ab'
    less = '%s.%s < %s.%s' % (a, n, b, n)
    if len(fs) > 1:
        less += ' or a.%s == b.%s and %s.%s < %s.%s' % (
            n, n, a, fs[1], b, fs[1])
    return '\n'.join([
        '', 'data %s = (%s)' % (d, ', '.join(
            '%s: %s' % (f, ty(t)) for f, t in o['fields'])),
        '  derives Eq, Show', '', 'given Ord<%s> =' % d, '  .less(a, b) =>',
        '    if %s then bug("no order")' % bad, '    ' + less])


def iface_text(head, ops, multi, exits):
    ls = ['', head + ' =']
    for o, (ats, r, e) in ops.items():
        if multi:
            ls.append('  \1multishot')
        s = '  .%s(%s): %s' % (o, ', '.join(
            'a%d: %s' % (i, ty(t)) for i, t in enumerate(ats)), ty(r))
        if e:
            s += ' | %s%s' % (e, ': ' + ty(exits[e]) if exits.get(e) else '')
        ls.append(s)
    return '\n'.join(ls)


def obj_lines(o, effects=()):
    ps = ', '.join('%s: %s' % (p, ty(t)) for p, t, _ in o.params)
    # a provider that keeps state says so in its type
    word = 'resource ' if o.own is not None else (
        'unique ' if o.state and o.iface in effects else '')
    ls = ['fn %s(%s): %s%s =' % (o.name, ps, word, o.iface)]
    ls += ['  use %s = res("%s", %d)' % g for g in o.own or []]
    if o.state:
        ls += expr_at('var %s: %s = ' % (o.state[0], ty(o.state[1])),
                      o.state[2], 1)
    for op_, (pn, b) in o.clauses.items():
        ls += body('.%s(%s) =>' % (op_, ', '.join(pn)), b, 1)
    return ls
