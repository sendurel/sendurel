# cases_types.py <tests folder>: writes rational.sndl, complex.sndl and
# f16.sndl for std/numerics, with results from Python's fractions, cmath
# and struct (the 'e' format is the 16-bit float of IEEE 754).
import sys, random, struct, cmath, math
from fractions import Fraction as F
out = sys.argv[1]
random.seed(20261224)

def fbits(x): return struct.unpack('<Q', struct.pack('<d', x))[0]
def fl(x): return "floatFromBits(0x%016x)" % fbits(x)

# ---------------------------------------------------------------- Rational
def rq(fr): return 'q("%d", "%d")' % (fr.numerator, fr.denominator)
def rnd_frac():
    k = random.choice([4, 4, 20, 70, 200])
    n = random.randint(-(1 << k), 1 << k)
    d = random.randint(1, 1 << random.choice([3, 5, 20, 64, 150]))
    return F(n, d)
L = ["// std/numerics/tests/rational.sndl",
     "// Rational. The results were computed with Python's fractions.", "",
     "import std/numerics", "import std/numerics { BigInt, Rational, big, parseBig, rational, toRational }",
     "import std/test { expectBug }", "",
     "fn b(s: Str): BigInt =", '  parseBig(s) orelse bug("{s} is no number")', "",
     "fn q(n: Str, d: Str): Rational = rational(b(n), b(d))", "",
     "fn same(a: Rational, want: Rational): Bool = a == want", "",
     "fn sameBig(a: BigInt, want: BigInt): Bool = a == want", "",
     "fn sameBits(x: Float, want: Float): Bool = x.bits == want.bits", ""]
ops = [("+", lambda a, b: a + b), ("-", lambda a, b: a - b), ("*", lambda a, b: a * b), ("/", lambda a, b: a / b)]
for name, f in ops:
    L.append('test "%s on two fractions" {' % name)
    for _ in range(40):
        a, c = rnd_frac(), rnd_frac()
        if name == "/" and c == 0: c = F(1, 3)
        L.append("  assert same(%s %s %s," % (rq(a), name, rq(c)))
        L.append("              %s)" % rq(f(a, c)))
    L.append("}"); L.append("")
L.append('test "the order of fractions" {')
for _ in range(40):
    a, c = rnd_frac(), rnd_frac()
    L.append("  assert (%s < %s) == %s" % (rq(a), rq(c), "true" if a < c else "false"))
L += ["  assert q(\"1\", \"2\") == q(\"2\", \"4\")", "  assert q(\"1\", \"-2\") == q(\"-1\", \"2\")",
      "  assert q(\"1\", \"3\") <= q(\"1\", \"3\")", "}", ""]
def half_away(a):
    s = -1 if a < 0 else 1
    return s * math.floor(abs(a) + F(1, 2))
L.append('test "floor, ceil, round and truncate" {')
frs = [F(7, 2), F(-7, 2), F(5, 2), F(-5, 2), F(1, 3), F(-1, 3), F(0), F(4), F(-4), F(2, 3), F(-2, 3)] + [rnd_frac() for _ in range(30)]
for a in frs:
    L.append('  assert sameBig(%s.floor, b("%d"))' % (rq(a), math.floor(a)))
    L.append('  assert sameBig(%s.ceil, b("%d"))' % (rq(a), math.ceil(a)))
    L.append('  assert sameBig(%s.round, b("%d"))' % (rq(a), half_away(a)))
    L.append('  assert sameBig(%s.truncate, b("%d"))' % (rq(a), math.trunc(a)))
L.append("}"); L.append("")
L.append('test "toFloat rounds once to the nearest" {')
tf = [F(1, 3), F(-1, 3), F(2, 3), F(1, 10), F(0), F(1, 1 << 1074), F(1, 1 << 1075), F(3, 1 << 1075), F(1, 1 << 1076),
      F((1 << 53) + 1, 1), F((1 << 53) + 1, 2), F((1 << 54) + 2, 1), F((1 << 54) + 6, 1), F(10 ** 308 * 17, 10),
      F(2 ** 1024 - 2 ** 970, 1), F(2 ** 1024 - 2 ** 970 - 1, 1), F(2 ** 1024, 1), F(-2 ** 1024, 1), F(10 ** 400, 1),
      F(1, 10 ** 400), F(-1, 10 ** 400), F((1 << 52) + 1, 1 << 1075), F((1 << 53) - 1, 1 << 1075), F(2 ** 53 - 1, 2 ** 1128),
      F(4503599627370497, 2 ** 1126), F(123456789, 1000), F(-7, 9)]
