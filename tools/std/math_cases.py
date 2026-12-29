# math_cases.py <ref program> <out.sndl> <title> <fn>... : a test file for std/math
# from the answers of the reference program that tools/std/msun-ref/build.sh builds.
import sys, struct, random, subprocess, math
REF, out, title, fns = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4:]
random.seed(20261213)
def bits(x): return struct.unpack('<Q', struct.pack('<d', x))[0]
def fl(b): return struct.unpack('<d', struct.pack('<Q', b))[0]
inf = float('inf'); nan = float('nan')
special = [0.0, -0.0, 1.0, -1.0, 2.0, 0.5, -0.5, 10.0, 100.0, 1e-300, 5e-324, 1e-310,
  2.2250738585072014e-308, 1.7976931348623157e308, inf, -inf, nan, 1e22, 1e300, 3.0, 4.0, 8.0, 1024.0,
  0.1, 0.7, 0.9999999999999999, 1.0000000000000002, 1e-10, 1e-5, -1e-5, 709.0, 709.78, 710.0, -745.0, -745.2, -746.0,
  3.141592653589793, 1.5707963267948966, 0.7853981633974483, 2.356194490192345, 6.283185307179586, 1e5, 1e10, -1e10,
  0.3, 0.35, 0.6, 20.0, 22.0, 23.0, -20.0, 40.0, 0.46875, 0.4375, 0.6875, 1.1875, 2.4375, 0.67434, 1e-9, 1e-200]
def rnd(lo, hi): return random.uniform(lo, hi)
# the high words where the C code of a function changes branch, and a range
edges = {
  "expm1": ([0x4043687A, 0x40862E42, 0x3fd62e42, 0x3fd62e43, 0x3FF0A2B2, 0x3c900000, 0x7ff00000], -60, 720),
  "log1p": ([0x3FDA827A, 0x3ff00000, 0x3e200000, 0x3c900000, 0x3fd2bec4, 0x3fd2bec5, 0x43400000, 0x7ff00000], -1, 20),
  "asinh": ([0x7ff00000, 0x3e300000, 0x41b00000, 0x41b00001, 0x40000000, 0x40000001], -5, 5),
  "acosh": ([0x3ff00000, 0x41b00000, 0x40000000, 0x40000001, 0x7ff00000], 1, 4),
  "atanh": ([0x3ff00000, 0x3e300000, 0x3fe00000, 0x7ff00000], -1, 1),
  "exp2": ([0x40900000, 0x7ff00000, 0x3c900000], -1080, 1030)}
def at_edges(fn):
    highs, lo, hi = edges[fn]
    xs = [s * fl((h << 32) + d) for h in highs for d in (-1, 0, 1) for s in (1.0, -1.0)]
    if fn == "exp2":
        xs += [-1021.0, -1021.6, -1022.0, -1022.5, -1023.0, -1050.3, -1074.0, -1074.4, -1074.6, -1075.0, 1023.0, 1023.4, 1023.6]
        xs += [k / 256 + d for k in (-129, -128, -127, 0, 1, 127, 128) for d in (0.0, 1 / 512, -1e-9)]
    if fn == "expm1":
        xs += [k * 0.6931471805599453 + d for k in (-2, 2, 19, 20, 56, 57, 1023) for d in (0.0, 0.3)]
        xs += [-0.6, -0.8, 0.5, 0.9, 709.5, 709.782712893384, 709.7827128933841]
    if fn == "log1p":
        xs += [2.0 ** k - 1.0 for k in (1, 2, 20, 53)] + [2.0 ** 52, 2.0 ** 53, 2.0 ** 60, -0.9999999999999999, 1e-7, 3.0000001]
    return xs + [rnd(lo, hi) for _ in range(40)]
def one(fn):
    xs = list(special)
    if fn in ('sinh','cosh','tanh'): xs += [710.4, 710.47, 710.4758, 710.48, -710.47, 21.99, 22.01, 36.7, 36.9, 37.5, 39.0, -38.0, 0.34, 0.345, 1e-17, 1e-8] + [rnd(700, 711) for _ in range(6)] + [rnd(-2,2) for _ in range(10)]
    xs += [rnd(-1, 1) for _ in range(12)] + [rnd(-40, 40) for _ in range(12)]
    xs += [rnd(0, 1e6) for _ in range(6)] + [fl(random.getrandbits(64)) for _ in range(14)]
    xs += [2.0 ** random.randint(-1070, 1020) * rnd(1, 2) for _ in range(8)]
    if fn in edges: xs += at_edges(fn)
    return [(x, 0.0) for x in xs]
