# cases_big.py <tests folder>: writes bigdecimal.sndl for std/numerics. The
# results come from Python's fractions and decimal.
import sys, random, struct, math, decimal
from fractions import Fraction as F
from decimal import Decimal as D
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


def test(name, lines):
    L.append('test "%s" {' % name)
    for x in "\n".join(lines).split("\n"):
        # a dot call may start the next line
        if len(x) > 80 and ".toRational" in x: x = x.replace(".toRational", "\n    .toRational", 1)
        assert max(map(len, x.split("\n"))) <= 80, x
        L.append(x.replace(" \n", "\n").rstrip())
    L.extend(["}", ""])
# ---------------------------------------------------------------- BigDecimal
C = decimal.Context(prec=3000, Emax=999999999, Emin=-999999999, traps=[decimal.InvalidOperation, decimal.DivisionByZero, decimal.Overflow])
decimal.setcontext(C)
MODES = [("HalfEven", decimal.ROUND_HALF_EVEN), ("HalfUp", decimal.ROUND_HALF_UP), ("Down", decimal.ROUND_DOWN), ("Up", decimal.ROUND_UP)]
def dt(d):
    # the text a BigDecimal shows: the digits and the scale as they are
    s, ds, e = d.as_tuple(); n = "".join(map(str, ds)).lstrip("0") or "0"; g = "-" if s and n != "0" else ""
    if e == 0: return g + n
    if e > 0: return g + n[0] + ("." + n[1:] if len(n) > 1 else "") + "e%d" % (len(n) - 1 + e)
    n = n.rjust(1 - e, "0"); return g + n[:e] + "." + n[e:]
def rd(k=None):
    k = k or random.choice([1, 3, 9, 10, 25, 60])
    n = random.randint(0, 10 ** k)
    if random.random() < .2: n = 10 ** k - 1
    if random.random() < .2: n *= 10 ** random.randint(1, 12)
    return D((random.randint(0, 1), tuple(map(int, str(n))), -random.choice([0, 1, 2, 5, 9, 30, -3])))
def qz(d, k, m):
    r = d.quantize(D((0, (1,), -k)), rounding=m) if d.as_tuple()[2] < -k else d
    return r
L = ["// std/numerics/tests/bigdecimal.sndl",
     "// BigDecimal. Written by std/numerics/scripts/cases_big.py: the results",
     "// were computed with Python's decimal and fractions.", "",
     "import std/numerics",
     "import std/numerics { BigDecimal, BigInt, big, bigDecimal, divide, parseBig }",
     "import std/numerics { parseBigDecimal, rational, toRational }",
     "import std/test { expectBug }", "",
     "fn b(s: Str): BigInt =", '  parseBig(s) orelse bug("{s} is no number")', "",
     "fn d(s: Str): BigDecimal =", '  parseBigDecimal(s) orelse bug("{s} is no number")', "",
     "// the same digits and the same scale", "fn gives(x: BigDecimal, want: Str): Bool = x.show == want", "",
     "fn sameBits(x: Float, want: Float): Bool = x.bits == want.bits", ""]
def d(x): return "d(%s)" % text(x if isinstance(x, str) else dt(x))
def gv(expr, want): return "  assert gives(%s,\n    %s)" % (expr, text(want if isinstance(want, str) else dt(want)))
for name, f in [("+", lambda a, c: a + c), ("-", lambda a, c: a - c), ("*", lambda a, c: a * c)]:
    T = []
    for _ in range(50):
        a, c = rd(), rd(); T.append(gv("%s %s\n    %s" % (d(a), name, d(c)), f(a, c)))
    test("%s is exact" % name, T)
T = []
for _ in range(20):
    a, n = rd(random.choice([1, 3, 12])), random.choice([0, 1, 2, 3, 7, 20])
    T.append(gv("%s ** %d" % (d(a), n), a ** n if a else dt(math.prod([a] * n)) if n else "1"))
