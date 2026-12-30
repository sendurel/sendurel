# special_ulps.py [samples] [row...]: the largest and the mean error of beta, lnBeta,
# digamma, erfInv, erfcInv and the incomplete functions of math.special, in units of
# the last place of the true value.
#
#   SNDL=out/p9/sndl python3 tools/ext/special_ulps.py 20000
#
# It builds tools/ext/special_values.sndl with the tool named by SNDL, gives it random
# arguments, and compares with mpmath at 60 digits and more. The true values of the
# incomplete functions are other formulas than the ones in Sendurel: sums of positive terms
# in whole numbers of 400 bits, and Legendre's fraction for Q. Every 50th sample is
# computed again with 25 digits more, and mpmath's own function is asked for every
# 400th; the script stops if two of them differ. Needs `pip install mpmath`; gmpy2
# makes it faster. It uses every processor and takes some minutes for 20000.
import sys, os, math, random, struct, subprocess, tempfile, time
from multiprocessing import Pool
import mpmath as mp
from mpmath import mpf
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
TOOL = os.path.abspath(os.environ.get("SNDL", ROOT + "/out/p9/sndl"))
DPS = 60
mp.mp.dps = DPS

def extra(*v):   # digits that arguments far from 1 cost
    return sum(int(abs(mp.log10(mpf(x)))) for x in v if x > 0)
def lng(x): return mp.loggamma(x)
def t_lnbeta(a, b):
    with mp.workdps(mp.mp.dps + 2 * extra(a, b)):
        a = mpf(a); b = mpf(b); return (lng(a) + lng(b) - lng(a + b),)
def t_beta(a, b):
    with mp.workdps(mp.mp.dps + 2 * extra(a, b)): return (mp.exp(t_lnbeta(a, b)[0]),)
def t_digamma(x):
    if x < 0 and x == math.floor(x): return (mpf(0),)   # a pole, not counted
    with mp.workdps(mp.mp.dps + 20): return (mp.digamma(mpf(x)),)
def t_erfcinv(q):   # Newton on erfc, from the result of a short bisection in floats
    q = mpf(q)
    if q > 1: return (-t_erfcinv(2 - q)[0],)
    lo, hi = 0.0, 28.0
    for _ in range(60):
        m = (lo + hi) / 2
        if mp.erfc(m) > q: lo = m
        else: hi = m
    y = mpf(lo)
    for _ in range(4):
        e = mp.erfc(y); y += mp.log(e / q) * e * mp.sqrt(mp.pi) / 2 * mp.exp(y * y)
    return (y,)
def t_erfinv(p):
    p = mpf(p)
    if abs(p) > 0.5:
        with mp.workdps(mp.mp.dps + 20): y = t_erfcinv(1 - abs(p))[0]
        return (y if p > 0 else -y,)
    return (mp.erfinv(p),)
def fixed(v, bits): return int(mp.floor(mp.ldexp(v, bits)))
def bits(): return int(mp.mp.prec) + 40
def positive(top, below, x):
    # 1 + x(top+0)/(below+0) + ..., the ratio of two terms x (top + n) / (below + n);
    # with top None it is x / (below + n)
    B = bits(); X = fixed(x, B); C = fixed(below, B); one = 1 << B
    t = one; s = one
    if top is None:
        X <<= B
        while t:
            t = t * X // C >> B; s += t; C += one
    else:
        T = fixed(top, B)
        while t:
            t = (t * X >> B) * T // C; s += t; C += one; T += one
    return mp.ldexp(mpf(s), -B)
def t_gamma(a, x):
    with mp.workdps(mp.mp.dps + extra(a, x)):
        a = mpf(a); x = mpf(x)
        L = a * mp.log(x) - x - lng(a + 1)
        if x < a + 1 or x < 5:
            P = mp.exp(L) * positive(None, a + 1, x)
            return P, 1 - P
        eps = mpf(10) ** (-mp.mp.dps - 3)
        b = x + 1 - a; c = mpf(10) ** 500; g = 1 / b; h = g; i = 0
        while True:
            i += 1; an = -i * (i - a); b += 2; g = 1 / (an * g + b); c = b + an / c; de = g * c; h *= de
            if abs(de - 1) < eps: break
        Q = mp.exp(L) * a * h
        return 1 - Q, Q
def by_powers(a, b, x):  # I_x(a, b) for a small x, DLMF 8.17.7
    eps = mpf(10) ** (-mp.mp.dps - 3)
    t = mpf(1); s = t; n = 0
    while True:
        n += 1; t *= (n - b) * x / n; u = a * t / (a + n); s += u
        if abs(u) < eps * abs(s) or t == 0: break
    return mp.exp(a * mp.log(x) - (lng(a + 1) + lng(b) - lng(a + b))) * s
def by_terms(a, b, x, y):  # DLMF 8.17.8, every term positive
    L = a * mp.log(x) + b * mp.log(y) - (lng(a + 1) + lng(b) - lng(a + b))
    return mp.exp(L) * positive(a + b, a + 1, x)