for _ in range(60):
    n = random.getrandbits(random.choice([10, 60, 120, 1200])) + 1
    d = random.getrandbits(random.choice([10, 60, 120, 1200])) + 1
    tf.append(F(random.choice([1, -1]) * n, d))
for _ in range(20):
    e = random.randint(1060, 1080)
    tf.append(F(random.getrandbits(60) + 1, 1 << e))
def tofloat(fr):
    try: return fr.numerator / fr.denominator
    except OverflowError: return math.inf if fr > 0 else -math.inf
for a in tf:
    L.append("  assert sameBits(%s.toFloat," % rq(a))
    L.append("                  %s)" % fl(tofloat(a)))
L.append("}"); L.append("")
L.append('test "the exact value of a Float" {')
xs = [0.1, -0.1, 0.5, 1.0, 5e-324, -5e-324, 1.7976931348623157e308, 2.2250738585072014e-308, 3.0, 1e22, 0.0, -0.0, 1 / 3]
xs += [struct.unpack('<d', struct.pack('<Q', random.getrandbits(64) & 0xFFEFFFFFFFFFFFFF))[0] for _ in range(30)]
xs = [x for x in xs if x == x and abs(x) != math.inf]
for x in xs:
    L.append("  assert same(toRational(%s)," % fl(x))
    L.append("              %s)" % rq(F(x)))
    L.append("  assert sameBits(toRational(%s).toFloat," % fl(x))
    L.append("                  %s)" % fl(x + 0.0 if x != 0 else 0.0))
L.append("}"); L.append("")
# the simplest fraction in [lo, hi], an independent walk of the Stern-Brocot tree
def simplest(lo, hi):
    if lo <= 0 <= hi: return F(0)
    if hi < 0: return -simplest(-hi, -lo)
    fl_ = math.floor(lo)
    if fl_ == lo: return F(fl_)
    if fl_ < math.floor(hi): return F(fl_ + 1)
    return fl_ + 1 / simplest(1 / (hi - fl_), 1 / (lo - fl_))
L.append('test "rationalize gives the simplest fraction that near" {')
for x, t in [(3.14159, 0.001), (0.333, 0.01), (math.pi, 1e-6), (math.pi, 1e-12), (-math.e, 1e-4), (0.1, 0.0), (0.75, 0.0),
             (1e-5, 1e-3), (123.456, 0.5), (0.5, 0.25), (2.5, 1e-9), (-0.2, 1e-3)] + \
            [(random.uniform(-10, 10), 10.0 ** -random.randint(1, 12)) for _ in range(25)]:
    L.append("  assert same(numerics.rationalize(%s," % fl(x))
    L.append("    %s)," % fl(t))
    L.append("    %s)" % rq(simplest(F(x) - F(t), F(x) + F(t))))
L.append("}"); L.append("")
L += ['test "powers, the inverse and the parts" {',
      '  assert same(q("2", "3") ** 3, q("8", "27"))', '  assert same(q("2", "3") ** -3, q("27", "8"))',
      '  assert same(q("-2", "3") ** -3, q("-27", "8"))', '  assert same(q("2", "3") ** 0, q("1", "1"))',
      '  assert same(q("0", "5") ** 0, q("1", "1"))', '  assert same(q("-2", "3").inverse, q("-3", "2"))',
      '  assert same(q("-2", "3").abs, q("2", "3"))', '  assert same(-q("2", "3"), q("-2", "3"))',
      '  assert sameBig(q("6", "-8").numerator, big(-3))', '  assert sameBig(q("6", "-8").denominator, big(4))',
      '  assert q("8", "4").isWhole', '  assert not q("8", "3").isWhole',
      '  assert same(rational(6, -8), q("-3", "4"))', '  assert same(toRational(5), q("5", "1"))',
      '  assert same(toRational(big(5)), q("5", "1"))', "}", "",
      'test "a fraction as text" {', '  assert "{q("6", "-8")}" == "-3/4"', '  assert "{q("8", "4")}" == "2"',
      '  assert "{q("0", "4")}" == "0"',
      '  assert same(numerics.parseRational("-6/8") orelse q("0", "1"), q("-3", "4"))',
      '  assert same(numerics.parseRational("17") orelse q("0", "1"), q("17", "1"))',
      '  assert same(numerics.parseRational("123456789012345678901234567890/10") orelse q("0", "1"),',
      '              q("12345678901234567890123456789", "1"))',
      '  assert capture { numerics.parseRational("") } is Bad(Empty)',
      '  assert capture { numerics.parseRational("1/") } is Bad(Invalid(_, 2))',
      '  assert capture { numerics.parseRational("1/0") } is Bad(Invalid(_, 2))',
      '  assert capture { numerics.parseRational("1/-2") } is Bad(Invalid(_, 2))',
      '  assert capture { numerics.parseRational("1/2x") } is Bad(Invalid(_, 3))',
      '  assert capture { numerics.parseRational("x/2") } is Bad(Invalid(_, 0))', "}", "",
      'test "what is a bug" {', '  expectBug { rational(1, 0) }', '  expectBug { q("1", "2") / q("0", "3") }',
      '  expectBug { q("0", "2").inverse }', '  expectBug { q("0", "2") ** -1 }',
      '  expectBug { toRational(Float.nan) }', '  expectBug { toRational(Float.infinity) }',
      '  expectBug { numerics.rationalize(1.0, -1.0) }', "}", ""]
