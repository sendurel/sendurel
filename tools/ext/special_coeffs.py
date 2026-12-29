# special_coeffs.py [out.sndl]: writes the tables of ext/math/src/math/special/tables.sndl,
# computed here from their definitions with mpmath. Without an argument it prints
# what each fit reaches. Needs `pip install mpmath`; takes about a minute.
#
# - ln(j / 32), pi, ln 2, 1/k! and the numbers of Stirling's series, each as a
#   Float and the rest that the Float leaves out
# - Temme's series: the coefficients of c0(eta) .. c7(eta) in powers of eta
# - the inverse of erf: rational functions fitted by weighted least squares
import sys
from fractions import Fraction as Fr
import mpmath as mp
mp.mp.dps = 80

def pair(x):
    x = mp.mpf(x)
    hi = float(x)
    return hi, float(x - mp.mpf(hi))

def frac(f): return mp.mpf(f.numerator) / f.denominator

# ---- Temme: eta**2/2 = mu - ln(1 + mu), DLMF 8.12

ORDER = 64
def temme(rows, order=ORDER):
    # mu = eta + m2 eta^2 + ..., from mu * mu' = eta * (1 + mu)
    m = [Fr(0), Fr(1)]
    for n in range(2, order + 2):
        # the coefficient of eta^n: sum i*m_i*m_(n+1-i) = m_(n-1)
        s = Fr(m[n - 1])
        for i in range(2, n): s -= i * m[i] * m[n + 1 - i]
        m.append(s / (n + 1))
    # 1/mu = (1/eta) * inv
    a = m[1:]
    inv = [Fr(1)]
    for n in range(1, len(a)):
        inv.append(-sum(a[k] * inv[n - k] for k in range(1, n + 1)))
    # 1/mu = 1/eta + r0 + r1 eta + ...
    r = inv[1:]
    c = [r[:]]                       # c0 = 1/mu - 1/eta
    # c_k = (1/eta) c_(k-1)' + g_k / mu, where g_k removes the pole at 0
    for k in range(1, rows):
        p = c[-1]
        d = [(i + 1) * p[i + 1] for i in range(len(p) - 1)]
        g = -d[0]
        c.append([d[i + 1] + g * r[i] for i in range(min(len(d) - 1, len(r)))])
    return c

# ---- rational fits

def fit(f, lo, hi, n, m, rounds=12):
    # p(x)/q(x) near f with the relative error made even, q(0) = 1
    N = 6 * (n + m + 2)
    xs = [(lo + hi) / 2 + (hi - lo) / 2 * mp.cos(mp.pi * (2 * i + 1) / (2 * N)) for i in range(N)]
    fs = [f(x) for x in xs]
    qs = [mp.mpf(1)] * N
    ws = [mp.mpf(1)] * N
    best = None
    for _ in range(rounds):
        A = mp.matrix(N, n + m + 1); b = mp.matrix(N, 1)
        for i in range(N):
            w = ws[i] / (abs(fs[i]) * qs[i])
            for j in range(n + 1): A[i, j] = w * xs[i] ** j
            for j in range(1, m + 1): A[i, n + j] = -w * fs[i] * xs[i] ** j
            b[i] = w * fs[i]
        s = mp.lu_solve(A, b)
        p = [s[j] for j in range(n + 1)]; q = [mp.mpf(1)] + [s[n + j] for j in range(1, m + 1)]
        qs = [mp.polyval(q[::-1], x) for x in xs]
        e = [abs(mp.polyval(p[::-1], x) / qx / fx - 1) for x, qx, fx in zip(xs, qs, fs)]
        top = max(e)
        if best is None or top < best[0]: best = (top, p, q)
        # Lawson's weights, damped
        ws = [w * mp.sqrt(ei / top + mp.mpf(1) / 50) for w, ei in zip(ws, e)]
        t = max(ws); ws = [w / t for w in ws]
    return best

def erfinv(p): return mp.erfinv(p)
def erfcinv_t(t):
    # y with erfc(y) = exp(-t*t), by Newton on the logarithm
    y = t if t < 1 else mp.sqrt(max(t * t - mp.log(t * mp.sqrt(mp.pi)), mp.mpf(1) / 10))
    L = -t * t
    for _ in range(200):
        e = mp.erfc(y); g = mp.log(e) - L
        dy = g * e * mp.sqrt(mp.pi) / 2 * mp.exp(y * y)
        y += dy
        if abs(dy) < mp.mpf(10) ** -60 * abs(y): break
    return y

def near_one(s): return erfinv(mp.sqrt(s)) / mp.sqrt(s)
HALF_ROOT_PI = mp.sqrt(mp.pi) / 2

INV = [  # name, function, range, degrees
  # erfInv(p) = p * (sqrt(pi)/2 + s * f(1 - s)), s = p * p, to |p| = 0.75
  ("Center", lambda r: (near_one(1 - r) - HALF_ROOT_PI) / (1 - r), mp.mpf("0.4374"), 1 - mp.mpf(1) / 10 ** 8, 8, 8),
  # erfcInv(q) = t + t * f(t), t = sqrt(-ln(q))
  ("Near", lambda t: erfcinv_t(t) / t - 1, mp.mpf("1.17"), mp.mpf("2.5"), 7, 7),
  ("Middle", lambda t: erfcinv_t(t) / t - 1, mp.mpf("2.5"), mp.mpf(7), 7, 7),
  ("Far", lambda t: erfcinv_t(t) / t - 1, mp.mpf(7), mp.mpf(28), 8, 8),
]
# exp(z*z) * erfc(z) = (1/sqrt(pi) - s * f(s)) / z, s = 1 / z**2
def erfcx_s(s):
    z = 1 / mp.sqrt(s)
    return (1 / mp.sqrt(mp.pi) - z * mp.exp(z * z) * mp.erfc(z)) / s
