"""Makes a failing unit smaller, as long as it fails in the same way.

Each round lists the ways to make the unit smaller, tries many of them
at once, as units of one program, and joins those that kept the
failure.
"""
import os
import re
import tempfile
from concurrent.futures import ProcessPoolExecutor

import gen
import ir
import run
from ir import N, walk


def mark(v):
    """What must stay the same: the kind, and the message with no names."""
    k, d = v
    if k in ('refused', 'no build', 'not built (interpreter)',
             'interpreter crash'):
        return k, re.sub(r'`[^`]*`|\S*batch\.sndl\S*|\d+', '', d)[:90]
    if k == 'native crash':
        return k, d.split(':')[0]
    if k == 'differ':
        return k, d.startswith('end')
    return k, ''


def at(u, path):
    """The holder of a node: (list or a setter's owner, key)."""
    roots = list(u.roots())
    h, key, n = roots[path[0]]
    for i in path[1:]:
        h, key, n = n.c, i, n.c[i]
    return h, key, n


def put(u, path, new):
    """The unit with another node at the path. A list stands for
    statements that take the place of one."""
    v = u.copy()
    h, key, _ = at(v, path)
    if isinstance(h, list):
        h[key:key + 1] = new if isinstance(new, list) else [new]
    elif key == 'body':
        h.body = new
    elif key == 'state':
        h.state = h.state[:2] + (new,)
    else:
        h.clauses[key] = (h.clauses[key][0], new)
    return v


def nodes(n, path):
    yield path, n
    for i, c in enumerate(n.c):
        yield from nodes(c, path + (i,))


SIZE = 24        # units in one program
LEAST = {'lit', 'empty', 'ref'}


