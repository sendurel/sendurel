#!/usr/bin/env python3
"""Tries resources that are moved while something leaves.

A unit is a function that opens resources and moves them: into
arguments, tuples, lists, records, options, results, a channel, a
task, and the branches of `par` and `race`. Between the moves stand
calls that may leave. The unit runs once for each such call and each
way to leave, an exit or a bug, and once with no leave. The resource
type is a plain one or one marked `@finish`.

Each resource writes down its opening and its close. After each run
the unit compares the two lists: every resource that was opened is
closed once. So a unit prints `ok` for each run, and anything else is a
fault. `slices.py` has the runner.
"""
import os
import random
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import slices  # noqa: E402

HEAD = '''import std/time { sleep }
import std/sync { channel }
fn boom(how: Int, at: Int, k: Int): Int | fail: Str =
  if at != k then return k
  if how == 1 then exit fail("leave")
  bug("boom")
effect Gate =
  .pass(): Int
fn gated(how: Int, at: Int, k: Int): Int | fail: Str needs Gate =
  let a = pass()
  let b = boom(how, at, k)
  a + b + pass()
fn verdict(o: Shared<List<Int>>, c: Shared<List<Int>>, how: Int,
           at: Int): Str =
  if o.value.sort() == c.value.sort() then return "ok"
  "how {how} at {at}: opened {o.value} closed {c.value}"
'''

# Written once for each of the two resource types.
OVER = '''$M
resource codata $T =
  .id(): Int
  .close()
fn mk#(o: Shared<List<Int>>, c: Shared<List<Int>>, n: Int): $T =
  o.update(xs => xs + [n])
  res#(c, n)
fn res#(c: Shared<List<Int>>, n: Int): $T =
  .id() => n
  .close() => c.update(xs => xs + [n])
$M
resource data Holder# = (a: $T, n: Int)
fn none#(): List<$T> = []
fn done#(c: $T) = c.close()
fn take2#(c: $T, x: Int): Int =
  use o = c
  let n = o.id() + x
  done#(o)
  n
fn take2b#(x: Int, c: $T): Int = take2#(c, x)
fn take3#(a: $T, b: $T, x: Int): Int = take2#(a, x) + take2#(b, x)
fn take3b#(a: $T, x: Int, b: $T): Int = take2#(b, x) + take2#(a, x)
fn pass#(c: $T): $T = c
fn keep#(c: $T, x: Int): $T = c
fn more#(c: $T, x: Int): List<$T> = [c]
fn opt#(c: $T, x: Int): Option<$T> = Some(c)
fn made#(o: Shared<List<Int>>, c: Shared<List<Int>>, n: Int,
         how: Int, at: Int, k: Int): $T | fail: Str =
  use r = mk#(o, c, n)
  let _ = boom(how, at, k)
  r
fn slow#(o: Shared<List<Int>>, c: Shared<List<Int>>, n: Int,
         how: Int, at: Int, k: Int): $T | fail: Str =
  giveWay()
  let _ = boom(how, at, k)
  giveWay()
  mk#(o, c, n)
fn gen#(o: Shared<List<Int>>, c: Shared<List<Int>>, n: Int)
    needs Yield<Int> =
  use r = mk#(o, c, n)
  yield(1)
  yield(2)
  done#(r)
fn held#(o: Shared<List<Int>>, c: Shared<List<Int>>, n: Int): Int
    needs Gate =
  use r = mk#(o, c, n)
  let a = pass()
  done#(r)
  a
fn put#(xs: List<$T>, c: $T, x: Int): List<$T> =
  use all = xs
  use own = c
  [own] + all
fn all#(xs: List<$T>) = xs.consume(c => done#(c))
'''

# The parts in which nothing leaves beside a resource that has no
# `use` yet. `SIBLING=0` writes only these.
APART = [1, 7, 8, 13, 14, 18, 21, 22, 23, 24, 25, 26, 29, 30, 32, 33, 34, 35]

