# cases_exact.py <tests folder>: writes fma.sndl, degrees.sndl and
# sincos.sndl for std/math. The results of fma come from Python's fractions,
# rounded once, and those of degrees and radians from mpmath with 1600 bits.
# It also proves that 128 bits of the constant are enough for degrees and
# radians, and stops when they are not.
import sys, random, struct, math
from fractions import Fraction as F
import mpmath
out = sys.argv[1]
random.seed(20261224)
inf, nan = math.inf, math.nan
BIG = 1.7976931348623157e308
TINY = 5e-324
MIN = 2.2250738585072014e-308

def bits(x): return struct.unpack('<Q', struct.pack('<d', x))[0]
def fl(b): return struct.unpack('<d', struct.pack('<Q', b & (2 ** 64 - 1)))[0]
def rounded(r, sign):
    # the nearest float to |r|, with the sign: Python's division of two
    # integers rounds once, a tie to even, subnormals too
    try: v = float(abs(r))
    except OverflowError: v = inf
    return math.copysign(v, sign)

def fma(x, y, z):
    if any(v != v for v in (x, y, z)): return nan
    s = math.copysign(1, x) * math.copysign(1, y)
    if math.isinf(x) or math.isinf(y):
        if x == 0 or y == 0: return nan
        if math.isinf(z) and math.copysign(1, z) != s: return nan
        return s * inf
    if math.isinf(z): return z
    r = F(x) * F(y) + F(z)
    if r == 0:
        # an exact zero is -0.0 only when both parts are negative zeros
        if x * y == 0 and z == 0 and s == math.copysign(1, z) and (x == 0 or y == 0): return s * 0.0
        return 0.0
    return rounded(r, 1 if r > 0 else -1)

HEAD = """fn digit(b: U8): U64 =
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
"""
def write(name, lines, title, head, groups, n):
    L = ["// std/math/tests/%s.sndl" % name] + ["// " + t for t in title] + ["", "import std/math", ""] + head
    for g, rows in groups:
        for c in range(0, len(rows), n):
            L += ['test "%s, cases %d to %d" {' % (g, c + 1, min(c + n, len(rows))),
                  '  assert wrong("""'] + ["    " + r for r in rows[c:c + n]] + ['    """) == []', "}", ""]
    open("%s/%s.sndl" % (out, name), "w").write("\n".join(L + lines).rstrip("\n") + "\n")
    print(name, {g: len(r) for g, r in groups})
def row(*xs): return " ".join("%016x" % bits(x) for x in xs)

# ---------------------------------------------------------------- fma
def sg(): return random.choice((1.0, -1.0))
def rnd(lo, hi): return sg() * math.ldexp(random.getrandbits(52) | 1 << 52, random.randint(lo, hi) - 52)
def anyf():
    while True:
        x = fl(random.getrandbits(64))
        if x == x: return x
groups = []
base = [0.0, -0.0, 1.0, -1.0, inf, -inf, nan, TINY, -TINY, BIG, -BIG, MIN, 1.5]
groups.append(("fma of zeros, infinities, NaN and the ends", [(x, y, z) for x in base for y in base for z in base]))
groups.append(("fma of near numbers", [(rnd(-3, 3), rnd(-3, 3), rnd(-60, 60)) for _ in range(400)]))
groups.append(("fma of any bits", [(anyf(), anyf(), anyf()) for _ in range(200)]))
c = []
while len(c) < 500:       # z is the rounded product, or a float near it
    e = random.choice((0, 0, 400, -400, -500, 500))
    x, y = rnd(-3 + e, 3 + e), rnd(-3, 3)
    z = -(x * y)
    for _ in range(random.choice((0, 0, 1, 2, 5))): z = math.nextafter(z, random.choice((inf, -inf)))
    c.append((x, y, z))
groups.append(("fma that cancels", c))
c = []
while len(c) < 400:       # few bits, so that an exact zero and ties are common
    x, y = sg() * random.randint(1, 2 ** 27), sg() * random.randint(1, 2 ** 27)
    z = random.choice((-x * y, -x * y, -x * y + random.randint(-3, 3), sg() * random.randint(1, 2 ** 54)))
    k = random.choice((0, 30, -30)); c.append((math.ldexp(x, k), y, math.ldexp(z, k)))
