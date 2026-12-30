#!/usr/bin/env python3
# Writes the block functions of SHA-1, SHA-256 and SHA-512
# in std/crypto/src/crypto/hash.sndl anew: from the comment
# of `block1` to the constants of FIPS 180-4. Sixteen rounds
# are written out, as the language has no macro for them.
# And MD5 in md5.sndl and Keccak in sha3.sndl.
#
#   python3 std/crypto/scripts/rounds.py
import math
import os
p = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                 "..", "src", "crypto", "hash.sndl")
s = open(p).read()
def rr(x,n): return f"{x}.rotateRight({n})"
def sha2(name,ty,rounds,size,kn,S1,S0,s1,s0,loader,doc):
    o=[doc,f"fn {name}(st: !Array<{ty}>, msg: Bytes, at: Int) ="]
    v="abcdefgh"
    for i,c in enumerate(v): o.append(f"  var {c} = st[{i}]")
    for i in range(16): o.append(f"  var w{i} = {loader}(msg, at + {size*i})")
    o.append("  var i = 0")
    o.append(f"  while i < {rounds}")
    for t in range(16):
        A,B,C,D,E,F,G,H=[v[(i-t)%8] for i in range(8)]
        W=f"w{t}"
        o.append(f"    {H} = {H} +% {kn}[i + {t}] +% {W}")
        o.append(f"      +% ({rr(E,S1[0])} ^ {rr(E,S1[1])} ^ {rr(E,S1[2])})")
        o.append(f"      +% (({E} & {F}) ^ (~{E} & {G}))")
        o.append(f"    {D} = {D} +% {H}")
        o.append(f"    {H} = {H} +% (({A} & {B}) ^ ({A} & {C}) ^ ({B} & {C}))")
        o.append(f"      +% ({rr(A,S0[0])} ^ {rr(A,S0[1])} ^ {rr(A,S0[2])})")
    o.append("    i += 16")
    o.append("    // the words of the next 16 rounds")
    o.append(f"    if i < {rounds} then")
    for t in range(16):
        W=f"w{t}"; x=f"w{(t+1)%16}"; y=f"w{(t+14)%16}"
        o.append(f"      {W} = {W} +% w{(t+9)%16}")
        o.append(f"        +% ({rr(x,s0[0])} ^ {rr(x,s0[1])} ^ ({x} >> {s0[2]}))")
        o.append(f"        +% ({rr(y,s1[0])} ^ {rr(y,s1[1])} ^ ({y} >> {s1[2]}))")
    for i,c in enumerate(v): o.append(f"  st[{i}] = st[{i}] +% {c}")
    return "\n".join(o)+"\n"
def sha1():
    o=["""// A block of SHA-1 at `at` of `msg` into the
// state. Sixteen rounds are written out, with
// the last 16 words of the block in names: a
// round reads no array and makes no object.
// `scripts/rounds.py` wrote the three
// functions.""","fn block1(st: !Array<U32>, msg: Bytes, at: Int) ="]
    v="abcde"
    for i,c in enumerate(v): o.append(f"  var {c} = st[{i}]")
    for i in range(16): o.append(f"  var w{i} = word32(msg, at + {4*i})")
    o.append("  var i = 0")
    o.append("  while i < 80")
    for t in range(16):
        A,B,C,D,E=[v[(i-t)%5] for i in range(5)]
        W=f"w{t}"
        o.append(f"    {E} = {E} +% {A}.rotateLeft(5) +% {W}")
        o.append(f"      +% mix1(i + {t}, {B}, {C}, {D})")
        o.append(f"    {B} = {B}.rotateLeft(30)")
    o.append("    i += 16")
    o.append("    // 16 rounds turn the five names by one")
    o.append("    let x = e")
    o.append("    e = d"); o.append("    d = c"); o.append("    c = b"); o.append("    b = a"); o.append("    a = x")
    o.append("    if i < 80 then")
    for t in range(16):
        W=f"w{t}"
        o.append(f"      {W} = ({W} ^ w{(t+13)%16} ^ w{(t+8)%16}")
        o.append(f"        ^ w{(t+2)%16}).rotateLeft(1)")
    for i,c in enumerate(v): o.append(f"  st[{i}] = st[{i}] +% {c}")
    o.append("")
    o.append("""// The function of round `t` of SHA-1 with its
// constant.
fn mix1(t: Int, b: U32, c: U32, d: U32): U32 =
  if t < 20 then ((b & c) | (~b & d)) +% 0x5a827999
  else if t < 40 then (b ^ c ^ d) +% 0x6ed9eba1
  else if t < 60 then
    ((b & c) | (b & d) | (c & d)) +% 0x8f1bbcdc
  else (b ^ c ^ d) +% 0xca62c1d6""")
    return "\n".join(o)+"\n"