# Python's power of a zero forgets the scale, and a product keeps it
T += [gv('d("0.00") ** 0', "1"), gv('d("0.00") ** 3', "0.000000"), gv('d("1.10") ** 2', "1.2100"), gv('d("2e3") ** 2', "4e6"), gv('-d("1.50")', "-1.50"), gv('-d("0.0")', "0.0")]
test("a power is exact, and the minus sign", T)
def exact_round(q, m):
    s = -1 if q < 0 else 1; a = abs(q); n = math.floor(a); r = a - n
    up = {"HalfEven": r > F(1, 2) or r == F(1, 2) and n % 2 == 1, "HalfUp": r >= F(1, 2), "Down": False, "Up": r > 0}[m]
    return s * (n + up)
T = []
def dv(a, c, k):
    for m, pm in MODES:
        w = exact_round(F(a) / F(c) * F(10) ** k, m)
        e = (a / c).quantize(D((0, (1,), -k)), rounding=pm)
        assert F(e) == F(w) / F(10) ** k, (a, c, k, m)
        T.append(gv("divide(%s, %s,\n    %d, %s)" % (d(a), d(c), k, m), e))
for a, c, k in [("1", "3", 5), ("2", "3", 5), ("-2", "3", 0), ("1", "8", 2), ("3", "8", 2), ("-1", "8", 2), ("1", "2", 0), ("3", "2", 0), ("-5", "2", 0), ("999.96", "1", 1),
                ("0", "7", 3), ("0.00", "-7", 0), ("1", "4", 6), ("1250", "1", -2), ("1350", "1", -2), ("49", "1", -2), ("50", "1", -2), ("51", "1", -2), ("7", "1e3", 2),
                ("1e30", "7", 3), ("1", "7e40", 3), ("5", "1e5", 4), ("-5", "1e4", 3)]:
    dv(D(a), D(c), k)
for _ in range(25):
    a, c = rd(), rd()
    if c != 0: dv(a, c, random.choice([0, 1, 2, 10, 40, -1, -3]))
test("divide names the digits and the rounding", T)
T = []
rs = [("2.345", 2), ("2.355", 2), ("-2.345", 2), ("2.3451", 2), ("0.5", 0), ("1.5", 0), ("-2.5", 0), ("9.99", 1), ("99.95", 1), ("-0.004", 2), ("0.005", 2), ("0.015", 2),
      ("1.5", 3), ("1.50", 2), ("1250", -2), ("1350", -2), ("50", -2), ("49", -2), ("1e-90", 3), ("1", -3), ("1.5e10", 0), ("0.000", 1)]
for a, k in rs + [(dt(rd()), random.choice([0, 1, 2, 8, -2])) for _ in range(30)]:
    for m, pm in MODES: T.append(gv("%s.round(%d, %s)" % (d(a), k, m), qz(D(a), k, pm)))
test("round names the digits and the rounding", T)
T = []
for a in [D(x) for x in ["0", "0.00", "1.5", "-1.5", "0.01", "-0.01", "-0.99", "2.00", "-2.00", "1.5e10", "-3e5", "1e-90", "-1e-90", "123456789012345678901234567890.5"]] + [rd() for _ in range(20)]:
    for nm, fn in [("floor", math.floor), ("ceil", math.ceil), ("truncate", math.trunc)]:
        T.append("  assert %s.%s\n    == b(%s)" % (d(a), nm, text(fn(F(a)))))
test("floor, ceil and truncate", T)
T = []
for a in ["0", "0.000", "1.50", "-1.50", "1200", "-1200", "1000000000", "1000000000000000000000", "1.5e10", "0.0010", "100.00", "123.456", "0e7", "999999999", "1000000001"] + [dt(rd()) for _ in range(20)]:
    n = D(a).normalize(); w = dt(n) if D(a) != 0 else "0"
    T.append(gv("numerics.normalized(%s)" % d(a), w)); T.append("  assert %s.normalized\n    == %s" % (d(a), d(a)))
    T.append("  assert hash(%s.normalized)\n    == hash(%s)" % (d(a), d(a)))
    s, ds, e = D(a).as_tuple()
    T.append("  assert %s.scale == %d" % (d(a), -e))
    T.append("  assert %s.unscaled\n    == b(%s)" % (d(a), text(("-" if s and D(a) != 0 else "") + str(int("".join(map(str, ds)))))))