open(out + "/rational.sndl", "w").write("\n".join(L))

# ---------------------------------------------------------------- Complex
def cx(z): return "complex(%s, %s)" % (fl(z.real), fl(z.imag))
L = ["// std/numerics/tests/complex.sndl",
     "// Complex. The results were computed with Python's complex and cmath;",
     "// a function may differ from them in the last places.", "",
     "import std/numerics", "import std/numerics { Complex, complex, toComplex }", "import std/math", "",
     "// each part within a few units of the last place of the larger part. A",
     "// NaN is below every number, so it is refused by itself.",
     "fn near(z: Complex, want: Complex): Bool =",
     "  if z.isNaN then return false",
     "  let size = if want.abs > 1.0e-300 then want.abs else 1.0e-300",
     "  (z.re - want.re).abs <= size * 4.0e-15", "    and (z.im - want.im).abs <= size * 4.0e-15", "",
     "fn sameBits(z: Complex, want: Complex): Bool =",
     "  z.re.bits == want.re.bits and z.im.bits == want.im.bits", ""]
def rz():
    s = random.choice([1, 1, 5, 100])
    return complex(random.uniform(-s, s), random.uniform(-s, s))
L.append('test "+ and - are exact in each part" {')
for _ in range(20):
    a, c = rz(), rz()
    L.append("  assert sameBits(%s + %s, %s)" % (cx(a), cx(c), cx(a + c)))
    L.append("  assert sameBits(%s - %s, %s)" % (cx(a), cx(c), cx(a - c)))
L.append("}"); L.append("")
L.append('test "* and /" {')
for _ in range(30):
    a, c = rz(), rz()
    L.append("  assert near(%s * %s, %s)" % (cx(a), cx(c), cx(a * c)))
    L.append("  assert near(%s / %s, %s)" % (cx(a), cx(c), cx(a / c)))
L.append("}"); L.append("")
fns = [("exp", cmath.exp, 5), ("ln", cmath.log, 100), ("sqrt", cmath.sqrt, 100), ("sin", cmath.sin, 5), ("cos", cmath.cos, 5),
       ("tan", cmath.tan, 3), ("sinh", cmath.sinh, 5), ("cosh", cmath.cosh, 5), ("tanh", cmath.tanh, 3)]
for name, f, s in fns:
    L.append('test "%s of a complex number" {' % name)
    zs = [complex(1, 2), complex(-1, 0.5), complex(0.25, -3), complex(-2, -2), complex(1e-3, 1e-3), complex(3, 0), complex(0, 3)]
    zs += [complex(random.uniform(-s, s), random.uniform(-s, s)) for _ in range(20)]
    for z in zs:
        L.append("  assert near(numerics.%s(%s)," % (name, cx(z)))
        L.append("              %s)" % cx(f(z)))
    L.append("}"); L.append("")
