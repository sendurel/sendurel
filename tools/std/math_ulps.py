# math_ulps.py <ref program> [samples]: the largest error of each function of
# std/math, in units of the last place, against mpmath at 60 digits. It asks the
# reference program of tools/std/msun-ref/build.sh, whose bits the tests of
# std/math prove equal to the functions in Sendurel. Needs `pip install mpmath`.
import sys, math, random, struct, subprocess
import mpmath as mp
mp.mp.dps = 60
REF = sys.argv[1]; N = int(sys.argv[2]) if len(sys.argv) > 2 else 20000
random.seed(20261224)
def u(lo, hi): return lambda: random.uniform(lo, hi)
def logu(lo, hi):  # either sign, sizes spread over the exponents
    return lambda: random.choice([1, -1]) * 2.0 ** random.uniform(lo, hi)
def pos(lo, hi): return lambda: 2.0 ** random.uniform(lo, hi)
one = {
  "exp": (u(-700, 700), mp.exp), "expm1": (logu(-30, 9), mp.expm1), "exp2": (u(-1000, 1000), lambda x: mp.power(2, x)),
  "ln": (pos(-1000, 1000), mp.log), "log2": (pos(-1000, 1000), lambda x: mp.log(x, 2)),
  "log10": (pos(-1000, 1000), mp.log10), "log1p": (lambda: random.choice([u(-0.99, 5)(), logu(-40, 0)()]), mp.log1p),
  "sin": (logu(-10, 20), mp.sin), "cos": (logu(-10, 20), mp.cos), "tan": (logu(-10, 20), mp.tan),
  "asin": (u(-1, 1), mp.asin), "acos": (u(-1, 1), mp.acos), "atan": (logu(-20, 20), mp.atan),
  "sinh": (logu(-10, 9), mp.sinh), "cosh": (logu(-10, 9), mp.cosh), "tanh": (logu(-10, 5), mp.tanh),
  "asinh": (logu(-20, 100), mp.asinh), "acosh": (lambda: 1 + pos(-20, 100)(), mp.acosh), "atanh": (u(-1, 1), mp.atanh),
  "cbrt": (logu(-1000, 1000), lambda x: mp.sign(x) * mp.cbrt(abs(x))),
  "erf": (logu(-20, 3), mp.erf), "erfc": (lambda: random.choice([u(-5, 26)(), logu(-20, 0)()]), mp.erfc),
  "lnGamma": (lambda: random.choice([pos(-20, 60)(), u(-170, 0)()]), lambda x: mp.log(abs(mp.gamma(x)))),
  "gamma": (lambda: random.choice([u(0, 171)(), u(-170, 0)(), pos(-20, 0)()]), mp.gamma),
  "besselJ0": (logu(-5, 12), lambda x: mp.besselj(0, x)), "besselJ1": (logu(-5, 12), lambda x: mp.besselj(1, x)),
  "besselY0": (pos(-5, 12), lambda x: mp.bessely(0, x)), "besselY1": (pos(-5, 12), lambda x: mp.bessely(1, x)),
}
two = {
  "hypot": (logu(-500, 500), logu(-500, 500), mp.hypot), "atan2": (logu(-50, 50), logu(-50, 50), mp.atan2),
  "pow": (pos(-20, 20), u(-40, 40), mp.power),
}
slow = {"besselJ0", "besselJ1", "besselY0", "besselY1", "lnGamma", "gamma"}
def ulp(t):  # the unit of the last place of a double at the size of t
    t = abs(t)
    if t == 0: return mp.mpf(2) ** -1074
    e = int(mp.floor(mp.log(t, 2)))
    return mp.mpf(2) ** (max(e, -1022) - 52)
def ask(lines):
    r = subprocess.run([REF], input="\n".join(lines) + "\n", capture_output=True, text=True).stdout.split("\n")
    return [struct.unpack('<d', struct.pack('<Q', int(l.split()[-1], 16)))[0] for l in r if l.strip()]
print("%-10s %8s %9s %9s  worst argument" % ("function", "samples", "max ulp", "over 1"))
for name in list(one) + list(two):
    n = N // 8 if name in slow else N
    if name in one:
        g, f = one[name]; args = [(g(), 0.0) for _ in range(n)]
    else:
        g1, g2, f3 = two[name]; args = [(g1(), g2()) for _ in range(n)]
        f = None
    got = ask(["%s %s %s" % (name, a.hex(), b.hex()) for a, b in args])
    assert len(got) == len(args), name
    worst = 0; at = None; over = 0; used = 0
    for (a, b), y in zip(args, got):
        try: t = f(mp.mpf(a)) if f else f3(mp.mpf(a), mp.mpf(b))
        except Exception: continue
        if not mp.isfinite(t) or y != y or abs(y) == math.inf: continue
        if abs(t) > mp.mpf(1.7976931348623157e308) or abs(t) < mp.mpf(2) ** -1022: continue
        e = abs(mp.mpf(y) - t) / ulp(t); used += 1
        if e > 1: over += 1
        if e > worst: worst, at = e, (a, b)
    print("%-10s %8d %9.3f %9d  %s" % (name, used, float(worst), over, at[0].hex() + ("" if name in one else " " + at[1].hex())))
