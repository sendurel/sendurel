# cases_bigfloat.py <tests folder>: writes bigfloat.sndl for std/numerics. The results
# come from Python's fractions, with a rounding to p bits written here. Each
# + - * / and sqrt is computed a second time with mpmath (pip install mpmath),
# and the two must agree.
import sys, random, struct, math, decimal
from fractions import Fraction as F
from decimal import Decimal as D
import mpmath
from mpmath import mp
out = sys.argv[1]
random.seed(20261224)
if hasattr(sys, "set_int_max_str_digits"): sys.set_int_max_str_digits(0)

def fl(x):
    b = struct.unpack('<Q', struct.pack('<d', x))[0]
    return "floatFromBits(0x%016x)" % b
def tofloat(fr):
    try: return fr.numerator / fr.denominator
    except OverflowError: return math.inf if fr > 0 else -math.inf
def text(s):
    # a string of any length; a long one starts a line of its own
    s = str(s)
    if len(s) <= 20: return '"%s"' % s
    return "\n    " + "\n    + ".join('"%s"' % s[i:i + 48] for i in range(0, len(s), 48))
def even(q):
    # a fraction to the nearest whole number, half to even
    n = math.floor(q); r = q - n
    return n + 1 if r > F(1, 2) or (r == F(1, 2) and n % 2 == 1) else n


def two(e): return F(1 << e) if e >= 0 else F(1, 1 << -e)
def top(x):
    # 2 ** (top - 1) <= abs(x) < 2 ** top
    x = abs(x); t = x.numerator.bit_length() - x.denominator.bit_length()
    while x >= two(t): t += 1
    while x < two(t - 1): t -= 1
    return t
def rnd(x, p):
    x = F(x)
    if x == 0: return F(0)
    unit = two(top(x) - p)
    return even(x / unit) * unit
def mpv(x):
    # a dyadic fraction as an mpf, exactly
    with mpmath.workprec(max(64, x.numerator.bit_length() + 8)):
        return mpmath.ldexp(mpmath.mpf(x.numerator), -(x.denominator.bit_length() - 1))
def unmp(m):
    s, man, e, _ = m._mpf_
    return (-1 if s else 1) * F(int(man)) * two(int(e))
def bf(x, p):
    # the text of a call that makes the number x, exact at p bits
    x = F(x); assert rnd(x, p) == x
    n, d = x.numerator, x.denominator
    e = -(d.bit_length() - 1)
    if e == 0 and n != 0:
        while n % 2 == 0: n //= 2; e += 1
    return "f(%s, %d, %d)" % (text(n), e, p)