groups.append(("fma of small whole numbers", c))
c = []
while len(c) < 500:       # ties and what is just beside them
    q = random.getrandbits(52) | 1 << 52
    k = random.randint(1, 300)
    z = float(q)
    m = random.choice((0.5, 0.5, 0.5 + 2.0 ** -53, 0.5 - 2.0 ** -54, 1.5, 0.25))
    x = math.ldexp(m, k); y = sg() * math.ldexp(1.0, -k)
    c.append((x, y, sg() * z))
    c.append((1.0 + 2.0 ** -random.randint(20, 52), 1.0 + 2.0 ** -random.randint(1, 52), sg() * 2.0 ** random.randint(-110, 55)))
groups.append(("fma at ties", c))
c = []
while len(c) < 600:       # the result is subnormal or beside the edge
    k = random.randint(-1000, -20); t = random.randint(-1082, -1018)
    x = rnd(k, k); y = rnd(t - k, t - k)
    z = random.choice((sg() * random.randint(0, 40) * TINY, sg() * random.getrandbits(52) * TINY, rnd(-1022, -1019),
                       -(x * y), math.nextafter(-(x * y), inf), sg() * MIN))
    c.append((x, y, z))
for q in range(1, 40):    # exact halves of the smallest unit
    for z in (0.0, TINY, -TINY, 3 * TINY, MIN, -MIN): c.append((q * 2.0 ** -500, sg() * 2.0 ** -575, z))
groups.append(("fma in the subnormal range", c))
c = []
while len(c) < 400:       # overflow, and a product that overflows alone
    k = random.randint(1, 1022); t = random.randint(1021, 1026)
    x = rnd(k, k); y = rnd(max(t - k, -1022), max(t - k, -1022)) if t - k <= 1023 else rnd(1, 3)
    c.append((x, y, random.choice((rnd(1020, 1023), BIG, -BIG, rnd(960, 975)))))
for d in (2.0 ** 969, 2.0 ** 970, math.nextafter(2.0 ** 970, 0), math.nextafter(2.0 ** 970, inf)):
    for s in (1.0, -1.0): c += [(s * 1.0, d, s * BIG), (s * 2.0, d / 2, s * BIG), (s * BIG, 2.0, -s * BIG), (s * BIG, 1.0, s * d)]
groups.append(("fma that overflows", c))
c = []
while len(c) < 300:       # one part is far below the other
    e = random.randint(-200, 200); g = random.choice((52, 53, 54, 55, 60, 63, 64, 65, 72, 73, 74, 105, 106, 107, 108, 126, 127, 128, 129, 200))
    x, y = rnd(e, e), rnd(0, 0); z = rnd(e + g, e + g) if random.random() < .5 else rnd(e - g, e - g)
    if random.random() < .5: x = math.copysign(2.0 ** e, x)
    if random.random() < .5: z = math.copysign(2.0 ** math.frexp(z)[1], z)
    c.append((x, y, z))
groups.append(("fma of parts far apart", c))
try:                      # the C library of this machine, when it has a sound fma
    import ctypes
    cf = ctypes.CDLL("libm.so.6").fma
    cf.restype = ctypes.c_double; cf.argtypes = [ctypes.c_double] * 3
    for _, g in groups:
        for x, y, z in g:
            a, b = fma(x, y, z), cf(x, y, z)
            assert bits(a) == bits(b) or (a != a and b != b), (x, y, z, a, b)
    print("fma agrees with the C library")
except OSError: print("no C library to compare fma with")
write("fma", [], ["fma, against the exact result rounded once by Python.",
  "A row has the bits of x, y, z and the result."],
  [HEAD, """// the rows that are not so
fn wrong(rows: Str): List<Str> =
  var bad: List<Str> = []
  for line in rows.lines
    let w = line.split(" ").toList
    let r = math.fma(at(w[0]), at(w[1]), at(w[2]))
    if not same(r, at(w[3])) then bad = bad + [line]
  bad
"""], [(g, [row(x, y, z, fma(x, y, z)) for x, y, z in r]) for g, r in groups], 200)

