# special_cases.py: writes ext/math/tests/special_more.sndl, points of beta, lnBeta,
# digamma, erfInv, erfcInv and the incomplete functions with the Float nearest to the
# true value, from mpmath by the formulas of special_ulps.py. A result that is one
# unit off is written with `near`; the script stops at one that is further off.
#
#   python3 tools/ext/special_cases.py
import sys, os, math, random, subprocess, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import special_ulps as S
random.seed(20261225)
up = lambda x: math.nextafter(x, math.inf)
down = lambda x: math.nextafter(x, -math.inf)
def sides(x): return [down(x), x, up(x)]
R = lambda lo, hi: float("%.6g" % (2.0 ** random.uniform(lo, hi)))
CASES = {
  "beta": [(1.0, 1.0), (0.5, 0.5), (2.0, 3.0), (1.0, 7.0), (1e-20, 1e-20), (1e5, 1e-20), (1e-300, 2.0), (1e300, 0.5),
           (300.0, 300.0), (1e300, 1e-300), (520.0, 510.0)] + [(a, 0.7) for a in sides(16.0)] + [(20.0, b) for b in sides(16.0)]
           + [(R(-10, 7), R(-10, 7)) for _ in range(12)],
  "lnBeta": [(1.0, 3.0), (1e5, 2e5), (5e-324, 5e-324), (1e300, 1e299), (1e300, 0.5), (1e280, 1e220), (1.5, 0.63),
             (1e15, 1e-5), (1e15, 1e15)] + [(a, 5.5) for a in sides(2.0 ** 900)] + [(R(-40, 60), R(-40, 60)) for _ in range(14)],
  "digamma": [(x,) for x in [1.0, 0.5, 2.0, 1.46, 1e-10, -1e-10,
              1e-300, -1e-300, 5.6e-309, -0.5, -0.504, -1.5735, -2.75, -20.25, -1000.3, -4503599627370495.5,
              -2251799813685247.75, 1e10, 1e18, 1e19, 1e308] + sides(16.0) + sides(2.0 ** -60) + sides(-3.0)[::2] + [R(-20, 20) for _ in range(6)]
              + [-R(-10, 10) for _ in range(6)]],
  "erfInv": [(x,) for x in [0.5, -0.5, 0.1, 1e-10, 1e-300, 1e-310, 5e-324, 0.9, 0.99, 0.999999, down(1.0), up(-1.0)]
             + sides(0.75) + [random.uniform(-1, 1) for _ in range(10)]],
  "erfcInv": [(x,) for x in [1.0, 0.5, 1.5, 0.1, 1e-10, 1e-20, 1e-100, 1e-300, 1e-310, 5e-324, down(1.0), up(1.0), 1.9, down(2.0)]
              + sides(0.25) + sides(1.75) + sides(math.exp(-6.25))[::2] + sides(math.exp(-49.0))[::2] + [random.uniform(0, 2) for _ in range(6)]],
  "gammaInc": [(1.0, 1.0), (0.5, 0.25), (2.5, 1.5), (2.5, 7.0), (3.0, 100.0), (1.0, 700.0), (1e-3, 1e-3), (1e-3, 5.0), (1e-20, 1.0),
               (1e-20, 1e-30), (1e-300, 2.0), (1e-300, 20.0), (0.01, 1e-300), (150.0, 150.0), (150.0, 120.0), (150.0, 200.0),
               (200.0, 100.0), (1000.0, 500.0), (1000.0, 1400.0), (1e5, 1e5), (1e5, 99000.0), (1e5, 101500.0), (1e8, 1.0001e8),
               (20.0, 1e-15), (30.0, 1e-9)]
               + [(2.0, x) for x in sides(4.0)] + [(7.5, x) for x in sides(7.5)] + [(a, 190.0) for a in sides(200.0)[:2]]
               + [(a, 17.0) for a in sides(16.0)[:2]] + [(500.0, x) for x in [349.99, 350.01, 649.99, 650.01]],
  "betaInc": [(1.0, 1.0, 0.25), (2.0, 3.0, 0.5), (0.5, 0.5, 0.1), (1e-3, 1e-3, 0.5), (1e-3, 1e4, 1e-6), (1e4, 1e-3, 0.9999), (1e4, 1e4, 0.49),
              (1e4, 1e4, 0.5), (1e4, 2e4, 0.35), (50.0, 0.5, 0.999), (0.5, 50.0, 0.001), (1e-15, 2.0, 0.25), (2.0, 1e-15, 0.75), (1e-80, 3e-80, 0.5),
              (1e-300, 1e-290, 0.125), (20.0, 20.0, 1e-10), (20.0, 20.0, 1.0 - 2.0 ** -40), (3.0, 1e9, 2e-9), (1e6, 2e6, 0.3335), (2.0, 1e300, 1.5e-300),
              (15.0, 16.0, 0.4), (16.0, 15.0, 0.4), (16.0, 16.0, 0.4), (100.0, 5.0, 0.9), (1e10, 1e10, 0.50001), (1e10, 3e10, 0.24999), (5.0, 5.0, 1e-60)],
}
TITLES = {"gammaInc": ("gammaP", "gammaQ"), "betaInc": ("betaInc", "betaIncUpper")}
HEAD = """// ext/math/tests/special_more.sndl
// beta, lnBeta, digamma, erfInv, erfcInv and the
// incomplete functions of math.special at points
// where the true value is known. Written by
// tools/ext/special_cases.py: each number is the Float
// nearest to what mpmath gives at 60 digits.

import ext/math.special as special
import std/math

// the Float beside the nearest one at most
fn near(x: Float, want: Float): Bool =
  x == want or x == math.nextUp(want)
    or x == math.nextDown(want)
"""
def lit(x):
    s = repr(x)
    if "e" in s and "." not in s.split("e")[0]: s = s.replace("e", ".0e")
    return s.replace("e+", "e")
def main():
    out = HEAD
    with tempfile.TemporaryDirectory() as folder:
        program = S.build(folder + "/values")
        for name, cases in CASES.items():
            got = S.ask(program, name, cases)
            for k, fn in enumerate(TITLES.get(name, (name,))):
                lines = []
                for args, y in zip(cases, got):
                    t = float(S.TRUE[name](*args)[k])
                    call = "special.%s(%s)" % (fn, ", ".join(lit(a) for a in args))
                    if y[k] == t: line = "  assert %s\n    == %s\n" % (call, lit(t))
                    elif y[k] in (math.nextafter(t, 9), math.nextafter(t, -9)) or abs(y[k] - t) <= math.ulp(t):
                        line = "  assert near(%s,\n              %s)\n" % (call, lit(t)); print("one unit:", call)
                    else: sys.exit("%s gives %r, not %r" % (call, y[k], t))
                    lines.append(line)
                for i in range(0, len(lines), 20):
                    out += '\ntest "%s at known points, %d" {\n%s}\n' % (fn, i // 20 + 1, "".join(lines[i:i + 20]))
    path = S.ROOT + "/ext/math/tests/special_more.sndl"
    open(path, "w").write(out)
    subprocess.run([S.TOOL, "fmt", path], check=True)
main()