L += ['test "the square root at its edges" {',
      "  assert sameBits(numerics.sqrt(complex(-4.0, 0.0)), complex(0.0, 2.0))",
      "  assert sameBits(numerics.sqrt(complex(-4.0, -0.0)), complex(0.0, -2.0))",
      "  assert sameBits(numerics.sqrt(complex(4.0, 0.0)), complex(2.0, 0.0))",
      "  assert sameBits(numerics.sqrt(complex(0.0, 0.0)), complex(0.0, 0.0))",
      "  assert near(numerics.sqrt(complex(1.0e308, 1.0e308)), %s)" % cx(cmath.sqrt(complex(1e308, 1e308))),
      "  assert near(numerics.sqrt(complex(-1.0e308, 1.0e308)), %s)" % cx(cmath.sqrt(complex(-1e308, 1e308))),
      "  assert near(numerics.sqrt(complex(1.0e-310, 1.0e-310)), %s)" % cx(cmath.sqrt(complex(1e-310, 1e-310))),
      "}", "",
      'test "the parts of a complex number" {',
      "  let z = complex(3.0, -4.0)", "  assert z.abs == 5.0", "  assert z.abs2 == 25.0",
      "  assert z.conj == complex(3.0, 4.0)", "  assert z.arg == math.atan2(-4.0, 3.0)",
      "  assert z.re == 3.0 and z.im == -4.0", "  assert -z == complex(-3.0, 4.0)",
      "  assert toComplex(2.5) == complex(2.5, 0.0)", "  assert complex(1.0e200, 1.0e200).abs == %s" % fl(abs(complex(1e200, 1e200))),
      "  assert near(numerics.polar(2.0, 0.5), %s)" % cx(cmath.rect(2.0, 0.5)),
      "  assert complex(Float.nan, 1.0).isNaN", "  assert not z.isNaN",
      "  assert complex(1.0, Float.infinity).isInfinite", "  assert not z.isInfinite", "}", "",
      'test "a float on either side" {', "  let z = complex(3.0, -4.0)", "  let two = 2.0",
      "  assert z + two == complex(5.0, -4.0)", "  assert two + z == complex(5.0, -4.0)",
      "  assert z - two == complex(1.0, -4.0)", "  assert two - z == complex(-1.0, 4.0)",
      "  assert z * two == complex(6.0, -8.0)", "  assert two * z == complex(6.0, -8.0)",
      "  assert z / two == complex(1.5, -2.0)", "  assert near(two / z, %s)" % cx(2.0 / complex(3, -4)), "}", "",
      'test "powers" {', "  let z = complex(1.0, 2.0)",
      "  assert z ** 0 == complex(1.0, 0.0)", "  assert z ** 1 == z", "  assert z ** 3 == complex(-11.0, -2.0)",
      "  assert near(z ** -2, %s)" % cx(complex(1, 2) ** -2),
      "  assert near(z.power(z), %s)" % cx(complex(1, 2) ** complex(1, 2)),
      "  assert near(z.power(complex(0.5, 0.0)), %s)" % cx(cmath.sqrt(complex(1, 2))),
      "  assert complex(0.0, 0.0).power(complex(0.0, 0.0)) == complex(1.0, 0.0)",
      "  assert complex(0.0, 0.0).power(z) == complex(0.0, 0.0)", "}", "",
      'test "a complex number as text" {', '  assert "{complex(1.0, 2.0)}" == "1.0+2.0i"',
      '  assert "{complex(1.5, -2.25)}" == "1.5-2.25i"', '  assert "{complex(0.0, -0.0)}" == "0.0-0.0i"', "}", ""]
open(out + "/complex.sndl", "w").write("\n".join(L))

# ---------------------------------------------------------------- F16
def h(x):
    try: return struct.unpack('<H', struct.pack('<e', x))[0]
    except OverflowError: return 0x7c00 if x > 0 else 0xfc00
def hv(b): return struct.unpack('<e', struct.pack('<H', b))[0]
L = ["// std/numerics/tests/f16.sndl",
     "// F16. The bits were computed with Python's struct, whose format 'e'",
     "// is the 16-bit float of IEEE 754.", "",
     "import std/numerics", "import std/numerics { F16, f16FromBits, toF16 }", "",
     "fn hb(b: Int): F16 = f16FromBits(b.toU16)", "",
     "fn gives(x: Float, want: Int): Bool =", "  toF16(x).bits.toInt == want", "",
     "fn same(a: F16, want: Int): Bool =", "  a.bits.toInt == want", ""]
