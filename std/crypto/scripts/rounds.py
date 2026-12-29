#!/usr/bin/env python3
# Writes the block functions of SHA-1, SHA-256 and SHA-512
# in std/crypto/src/crypto/hash.sndl anew: from the comment
# of `block1` to the constants of FIPS 180-4. Sixteen rounds
# are written out, as the language has no macro for them.
#
#   python3 std/crypto/scripts/rounds.py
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