def two(fn):
    base = [0.0, -0.0, 1.0, -1.0, 2.0, 0.5, inf, -inf, nan, 3.0, -3.0, 1e300, 1e-300, 5e-324, 10.0, -2.0, 0.1]
    ps = [(a, b) for a in base for b in base]
    ps += [(rnd(-10, 10), rnd(-10, 10)) for _ in range(30)]
    ps += [(rnd(0, 100), rnd(-50, 50)) for _ in range(30)]
    ps += [(2.0 ** random.randint(-1070, 1020) * rnd(1, 2), 2.0 ** random.randint(-1070, 1020) * rnd(1, 2)) for _ in range(20)]
    return ps
binary = {"hypot", "atan2", "pow"}
# math.special: the high words where a branch of the C begins
edges = {
  "erf": [0x00800000, 0x3e300000, 0x3feb0000, 0x3ff40000, 0x4006db6e, 0x40180000],
  "erfc": [0x3c700000, 0x3fd00000, 0x3feb0000, 0x3ff40000, 0x4006db6d, 0x40180000, 0x403c0000],
  "lnGamma": [0x3c700000, 0x3fcda661, 0x3fe76944, 0x3feccccd, 0x3ff00000, 0x3ff3b4c4, 0x3ffbb4c3, 0x40000000,
    0x40080000, 0x40100000, 0x40140000, 0x40180000, 0x401c0000, 0x40200000, 0x43200000, 0x43300000, 0x43700000],
  "gamma": [0x3c700000, 0x3fb10000, 0x3ff10eb8, 0x40000000, 0x40100000, 0x40180000, 0x406574fa, 0x40654000, 0x4067c000],
  "besselJ0": [0x3e400000, 0x3f200000, 0x3ff00000, 0x40000000, 0x4006db6d, 0x40122e8b, 0x40200000, 0x48000001, 0x7fe00000],
}
edges["gammaSign"] = edges["lnGamma"]
for name in ("besselJ1", "besselY0", "besselY1"): edges[name] = edges["besselJ0"] + [0x3e400001, 0x3c900001]
def around(high): return [fl((high << 32) - 1), fl(high << 32), fl((high << 32) + 1)]
def unary(fn):
    if fn not in edges: return one(fn)
    xs = [x for x, _ in one(fn)]
    for high in edges[fn]: xs += [v for x in around(high) for v in (x, -x)]
    if fn in ("erf", "erfc"): xs += [rnd(-7, 7) for _ in range(30)] + [rnd(6, 29) for _ in range(20)] + [26.5, 26.6, 27.2, 27.3]
    elif "amma" in fn:
        xs += [float(-n) for n in range(2, 12)] + [-n + d for n in (1, 2, 5, 20, 100, 150) for d in (1e-9, -1e-9, 0.25, -0.25, 0.5)]
        xs += [1 + 0.46163214496836236 - 0.3955078125, 171.6243769563027, 171.62437695630274, 171.62, 171.63, 172.0]
        xs += [-170.0, -171.0, -170.5, -175.5, -177.5, -177.78, -178.0001, -184.0, -185.3, -190.0, -190.5, -1e6 - 0.5, -4503599627370495.5]
        xs += [math.nextafter(-n, 0.0) for n in (1.0, 2.0, 3.0, 40.0, 171.0)] + [math.nextafter(-n, -inf) for n in (1.0, 2.0, 3.0, 40.0, 171.0)]
        xs += [rnd(-6, 8) for _ in range(40)] + [rnd(6, 172) for _ in range(20)] + [rnd(-190, 0) for _ in range(30)]
    else:
        xs += [rnd(0, 9) for _ in range(30)] + [rnd(0, 300) for _ in range(20)] + [10.0 ** rnd(2, 300) for _ in range(15)]
        xs += [2.404825557695773, 3.8317059702075125, 0.8935769662791675, 2.197141326031017, 1e15, 1e100]
    return [(x, 0.0) for x in xs]
