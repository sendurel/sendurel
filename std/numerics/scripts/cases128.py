#!/usr/bin/env python3
# std/numerics/scripts/cases128.py
# Writes std/numerics/tests/u128.sndl and i128.sndl:
# the operators and functions of `U128` and `I128` on
# numbers at the ends, around the words, and at random,
# with the results of Python's integers. Run from the
# root. The numbers are the same on every run.
import random
import struct

M = 1 << 128


def pool(rng, signed):
    xs = [0, 1, 2, 3, 7, 10, 255, 2**32 - 1, 2**32, 2**63 - 1, 2**63,
          2**63 + 1, 2**64 - 1, 2**64, 2**64 + 1, 10**19, 2**96 + 5,
          2**127 - 1, 10**38]
    if not signed:
        xs += [2**127, 2**127 + 1, M - 2, M - 1, 3 * 10**38]
    for _ in range(26):
        bits = rng.choice([8, 31, 33, 60, 64, 65, 90, 100, 120, 126,
                           127 if signed else 128])
        x = rng.getrandbits(bits)
        kind = rng.randrange(4)
        if kind == 1:
            x |= (1 << bits) - (1 << (bits // 2))   # many ones on top
        elif kind == 2:
            x &= ~((1 << (bits // 2)) - 1)          # zeros below
        xs.append(x)
    if signed:
        xs = xs + [-x for x in xs] + [-2**127, -2**127 + 1]
    return xs


def fits(x, signed):
    return -2**127 <= x < 2**127 if signed else 0 <= x < M


def wrap(x, signed):
    x %= M
    return x - M if signed and x >= 2**127 else x


def val(x, signed):
    return str(x) if fits(x, signed) else "bug"


def tdiv(a, b):
    q = abs(a) // abs(b)
    return -q if (a < 0) != (b < 0) else q


def base(x, digits, n):
    if x < 0:
        return "-" + base(-x, digits, n)
    out = ""
    while True:
        out = digits[x % n] + out
        x //= n
        if x == 0:
            return out


def rows(name, rs, f):
    f.write("let %s: List<List<Str>> = [\n" % name)
    for r in rs:
        line = "  [" + ", ".join('"%s"' % c for c in r) + "],"
        while len(line) > 80:
            cut = line.rfind(", ", 4, 80) + 1
            if cut == 0:
                break
            f.write(line[:cut] + "\n")
            line = "   " + line[cut:]
        f.write(line + "\n")
    f.write("]\n\n")


def write(signed):
    T = "I128" if signed else "U128"
    low = T.lower()
    rng = random.Random(128 + signed)
    xs = pool(rng, signed)
    pairs = [(a, b) for a in xs[:8] for b in xs[:8] if signed is False][:20]
    ends = [x for x in xs if abs(x) in (0, 1, 2**64 - 1, 2**64, 2**127 - 1,
                                         2**127, M - 1)]
    pairs += [(a, b) for a in ends for b in ends]
    while len(pairs) < 150:
        pairs.append((rng.choice(xs), rng.choice(xs)))
    f = open("std/numerics/tests/%s.sndl" % low, "w")
    f.write("""// std/numerics/tests/%s.sndl
// %s. Written by std/numerics/scripts/cases128.py: the wanted values are those
// of Python's integers.

import std/numerics {
  parse%s, big, parseBig, U128, I128, toU128, toI128, fullMul, tryU128,\n  wrapU128, tryI128, wrapI128,
}
import std/test { expectBug }

fn n(s: Str): %s =
  parse%s(s) orelse bug("{s} is no number")

fn offsetOfBad(s: Str): Int =
  let _ = parse%s(s)
    on bad(e) => return (match e
      Invalid(_, at) => at
      Empty => -2)
  -1

""" % (low, T, T, T, T, T))
    # a, b, then one column for each operator
    two = []
    for a, b in pairs:
        r = [str(a), str(b), val(a + b, signed), val(a - b, signed),
             val(a * b, signed)]
        if b == 0:
            r += ["bug", "bug", "bug", "bug"]
        else:
            # the smallest value by -1: `/` and `%` are a bug, as on
            # `Int`, and remTrunc is zero
            r += [val(a // b, signed),
                  val(a % b, signed) if fits(a // b, signed) else "bug",
                  val(tdiv(a, b), signed), val(a - tdiv(a, b) * b, signed)]
        r += [str(wrap(a + b, signed)), str(wrap(a - b, signed)),
              str(wrap(a * b, signed)), str(a & b), str(a | b), str(a ^ b),
              "true" if a < b else "false"]
        lo, hi = (-2**127, 2**127 - 1) if signed else (0, M - 1)
        r += [str(min(hi, max(lo, v))) for v in (a + b, a - b, a * b)]
        two.append(r)
    rows("pairs", two, f)
    ops = [("+", "a + b"), ("-", "a - b"), ("*", "a * b"), ("/", "a / b"),
           ("%", "a % b"), ("divTrunc", "a.divTrunc(b)"),
           ("remTrunc", "a.remTrunc(b)"), ("+%", "a +% b"), ("-%", "a -% b"),
           ("*%", "a *% b"), ("&", "a & b"), ("|", "a | b"), ("^", "a ^ b"),
           ("<", "a < b"), ("saturatingAdd", "a.saturatingAdd(b)"),
           ("saturatingSub", "a.saturatingSub(b)"),
           ("saturatingMul", "a.saturatingMul(b)")]
    for i, (name, code) in enumerate(ops):
        f.write("""test "%s of two numbers" {
  for r in pairs
    let a = n(r[0])
    let b = n(r[1])
    if r[%d] == "bug" then
      let _ = expectBug { %s }
    else assert "{%s}" == r[%d]
}

""" % (name, i + 2, code, code, i + 2))
    f.write("""test "the order agrees with equality" {
  for r in pairs
    let a = n(r[0])
    let b = n(r[1])
    assert (a == b) == (r[0] == r[1])
    assert (a <= b) == (a < b or a == b)
    assert (a > b) == (b < a)
    assert (a == b) == (a.hash == b.hash) or a != b
    assert a.big == (parseBig(r[0]) orelse bug("no number"))
}

""")
    # one number
    one = []
    for a in xs:
        w = a % M
        fl = struct.unpack("<Q", struct.pack("<d", float(a)))[0]
        one.append([str(a), str(wrap(~a, signed)), str(bin(w).count("1")),
                    str(128 - w.bit_length()),
                    str((w & -w).bit_length() - 1 if w else 128),
                    base(a, "0123456789abcdef", 16), base(a, "01", 2),
                    base(a, "01234567", 8), str(fl),
                    val(-a, signed) if signed else str(a),
                    val(abs(a), signed), val(a, True), val(a, False),
                    str(a) if -2**63 <= a < 2**63 else "bug",
                    str(a) if 0 <= a < 2**64 else "bug",
                    str(w % 2**64)])
    rows("ones", one, f)
    f.write("""test "the bits of a number" {
  for r in ones
    let a = n(r[0])
    assert "{~a}" == r[1]
    assert "{a.countOnes}" == r[2]
    assert "{a.leadingZeros}" == r[3]
    assert "{a.trailingZeros}" == r[4]
}

test "a number as text" {
  for r in ones
    let a = n(r[0])
    assert "{a}" == r[0]
    assert a.hex == r[5]
    assert a.bin == r[6]
    assert a.oct == r[7]
    assert "{a:x}" == r[5]
    assert "{a:X}" == r[5].upper
}

test "the nearest Float" {
  for r in ones
    assert "{n(r[0]).toFloat.bits}" == r[8]
}

""")
    if signed:
        f.write("""test "the minus sign and abs" {
  for r in ones
    let a = n(r[0])
    if r[9] == "bug" then
      let _ = expectBug { -a }
    else assert "{-a}" == r[9]
    if r[10] == "bug" then
      let _ = expectBug { a.abs }
    else assert "{a.abs}" == r[10]
}

""")
    other = "U128" if signed else "I128"
    col = 12 if signed else 11
    f.write("""test "to the other types and back" {
  for r in ones
    let a = n(r[0])
    if r[%d] == "bug" then
      let _ = expectBug { a.to%s }
      assert (a.try%s orelse 7) == 7
    else
      assert "{a.to%s}" == r[%d]
      assert (a.try%s orelse 7).to%s == a
    assert a.wrap%s.wrap%s == a
    if r[13] == "bug" then
      let _ = expectBug { a.toInt }
      assert (a.tryInt orelse 7) == 7
    else
      assert "{a.toInt}" == r[13]
      assert a.toInt.to%s == a
      assert (a.tryInt orelse 7) == a.toInt
    if r[14] == "bug" then
      let _ = expectBug { a.toU64 }
      assert (a.tryU64 orelse 7) == 7
    else
      assert "{a.toU64}" == r[14]
      assert a.toU64.to%s == a
    assert "{a.wrapU64}" == r[15]
    assert a.wrapInt.wrapU64 == a.wrapU64
    assert a.big.to%s == a
    assert (a.big.try%s orelse 7) == a
    assert a.big.wrap%s == a
    assert %s.fromWords(a.low, a.high) == a
}

""" % (col, other, other, other, col, other, T, other, T, T, T, T, T, T, T))
    # shifts and turns
    sh = []
    for _ in range(60):
        a = rng.choice(xs)
        k = rng.choice([0, 1, 5, 31, 32, 33, 63, 64, 65, 100, 127])
        w = a % M
        rl = ((w << k) | (w >> (128 - k))) % M
        rr = ((w >> k) | (w << (128 - k))) % M
        sh.append([str(a), str(k), str(wrap(a << k, signed)), str(a >> k),
                   str(wrap(rl, signed)), str(wrap(rr, signed))])
    rows("shifts", sh, f)
    f.write("""test "shifts and turns" {
  for r in shifts
    let a = n(r[0])
    let k = parseInt(r[1]) orelse bug("no number")
    assert "{a << k}" == r[2]
    assert "{a >> k}" == r[3]
    assert "{a.rotateLeft(k)}" == r[4]
    assert "{a.rotateRight(k)}" == r[5]
    assert a.rotateLeft(k + 128) == a.rotateLeft(k)
    assert a.rotateLeft(-k) == a.rotateRight(k)
}

test "a count of a shift out of the width is a bug" {
  let a = n("5")
  let wide = 128
  let below = -1
  let _ = expectBug { a << wide }
  let _ = expectBug { a >> wide }
  let _ = expectBug { a << below }
  let _ = expectBug { a >> below }
}

""")
    pw = []
    for a in [0, 1, 2, 3, 10, 2**32, 2**64 - 1] + ([-1, -2, -3, -10]
                                                 if signed else []):
        for k in [0, 1, 2, 3, 38, 39, 63, 64, 80, 126, 127, 128]:
            pw.append([str(a), str(k), val(a ** k, signed)])
    rows("powers", pw, f)
    f.write("""test "a power" {
  for r in powers
    let a = n(r[0])
    let k = parseInt(r[1]) orelse bug("no number")
    if r[2] == "bug" then
      let _ = expectBug { a ** k }
    else assert "{a ** k}" == r[2]
  let below = -1
  let _ = expectBug { n("2") ** below }
}

test "a division by zero" {
  let a = n("5")
  let zero = n("0")
  let _ = expectBug { a / zero }
  let _ = expectBug { a %% zero }
  let _ = expectBug { a.divTrunc(zero) }
  let _ = expectBug { a.remTrunc(zero) }
  assert (a.checkedDiv(zero) orelse n("9")) == n("9")
  assert (a.checkedDiv(n("2")) orelse n("9")) == n("2")
}

test "literals" {
  let a: %s = 5
  assert a + 1 == n("6")
  assert 2 * a == n("10")
  assert a << 2 == n("20")
  assert a ** 2 == n("25")
  assert a > 4
  var b = a
  b += 3
  b *= 2
  assert b == 16
  let most: %s = 9223372036854775807
  assert "{most + 1}" == "9223372036854775808"
}

""" % (T, T))
    top = 2**127 - 1 if signed else M - 1
    f.write("""test "the ends" {
  assert "{%s.largest()}" == "%d"
""" % (T, top))
    if signed:
        f.write("""  assert "{I128.smallest()}" == "%d"
  let _ = expectBug { I128.smallest() - 1 }
  let _ = expectBug { I128.smallest() / -1 }
  let _ = expectBug { I128.smallest().divTrunc(-1) }
  let _ = expectBug { I128.smallest() %% -1 }
  assert I128.smallest().remTrunc(-1) == 0
  assert I128.smallest() -%% 1 == I128.largest()
  let small: I128 = -5
  assert "{small}" == "-5"
  assert small.toInt == -5
  assert (-9223372036854775807 - 1).toI128.toInt == -9223372036854775807 - 1
""" % (-2**127))
    else:
        f.write("""  let _ = expectBug { 0.toU128 - 1 }
  assert 0.toU128 -% 1 == U128.largest()
  let below = -1
  let _ = expectBug { below.toU128 }
  assert (below.tryU128 orelse 7) == 7
  assert below.wrapU128 == U128.largest()
  assert fullMul(18446744073709551615, 18446744073709551615)
    == n("340282366920938463426481119284349108225")
  assert fullMul(0, 5) == 0
""")
    f.write("""  let _ = expectBug { %s.largest() + 1 }
  let _ = expectBug { %s.largest() * 2 }
  assert %s.largest() +%% 1 == %s
}

test "parse%s reads the whole text" {
  assert n("0") == 0
  assert n("007") == 7
  assert n("%d") == %s.largest()
  assert offsetOfBad("") == -2
  assert offsetOfBad("12a") == 2
  assert offsetOfBad(" 1") == 0
  assert offsetOfBad("+1") == 0
  assert offsetOfBad("1_000") == 1
  assert offsetOfBad("%d") == %d
  assert offsetOfBad("9999999999999999999999999999999999999999") == %d
""" % (T, T, T, "I128.smallest()" if signed else "0", T, top, T, top + 1,
       len(str(top)) - 1, 38 if signed else 38))
    if signed:
        f.write("""  assert n("-0") == 0
  assert n("%d") == I128.smallest()
  assert offsetOfBad("-") == 1
  assert offsetOfBad("%d") == %d
  assert offsetOfBad("--1") == 1
""" % (-2**127, -2**127 - 1, len(str(2**127))))
    else:
        f.write("""  assert offsetOfBad("-1") == 0
""")
    f.write("""}

test "a key of a map, and a sorted list" {
  var m: Map<%s, Str> = [:]
  m = m with [n("%d"): "top"]
  m = m with [n("5"): "five"]
  assert (m.get(n("%d")) orelse "") == "top"
  assert (m.get(5) orelse "") == "five"
  let xs = [n("%d"), n("3"), n("18446744073709551616"), n("0")]
  assert xs.sort.map(x => "{x}").join(" ") == "0 3 18446744073709551616 %d"
}
""" % (T, top, top, top, top))
    f.close()


write(False)
write(True)