def rval(p):
    k = random.choice([2, p // 2 + 2, p, p])
    n = random.getrandbits(min(k, p)) | 1
    if random.random() < .15: n = (1 << p) - 1
    if random.random() < .1: n = 1
    if random.random() < .5: n = -n
    return F(n) * two(random.choice([0, -p, random.randint(-p - 3, 5), random.randint(-60, 60)]))
def root(x, p):
    n = 2 * p + 8 + 2 * abs(top(x)) + 2 * x.denominator.bit_length()
    s = x * two(2 * n); r = math.isqrt(s.numerator // s.denominator)
    v = F(r) if r * r == s else F(2 * r + 1, 2)
    return rnd(v / two(n), p)

PS = [2, 24, 53, 64, 113, 256, 1000]
L = ["// std/numerics/tests/bigfloat.sndl",
     "// BigFloat. Written by std/numerics/scripts/cases_bigfloat.py: the results are",
     "// exact fractions of Python, rounded once, and checked with mpmath.", "",
     "import std/numerics",
     "import std/numerics { BigFloat, BigInt, Rational, big, bigFloat, parseBig }",
     "import std/numerics { parseBigFloat, rational, toRational }",
     "import std/test { expectBug }", "",
     "fn b(s: Str): BigInt =", '  parseBig(s) orelse bug("{s} is no number")', "",
     "// n * 2 ** e as an exact fraction",
     "fn q(n: Str, e: Int): Rational =",
     "  if e >= 0 then toRational(b(n) << e)",
     "  else rational(b(n), big(1) << -e)", "",
     "// n * 2 ** e with a precision that holds it",
     "fn f(n: Str, e: Int, bits: Int): BigFloat =",
     "  bigFloat(q(n, e), bits: bits)", "",
     "fn p(s: Str, bits: Int): BigFloat =",
     '  parseBigFloat(s, bits: bits) orelse bug("{s} is no number")', "",
     "// the same number, with the same precision",
     "fn same(x: BigFloat, want: BigFloat): Bool =",
     "  x == want and x.precision == want.precision",
     "    and x.toRational == want.toRational", "",
     "fn sameBig(a: BigInt, want: BigInt): Bool = a == want", "",
     "fn sameBits(x: Float, want: Float): Bool = x.bits == want.bits", ""]
def test(name, lines):
    L.append('test "%s" {' % name)
    for x in "\n".join(lines).split("\n"):
        # a dot call may start the next line
        if len(x) > 80 and ".toRational" in x: x = x.replace(".toRational", "\n    .toRational", 1)
        assert max(map(len, x.split("\n"))) <= 80, x
        L.append(x.replace(" \n", "\n").rstrip())
    L.extend(["}", ""])
def ck(expr, want): return "  assert same(%s,\n    %s)" % (expr, want)
def qf(x):
    x = F(x); n, d = x.numerator, x.denominator
    return "q(%s, %d)" % (text(n), -(d.bit_length() - 1))

T = []
for p in PS:
    for _ in range(6):
        n = random.choice([1, -1]) * random.getrandbits(random.choice([p, p + 1, p + 2, 2 * p + 40]))
        T.append("  assert bigFloat(b(%s), bits: %d).toRational\n    == %s" % (text(n), p, qf(rnd(n, p))))
    for _ in range(6):
        n = random.choice([1, -1]) * random.getrandbits(random.choice([5, p, 2 * p]))
        d = random.getrandbits(random.choice([5, p, 2 * p])) + 1
        T.append("  assert bigFloat(rational(b(%s),\n    b(%s)), bits: %d).toRational\n    == %s"
                 % (text(n), text(d), p, qf(rnd(F(n, d), p))))
test("a BigInt and a fraction round once", T)
T = []
xs = [0.1, -0.1, 1.0, 0.0, -0.0, 5e-324, 1.7976931348623157e308, 1 / 3, 2.5, 1e22]
xs += [struct.unpack('<d', struct.pack('<Q', random.getrandbits(64) & 0xBFEFFFFFFFFFFFFF))[0] for _ in range(12)]
for x in xs:
    for p in [2, 24, 53, 256]:
        T.append("  assert bigFloat(%s, bits: %d)\n    .toRational == %s" % (fl(x), p, qf(rnd(F(x), p))))
    T.append("  assert sameBits(bigFloat(%s).toFloat,\n    %s)" % (fl(x), fl(x + 0.0 if x else 0.0)))
T += ["  assert bigFloat(0.1).precision == 256", "  assert bigFloat(7).precision == 256",
      "  assert bigFloat(big(7)).precision == 256", "  assert bigFloat(rational(1, 3)).precision == 256",
      "  assert bigFloat(7, bits: 2).toRational == toRational(8)",
      "  assert bigFloat(5, bits: 2).toRational == toRational(4)",
      "  assert bigFloat(-7, 3).toRational == toRational(-7)",
      "  assert bigFloat(-9223372036854775807 - 1).toRational\n    == %s" % qf(-2 ** 63)]
test("a Float and an Int, and the precision", T)

ops = [("+", lambda a, c: a + c, mpmath.fadd), ("-", lambda a, c: a - c, mpmath.fsub),
       ("*", lambda a, c: a * c, mpmath.fmul), ("/", lambda a, c: a / c, mpmath.fdiv)]
for name, f, mf in ops:
    T = []
    for p in PS:
        for i in range(9 if p < 1000 else 5):
            r = random.choice(PS[:PS.index(p) + 1]) if i % 3 else p
            a, c = rval(p), rval(r)
            pa, pc = p, r
            if i % 2: a, c, pa, pc = c, a, pc, pa
            w = rnd(f(a, c), p)
            m = mf(mpv(a), mpv(c), prec=p, rounding='n')
            assert unmp(m) == w, (name, a, c, p)
            T.append(ck("%s\n    %s %s" % (bf(a, pa), name, bf(c, pc)), bf(w, p)))
    test("%s rounds once to the larger precision" % name, T)
# more of the same against mpmath only, with no case written
for _ in range(4000):
    p = random.choice(PS[:6]); name, f, mf = random.choice(ops); a, c = rval(p), rval(p)
    assert unmp(mf(mpv(a), mpv(c), prec=p, rounding='n')) == rnd(f(a, c), p)

T = []
for p in PS:
    for i in range(10 if p < 1000 else 4):
        x = abs(rval(p))
        if i % 3 == 0 and p > 2: x = F(random.getrandbits(p // 2) + 1) ** 2 * two(2 * random.randint(-9, 9))
        w = root(x, p)
        with mpmath.workprec(p): assert unmp(mpmath.sqrt(mpv(x))) == w
        T.append(ck("numerics.sqrt(%s)" % bf(x, p), bf(w, p)))
T += [ck("bigFloat(0, 24).sqrt", "bigFloat(0, 24)"), ck("bigFloat(4).sqrt", "bigFloat(2)")]
test("the square root rounds once", T)

def powr(x, n, p):
    if abs(n) * x.numerator.bit_length() < 60000: return rnd(x ** n, p)
    with mpmath.workprec(p + 400): v = unmp(mpmath.mpf(mpv(x)) ** n)
    e = two(top(v) - p - 300); assert rnd(v - e, p) == rnd(v + e, p)
    return rnd(v, p)
T = []
def pw(x, n, p):
    T.append(ck("%s ** %d" % (bf(x, p), n), bf(powr(F(x), n, p), p)))
for p in PS:
    for _ in range(6 if p < 1000 else 3): pw(rval(p), random.choice([0, 1, 2, 3, 5, 10, 33, -1, -2, -3, -7, -20]), p)
# a square of p + 1 bits is odd, so it lies halfway
for n in [4097, 4099, 4101, 4103, 5791]: pw(n, 2, 24); pw(-n, 2, 24)
for n in [3, -3]: pw(n, 2, 3); pw(n, 3, 4); pw(n, 5, 7)
pw(1 + two(-52), 1000, 53); pw(1 - two(-53), 1000, 53); pw(1 + two(-52), 1000000, 53); pw(1 + two(-60), 10 ** 9, 64)
pw(1 + two(-52), -1000000, 53); pw(F(3, 2), -500, 113); pw(-3, -501, 53); pw(-2, 7, 2); pw(-2, -7, 2); pw(-1, 10 ** 15 + 1, 2)
T += [ck("bigFloat(0, 24) ** 0", "bigFloat(1, 24)"), ck("bigFloat(0, 24) ** 3", "bigFloat(0, 24)")]
test("a power rounds once", T)

def half_away(a): return (-1 if a < 0 else 1) * math.floor(abs(a) + F(1, 2))
T = []
for x in [F(0), F(1, 2), F(-1, 2), F(3, 2), F(-3, 2), F(5, 2), F(-5, 2), F(1, 4), F(-1, 4), F(3, 4), F(-3, 4), F(7), F(-7),
          F(96), F(-96), two(-90), -two(-90), F(2 ** 53 - 1, 2), F(2 ** 90)] + [rval(random.choice([24, 53, 113])) for _ in range(25)]:
    v = bf(x, 128)
    T += ["  assert sameBig(%s.floor,\n    b(%s))" % (v, text(math.floor(x))), "  assert sameBig(%s.ceil,\n    b(%s))" % (v, text(math.ceil(x))),
          "  assert sameBig(%s.round,\n    b(%s))" % (v, text(half_away(x))), "  assert sameBig(%s.truncate,\n    b(%s))" % (v, text(math.trunc(x)))]
test("floor, ceil, round and truncate", T)
T = []
for x in [F(1, 1), F(0), two(-1074), two(-1075), 3 * two(-1075), two(-1076), 3 * two(-1077), F(2 ** 1024 - 2 ** 970), F(2 ** 1024 - 2 ** 970 - 1),
          F(2 ** 1024), F(-2 ** 1024), F(2 ** 1023), -two(-1074), -two(-1080), two(-5000), F(2 ** 5000), F(2 ** 53 + 1), F(2 ** 54 + 6),
          (2 ** 52 + 1) * two(-1075), (2 ** 53 - 1) * two(-1075), 1 + two(-53), 1 + two(-53) + two(-500)] \
         + [rnd(rval(256) * two(random.choice([0, 900, -1000, -1060])), 1100) for _ in range(30)]:
    w = tofloat(x)
    if x < 0 and w == 0: w = -0.0
    T.append("  assert sameBits(%s.toFloat,\n    %s)" % (bf(x, 1100), fl(w)))
test("toFloat rounds once to the nearest", T)
T = []
for _ in range(25):
    p, r = random.choice(PS[2:]), random.choice(PS)
    x = rval(p); T.append(ck("%s\n    .withPrecision(%d)" % (bf(x, p), r), bf(rnd(x, r), r)))
T += [ck("bigFloat(1, 2).withPrecision(500)", "bigFloat(1, 500)"), ck("bigFloat(-3, 53).abs", "bigFloat(3, 53)"),
      ck("-bigFloat(3, 53)", "bigFloat(-3, 53)"), ck("-bigFloat(0, 53)", "bigFloat(0, 53)"),
      ck("bigFloat(15, 4).withPrecision(3)", "bigFloat(16, 3)"), ck("bigFloat(-15, 4).withPrecision(3)", "bigFloat(-16, 3)")]
test("withPrecision, abs and the minus sign", T)

T = []
def rtext():
    k = random.choice([1, 3, 17, 40, 90])
    s = str(random.getrandbits(4 * k))[:k]
    at = random.randint(0, len(s)); s = s[:at] + "." + s[at:] if random.random() < .7 else s
    if random.random() < .5: s += random.choice("eE") + random.choice(["", "+", "-"]) + str(random.choice([0, 3, 25, 330]))
    return random.choice(["", "-", "+"]) + s
for s in ["0", "-0", "0.0e5", "-1.25e-3", "1e23", "0.1", "9007199254740993", "9007199254740992.99999999999999999999999", ".5", "5.", "007",
          "1e5000", "1e-5000", "9007199254740993.00000000000000000000000000000000000000001"] + [rtext() for _ in range(40)]:
    for p in [2, 53, 256]:
        T.append("  assert p(%s, %d).toRational\n    == %s" % (text(s), p, qf(rnd(F(s), p))))
test("text rounds once", T)
T = ["  assert capture { parseBigFloat(\"\") } is Bad(Empty)"]
for s, at in [("-", 1), ("+", 1), (".", 1), ("x", 0), ("1x", 1), ("1.2.3", 3), ("1e", 2), ("1e-", 3), ("1e+-5", 3), ("1e5x", 3), ("1e5.0", 3), (" 1", 0),
              ("1 ", 1), ("1_000", 1), ("NaN", 0), ("-inf", 1), ("e5", 0), ("1e100001", 2), ("1e-100001", 2), ("1e99999999999999999999999", 2), ("123456789012x", 12)]:
    T.append('  assert capture { parseBigFloat("%s") }\n    is Bad(Invalid(_, %d))' % (s, at))
test("text that is refused, with its place", T)

def shortest(x, p):
    # the fewest digits that round back to x at p bits, and of those the nearest
    a = abs(x); e = math.floor((top(a) - 1) * math.log10(2)) - 1
    while F(10) ** (e + 1) <= a: e += 1
    for n in range(1, 2000):
        u = F(10) ** (e - n + 1); k = math.floor(a / u)
        c = sorted((abs(v * u - a), v % 2, v) for v in (k, k + 1) if v and rnd(v * u, p) == a)
        if c: return c[0][2], e - n + 1
def show(x, p):
    if x == 0: return "0.0"
    n, t = shortest(x, p); s = str(n); e = len(s) - 1 + t; s = s.rstrip("0"); g = "-" if x < 0 else ""
    if e < -5 or e > 14: return g + s[0] + "." + (s[1:] or "0") + "e%d" % e
    if e < 0: return g + "0." + "0" * (-e - 1) + s
    if len(s) <= e + 1: return g + s + "0" * (e + 1 - len(s)) + ".0"
    return g + s[:e + 1] + "." + s[e + 1:]
for _ in range(3000):   # the same digits as Python's own shortest text
    x = struct.unpack('<d', struct.pack('<Q', random.getrandbits(64)))[0]
    if x == x and 1e-290 < abs(x) < math.inf: assert D(show(F(x), 53)).normalize() == D(repr(x)).normalize(), x
T = []
xs = [(F(0), 2), (F(1), 2), (F(3), 2), (F(-1, 2), 53), (F(10 ** 14), 53), (F(10 ** 15), 53), (F(10) ** 14 - 1, 53), (F(0.1), 53), (F(0.1), 256), (F(1e-5), 53), (F(9.99e-6), 53),
      (F(1e23), 53), (F(9007199254740993), 54), (F(5e-324), 53), (F(2 ** 90), 2), (two(-90), 2), (F(1e22), 53), (rnd(F(1, 3), 256), 256), (rnd(F(2, 3), 113), 113)]
xs += [(two(k), p) for p in [2, 3, 5, 24, 53] for k in [-300, -44, -24, -3, 9, 31, 63, 89, 300]]
xs += [(F(n) * two(k), 3) for n in [4, 5, 6, 7] for k in range(-14, 15, 2)]
for p in PS: xs += [(rval(p), p) for _ in range(8 if p < 1000 else 3)]
for x, p in xs: T.append("  assert %s.show\n    == %s" % (bf(x, p), text(show(x, p))))
test("the shortest text that reads back", T)
T = ["  for bits in [2, 3, 24, 53, 113, 256]", "    for i in 1..60",
     "      let x = bigFloat(i * 7919 - 200_000, bits)", "        / bigFloat(i * i + 3, bits)",
     "        * bigFloat(3, bits) ** (i * 7 - 200)", "      assert same(p(\"{x}\", bits), x)"]
test("a number reads back from its text", T)

T = []
for _ in range(40):
    p, r = random.choice(PS[:6]), random.choice(PS[:6]); a, c = rval(p), rval(r)
    if random.random() < .3: c = rnd(a, r)
    T.append("  assert (%s\n    < %s) == %s" % (bf(a, p), bf(c, r), "true" if a < c else "false"))
    T.append("  assert (%s\n    == %s) == %s" % (bf(a, p), bf(c, r), "true" if a == c else "false"))
T += ["  let far = bigFloat(2) ** 1_000_000_000_000", "  assert bigFloat(3) < far", "  assert -far < bigFloat(3)", "  assert far < far * bigFloat(2)",
      "  assert bigFloat(1) / far > bigFloat(0)", "  assert bigFloat(1) / far < bigFloat(1)",
      "  assert bigFloat(6, 2) == bigFloat(6, 500)", "  assert hash(bigFloat(6, 2)) == hash(bigFloat(6, 500))",
      "  assert hash(bigFloat(1.5)) == hash(bigFloat(rational(3, 2), 9))"]
test("the order, and one number at two precisions", T)

T = ["  let tiny = bigFloat(1, 2) / bigFloat(2, 2) ** 1_000_000_000", "  let one = bigFloat(1, 24)",
     "  assert same(one + tiny, one)", "  assert same(one - tiny, one)", "  assert same(tiny - one, -one)",
     "  assert (tiny * tiny * tiny) < tiny", "  // halfway, and a little to a side",
     "  let half = f(\"1\", -24, 24)", "  let last = f(\"1\", -23, 24)", "  let odd = one + last",
     "  assert same(one + half, one)", "  assert same(odd + half, odd + last)",
     "  let wide = one.withPrecision(300) + half + tiny", "  assert same(wide, one.withPrecision(300) + half)",
     "  // the numbers just below one are twice as close", "  assert same(one - f(\"1\", -25, 24), one)",
     "  assert same(one - f(\"3\", -26, 24), f(\"16777215\", -24, 24))",
     "  assert same(one - f(\"1\", -24, 24), f(\"16777215\", -24, 24))",
     "  // a carry that adds a bit", "  let most = f(\"16777215\", 0, 24)",
     "  assert same(most + one, f(\"1\", 24, 24))", "  assert same(most + f(\"1\", -1, 24), f(\"1\", 24, 24))",
     "  assert same(most + f(\"7\", -4, 24), most)", "  assert same(most - most, bigFloat(0, 24))",
     "  // the larger precision, also with a zero", "  assert (one + bigFloat(0, 99)).precision == 99",
     "  assert (bigFloat(0, 99) + one).precision == 99", "  assert (one * bigFloat(0, 99)).precision == 99",
     "  assert (bigFloat(0, 99) / one).precision == 99"]
test("far apart, halfway and a carry", T)
bugs = ["bigFloat(Float.nan)", "bigFloat(Float.infinity)", "bigFloat(-Float.infinity)", "bigFloat(1, bits: 1)", "bigFloat(1.5, bits: 0)",
        "bigFloat(big(1), bits: -5)", "bigFloat(rational(1, 3), 1)", "parseBigFloat(\"1\", bits: 1)", "bigFloat(1).withPrecision(1)",
        "bigFloat(1) / bigFloat(0)", "bigFloat(0) / bigFloat(0)", "bigFloat(0) ** -1", "bigFloat(-1).sqrt"]
test("what is a bug", ["  expectBug { %s }" % x for x in bugs])
open(out + "/bigfloat.sndl", "w").write("\n".join(L))