def t_betainc(a, b, x):
    with mp.workdps(mp.mp.dps + extra(a, b, x) + extra(1 - mpf(x)) + 10):
        a = mpf(a); b = mpf(b); x = mpf(x); y = 1 - x
        if y < mpf(1) / 50 and a * y < 20:
            q = by_powers(b, a, y); return 1 - q, q
        if x < mpf(1) / 50 and b * x < 20:
            p = by_powers(a, b, x); return p, 1 - p
        if x * (a + b) < a:
            p = by_terms(a, b, x, y); return p, 1 - p
        q = by_terms(b, a, y, x); return 1 - q, q
# mpmath's own functions, for the check of the checker
OWN = {
  "beta": lambda a, b: (mp.beta(a, b),),
  "gammaInc": lambda a, x: (mp.gammainc(a, 0, x, regularized=True), mp.gammainc(a, x, regularized=True)),
  "betaInc": lambda a, b, x: (mp.betainc(a, b, 0, x, regularized=True), mp.betainc(a, b, x, 1, regularized=True)),
}
TRUE = {"beta": t_beta, "lnBeta": t_lnbeta, "digamma": t_digamma, "erfInv": t_erfinv, "erfcInv": t_erfcinv,
        "gammaInc": t_gamma, "betaInc": t_betainc}

def lu(lo, hi): return 2.0 ** random.uniform(lo, hi)
def u(lo, hi): return random.uniform(lo, hi)
def off(): return random.gauss(0, 1) * random.choice([0.3, 1, 4, 10])
def near_gamma(lo, hi):   # x within some deviations of a
    a = lu(lo, hi); return a, max(a + off() * math.sqrt(a), a * 1e-3)
def near_beta(lo, hi):
    a = lu(lo, hi); b = lu(lo, hi); m = a / (a + b)
    return a, b, min(max(m + off() * math.sqrt(m * (1 - m) / (a + b)), m * 1e-3), 1 - (1 - m) * 1e-3)
def any_x(): return random.choice([random.random(), lu(-60, 0), 1 - lu(-50, 0)])
ROWS = [   # name, function, what the arguments are, generator, share of the samples
  ("beta", "a and b from 2**-60 to 2**9", lambda: (lu(-60, 9), lu(-60, 9)), 1),
  ("beta", "a from 2**-1000 to 2**1000, b from 2**-10 to 1", lambda: (lu(-1000, 1000), lu(-10, 0)), 1),
  ("lnBeta", "a and b from 2**-60 to 2**60", lambda: (lu(-60, 60), lu(-60, 60)), 1),
  ("lnBeta", "a and b from 1/4 to 4, zeros inside", lambda: (lu(-2, 2), lu(-2, 2)), 1),
  ("lnBeta", "1 + s and 1 - s, s from 2**-30 to 2**-8", lambda: (lambda s: (1 + s, 1 - s))(lu(-30, -8)), 0.1),
  ("digamma", "2**-60 to 2**70", lambda: (lu(-60, 70),), 1),
  ("digamma", "1.45 to 1.47, round the zero", lambda: (u(1.45, 1.47),), 1),
  ("digamma", "the zeros 1.46163.. and -0.50408.., 2**20 floats about", lambda: (random.choice([1.4616321449683622, -0.5040830082644554])
      + random.randint(-2 ** 20, 2 ** 20) * 2.0 ** -52,), 0.1),
  ("digamma", "-40 to 0", lambda: (-u(0, 40),), 1),
  ("digamma", "-2**45 to -2**-60", lambda: (-lu(-60, 45),), 1),
  ("erfInv", "-1 to 1", lambda: (u(-1, 1),), 1),
  ("erfInv", "2**-1000 to 1", lambda: (random.choice([lu(-1000, 0), lu(-20, 0)]),), 1),
  ("erfInv", "1 - 2**-50 to 1/2", lambda: (1 - lu(-50, -1),), 1),
  ("erfcInv", "2**-1074 to 2**-2", lambda: (random.choice([lu(-1074, -2), lu(-40, -2)]),), 1),
  ("erfcInv", "0 to 2", lambda: (u(0, 2),), 1),
  ("gammaInc", "a and x from 2**-10 to 2**8", lambda: (lu(-10, 8), lu(-10, 8)), 1),
  ("gammaInc", "a and x from 2**-200 to 2**4", lambda: (lu(-200, 4), lu(-200, 4)), 1),
  ("gammaInc", "a from 1/8 to 199, x near a", lambda: near_gamma(-3, 7.636), 1),
  ("gammaInc", "a from 200 to 1e5, x near a", lambda: near_gamma(7.645, 16.61), 1),
  ("gammaInc", "a from 200 to 2000, x from a/2 to 3a/2", lambda: (lambda a: (a, a * u(0.5, 1.5)))(lu(7.645, 11)), 1),
  ("gammaInc", "a from 1e5 to 1e9, x near a", lambda: near_gamma(16.61, 29.9), 0.05),
  ("betaInc", "a and b from 1e-3 to 32, any x", lambda: (lu(-10, 5), lu(-10, 5), any_x()), 1),
  ("betaInc", "a and b from 2**-60 to 32, any x", lambda: (lu(-60, 5), lu(-60, 5), any_x()), 1),
  ("betaInc", "a and b from 8 to 1e4, x near the mean", lambda: near_beta(3, 13.29), 1),
  ("betaInc", "a from 1e-3 to 1, b to 1e4, any x", lambda: (lambda a, b, x: (a, b, x) if random.random() < 0.5 else (b, a, x))(lu(-10, 0), lu(0, 13.29), any_x()), 1),
  ("betaInc", "a and b from 1e4 to 1e7, x near the mean", lambda: near_beta(13.29, 23.25), 0.05),
  ("betaInc", "a and b from 1e10 to 1e11, x near the mean", lambda: near_beta(33.22, 36.54), 0.002),
]
def ulp(t):
    t = abs(t)
    return mpf(2) ** (max(int(mp.floor(mp.log(t, 2))), -1022) - 52) if t else mpf(2) ** -1074
