#!/bin/sh
# compiler/build/scripts/check-growth.sh
# The build itself grows in a straight line: a
# program of twice the source takes about twice
# the time to check and to build. The programs are
# written here: `n` blocks of a record, an enum and
# two functions, in one module, with the calls in
# groups of 50 so that no function grows with `n`.
# The time is the CPU time of the tool (user and
# system) with an empty cache, the least of two,
# less that of a program of one block, which is
# the cost of core and std. A ratio above $BOUND
# (default 3.4) fails: a straight line is near 2,
# and a square near 4. SNDL names the tool
# (default out/ci/sndl). A second program is a
# chain of `n` local functions with an in-out
# parameter, each calling the one before twice:
# the checker walks each of them once, and not once
# for each way that leads to it. A third is four local
# functions with `n` calls of each other, and a fourth
# `n` generic functions that hand a block on, each
# twice, to one that installs its effect. A fifth has
# `n` functions, `n` names and `n` local functions, each
# reached twice from the next one, for the walks that
# follow a provider and a need. A check of
# these that takes 120 s fails. Run from the root.
T=$(realpath "${SNDL:-out/ci/sndl}")
export SNDL_HOME=$(pwd) SNDL_CONFIG=
BOUND=${BOUND:-3.4}
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT

# program <n>: writes $tmp/p<n>.sndl
program() {
  python3 - "$1" > "$tmp/p$1.sndl" <<'PY'
import sys
n = int(sys.argv[1])
o=['// Written by check-growth.sh\n']
for i in range(n):
    o.append(f'''
data Item{i} = (size: Int, name: Str)

data Shape{i} =
  | Dot{i}
  | Line{i}(long: Int)
  | Box{i}(wide: Int, high: Int)

fn area{i}(s: Shape{i}): Int =
  match s
    Dot{i} => 0
    Line{i}(n) => n
    Box{i}(w, h) => w * h

fn total{i}(n: Int): Int =
  var sum = 0
  var items: List<Item{i}> = []
  for k in 0..n
    items .= push(Item{i}(k, "item {{k}}"))
  for it in items
    if it.size % 2 == 0 then
      sum += area{i}(Line{i}(it.size))
    else
      sum += area{i}(Box{i}(it.size, 2)) + it.name.byteSize
  sum
''')
for g in range(0,n,50):
    o.append(f'\nfn group{g}(): Int =\n  var all = 0\n')
    for i in range(g,min(g+50,n)): o.append(f'  all += total{i}(3)\n')
    o.append('  all\n')
o.append('\nfn main() =\n  var all = 0\n')
for g in range(0,n,50): o.append(f'  all += group{g}()\n')
o.append('  print(all)\n')
sys.stdout.write(''.join(o))
PY
}

# chain <n>: writes $tmp/c<n>.sndl
chain() {
  python3 - "$1" > "$tmp/c$1.sndl" <<'PY'
import sys
n = int(sys.argv[1])
o = ['// Written by check-growth.sh\n', 'fn outer(): Int =\n',
     '  fn g0(a: Int, e: !Int): Int = a\n']
for i in range(1, n + 1):
    o.append(f'  fn g{i}(a: Int, e: !Int): Int =\n'
             f'    g{i - 1}(a, !e) + g{i - 1}(a + 1, !e)\n')
o.append(f'  var m = 0\n  g{n}(1, !m)\n')
o.append('\nfn main() =\n  print(0)\n')
sys.stdout.write(''.join(o))
PY
}

# calls <n>: writes $tmp/l<n>.sndl
calls() {
  python3 - "$1" > "$tmp/l$1.sndl" <<'PY'
import sys
n = int(sys.argv[1])
o = ['// Written by check-growth.sh\n', 'fn outer(): Int =\n']
for f in range(4):
    o.append(f'  fn g{f}(a: Int): Int =\n    var sum = a\n')
    for i in range(n):
        o.append(f'    sum += g{(f + i) % 4}(a - {i + 1})\n')
    o.append('    sum\n')
o.append('  g0(1)\n\nfn main() =\n  print(0)\n')
sys.stdout.write(''.join(o))
PY
}

# hands <n>: writes $tmp/h<n>.sndl
hands() {
  python3 - "$1" > "$tmp/h$1.sndl" <<'PY'
import sys
n = int(sys.argv[1])
head = '<E>(p: E, f: {Int needs E}): Int needs Effect<E> ='
o = ['// Written by check-growth.sh\n',
     f'fn h0{head}\n  with E = p\n  f()\n']
for i in range(1, n + 1):
    o.append(f'\nfn h{i}{head}\n'
             f'  h{i - 1}<E>(p, f) + h{i - 1}<E>(p, f)\n')
o.append('\nfn main() =\n  print(0)\n')
sys.stdout.write(''.join(o))
PY
}

