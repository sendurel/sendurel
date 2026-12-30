# cases.py <tests folder>: writes cases.sndl for std/stats. Run `sndl fmt` on
# the file after it.
#
# The data are random lists of 1 to 200 floats, from a fixed seed. Every
# reference is computed exactly with fractions.Fraction and then rounded to
# the nearest float (a square root with decimal, at 60 digits). The script
# checks its references against math.fsum, statistics and numpy.
#
# - median: the exact bits.
# - quantile: the exact bits of the package's own steps done in Python,
#   which the script checks against the exact rank and against numpy.
# - sum, mean, variance, stdDev: within 4 units in the last place.
# - covariance, correlation: within 4 units in the last place of the larger
#   of the result and the product of the two deviations (1 for a
#   correlation), since a sum of products may cancel.
import sys, random, math, statistics
from decimal import Decimal, getcontext
from fractions import Fraction as F
import numpy as np

getcontext().prec = 60
random.seed(20261224)
out = sys.argv[1]


def lit(x):
    if x != x:
        return "Float.nan"
    if math.isinf(x):
        return "Float.infinity" if x > 0 else "-Float.infinity"
    s = repr(float(x))
    if "e" in s:
        m, e = s.split("e")
        if "." not in m:
            m += ".0"
        s = m + "e" + e
    return s


def block(name, xs, indent="  "):
    lines, line = [], ""
    for v in (lit(x) for x in xs):
        if line and len(indent) + 2 + len(line) + len(v) + 2 > 78:
            lines.append(line)
            line = ""
        line += v + ", "
    lines.append(line.rstrip(", "))
    body = "\n".join(indent + "  " + l.rstrip() for l in lines)
    return "%slet %s: List<Float> = [\n%s]" % (indent, name, body)


def ulp(x):
    return math.ulp(x)


def rnd(fr):
    try:
        return fr.numerator / fr.denominator
    except OverflowError:
        return math.inf if fr > 0 else -math.inf


def root(fr):
    d = Decimal(fr.numerator) / Decimal(fr.denominator)
    return float(d.sqrt())


def fmean(xs):
    return sum(map(F, xs)) / len(xs)


def fvar(xs, c):
    m = fmean(xs)
    return sum((F(x) - m) ** 2 for x in xs) / (len(xs) - c)


def fcov(xs, ys, c):
    mx, my = fmean(xs), fmean(ys)
    return sum((F(a) - mx) * (F(b) - my) for a, b in zip(xs, ys)) / (len(xs) - c)


def rank(n, p):
    h = (n - 1) * p
    j = int(math.floor(h))
    if j >= n - 1:
        return n - 1, 0.0
    return j, h - j


def quant(s, p):
    j, g = rank(len(s), p)
    if g == 0.0:
        return s[j]
    a, b = s[j], s[j + 1]
    if a == b:
        return a
    top = max(abs(a), abs(b))
    if abs(a - b) <= 1.4901161193847656e-8 * top:
        return a + g * (b - a)
    return (1.0 - g) * a + g * b


def median(xs):
    s = sorted(xs)
    k = len(s) // 2
    return s[k] if len(s) % 2 else s[k - 1] / 2 + s[k] / 2


KINDS = ["uniform", "normal", "offset", "wide", "few", "tiny", "huge"]


def draw(kind, n):
    r = random
    if kind == "uniform":
        return [r.uniform(-1e6, 1e6) for _ in range(n)]
    if kind == "normal":
        return [r.gauss(3.0, 2.0) for _ in range(n)]
    if kind == "offset":
        return [1e9 + r.random() for _ in range(n)]
    if kind == "wide":
        return [r.choice([-1, 1]) * 10.0 ** r.uniform(-100, 100) for _ in range(n)]
    if kind == "few":
        return [float(r.randint(-3, 3)) for _ in range(n)]
    if kind == "tiny":
        return [r.uniform(-1e-150, 1e-150) for _ in range(n)]
    return [r.uniform(0.5e308, 1.7e308) for _ in range(n)]


sizes = [1, 2, 3, 4, 5, 6, 7, 8, 10, 16, 17, 31, 32, 64, 100, 101, 199, 200]
sizes += [random.randint(1, 200) for _ in range(24)]

L = ["// std/stats/tests/cases.sndl",
     "// Written by std/stats/scripts/cases.py, which states how each number",
     "// was made. Do not edit it by hand.", "",
     "import std/stats", "",
     "fn sameBits(x: Float, want: Float): Bool = x.bits == want.bits", "",
     "fn near(x: Float, want: Float, tol: Float): Bool =",
     "  if want.isNaN then x.isNaN",
     "  else if want.isInfinite then x == want",
     "  else not x.isNaN and (x - want).abs <= tol", ""]


def check(call, want, tol=None):
    if tol is None:
        L.append("  assert sameBits(%s orelse 0.5," % call)
        L.append("                  %s)" % lit(want))
    else:
        L.append("  assert near(%s orelse 0.5," % call)
        L.append("              %s, %s)" % (lit(want), lit(tol)))


def tol4(want):
    return 4 * ulp(want) if math.isfinite(want) else 0.0


