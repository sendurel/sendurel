# writes the programs of the measurement: each loop 10 million times
head = 'import std/numerics { U128, I128, parseU128, parseI128 }\n\n'
N = 10_000_000
def typed(name, T, init, step, op, n=N):
    p = 'parse' + T
    open(name + '.sndl', 'w').write(head + f'''fn main() =
  var acc = {p}("{init}") orelse bug("no")
  let step = {p}("{step}") orelse bug("no")
  var i = 0
  while i < {n}
    acc = {op}
    i += 1
  print("{{acc}}")
''')
def pair(name, body, n=N, lo=1, hi=0, slo=55340232221128654833 % 2**64, shi=3):
    open(name + '.sndl', 'w').write(f'''fn main() =
  var lo: U64 = {lo}
  var hi: U64 = {hi}
  let slo: U64 = {slo}
  let shi: U64 = {shi}
  var i = 0
  while i < {n}
{body}
    i += 1
  print("{{lo}} {{hi}}")
''')
open('loop.sndl', 'w').write(f'''fn main() =
  var x: U64 = 1
  var i = 0
  while i < {N}
    x = x +% 3
    i += 1
  print("{{x}}")
''')
S = 55340232221128654833
typed('u_wadd', 'U128', 1, S, 'acc +% step')
typed('u_add', 'U128', 1, 12345678901234567890123, 'acc + step')
typed('u_wmul', 'U128', 1, S, 'acc *% step')
typed('u_mul', 'U128', 1, 3, 'if acc > step * step * step * step then step else acc * step')
typed('u_cmp', 'U128', 1, S, 'if acc < step then acc +% step else acc -% step')
typed('i_add', 'I128', -5, 12345678901234567890123, 'acc + step')
typed('i_wmul', 'I128', 1, -S, 'acc *% step')
typed('u_div', 'U128', '340282366920938463463374607431768211455', 3, 'acc / step +% acc', 1_000_000)
typed('u_div2', 'U128', '340282366920938463463374607431768211455', '36893488147419103235', 'acc / step +% acc', 1_000_000)
typed('u_show', 'U128', '340282366920938463463374607431768211455', 3, 'if "{acc}".byteSize > 0 then acc -% step else acc', 200_000)
pair('p_wadd', '''    let (l, c) = carryAdd(lo, slo, false)
    let (h, _) = carryAdd(hi, shi, c)
    lo = l
    hi = h''')
pair('p_add', '''    let (l, c) = carryAdd(lo, slo, false)
    let (h, over) = carryAdd(hi, shi, c)
    if over then bug("overflow")
    lo = l
    hi = h''')
pair('p_wmul', '''    let (l, h) = wideMul(lo, slo)
    hi = h +% lo *% shi +% hi *% slo
    lo = l''')
pair('u64_add', '''    lo = lo + shi''')
pair('u64_mul', '''    lo = lo *% slo''')
pair('u64_div', '''    hi = lo / shi +% hi''', 1_000_000, lo=2**64-1)
