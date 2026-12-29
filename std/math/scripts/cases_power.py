# cases_power.py <ref program> <out.sndl>: a test file for `x ** y` of two
# floats, from the answers of the reference program that
# tools/std/msun-ref/build.sh builds (FreeBSD's e_pow.c).
import sys, struct, random, subprocess
REF, out = sys.argv[1], sys.argv[2]
random.seed(20261224)
inf = float('inf'); nan = float('nan')
def bits(x): return struct.unpack('<Q', struct.pack('<d', x))[0]
def fl(b): return struct.unpack('<d', struct.pack('<Q', b))[0]
def rnd(lo, hi): return random.uniform(lo, hi)
base = [0.0, -0.0, 1.0, -1.0, 2.0, 0.5, inf, -inf, nan, 3.0, -3.0, 1e300, 1e-300, 5e-324, 10.0, -2.0, 0.1,
        1.5, -0.5, 2.5, 1e22, 0.9999999999999999, 1.0000000000000002, 4503599627370497.0, 9007199254740993.0, 2.0 ** 70]
ps = [(a, b) for a in base for b in base]
ps += [(rnd(0, 10), rnd(-10, 10)) for _ in range(300)]
ps += [(rnd(-10, 0), float(random.randint(-40, 40))) for _ in range(60)]
ps += [(rnd(0, 100), rnd(-300, 300)) for _ in range(200)]
ps += [(2.0 ** random.randint(-1070, 1020) * rnd(1, 2), rnd(-2, 2)) for _ in range(200)]
# results in the subnormal range, and at the two ends
ps += [(2.0, rnd(-1076, -1020)) for _ in range(100)] + [(10.0, rnd(-325, -306)) for _ in range(60)]
ps += [(2.0, rnd(1023, 1025)) for _ in range(30)] + [(rnd(1.1, 3), rnd(600, 8000)) for _ in range(40)]
# a base near one with a huge exponent
ps += [(1.0 + rnd(-1, 1) * 2.0 ** -random.randint(21, 50), rnd(-1, 1) * 2.0 ** random.randint(31, 62)) for _ in range(120)]
# the square root, of normal and subnormal numbers
ps += [(2.0 ** random.randint(-1074, 1023) * rnd(1, 2), 0.5) for _ in range(200)]
ps += [(fl(random.getrandbits(52)), 0.5) for _ in range(60)] + [(float(k * k), 0.5) for k in range(1, 40)]
ps += [(fl(random.getrandbits(64)), fl(random.getrandbits(64))) for _ in range(100)]
def h(x): return x.hex() if x == x and abs(x) != inf else repr(x)
inp = ["pow %s %s" % (h(a), h(b)) for a, b in ps]
res = subprocess.run([REF], input="\n".join(inp) + "\n", capture_output=True, text=True).stdout.split("\n")
rs = [int(l.split()[-1], 16) for l in res if l.strip()]
assert len(rs) == len(ps)
def w(x): b = bits(x); return "0x%08x, 0x%08x" % (b >> 32, b & 0xffffffff)
L = ["// std/math/tests/floatpower.sndl", "// `x ** y` of two floats. Each case gives the two words of each argument",
     "// and of the result that FreeBSD's msun gives for it.", "",
     "fn f(high: Int, low: Int): Float =", "  floatFromBits((high.wrapU64 << 32) | low.wrapU64)", "",
     "fn same(x: Float, high: Int, low: Int): Bool =", "  if x.isNaN then return f(high, low).isNaN",
     "  x.bits == f(high, low).bits", ""]
for c in range(0, len(ps), 20):
    L.append('test "x ** y, cases %d to %d" {' % (c + 1, min(c + 20, len(ps))))
    for (a, b), r in zip(ps[c:c + 20], rs[c:c + 20]):
        L.append("  assert same(f(%s) ** f(%s)," % (w(a), w(b)))
        L.append("              0x%08x, 0x%08x)" % (r >> 32, r & 0xffffffff))
    L.append("}"); L.append("")
open(out, "w").write("\n".join(L))
print(len(ps), "cases")