for i, n in enumerate(sizes):
    kind = KINDS[i % len(KINDS)]
    xs, ys = draw(kind, n), draw(kind, n)
    if kind == "few":
        ys = [x * 0.5 + random.randint(-1, 1) for x in xs]
    L.append('test "%s, %d values" {' % (kind, n))
    L.append(block("xs", xs))
    s = sum(map(F, xs))
    total = rnd(s)
    if kind != "huge":
        assert total == math.fsum(xs)
    want = total
    L.append("  assert near(stats.sumCompensated(xs),")
    L.append("              %s, %s)" % (lit(want), lit(tol4(want))))
    m = rnd(s / n)
    check("stats.mean(xs)", m, tol4(m))
    if kind != "huge":
        assert abs(m - statistics.mean(xs)) <= 2 * ulp(m)
        for c, name in ((1, ""), (0, ", corrected: false")):
            if n > c:
                v = rnd(fvar(xs, c))
                assert math.isclose(v, np.var(xs, ddof=c), rel_tol=1e-6, abs_tol=1e-290)
                sd = root(fvar(xs, c))
                check("stats.variance(xs%s)" % name, v, tol4(v))
                check("stats.stdDev(xs%s)" % name, sd, tol4(sd))
            else:
                check("stats.variance(xs%s)" % name, math.nan, 0.0)
    md = median(xs)
    assert md == statistics.median(xs) or kind == "huge"
    check("stats.median(xs)", md)
    s2 = sorted(xs)
    ps = [0.0, 0.25, 0.5, 0.75, 1.0, random.random(), random.random()]
    for p in ps:
        q = quant(s2, p)
        h = F(p) * (n - 1)
        j = math.floor(h)
        a, b = F(s2[j]), F(s2[min(j + 1, n - 1)])
        exact = a + (h - j) * (b - a)
        slack = 4 * F(ulp(float(max(abs(a), abs(b))))) + n * F(2) ** -50 * abs(b - a)
        assert abs(F(q) - exact) <= slack, (kind, n, p)
        if kind != "huge":
            assert abs(F(float(np.quantile(xs, p))) - exact) <= slack
    check("stats.quantile(xs, %s)" % lit(ps[5]), quant(s2, ps[5]))
    check("stats.quantile(xs, %s)" % lit(ps[1]), quant(s2, ps[1]))
    L.append("  let qs = stats.quantiles(xs,")
    L.append("    [%s,\n     %s]) orelse []" % (", ".join(map(lit, ps[:5])), ", ".join(map(lit, ps[5:]))))
    for k, p in enumerate(ps):
        L.append("  assert sameBits(qs[%d], %s)" % (k, lit(quant(s2, p))))
    if kind not in ("huge",):
        L.append(block("ys", ys))
        for c, name in ((1, ""), (0, ", corrected: false")):
            if n > c:
                cv = rnd(fcov(xs, ys, c))
                scale = root(fvar(xs, c)) * root(fvar(ys, c))
                check("stats.covariance(xs, ys%s)" % name, cv, 4 * ulp(max(abs(cv), scale)))
            else:
                check("stats.covariance(xs, ys%s)" % name, math.nan, 0.0)
        if len(set(xs)) > 1 and len(set(ys)) > 1:
            num = fcov(xs, ys, 0)
            den = fvar(xs, 0) * fvar(ys, 0)
            r = math.copysign(root(num * num / den), num)
            assert math.isclose(r, float(np.corrcoef(xs, ys)[0, 1]), rel_tol=1e-6, abs_tol=1e-9)
            check("stats.correlation(xs, ys)", r, 4 * ulp(1.0))
        else:
            check("stats.correlation(xs, ys)", math.nan, 0.0)
    L.append("}")
    L.append("")


# An input that makes quickselect slow: McIlroy's adversary, run against the
# same steps as `select` of the package, decides each value as late as it
# can. The median then needs the fall back to a sort.
def killer(n):
    gas = n
    val = [gas] * n
    state = {"solid": 0, "candidate": 0}

    def less(x, y):
        if val[x] == gas and val[y] == gas:
            z = x if x == state["candidate"] else y
            val[z] = state["solid"]
            state["solid"] += 1
        if val[x] == gas:
            state["candidate"] = x
        elif val[y] == gas:
            state["candidate"] = y
        return val[x] < val[y]

    v = list(range(n))
    k = n // 2
    lo, hi = 0, n
    rounds, m = 2, n
    while m > 1:
        rounds += 2
        m //= 2
    used = False
    while hi - lo > 1:
        if rounds == 0:
            used = True
            break
        rounds -= 1
        a, b, c = v[lo], v[lo + (hi - lo) // 2], v[hi - 1]
        if less(a, b):
            pivot = b if less(b, c) else (c if less(a, c) else a)
        else:
            pivot = a if less(a, c) else (c if less(b, c) else b)
        lt, i, more = lo, lo, hi
        while i < more:
            x = v[i]
            if less(x, pivot):
                v[i], v[lt] = v[lt], x
                lt += 1
                i += 1
            elif less(pivot, x):
                more -= 1
                v[i], v[more] = v[more], x
            else:
                i += 1
        if k < lt:
            hi = lt
        elif k >= more:
            lo = more
        else:
            break
    return [float(x) for x in val], used


for n in (199, 200):
    xs, used = killer(n)
    assert used
    s2 = sorted(xs)
    L.append('test "an input that is slow for quickselect, %d values" {' % n)
    L.append(block("xs", xs))
    check("stats.median(xs)", median(xs))
    check("stats.quantile(xs, 0.5)", quant(s2, 0.5))
    L.append("}")
    L.append("")

open(out + "/cases.sndl", "w").write("\n".join(L[:-1]) + "\n")
print("cases written")