T += [gv('d("-1.50").abs', "1.50"), gv('d("1.50").abs', "1.50")]
test("the parts, and the zeros at the end", T)
T = []
for _ in range(60):
    a, c = rd(), rd()
    r = random.random()
    if r < .3: c = a.quantize(D((0, (1,), a.as_tuple()[2] - random.randint(1, 12))))
    elif r < .5: c = a + D((0, (1,), a.as_tuple()[2] - 5))
    T.append("  assert (%s\n    < %s) == %s" % (d(a), d(c), "true" if a < c else "false"))
    T.append("  assert (%s\n    == %s) == %s" % (d(a), d(c), "true" if a == c else "false"))
T += ['  assert d("1.0") == d("1.00")', '  assert hash(d("1.0")) == hash(d("1.00"))', '  assert hash(d("0")) == hash(d("0e9"))',
      '  assert d("0") == d("0.000")', '  assert d("1e100000") > d("1e-100000")', '  assert d("-1e100000") < d("1e-100000")',
      '  let far = d("1e100000") ** 1_000_000_000', '  assert far > d("9") and -far < d("9")', '  assert far == far',
      '  assert d("7e8") == d("700000000.00")']
test("the order and the hash go by the value", T)
T = []
xs = [0.1, 0.5, -0.5, 1.0, 0.0, -0.0, 5e-324, 1.7976931348623157e308, 1e22, 1 / 3, 1e-7, 123456.75]
xs += [struct.unpack('<d', struct.pack('<Q', random.getrandbits(64) & 0xBFEFFFFFFFFFFFFF | 0x2000000000000000))[0] for _ in range(12)]
for x in xs:
    w = D(x); w = D(int(w)) if w == int(w) else w
    T.append(gv("bigDecimal(%s)" % fl(x), w))
    T.append("  assert sameBits(bigDecimal(%s).toFloat,\n    %s)" % (fl(x), fl(x if x else 0.0)))
for s in ["0.1", "-0.1", "1e308", "1.7976931348623157e308", "1.7976931348623159e308", "1e309", "-1e309", "1e310", "1e99999", "4.9e-324", "2.4703282292062327e-324", "2.4703282292062328e-324",
          "-1e-325", "1e-400", "-1e-99999", "9007199254740993", "9007199254740993.00000000000000000000000001", "0.000", "0e500", "123456789012345678901234567890e-20"]:
    w = tofloat(F(s)) if abs(D(s).adjusted()) < 5000 else (math.copysign(math.inf if D(s).adjusted() > 0 else 0.0, D(s)))
    if s[0] == "-" and w == 0: w = -0.0
    T.append("  assert sameBits(%s.toFloat,\n    %s)" % (d(s), fl(w)))
for _ in range(25):
    s = "%d.%de%d" % (random.randint(1, 9), random.getrandbits(random.choice([20, 60, 200])), random.randint(-330, 312))
    T.append("  assert sameBits(%s.toFloat,\n    %s)" % (d(s), fl(tofloat(F(s)))))
test("a Float, both ways", T)
T = []
cd = decimal.Context(prec=34, Emax=6144, Emin=-6143, clamp=0, rounding=decimal.ROUND_HALF_EVEN)
for s in ["0", "0.00", "1.50", "-1.50", "1234567890123456789012345678901234", "12345678901234567890123456789012345", "12345678901234567890123456789012335", "1.0000000000000000000000000000000005",
          "1.0000000000000000000000000000000015", "1.00000000000000000000000000000000050001", "99999999999999999999999999999999995", "-0.99999999999999999999999999999999999", "1e30", "1.5e10",
          "0.1234567890123456789012345678901234567890"]:
    r = cd.create_decimal(D(s)); r = r if r.as_tuple()[2] <= 0 else D(int(r))
    T.append('  assert "{%s.toDecimal}"\n    == "%s"' % (d(s), format(r, "f")))