def close(a, b, digits):
    return all(abs(p - q) <= abs(p) * mpf(10) ** -digits for p, q in zip(a, b))
def one(job):
    i, name, args, got = job
    t = TRUE[name](*args)
    if i % 50 == 0:
        with mp.workdps(DPS + 25): again = TRUE[name](*args)
        if not close(again, t, 30): return "two precisions differ at %s %r" % (name, args)
    if i % 400 == 0 and name in OWN and max(args) < 1000 and min(args) > 1e-10 and min(t) > 1e-20:
        with mp.workdps(DPS + 40): own = OWN[name](*[mpf(v) for v in args])
        if not close(own, t, 30): return "mpmath's function differs at %s %r" % (name, args)
    out = []
    for y, v in zip(got, t):
        if v == 0 or abs(v) > mpf(1.7976931348623157e308) or abs(v) < mpf(2) ** -1074: out.append(None)
        elif y != y or abs(y) == math.inf: out.append((1e99, 1e99, 0))
        else: out.append((float(abs(mpf(y) - v) / ulp(v)), float(abs(mpf(y) - v)), float(abs(v))))
    return out
def build(folder):
    os.makedirs(folder + "/src")
    open(folder + "/package.toml", "w").write(
        '[package]\nname = "ext/values"\nversion = "0.1.0"\nkind = "app"\n\n[dependencies]\n"ext/math" = "0.1"\n')
    text = open(ROOT + "/tools/ext/special_values.sndl").read()
    open(folder + "/src/main.sndl", "w").write(text)
    env = dict(os.environ, SNDL_HOME=os.environ.get("SNDL_HOME", ROOT))
    subprocess.run([TOOL, "build", "--release", "-o", folder + "/values", folder], check=True, env=env, stdout=subprocess.DEVNULL)
    return folder + "/values"
def word(x): return "%016x" % struct.unpack("<Q", struct.pack("<d", x))[0]
def ask(program, name, args):
    lines = "".join(" ".join([name] + [word(v) for v in a]) + "\n" for a in args)
    out = subprocess.run([program], input=lines, capture_output=True, text=True, check=True).stdout.split("\n")
    got = [[struct.unpack("<d", struct.pack("<Q", int(w)))[0] for w in l.split()] for l in out if l]
    assert len(got) == len(args), name
    return got
def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 20000
    wanted = sys.argv[2:]
    pairs = {"gammaInc": ("gammaP", "gammaQ"), "betaInc": ("betaInc", "betaIncUpper")}
    print("%-13s %-54s %7s %7s %7s %6s %8s  worst arguments" % ("function", "arguments", "samples", "max", "mean", "over 1", "absolute"))
    with tempfile.TemporaryDirectory() as folder, Pool() as pool:
        program = build(folder + "/values")
        for name, what, make, share in ROWS:
            if wanted and name not in wanted: continue
            random.seed(20261224)
            args = [make() for _ in range(max(1, int(n * share)))]
            got = ask(program, name, args)
            res = pool.map(one, [(i, name, a, y) for i, (a, y) in enumerate(zip(args, got))], 20)
            for r in res:
                if isinstance(r, str): sys.exit(r)
            for k, fn in enumerate(pairs.get(name, (name,))):
                es = [(r[k][0], a) for r, a in zip(res, args) if r[k]]
                top, at = max(es)
                print("%-13s %-54s %7d %7.4g %7.4g %6d %8.2g  %s" % (fn, what, len(es), top, sum(e for e, _ in es) / len(es),
                      sum(e > 1 for e, _ in es), max(r[k][1] for r in res if r[k]), " ".join(repr(v) for v in at)), flush=True)
if __name__ == "__main__": main()