SCALED = [
  ("Low", erfcx_s, mp.mpf("0.1224"), mp.mpf("0.6401"), 7, 7),
  ("High", erfcx_s, 1 / mp.mpf(900), mp.mpf("0.1226"), 7, 7),
]

TEMME = [18, 16, 14, 12, 10, 8, 6, 4]   # how many coefficients of each row

def tables():
    t = {}
    t["ln"] = [pair(mp.log(mp.mpf(j) / 32)) for j in range(22, 47)]
    t["fact"] = [pair(1 / mp.factorial(k)) for k in range(0, 29)]
    t["stir"] = [pair(mp.bernoulli(2 * k) / (2 * k * (2 * k - 1))) for k in range(1, 14)]
    t["psi"] = [pair(mp.bernoulli(2 * k) / (2 * k)) for k in range(1, 14)]
    t["pi"] = pair(mp.pi); t["ln2"] = pair(mp.log(2)); t["halfLn2Pi"] = pair(mp.log(2 * mp.pi) / 2)
    t["rootPi"] = pair(HALF_ROOT_PI)
    t["invRootPi"] = pair(1 / mp.sqrt(mp.pi)); t["invRoot2Pi"] = pair(1 / mp.sqrt(2 * mp.pi))
    t["invRoot2"] = pair(1 / mp.sqrt(2))
    t["odd"] = [pair(mp.mpf(1) / k) for k in (3, 5, 7)]
    t["euler"] = pair(mp.euler)
    # ln gamma(1 + a) / a = -euler + z2 a - z3 a^2 + ...
    t["zeta"] = [pair((-1) ** k * mp.zeta(k) / k) for k in range(2, 6)]
    c = temme(len(TEMME))
    t["temme"] = [[float(frac(x)) for x in row[:n]] for row, n in zip(c, TEMME)]
    t["inv"] = {}
    for name, f, lo, hi, n, m in INV + SCALED:
        e, p, q = fit(f, lo, hi, n, m)
        t["inv"][name] = (float(e), [float(x) for x in p], [float(x) for x in q])
    return t

HEAD = """// ext/math/src/math/special/tables.sndl
// The tables of beta, digamma, the inverses of
// erf and the incomplete functions. Written by
// tools/ext/special_coeffs.py, which computes
// each from its definition; do not edit.
//
// A Pair is the Float nearest to the number and
// the rest that it leaves out.
"""

def num(x): return repr(float(x))
def one(name, about, p):
    return "\n%slet %s: Pair =\n  Pair(%s,\n    %s)\n" % (note(about), name, num(p[0]), num(p[1]))
def note(text): return "".join("// %s\n" % l for l in text.split("\n"))
def pairs(name, about, ps):
    return "\n%slet %s: List<Pair> = [\n%s]\n" % (note(about), name,
        "".join("  Pair(%s,\n    %s),\n" % (num(a), num(b)) for a, b in ps))
def floats(name, about, xs):
    return "\n%slet %s: List<Float> = [\n%s]\n" % (note(about), name, "".join("  %s,\n" % num(x) for x in xs))
def rows(name, about, rs):
    return "\n%slet %s: List<List<Float>> = [\n%s]\n" % (note(about), name,
        "".join("  [\n%s  ],\n" % "".join("    %s,\n" % num(x) for x in r) for r in rs))

def source(t):
    s = HEAD
    s += one("pairPi", "pi", t["pi"]) + one("pairLn2", "ln 2", t["ln2"])
    s += one("pairHalfLn2Pi", "ln(2 pi) / 2", t["halfLn2Pi"]) + one("pairEuler", "Euler's constant", t["euler"])
    s += one("pairHalfRootPi", "sqrt(pi) / 2", t["rootPi"])
    s += one("pairInvRootPi", "1 / sqrt(pi)", t["invRootPi"]) + one("pairInvRoot2Pi", "1 / sqrt(2 pi)", t["invRoot2Pi"])
    s += one("pairInvRoot2", "1 / sqrt(2)", t["invRoot2"])
    s += pairs("oddParts", "1/3, 1/5, 1/7", t["odd"])
    s += pairs("lnSteps", "ln(j / 32) for j from 22 to 46", t["ln"])
    s += pairs("factorials", "1 / k! for k from 0 to 28", t["fact"])
    s += pairs("stirling", "B(2k) / (2k (2k - 1)) for k from 1", t["stir"])
    s += pairs("digammaTail", "B(2k) / (2k) for k from 1", t["psi"])
    s += pairs("lnGammaNear", "(-1)^k zeta(k) / k for k from 2", t["zeta"])
    s += rows("temmeRows", "Temme's c0 .. c7, in powers of eta", t["temme"])
    for name, about in [("Center", "erfInv(p) to |p| = 0.75, in 1 - p*p"),
            ("Near", "erfcInv(q) in sqrt(-ln q), to 2.5"), ("Middle", "from 2.5 to 7"), ("Far", "from 7 to 28"),
            ("Low", "exp(z*z) erfc(z) in 1/z**2, z to 1/0.35"), ("High", "the same, z from 1/0.35 to 30")]:
        e, p, q = t["inv"][name]
        s += floats("fit%sTop" % name, about + ",\nabove the line", p) + floats("fit%sBottom" % name, "the same, below the line", q)
    return s

if __name__ == "__main__":
    t = tables()
    if len(sys.argv) > 1: open(sys.argv[1], "w").write(source(t))
    else:
        for k, v in t["inv"].items(): print("%-8s largest relative error of the fit %.3g" % (k, v[0]))
