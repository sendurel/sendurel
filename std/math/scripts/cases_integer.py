# cases_integer.py <tests folder>: writes number.sndl for std/math: the
# functions on integers against Python's integers. Whether a large number is
# prime comes from the strong test to the seven bases of Jim Sinclair, which
# are not the bases that isPrime uses.
import sys, random, math
out = sys.argv[1]
random.seed(20261224)
TOP = 2 ** 63 - 1
def strong(n, b):
    b %= n
    if b == 0: return True
    d, s = n - 1, 0
    while d % 2 == 0: d //= 2; s += 1
    x = pow(b, d, n)
    if x in (1, n - 1): return True
    for _ in range(s - 1):
        x = x * x % n
        if x == n - 1: return True
    return False
def prime(n):
    if n < 2: return False
    if n % 2 == 0: return n == 2
    return all(strong(n, b) for b in (2, 325, 9375, 28178, 450775, 9780504, 1795265022))
def small(n): return n > 1 and all(n % k for k in range(2, math.isqrt(n) + 1))
assert all(prime(n) == small(n) for n in range(20000))
def size(): return random.getrandbits(random.randint(1, 63))
def sized(): return random.choice((1, -1)) * size()

L = ["// std/math/tests/number.sndl",
     "// The functions on integers, against Python's. Each row has the arguments",
     "// and then the result.", "", "import std/math", "",
     "fn numbers(line: Str): List<Int> =",
     '  line.split(" ").toList.map(w =>',
     '    parseInt(w) orelse bug("{w} is no number"))', "",
     "// the rows for which ok is false",
     "fn wrong(rows: Str, ok: List<Int> -> Bool): List<Str> =",
     "  rows.lines.toList.filter(line => not ok(numbers(line)))", ""]
def group(name, rows, ok, n=150):
    rows = [" ".join(map(str, r)) for r in rows]
    rows = [r for r in rows if len(r) <= 80]
    fn = name.split()[0] + "Ok"
    L.extend(["fn %s(w: List<Int>): Bool =" % fn] + ["  " + o for o in ok] + [""])
    for c in range(0, len(rows), n):
        L.append('test "%s, cases %d to %d" {' % (name, c + 1, min(c + n, len(rows))))
        L.extend(['  let bad = wrong("""'] + rows[c:c + n] + ['""", %s)' % fn, "  assert bad == []", "}", ""])
    print(name, len(rows))

group("factorial", [(n, math.factorial(n)) for n in range(21)], ["math.factorial(w[0]) == w[1]"])

rows = [(n, k, math.comb(n, k)) for n in range(0, 13) for k in range(0, n + 1)]
for k in range(2, 34):          # the largest n whose result fits, for each k
    n = k
    step = 1 << 62
    while step:
        if math.comb(n + step, k) <= TOP: n += step
        step >>= 1
    rows += [(n, k, math.comb(n, k)), (n, n - k, math.comb(n, k)), (n - 1, k, math.comb(n - 1, k))]
rows += [(TOP, 1, TOP), (TOP, TOP - 1, TOP), (TOP, 0, 1), (TOP, TOP, 1), (5, 6, 0), (5, -1, 0), (0, 1, 0)]
while len(rows) < 300:
    n = random.randint(13, 5000); k = random.randint(0, n)
    if random.random() < .6: k = random.randint(0, 6)
    if math.comb(n, k) <= TOP: rows.append((n, k, math.comb(n, k)))
group("binomial", rows, ["math.binomial(w[0], w[1]) == w[2]"])

# strong pseudoprimes to the first bases: the smallest for each count of bases
psi = [2047, 1373653, 25326001, 3215031751, 2152302898747, 3474749660383, 341550071728321, 3825123056546413051]
first = [2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37]
for i, n in enumerate(psi):
    k = i + 1 if i < 7 else 9
    assert all(strong(n, b) for b in first[:k]) and not prime(n)
