#!/usr/bin/env python3
"""Tries resources and unique values that go through channels.

A unit has a scope with a channel of resources, of pairs or lists of
them, or of unique counters. Tasks send into it: in a loop, with
`consume` over a list, or after they were handed the item at their
start. Other tasks receive, and some stop early or close the channel
while items are on their way. The scheduler is the seeded one or a pool
of threads.

Whatever the order of the tasks, each resource is closed once, and when
every receiver runs to the end each item is served or its send fails.
The unit prints those counts, and the writer knows them. `slices.py`
has the runner.
"""
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import slices  # noqa: E402

HEAD = '''import std/sync { channel }
resource codata Conn =
  .id(): Int
  .close()
fn conn(t: Shared<List<Int>>, n: Int): Conn =
  .id() => n
  .close() => t.update(xs => xs + [n])
unique codata Counter =
  .next(): Int
fn counter(from: Int): Counter =
  var n = from
  .next() =>
    n += 1
    n
fn closes(t: Shared<List<Int>>): Str =
  var sum = 0
  var squares = 0
  for x in t.value
    sum += x
    squares += x * x
  "{t.value.size} {sum} {squares}"
fn add(c: Shared<Int>, n: Int) = c.update(x => x + n)
'''

# An item kind: the type, how one is made from a number, what a
# receiver reads of it, the ids of the resources in it, and its worth.
KINDS = {
    'conn': ('Conn', 'conn(t, %d)', 'c.id()',
             lambda n: [n], lambda n: n),
    'pair': ('(Conn, Int)', '(conn(t, %d), 3)', 'c.0.id() + c.1',
             lambda n: [n], lambda n: n + 3),
    'list': ('List<Conn>', '[conn(t, %d), conn(t, %d + 100)]',
             'c[0].id() + c[1].id()',
             lambda n: [n, n + 100], lambda n: 2 * n + 100),
    'counter': ('Counter', 'counter(%d)', 'c.next()',
                lambda n: [], lambda n: n + 1),
}


class Unit:
    def __init__(self, seed):
        r = random.Random(seed)
        kind = r.choice(['conn', 'conn', 'pair', 'list', 'counter'])
        ty, mk, read, ids, worth = KINDS[kind]
        res = kind != 'counter'
        self.ids, self.worth, self.nid = [], 0, 0
        pool = r.random() < .35
        early = res and r.random() < .35
        b = self.body = []
        b.append('with Async = %s' % (
            'threadPool(%d)' % r.randint(2, 4) if pool else 'deterministic()'))
        b += ['let t = Shared<List<Int>>([])', 'let served = Shared(0)',
              'let failed = Shared(0)', 'scope s']
        cap = r.choice(['', '1', '2', '5'])
        b.append('  let ch = %s<%s>(%s)' % (
            's.channel' if res else 'channel', ty, cap))

        def item():
            self.nid += 1
            n = self.nid
            self.ids += ids(n)
            self.worth += worth(n)
            return (mk % ((n,) * mk.count('%d'))), worth(n)

        def send(ind, text, w):
            return [ind + 'ch.send(%s) orelse add(failed, %s)' % (text, w)]

        def receiver():
            ls = ['  s.spawn {']
            stop = early and r.random() < .6
            if stop:
                ls.append('    var left = %d' % r.randint(1, 3))
            ls += ['    loop',
                   '      %s c = ch.receive() orelse break' % (
                       'use' if res else 'let'),
                   '      add(served, %s)' % read]
            if stop:
                # it closes the channel, or a sender would wait with
                # no receiver left
                ls += ['      left -= 1', '      if left == 0 then',
                       '        ch.close()', '        break']
            ls.append('  }')
            return ls

        def producer(inline):
            ind = '  ' if inline else '    '
            ls = [] if inline else ['  s.spawn {']
            z = r.random()
            n = r.randint(1, 4)
            if z < .4:
                for _ in range(n):
                    tx, w = item()
                    ls += send(ind, tx, w)
            elif z < .6 and kind in ('conn', 'counter'):
                first = self.nid + 1
                for _ in range(n):
                    item()
                ls += [ind + 'for n in %d..%d' % (first, first + n)] \
                    + send(ind + '  ', mk.replace('%d', 'n'),
                           'n' if kind == 'conn' else 'n + 1')
            elif z < .8 and kind == 'conn':
                # a list of them, each handed over by `consume`
                first = self.nid + 1
                xs = [item()[0] for _ in range(n)]
                ls += [ind + '[%s].consume { c =>' % ', '.join(xs),
                       ind + '  let n = c.id()'] \
                    + send(ind + '  ', 'c', 'n') + [ind + '}']
            elif res and kind != 'list':
                # a task that is handed the item at its start
                tx, w = item()
                if r.random() < .5:
                    ls += [ind + 's.spawn(%s) { c =>' % tx] \
                        + send(ind + '  ', 'c', w) + [ind + '}']
                else:
                    ls += [ind + 's.spawn(%s) { d =>' % tx,
                           ind + '  use c = d',
                           ind + '  add(served, %s)' % read, ind + '}']
            else:
                tx, w = item()
                ls += send(ind, tx, w)
            if not inline:
                ls.append('  }')
            return ls

        parts = [receiver() for _ in range(r.randint(1, 3))]
        parts += [producer(False) for _ in range(r.randint(0, 3))]
        r.shuffle(parts)
        for p in parts:
            b += p
        for _ in range(r.randint(1, 2)):
            b += producer(True)
        if r.random() < .5:
            b.append('  giveWay()')
        b.append('  ch.close()')
        self.want = []
        if res:
            b.append('print(closes(t))')
            self.want.append('%d %d %d' % (len(self.ids), sum(self.ids),
                                           sum(x * x for x in self.ids)))
        if not early:
            b.append('print("{served.value + failed.value}")')
            self.want.append(str(self.worth))


def program(seeds):
    out, want = [HEAD.rstrip()], {}
    for s in seeds:
        u = Unit(s)
        out.append('fn run%d() =' % s)
        out += ['  ' + x for x in u.body]
        want[s] = u.want
    out.append('fn main() =')
    for s in seeds:
        out += ['  print("# %d")' % s, '  run%d()' % s]
    return '\n'.join(out) + '\n', want


if __name__ == '__main__':
    slices.main(program)