def ways(u):
    """(gain, path, what takes the node's place), the largest gain first."""
    g = gen.Gen.__new__(gen.Gen)
    g.u, g.count = u, 9000
    names = ir.used(u)
    out = []
    for i, (h, key, root) in enumerate(u.roots()):
        if getattr(h, 'name', None) is not None and h.name not in names:
            continue
        for path, n in nodes(root, (i,)):
            size = sum(1 for _ in walk(n))
            if n.k == 'block':
                k = len(n.c)
                last = k if n.t == 'Unit' else k - 1
                step = k // 2
                while step >= 2:
                    for a in range(0, last, step):
                        rest = n.c[:a] + n.c[min(a + step, last):]
                        if rest:
                            out.append((size // 2, path, N('block', n.t, rest)))
                    step //= 2
                for a in range(last):
                    if k > 1:
                        out.append((sum(1 for _ in walk(n.c[a])), path
                                    + (a,), []))
            elif n.k in ir.STMT:
                for b in n.c:
                    if b.k == 'block' and len(path) > 1:
                        out.append((2, path, list(b.c)))
                if n.k == 'lexit':
                    out.append((3, path, [n.c[0]]))
            if n.k in ir.STMT or n.t in (None, 'Never') or n.k == 'gen':
                continue
            if n.k == 'lit' and n.t == 'Int' and n.a['v'] not in (0, 1):
                out.append((0.5, path, N('lit', 'Int', v=1)))
                if n.a['v'] > 3:
                    out.append((0.5, path, N(
                        'lit', 'Int', v=n.a['v'] // 2)))
            if n.k == 'lit' and n.t == 'Str' and len(n.a['v']) > 1:
                out.append((0.5, path, N('lit', 'Str', v='a')))
            if n.k == 'on' and len(n.c) > 2:
                for j in range(len(n.a['cl'])):
                    out.append((3, path, N(
                        'on', n.t, n.c[:j + 1] + n.c[j + 2:],
                        cl=n.a['cl'][:j] + n.a['cl'][j + 1:])))
            if n.k == 'match' and len(n.a['arms']) > 1:
                j = 1
                for m, (p, gd) in enumerate(n.a['arms'][:-1]):
                    w = 2 if gd else 1
                    out.append((3, path, N(
                        'match', n.t, n.c[:j] + n.c[j + w:],
                        arms=n.a['arms'][:m] + n.a['arms'][m + 1:])))
                    j += w
            if n.k in LEAST or n.k == 'lam' and n.a.get('kept') \
                    and n.c[0].k in LEAST:
                continue
            try:
                x = g.least(n.t) if n.k != 'lam' else None
            except (KeyError, IndexError, ValueError):
                x = None
            if x is not None and not (n.k == x.k == 'con' and size == sum(
                    1 for _ in walk(x))):
                out.append((size, path, x))
            seen = 0
            for m in walk(n):
                if m is not n and m.t == n.t and m.k not in ir.STMT \
                        and m.k not in LEAST and seen < 4:
                    seen += 1
                    out.append((size - sum(1 for _ in walk(m)), path, m))
    out.sort(key=lambda w: -w[0])
    return out


def judge(job):
    units, tmp, native, off = job
    with tempfile.TemporaryDirectory(dir=tmp) as d:
        b = run.Batch([(str(i + 1), u) for i, u in enumerate(units)], d,
                      native, off).run()
    return [b.res.get(str(i + 1), ('ok', '')) for i in range(len(units))]


def fits(u):
    try:
        ir.unit_text(u, '1')
        return True
    except Exception:
        return False


def judges(ex, units, a, size=16, native=True):
    parts = [(units[i:i + size], a.tmp, native, a.off) for i in range(0, len(units), size)]
    return [v for r in ex.map(judge, parts) for v in r]


def shrink(seed, a):
    u = run.make(seed, a.size, a.off)
    with ProcessPoolExecutor(a.jobs) as ex:
        want = judges(ex, [u], a)[0]
        if want[0] == 'ok':
            print('%d: ok' % seed)
            return
        key = mark(want)
        native = key[0] not in ('refused', 'interpreter crash',
                                'not built (interpreter)',
                                'both against the model')
        for _ in range(a.rounds):
            size = len(ir.single(u))
            seen, cands = set(), []
            for g, path, new in ways(u):
                v = put(u, path, new)
                if not fits(v):
                    continue
                t = ir.single(v)
                if t in seen or len(t) > size or len(t) == size and g > 0.5:
                    continue
                seen.add(t)
                cands.append((len(t), path, new, v))
            cands.sort(key=lambda c: c[0])
            good = []
            # a build that stops names no unit, so few stand together
            many = 4 if key[0] == 'no build' else SIZE
            step = many * a.jobs
            for i in range(0, len(cands), step):
                part = cands[i:i + step]
                vs = judges(ex, [c[3] for c in part], a, many, native)
                good += [c for c, v in zip(part, vs) if mark(v) == key]
                if good:
                    break
            if not good:
                break
            # join those that do not touch each other
            joined, done = [good[0][3]], [good[0]]
            for c in good[1:]:
                if len(done) > 30:
                    break
                p = c[1]
                if any(p[:len(q[1])] == q[1] or q[1][:len(p)] == p
                       or q[1][:-1] == p[:-1] for q in done):
                    continue
                # a longer path first, so that no place moves
                v = u
                for q in sorted(done + [c], key=lambda q: q[1], reverse=True):
                    v = put(v, q[1], q[2])
                if fits(v):
                    done.append(c)
                    joined.append(v)
            if len(joined) > 1:
                vs = judges(ex, joined, a, 8, native)
                ok = [v for v, r in zip(joined, vs) if mark(r) == key]
                u = min(ok or joined[:1], key=lambda v: len(ir.single(v)))
            else:
                u = joined[0]
            save(u, seed, want, a)
        last = judges(ex, [u], a)[0]
    print(save(u, seed, last, a), flush=True)


def save(u, seed, last, a):
    """Writes the program as small as it is by now."""
    text = '// seed %d: %s: %s\n' % (seed, last[0], last[1][:150]) \
        + ir.single(u)
    path = os.path.join(a.out, '%d.sndl' % seed)
    with open(path, 'w') as f:
        f.write(text)
    return text