# The parts of a unit. `$R` opens a resource, `$B` may leave, `@` is
# the number of the part.
PARTS = [
    ['let a@ = take2#($R, $B)'],
    ['let a@ = take2b#($B, $R)'],
    ['let a@ = take3#($R, $R, $B)'],
    ['let a@ = take3b#($R, $B, $R)'],
    ['let a@ = take2#(pass#($R), $B)'],
    ['let a@ = $R.take2#($B)'],
    ['let a@ = take2#(keep#($R, $B), $B)'],
    ['use c@ = $R', 'let v@ = $B', 'done#(c@)'],
    ['use c@ = $R', 'use d@ = $R', 'let v@ = $B', 'done#(d@)',
     'let w@ = $B', 'done#(c@)'],
    ['use (x@, n@, y@) = ($R, $B, $R)', 'let v@ = $B', 'done#(x@)',
     'let w@ = $B', 'done#(y@)'],
    ['use xs@ = [$R, keep#($R, $B), $R]', 'let v@ = $B', 'all#(xs@)'],
    ['use xs@ = $R :: more#($R, $B)', 'let v@ = $B', 'all#(xs@)'],
    ['use h@ = Holder#($R, $B)', 'let v@ = $B', 'done#(h@.a)'],
    ['[$R, $R, $R].consume { c =>', '  use own = c', '  let _ = $B',
     '  done#(own)', '}'],
    ['use c@ = made#(o, c, $N, how, at, $K)', 'let v@ = $B', 'done#(c@)'],
    ['match opt#($R, $B)', '  Some(c) => done#(c)', '  None => ()'],
    ['use xs@ = put#(put#(none#(), $R, $B), $R, $B)',
     'let v@ = $B', 'all#(xs@)'],
    ['scope s@', '  let ch@ = s@.channel<$T>(2)',
     '  ch@.send($R) orelse ()', '  let v@ = $B',
     '  ch@.send(keep#($R, $B)) orelse ()',
     '  ch@.close()', '  loop',
     '    use c = ch@.receive() orelse break',
     '    let w@ = $B', '    done#(c)'],
    ['scope s@', '  s@.spawn($R) { c =>', '    use own = c',
     '    giveWay()', '    let _ = $B orelse 0', '    done#(own)', '  }',
     '  let v@ = $B', '  giveWay()', '  let w@ = $B'],
    ['scope s@', '  s@.spawn(keep#($R, $B), done#)', '  use c@ = $R',
     '  s@.spawn(c@, done#)', '  let v@ = $B'],
    ['timeout(1.ms) {', '  use c = $R', '  let v = $B', '  sleep(5.ms)',
     '  done#(c)', '}', '  on late => ()', 'let w@ = $B'],
    ['scope s@', '  let ch@ = s@.channel<$T>(2)', '  use c@ = $R',
     '  let v@ = $B', '  ch@.send(c@) orelse ()', '  let w@ = $B',
     '  ch@.close()', '  loop',
     '    use d = ch@.receive() orelse break', '    let u@ = $B',
     '    done#(d)'],
    ['use a@ = $R', 'use b@ = $R', 'let v@ = $B', 'use xs@ = [a@, b@]',
     'let w@ = $B', 'all#(xs@)'],
    ['use a@ = $R', 'let v@ = $B', 'use h@ = Holder#(a@, 1)',
     'let w@ = $B', 'done#(h@.a)'],
    ['for i@ in 0..3', '  use c = $R', '  if i@ == 1 then', '    done#(c)',
     '    continue', '  let v = $B', '  done#(c)'],
    ['use a@ = $R', 'defer', '  let _ = $B orelse 0', 'use b@ = $R',
     'let v@ = $B', 'done#(b@)', 'done#(a@)'],
    ['scope s@', '  let ch@ = s@.channel<$T>(1)', '  use c@ = $R',
     '  select', '    ch@.send(c@) orelse () => ()',
     '    sleep(0.sec) => ()', '  let v@ = $B'],
    ['par', '  a@ = $R', '  b@ = slow#(o, c, $N, how, at, $K)',
     'use c@ = a@', 'use d@ = b@', 'let v@ = $B', 'done#(c@)',
     'done#(d@)'],
    ['par', '  a@ = slow#(o, c, $N, how, at, $K)', '  n@ = $B',
     '  b@ = $R', 'use c@ = a@', 'use d@ = b@', 'done#(d@)',
     'done#(c@)'],
    ['use w@ = race', '  slow#(o, c, $N, how, at, $K)', '  $R',
     'let v@ = $B', 'done#(w@)'],
    ['use w@ = race', '  $R', '  slow#(o, c, $N, how, at, $K)',
     'let v@ = $B', 'done#(w@)'],
    ['use w@ = race', '  $R', '  $R', 'let v@ = $B', 'done#(w@)'],
    ['let h@ = handle gated(how, at, $K)', '  .pass() =>',
     '    use c = $R', '    let r = resume(1)', '    done#(c)', '    r',
     '  done(x) => x'],
    ['var p@ = pull { gen#(o, c, $N) }', 'let _ = next(!p@)',
     'let v@ = $B'],
    ['use c@ = $R', 'let h@ = handle gated(how, at, $K)',
     '  .pass() => resume(c@.id())', '  done(x) => x', 'done#(c@)'],
    ['let k@ = handle held#(o, c, $N)', '  .pass() => 1',
     '  done(x) => x', 'let v@ = $B'],
]
SELECT = 26