def order(fn):
    ps = [(n, x) for n in (0, 1, -1, 2, -2, 3, -3, 33, 34, 200) for x in (0.0, -0.0, inf, -inf, nan, 1.0, -1.0, 1e-12)]
    ps += [(n, x) for n in range(-3, 61) for x in (rnd(0, 2), rnd(0, 80))]
    ps += [(n, x) for n in (2, 3, 4, 5, 60, 1000) for x in (*around(0x52d00000), 1e300, 1.7976931348623157e308, 1e80)]
    ps += [(n, x) for n in (2, 3, 7, 33, 34, 60) for x in (*around(0x3e100000), 1e-300, 5e-324)]
    ps += [(n, x) for n in (200, 1000, -1000, 1001, -1001) for x in (0.5, 30.0, 199.0, 200.0, 201.0, 700.0, 999.9, 1000.0, 1000.1, 5000.0, 1e6)]
    ps += [(random.randint(-3, 60), -rnd(0, 60)) for _ in range(20)]
    return ps
binary |= {"besselJ", "besselY"}
inp = []
for fn in fns:
    for a, b in (order(fn) if fn in ("besselJ", "besselY") else two(fn) if fn in binary else unary(fn)):
        a, b = float(a), float(b)
        inp.append("%s %s %s" % (fn, a.hex() if a == a and abs(a) != inf else repr(a), b.hex() if b == b and abs(b) != inf else repr(b)))
# the reference reads with strtod, which takes hex floats
res = subprocess.run([REF], input="\n".join(inp) + "\n", capture_output=True, text=True).stdout.split("\n")
lines = [l.split() for l in res if l.strip()]
assert len(lines) == len(inp), (len(lines), len(inp))
L = ["// std/math/tests/%s" % out.split("/")[-1], "// " + title, "// Each case gives the two words of the argument and of the", "// result that FreeBSD's msun gives for it.", "", "import std/math", ""]
L += ["fn f(high: Int, low: Int): Float =", "  floatFromBits((high.wrapU64 << 32) | low.wrapU64)", "",
      "fn same(x: Float, high: Int, low: Int): Bool =", "  if x.isNaN then return f(high, low).isNaN", "  x.bits == f(high, low).bits", ""]
specials = set(edges) | {"besselJ", "besselY"}
if fns[0] in specials:
    L[0] = L[0].replace("// std/math/", "// ext/math/")
    L[5:5] = ["import ext/math.special as special", ""]
def w(x): b = bits(x); return "0x%08x, 0x%08x" % (b >> 32, b & 0xffffffff)
k = 0
for fn in fns:
    mine = []
    while k < len(lines) and inp[k].split()[0] == fn:
        name, a, b = inp[k].split(); a = float.fromhex(a) if 'x' in a else float(a); b = float.fromhex(b) if 'x' in b else float(b)
        r = int(lines[k][-1], 16)
        mine.append((a, b, r)); k += 1
    sq = ("special." if fn in specials else "math.") + fn
    for c in range(0, len(mine), 20):
        L.append('test "%s, cases %d to %d" {' % (fn, c + 1, min(c + 20, len(mine))))
        for a, b, r in mine[c:c + 20]:
            if fn == "gammaSign":
                L.append("  assert %s(f(%s)) == %d" % (sq, w(a), fl(r)))
                continue
            if fn in ("besselJ", "besselY"):
                L.append("  assert same(%s(%d, f(%s))," % (sq, a, w(b)))
                L.append("              0x%08x, 0x%08x)" % (r >> 32, r & 0xffffffff))
                continue
            arg = "f(%s)" % w(a) + (", f(%s)" % w(b) if fn in binary else "")
            if fn in binary:
                a1, a2 = arg.split("), ")
                L.append("  assert same(%s(%s)," % (sq, a1))
                L.append("                         %s)," % a2)
            else:
                L.append("  assert same(%s(%s)," % (sq, arg))
            L.append("              0x%08x, 0x%08x)" % (r >> 32, r & 0xffffffff))
        L.append("}"); L.append("")
open(out, "w").write("\n".join(L))
print(len(inp), "cases")