L += ['test "every F16 goes to a Float and back" {', "  for b in 0..65536", "    let x = hb(b)",
      "    if x.isNaN then", "      assert x.toFloat.isNaN", "      assert toF16(x.toFloat).isNaN",
      "    else", "      assert toF16(x.toFloat).bits.toInt == b", "      assert toF16(x.toF32).bits.toInt == b", "}", "",
      'test "every F16 shows as text that reads back" {', "  for b in 0..65536", "    let x = hb(b)",
      "    if not x.isNaN and not x.isInfinite then", '      let back = parseFloat("{x}") orelse Float.nan',
      "      assert toF16(back).bits.toInt == b", "}", ""]
xs = [0.0, -0.0, 1.0, -1.0, 0.1, 1 / 3, 65504.0, 65519.99, 65520.0, 65536.0, 1e10, -1e10, math.inf, -math.inf,
      2.0 ** -24, 2.0 ** -25, 2.0 ** -25 * 1.0000001, 2.0 ** -26, 3 * 2.0 ** -25, 2.0 ** -14, 2.0 ** -14 - 2.0 ** -25,
      2.0 ** -14 - 2.0 ** -26, 1.0 + 2.0 ** -11, 1.0 + 2.0 ** -11 + 2.0 ** -30, 1.0 + 3 * 2.0 ** -11, 2.0 - 2.0 ** -12,
      5e-324, 1e-300, 1e300, 1023.5, 2047.9999, 6.1e-5, 6.0975552e-05]
for _ in range(150):
    b = random.getrandbits(16)
    if (b & 0x7c00) == 0x7c00: continue
    v = hv(b); u = abs(hv(b ^ 1) - v) if (b & 0x3ff) not in (0,) else abs(v) * 2.0 ** -10 or 2.0 ** -24
    xs += [v + u * random.uniform(-0.6, 0.6), v + u * 0.5, v - u * 0.5]
for _ in range(60):
    xs.append(struct.unpack('<d', struct.pack('<Q', random.getrandbits(64)))[0])
xs = [x for x in xs if x == x]
L.append('test "a Float rounds once to the nearest F16" {')
for x in xs:
    L.append("  assert gives(%s, 0x%04x)" % (fl(x), h(x)))
L += ["  assert toF16(Float.nan).isNaN", "  assert toF16(1.5.toF32).bits.toInt == 0x%04x" % h(1.5), "}", ""]
L.append('test "arithmetic rounds as IEEE 754 says" {')
for name, f in [("+", lambda a, b: a + b), ("-", lambda a, b: a - b), ("*", lambda a, b: a * b), ("/", lambda a, b: a / b)]:
    for _ in range(60):
        a = random.getrandbits(16); c = random.getrandbits(16)
        if (a & 0x7c00) == 0x7c00 or (c & 0x7c00) == 0x7c00: continue
        va, vc = F(hv(a)), F(hv(c))
        if name == "/" and vc == 0: continue
        r = f(va, vc)
        # exact result, rounded once to a double (a half and its sums fit one), then once to 16 bits:
        # a double has more than twice the bits of a half plus two, so the two steps round as one
        L.append("  assert same(hb(0x%04x) %s hb(0x%04x), 0x%04x)" % (a, name, c, h(tofloat(r))))
L += ["}", "",
      'test "the order, the sign and the text" {',
      "  assert toF16(1.0) < toF16(2.0)", "  assert toF16(-1.0) < toF16(1.0)", "  assert toF16(0.5) == hb(0x3800)",
      "  assert same(-toF16(1.0), 0xbc00)", "  assert same(toF16(-2.5).abs, 0x%04x)" % h(2.5),
      "  assert hb(0x7c00).isInfinite", "  assert hb(0xfc00).isInfinite", "  assert hb(0x7e00).isNaN",
      "  assert not hb(0x7c00).isNaN", "  assert not hb(0x3c00).isInfinite",
      '  assert "{toF16(0.1)}" == "0.1"', '  assert "{toF16(1.0)}" == "1.0"', '  assert "{toF16(65504.0)}" == "65500.0"',
      '  assert "{toF16(0.333333)}" == "0.3333"', '  assert "{toF16(-2.5)}" == "-2.5"',
      "  assert toF16(0.1).toFloat == 0.0999755859375", "}", ""]
open(out + "/f16.sndl", "w").write("\n".join(L))