T += ['  assert d("1e6144").toDecimal == 10.toDecimal ** 6144', '  assert d("1e-6176").toDecimal > 0.toDecimal',
      '  // rounded once: 0.5 of the last place, and a little more',
      '  assert d("5e-6177").toDecimal == 0.toDecimal', '  assert d("5000000000000000000000000000000000000001e-6216").toDecimal', '    == d("1e-6176").toDecimal',
      '  assert d("4999999999999999999999999999999999999999e-6216").toDecimal', '    == 0.toDecimal',
      '  assert d("1e-90000").toDecimal == 0.toDecimal', '  assert "{(d("0e100000") * d("0e100000")).toDecimal}" == "0"',
      '  assert (d("0e-100000") * d("0e-100000")).toDecimal == 0.toDecimal',
      '  assert capture { d("1e6145").tryDecimal } is Overflow', '  assert capture { d("-1e6145").tryDecimal } is Overflow',
      '  assert capture { (d("1e100000") ** 2).tryDecimal } is Overflow', '  assert "{d("2.50").tryDecimal orelse 0.toDecimal}" == "2.50"',
      '  let price: Decimal = 19.90', '  assert gives(bigDecimal(price), "19.90")', '  assert gives(bigDecimal(-price), "-19.90")',
      '  assert gives(bigDecimal(10.toDecimal ** 20), "100000000000000000000")', '  let small = 1.toDecimal / 10.toDecimal ** 6000',
      '  assert bigDecimal(small) == d("1e-6000")', '  assert bigDecimal(10.toDecimal ** 6000) == d("1e6000")']
test("a Decimal, both ways", T)
T = []
for s in ["0", "0.0", "1.50", "-0.75", "1.5e3", "-3e2", "0.125"]:
    T.append("  assert %s.toRational == rational(%d, %d)" % (d(s), F(s).numerator, F(s).denominator))
T += [gv("bigDecimal(-42)", "-42"), gv("bigDecimal(big(10) ** 30)", "1" + "0" * 30), gv("bigDecimal(-9223372036854775807 - 1)", "-9223372036854775808")]
test("whole numbers and fractions", T)
T = []
for s, w in [("-12.340", "-12.340"), ("1.5e10", "1.5e10"), ("1.5E+10", "1.5e10"), ("15e-1", "1.5"), ("+7", "7"), ("-0", "0"), ("-0.00", "0.00"), (".5", "0.5"), ("5.", "5"), ("007.10", "7.10"),
             ("0e3", "0e3"), ("1e0", "1"), ("1e-5", "0.00001"), ("12e3", "1.2e4"), ("1.50e2", "150"), ("1.50e1", "15.0"), ("1.50e3", "1.50e3"), ("1e100000", "1e100000"),
             ("123456789.123456789", "123456789.123456789"), ("1000000000.000000000", "1000000000.000000000"), ("9" * 100 + "." + "1" * 50, "9" * 100 + "." + "1" * 50)]:
    T.append(gv(d(s), w))
    T.append(gv("d(%s.show)" % d(s), w))
test("the text keeps the scale", T)
T = ['  assert capture { parseBigDecimal("") } is Bad(Empty)']
for s, at in [("-", 1), (".", 1), ("x", 0), ("1x", 1), ("1.2.3", 3), ("1e", 2), ("1e+", 3), ("1e+-5", 3), ("1e5x", 3), (" 1", 0), ("1 ", 1), ("1,5", 1), ("NaN", 0), ("1e100001", 2), ("1e-100001", 2), ("1234567890.12345678901x", 22)]:
    T.append('  assert capture { parseBigDecimal("%s") }\n    is Bad(Invalid(_, %d))' % (s, at))
test("text that is refused, with its place", T)
bugs = ['bigDecimal(Float.nan)', 'bigDecimal(Float.infinity)', 'divide(d("1"), d("0"), 2, HalfEven)', 'divide(d("0"), d("0.00"), 2, Down)', 'd("2") ** -1', 'd("1e6145").toDecimal', 'd("-1e6145").toDecimal']
test("what is a bug", ["  expectBug { %s }" % x for x in bugs])
open(out + "/bigdecimal.sndl", "w").write("\n".join(L))