# ---------------------------------------------------------------- degrees and radians
mpmath.mp.prec = 1600
consts = {"degrees": 180 / mpmath.pi, "radians": mpmath.pi / 180}
def convergents(a, limit):
    # the numbers below limit that bring a * n nearest to a whole number
    p0, q0, p1, q1 = 0, 1, 1, 0
    r = a
    while True:
        i = int(mpmath.floor(r)); p0, q0, p1, q1 = p1, q1, i * p1 + p0, i * q1 + q0
        if q1 >= limit: return
        yield q1
        r = 1 / (r - i)
hard = {}
for name, c in consts.items():
    c = c / mpmath.mpf(2) ** int(mpmath.floor(mpmath.log(c, 2)))     # from 1 to 2
    least = 1; hard[name] = []
    # a 53-bit x times c, against the midpoints (2k+1) * 2 ** (t-1): t is 0 and 1
    # for a normal result, and more for a subnormal one
    for t in range(0, 56):
        b = c / mpmath.mpf(2) ** (t - 1)
        for q in convergents(b, 2 ** 53):
            d = abs(b * q - mpmath.nint(b * q)) * mpmath.mpf(2) ** (t - 1)
            least = min(least, d)
            hard[name].append(q)
    print(name, "nearest to a midpoint: 2 **", mpmath.nstr(mpmath.log(least, 2), 6), "and the steps lose under 2 ** -72")
    assert least > mpmath.mpf(2) ** -72
def conv(name, x):
    if x != x or math.isinf(x) or x == 0: return x
    r = consts[name] * mpmath.mpf(x)
    m, e = mpmath.frexp(r)
    n = int(mpmath.floor(abs(m) * 2 ** 1500)); return rounded(F(n * 2 + 1) * F(2) ** (int(e) - 1501), x)
groups = []
for name in consts:
    xs = [0.0, -0.0, 1.0, -1.0, inf, -inf, nan, TINY, -TINY, 57 * TINY, 28 * TINY, 29 * TINY, 86 * TINY, MIN, BIG, -BIG, math.pi, math.pi / 2,
          180.0, 90.0, 45.0, 30.0, 360.0, 1e-305, 1e-306, 1e-307, 3.1376e306, 3.1375e306]
    xs += [q * 2.0 ** k for q in hard[name] if q > 2 ** 45 for k in random.sample(range(-1000, 900), 1)][:150]
    xs += [rnd(-10, 10) for _ in range(100)] + [anyf() for _ in range(100)] + [rnd(-1074, -1010) for _ in range(120)]
    groups.append((name, [(row(x, conv(name, x))) for x in xs]))
def two(fn): return """// the rows that are not so
fn wrong%s(rows: Str): List<Str> =
  var bad: List<Str> = []
  for line in rows.lines
    let w = line.split(" ").toList
    if not same(math.%s(at(w[0])), at(w[1])) then
      bad = bad + [line]
  bad
""" % (fn.capitalize(), fn)
write("degrees", [], ["degrees and radians, against the exact result rounded once.",
  "A row has the bits of x and of the result."], [HEAD, two("degrees"), two("radians")], groups, 200)
p = out + "/degrees.sndl"; s = open(p).read().split('test "')
s = [s[0]] + [b.replace("wrong(", "wrong" + b.split(",")[0].capitalize() + "(") for b in s[1:]]
open(p, "w").write('test "'.join(s))

# ---------------------------------------------------------------- sinCos
xs = [0.0, -0.0, inf, -inf, nan, TINY, BIG, -BIG, 1e22, math.pi, math.pi / 2, math.pi / 4]
for h in (0x3fe921fb, 0x3e500000, 0x3e46a09e, 0x7ff00000):
    xs += [s * fl((h << 32) + d) for d in (-1, 0, 1, 2 ** 32) for s in (1.0, -1.0)]
xs += [sg() * random.uniform(0, 30) for _ in range(120)] + [anyf() for _ in range(80)] + [sg() * random.uniform(0, 1e7) for _ in range(40)]
write("sincos", [], ["sinCos gives what sin and cos give, bit for bit.", "A row has the bits of the angle."],
  [HEAD, """// the rows that are not so
fn wrong(rows: Str): List<Str> =
  var bad: List<Str> = []
  for line in rows.lines
    let x = at(line)
    let (s, c) = math.sinCos(x)
    if not same(s, math.sin(x))
      or not same(c, math.cos(x)) then
      bad = bad + [line]
  bad
"""], [("sinCos", [row(x) for x in xs])], 200)