body=sha1()+"\n"+sha2("block256","U32",64,4,"k256",(6,11,25),(2,13,22),(17,19,10),(7,18,3),"word32",
  "// The same for SHA-256: 64 rounds.")+"\n"+sha2("block512","U64",80,8,"k512",(14,18,41),(28,34,39),(19,61,6),(1,8,7),"word64",
  "// The same for SHA-512: a block of 128 bytes,\n// 80 rounds on words of 8 bytes.")+"\n"
a=s.index("// A block of SHA-1 at `at`"); b=s.index("// the constants of FIPS 180-4")
s=s[:a]+body+s[b:]
open(p,"w").write(s)

# The part of md5.sndl and of sha3.sndl after this line
# is written the same way.
MARK = "// ---- written by scripts/rounds.py\n"


def rest(name, body):
    q = os.path.join(os.path.dirname(p), name)
    t = open(q).read()
    open(q, "w").write(t[:t.index(MARK)] + MARK + "\n" + body)


def md5():
    o = ["""// A block of MD5 at `at` of `msg` into the
// state: 64 steps, each with its constant.
fn block5(st: !Array<U32>, msg: Bytes, at: Int) =
  var a = st[0]
  var b = st[1]
  var c = st[2]
  var d = st[3]"""]
    o += ["  let w%d = lowWord(msg, at + %d)" % (i, 4 * i) for i in range(16)]
    turns = ((7, 12, 17, 22), (5, 9, 14, 20), (4, 11, 16, 23), (6, 10, 15, 21))
    v = "abcd"
    for t in range(64):
        a, b, c, d = [v[(i - t) % 4] for i in range(4)]
        mix, g = ((f"({d} ^ ({b} & ({c} ^ {d})))", t),
                  (f"({c} ^ ({d} & ({b} ^ {c})))", 5 * t + 1),
                  (f"({b} ^ {c} ^ {d})", 3 * t + 5),
                  (f"({c} ^ ({b} | ~{d}))", 7 * t))[t // 16]
        k = int(abs(math.sin(t + 1)) * 2 ** 32)
        o.append(f"  {a} = {b} +% ({a} +% {mix} +% w{g % 16}")
        o.append(f"    +% 0x{k:08x}).rotateLeft({turns[t // 16][t % 4]})")
    o += [f"  st[{i}] = st[{i}] +% {c}" for i, c in enumerate(v)]
    return "\n".join(o) + "\n"


def keccak():
    o = ["""// The permutation of Keccak, 24 rounds over 25
// words. The word in column x and row y is at
// x + 5 * y.
fn keccak(st: !Array<U64>) ="""]
    o += [f"  var a{i} = st[{i}]" for i in range(25)]
    o += ["  var r = 0", "  while r < 24",
          "    // theta: the parity of the columns beside"]
    for x in range(5):
        o.append(f"    let c{x} = " + " ^ ".join(f"a{x + 5 * y}" for y in range(5)))
    for x in range(5):
        o.append(f"    let d{x} = c{(x + 4) % 5} ^ c{(x + 1) % 5}.rotateLeft(1)")
    o.append("    // rho and pi: each word turned, in a new place")
    turn, x, y = {(0, 0): 0}, 1, 0
    for t in range(24):
        turn[x, y] = (t + 1) * (t + 2) // 2 % 64
        x, y = y, (2 * x + 3 * y) % 5
    b = {}
    for (x, y), n in turn.items():
        b[y + 5 * ((2 * x + 3 * y) % 5)] = f"(a{x + 5 * y} ^ d{x})" + (
            f".rotateLeft({n})" if n else "")
    o += [f"    let b{i} = {b[i]}" for i in range(25)]
    o.append("    // chi, and iota on the first word")
    for i in range(25):
        x, y = i % 5, i - i % 5
        last = " ^ roundWords[r]" if i == 0 else ""
        o.append(f"    a{i} = b{i} ^ (~b{y + (x + 1) % 5} & b{y + (x + 2) % 5}){last}")
    o.append("    r += 1")
    o += [f"  st[{i}] = a{i}" for i in range(25)]
    o += ["", "// The constants of the rounds.",
          "let roundWords: List<U64> = ["]
    words, s = [], 1
    for r in range(24):
        w = 0
        for j in range(7):
            w |= (s & 1) << (2 ** j - 1)
            s = s << 1 ^ (0x171 if s & 0x80 else 0)
        words.append(f"0x{w:016x}")
    o += ["  " + ", ".join(words[i:i + 2]) + ("," if i < 22 else "]")
          for i in range(0, 24, 2)]
    return "\n".join(o) + "\n"


rest("md5.sndl", md5())
rest("sha3.sndl", keccak())