class Unit:
    def __init__(self, seed, only=None):
        r = random.Random(seed)
        self.kind = r.choice('RT')
        if only == SELECT:
            # a `select` may leave the value with its `use`
            self.kind = 'R'
        self.nres, self.nboom = 0, 0
        body = []
        ok = [i for i in range(len(PARTS))
              if not (i == SELECT and self.kind == 'T')
              if os.environ.get('SIBLING') != '0' or i in APART]
        picks = [only] if only is not None else \
            [r.choice(ok) for _ in range(r.randint(1, 3))]
        for i, p in enumerate(picks):
            for ln in PARTS[p]:
                body.append(self.fill(ln.replace('@', str(i))))
        self.decl = ['fn s%d(o: Shared<List<Int>>, c: Shared<List<Int>>,'
                     % seed,
                     '    how: Int, at: Int): Int | fail: Str ='] \
            + ['  ' + x for x in body] + ['  0']
        self.body = [
            'with Async = deterministic()',
            'for how in 1..3',
            '  for at in 0..%d' % (self.nboom + 1),
            '    let o = Shared<List<Int>>([])',
            '    let c = Shared<List<Int>>([])',
            '    let r = supervise',
            '      on bug(_) => -1',
            '      s%d(o, c, how, at) orelse -2' % seed,
            '    print(verdict(o, c, how, at))']
        self.want = ['ok'] * (2 * (self.nboom + 1))

    def fill(self, ln):
        def res(m):
            self.nres += 1
            return 'mk#(o, c, %d)' % self.nres

        def boom(m):
            self.nboom += 1
            return 'boom(how, at, %d)' % self.nboom

        def num(m):
            self.nres += 1
            return str(self.nres)

        def key(m):
            self.nboom += 1
            return str(self.nboom)
        ln = re.sub(r'\$R', res, ln)
        ln = re.sub(r'\$N', num, ln)
        ln = re.sub(r'\$K', key, ln)
        ln = re.sub(r'\$B', boom, ln)
        return ln.replace('$T', 'Res' if self.kind == 'R' else 'Tx') \
            .replace('#', self.kind)


def program(seeds, only=None):
    out, want = [HEAD.rstrip()], {}
    for k, ty, mark in (('R', 'Res', ''), ('T', 'Tx', '@finish')):
        out.append(OVER.replace('$M\n', mark + '\n' if mark else '')
                   .replace('$T', ty).replace('#', k).rstrip())
    for s in seeds:
        u = Unit(s, only)
        out += u.decl
        out.append('fn run%d() =' % s)
        out += ['  ' + x for x in u.body]
        want[s] = u.want
    out.append('fn main() =')
    for s in seeds:
        out += ['  print("# %d")' % s, '  run%d()' % s]
    return '\n'.join(out) + '\n', want


def write(seeds):
    only = os.environ.get('PART')
    return program(seeds, int(only) if only else None)


if __name__ == '__main__':
    slices.main(write)