liars = []                      # p * q with q - 1 = 2 * (p - 1), near 2 ** 63
p = math.isqrt(TOP // 2)
while len(liars) < 40:
    p -= 1
    if p % 4 == 1 and prime(p) and prime(2 * p - 1) and strong(p * (2 * p - 1), 2): liars.append(p * (2 * p - 1))
carmichael = [561, 1105, 1729, 2465, 2821, 6601, 8911, 10585, 15841, 29341, 41041, 46657, 52633, 62745, 63973, 75361]
for k in [*range(10 ** 5, 11 * 10 ** 4), *range(190000, 192000)]:
    f = [6 * k + 1, 12 * k + 1, 18 * k + 1]     # all three prime: a Carmichael number
    if all(map(prime, f)): carmichael.append(f[0] * f[1] * f[2])
print(len(carmichael), "Carmichael numbers,", len(liars), "pseudoprimes to 2")
for n in carmichael:
    assert n <= TOP and not prime(n) and pow(2, n, n) == 2 % n
ns = psi + liars + carmichael + [TOP, TOP - 1, 9223372036854775783, 9223372036854775643, 2 ** 61 - 1, 2 ** 31 - 1, -7, -TOP - 1,
      0, 1, 2, 3, 4, 41 * 41, 41 * 43, 1669, 1681, 1693, 37 * 41, 3037000493 ** 2, 3037000493 * 3037000453, 4611686014132420609]
for c in (2 ** 31, 2 ** 32, 2 ** 53, 2 ** 62, TOP - 200, 3215031751, 341550071728321, 3825123056546413051):
    ns += [c + d for d in range(-15, 16)]
for _ in range(150): ns.append(size() | 1)
while len(ns) < 700:
    n = size() | 1
    if prime(n): ns.append(n)
ns = [n for n in ns if n <= TOP]
group("isPrime", [(n, int(n > 1 and prime(n))) for n in ns], ["math.isPrime(w[0]) == (w[1] == 1)"])

last = 9223372036854775783
assert prime(last) and not any(prime(n) for n in range(last + 1, TOP + 1))
rows = []
for n in [-5, 0, 1, 2, 3, 4, 7, 8, 24, 90, 114, 1328, 31398, 370262, 2010734, 20831324, last, last - 1, last - 30, 2 ** 31, 2 ** 32, 2 ** 62] + [min(size(), last) for _ in range(150)]:
    p = max(n, 2)
    while not prime(p): p += 1
    rows.append((n, p))
group("nextPrime", rows, ["math.nextPrime(w[0]) == w[1]"])

# gcdx of Julia (base/intfuncs.jl), on Python's integers
def gcdx(a, b):
    if a == 0 and b == 0: return 0, 0, 0
    if abs(b) == 1: return 1, 0, b
    if abs(a) == 1: return 1, a, 0
    s0, s1, t0, t1 = 1, 0, 0, 1
    while b:
        q = abs(a) // abs(b) * (1 if (a < 0) == (b < 0) else -1)
        a, b = b, a - q * b
        s0, s1, t0, t1 = s1, s0 - q * s1, t1, t0 - q * t1
    return (-a, -s0, -t0) if a < 0 else (a, s0, t0)
assert gcdx(12, 42) == (6, -3, 1) and gcdx(240, 46) == (2, -9, 47)
rows = [(a, b) for a in range(-7, 8) for b in range(-7, 8)]
rows += [(TOP, TOP - 1), (-TOP - 1, TOP), (-TOP - 1, -1), (-1, -TOP - 1), (-TOP - 1, 1), (-TOP - 1, 6), (6, -TOP - 1), (-TOP - 1, 3),
         (3, -TOP - 1), (7540113804746346429, 4660046610375530309), (12, 42), (240, 46), (TOP, 0), (0, -TOP)]
rows += [(sized(), sized()) for _ in range(150)]
for _ in range(100):
    g = random.getrandbits(20) + 1; rows.append((g * (sized() >> 21), g * (sized() >> 21)))
for a, b in rows:
    g, x, y = gcdx(a, b); assert a * x + b * y == g == math.gcd(a, b) and max(abs(x), abs(y)) <= TOP
group("gcdExtended", [(a, b) + gcdx(a, b) for a, b in rows], ["math.gcdExtended(w[0], w[1])", "  == (w[2], w[3], w[4])"])

rows = [(a, m) for m in range(1, 13) for a in range(-3, 13)] + [(3, TOP), (TOP - 1, TOP), (-TOP - 1, TOP), (2, TOP), (7, TOP)]
rows += [(sized(), size() + 1 if i % 2 else size() | 1) for i in range(200)]
rows = [(a, min(m, TOP)) for a, m in rows]
def inv(a, m):
    if m == 1: return 0
    return pow(a, -1, m) if math.gcd(a, m) == 1 else -1
group("invMod", [(a, m, inv(a, m)) for a, m in rows], ["let r = math.invMod(w[0], w[1]) orelse -1", "r == w[2]"])

rows = [(b, e, m) for m in (1, 2, 3, 4, 7, 8, TOP, TOP - 1, 2 ** 62, 2 ** 62 - 1, 2 ** 62 + 1, 2 ** 32, 2 ** 31, 2 ** 32 + 1)
        for b in (0, 1, 2, -1, m - 1, TOP) for e in (0, 1, 2, 3, TOP)]
rows += [(sized(), size(), size() + 1) for _ in range(200)] + [(sized(), size(), min(TOP, (1 << 62) + (size() >> 1))) for _ in range(180)]
def corrected(a, b, m):         # the product of powMod takes its last, rare correction
    B = 2 ** 64; s = 64 - m.bit_length(); d = m << s; p = (a << s) * b
    t = ((B * B - 1) // d - B) * (p >> 64) + p
    r = (p - ((t >> 64) + 1) * d) % B
    return ((r + d) % B if r > t % B else r) >= d
found = 0
while found < 60:               # in b * b ** 2, the last product of a cube
    m = 2 ** 62 + random.randrange(1, 1 << random.randint(1, 60))
    b = m - 1 - random.getrandbits(random.randint(0, 61))
    if corrected(b, b * b % m, m): rows.append((b, 3, m)); found += 1
group("powMod", [(b, e, m, pow(b, e, m)) for b, e, m in rows], ["math.powMod(w[0], w[1], w[2]) == w[3]"])

rows = [(n, int(n > 0 and n & (n - 1) == 0), 1 if n <= 1 else 1 << (n - 1).bit_length())
        for n in sorted({s * 2 ** k + d for k in range(63) for d in (-1, 0, 1) for s in (1, -1)} | {-TOP - 1, 0, 5}) if n <= 2 ** 62]
group("isPowerOfTwo and nextPowerOfTwo", rows, ["math.isPowerOfTwo(w[0]) == (w[1] == 1)", "  and math.nextPowerOfTwo(w[0]) == w[2]"])
assert max(map(len, L)) <= 80
open(out + "/number.sndl", "w").write("\n".join(L).rstrip("\n") + "\n")