# twice <n>: writes $tmp/t<n>.sndl
twice() {
  python3 - "$1" > "$tmp/t$1.sndl" <<'PY'
import sys
n = int(sys.argv[1])
o = ['// Written by check-growth.sh\n',
     'effect Ask =\n  .ask(): Int\n',
     'fn p0(b: Bool): Ask =\n  .ask() => 3\n']
for i in range(1, n + 1):
    o.append(f'fn p{i}(b: Bool): Ask =\n'
             f'  if b then p{i - 1}(b) else p{i - 1}(not b)\n')
o.append('fn names(b: Bool): Ask =\n  let q0 = p0(b)\n')
for i in range(1, n + 1):
    o.append(f'  let q{i} = if b then q{i - 1} else q{i - 1}\n')
o.append(f'  q{n}\n')
o.append('fn keepIt<..R>(f: keep {Int ..R}): keep {Int ..R} = f\n'
         'fn go<A>(g: keep {Int needs A}): Int needs A =\n'
         '  fn f0(): Int = g()\n')
for i in range(1, n + 1):
    o.append(f'  fn f{i}(): Int = f{i - 1}() + f{i - 1}()\n')
o.append(f'  let h = keepIt({{ f{n}() }})\n  h()\n')
o.append(f'fn main() =\n  let p = p{n}(true)\n  let q = names(true)\n'
         '  with Ask = p\n  print(go<Ask>({ ask() }) + p.ask())\n'
         '  with Ask = q\n  print(q.ask())\n')
sys.stdout.write(''.join(o))
PY
}

# cpu <command...>: the least CPU time of two
# runs, each with an empty cache; fails when the
# command does
cpu() {
  python3 - "$tmp/cache" "$@" <<'PY'
import os, resource, shutil, subprocess, sys
cache, cmd = sys.argv[1], sys.argv[2:]
env = dict(os.environ, SNDL_CACHE_DIR=cache)
def used():
    u = resource.getrusage(resource.RUSAGE_CHILDREN)
    return u.ru_utime + u.ru_stime
times = []
for _ in range(2):
    shutil.rmtree(cache, ignore_errors=True)
    before = used()
    r = subprocess.run(cmd, env=env, capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit((r.stdout + r.stderr)[-2000:])
    times.append(used() - before)
print("%.3f" % min(times))
PY
}

failed=0
# grow <command> <n>: the sizes n and 2n
grow() {
  what=$1; n=$2
  out=""
  [ "$what" = build ] && out="-o $tmp/out"
  for k in 1 "$n" $((n * 2)); do program "$k"; done
  t0=$(cpu "$T" "$what" $out "$tmp/p1.sndl") || exit 1
  t1=$(cpu "$T" "$what" $out "$tmp/p$n.sndl") || exit 1
  t2=$(cpu "$T" "$what" $out "$tmp/p$((n * 2)).sndl") || exit 1
  ratio=$(awk -v z="$t0" -v a="$t1" -v b="$t2" \
    'BEGIN { a -= z; if (a < 0.05) a = 0.05; printf "%.1f", (b - z) / a }')
  echo "$what: one block $t0 s, $n blocks $t1 s," \
    "$((n * 2)) blocks $t2 s, ratio $ratio (bound $BOUND)"
  awk -v r="$ratio" -v m="$BOUND" 'BEGIN { exit !(r > m) }' && failed=1
}

# checked <program> <letter> <n>: the check of the
# programs of n and 2n
checked() {
  what=$1; c=$2; n=$3
  for k in 1 "$n" $((n * 2)); do "$what" "$k"; done
  # a check that doubles with each function does not
  # end, so it is stopped
  slow="$what: the check is not done after 120 s"
  t0=$(cpu timeout 120 "$T" check "$tmp/${c}1.sndl") || { echo "$slow"; exit 1; }
  t1=$(cpu timeout 120 "$T" check "$tmp/${c}$n.sndl") \
    || { echo "$slow"; exit 1; }
  t2=$(cpu timeout 120 "$T" check "$tmp/${c}$((n * 2)).sndl") \
    || { echo "$slow"; exit 1; }
  ratio=$(awk -v z="$t0" -v a="$t1" -v b="$t2" \
    'BEGIN { a -= z; if (a < 0.05) a = 0.05; printf "%.1f", (b - z) / a }')
  # the search for a local by its name makes a chain a
  # square
  echo "$what: n = 1 $t0 s, n = $n $t1 s," \
    "n = $((n * 2)) $t2 s, ratio $ratio (bound 6)"
  awk -v r="$ratio" 'BEGIN { exit !(r > 6) }' && failed=1
}

grow check 400
grow build 200
checked chain c 100
checked calls l 100
checked hands h 100
checked twice t 30
[ $failed -eq 0 ]
