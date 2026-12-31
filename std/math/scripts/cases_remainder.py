# cases_remainder.py <tests folder>: writes remainder.sndl for std/math.
# The expected results of ieeeRem come from Python's fractions: the quotient
# is rounded to the nearest whole number, a tie to even, with no other
# rounding. Those of modf come from Python's math.modf.
# Run `sndl fmt` on the file after.
import sys, random, struct, math
from fractions import Fraction as F
out = sys.argv[1]
random.seed(20261231)
inf, nan = math.inf, math.nan
BIG = 1.7976931348623157e308
TINY = 5e-324
MIN = 2.2250738585072014e-308

def bits(x): return struct.unpack('<Q', struct.pack('<d', x))[0]
def fl(b): return struct.unpack('<d', struct.pack('<Q', b & (2 ** 64 - 1)))[0]

def rem(x, y):
    if x != x or y != y or math.isinf(x) or y == 0: return nan
    if math.isinf(y) or x == 0: return x
    r = F(x) - round(F(x) / F(y)) * F(y)
    if r == 0: return math.copysign(0.0, x)
    assert F(float(r)) == r
    return float(r)

def any_bits():
    while True:
        v = fl(random.getrandbits(64))
        if v == v: return v

def near(): return random.uniform(-100.0, 100.0)

special = [0.0, -0.0, 1.0, -1.0, 2.0, 3.0, 0.5, inf, -inf, nan, BIG, -BIG, TINY, -TINY, MIN]
pairs = [(x, y) for x in special for y in special]
# the quotient is half a whole number: a tie
pairs += [(s * k, t * 2.0) for k in range(1, 12) for s in (1.0, -1.0) for t in (1.0, -1.0)]
for _ in range(100): pairs.append((near(), near()))
for _ in range(100): pairs.append((any_bits(), any_bits()))
for _ in range(100):
    y = any_bits()
    pairs.append((math.copysign(BIG, y) * random.random(), y / 2.0 ** random.randrange(0, 40)))
# the exponents differ by little, subnormals too
for _ in range(100):
    e = random.randrange(-1074, 960)
    a = math.ldexp(random.random(), e + random.randrange(-3, 4))
    b = math.ldexp(random.random(), e)
    if b != 0: pairs.append((a, -b if random.random() < 0.5 else b))
for x, y in pairs:
    if all(math.isfinite(v) for v in (x, y)) and y != 0:
        assert rem(x, y) == math.remainder(x, y)

parts = [0.0, -0.0, 0.5, -0.5, 1.0, -1.0, 2.5, -2.5, 1e300, -1e300, 4503599627370495.5,
         -4503599627370495.5, 9007199254740992.0, inf, -inf, nan, BIG, TINY, -TINY]
parts += [near() for _ in range(50)] + [any_bits() for _ in range(50)]

def h(x): return '"%016x"' % bits(x)

L = ["// std/math/tests/remainder.sndl",
     "// ieeeRem and modf, bit for bit.",
     "// Written by std/math/scripts/cases_remainder.py.", "",
     "import std/math", "",
     """fn digit(b: U8): U64 =
  let n = b.toInt
  (if n >= 97 then n - 87 else n - 48).wrapU64

fn hex(s: Str): U64 =
  var r: U64 = 0
  for b in s.bytes
    r = (r << 4) | digit(b)
  r

fn at(s: Str): Float = floatFromBits(hex(s))

// the same bits, or a NaN for a NaN
fn same(x: Float, want: Float): Bool =
  if want.isNaN then x.isNaN
  else x.bits == want.bits
"""]

def group(title, rows, n=20):
    for c in range(0, len(rows), n):
        L.append('test "%s, %d" {' % (title, c // n + 1))
        L.extend(rows[c:c + n])
        L.append("}")
        L.append("")

group("ieeeRem", ["  assert same(math.ieeeRem(at(%s), at(%s)),\n    at(%s))" % (h(x), h(y), h(rem(x, y))) for x, y in pairs])
rows = []
for x in parts:
    f, w = (nan, nan) if x != x else math.modf(x)
    rows.append("  let (f%d, w%d) = math.modf(at(%s))\n  assert same(f%d, at(%s)) and same(w%d, at(%s))"
                % (len(rows), len(rows), h(x), len(rows), h(f), len(rows), h(w)))
group("modf", rows)
open(out + "/remainder.sndl", "w").write("\n".join(L).rstrip("\n") + "\n")
