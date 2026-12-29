# compiler/passes/scripts/loops_edges.py <out.sndl>
# Writes a program of loops over ranges written in the
# loop, for check-loops.sh: every form the pass `loops`
# takes and one it leaves, over six types of whole
# numbers, with ends and steps at and near the ends of
# each type. A loop prints at most eight values, with a
# `continue` in its third round and a `break` in its
# ninth. A step that is a bug prints `bug`.
import sys
import itertools
types = {"I8":(-128,127),"U8":(0,255),"I16":(-32768,32767),"U32":(0,2**32-1),
         "Int":(-2**63,2**63-1),"U64":(0,2**64-1)}
def lit(t,v):
    if t=="Int" and v==-2**63: return "(-9223372036854775807 - 1)"
    return str(v) if v>=0 else "(%d)"%v
shapes = [
 ("{r}",0),("({r}).by(s)",1),("({r}).reverse",0),("({r}).reverse.by(s)",1),
 ("({r}).by(s).reverse",1),("({r}).by(s).reverse.by(s2)",2),
 ("({r}).by(3)",0),("({r}).reverse.by(2)",0),("({r}).by(5).reverse",0),
]
out=[]
calls=[]
k=0
for t,(mn,mx) in types.items():
    for op in ["..","..="]:
        for sh,ns in shapes:
            k+=1
            r="lo%shi"%op
            out.append(f"fn f{k}(lo: {t}, hi: {t}, s: {t}, s2: {t}): Str =\n  var o = \"\"\n  var n = 0\n  for i in {sh.format(r=r)}\n    n += 1\n    if n == 3 then continue\n    o = o + \" {{i}}\"\n    if n >= 9 then break\n  o\n")
            pts=[mn,mn+1,mn+2,mn+7,mx-7,mx-2,mx-1,mx]
            if mn<0: pts+=[-3,0,4]
            else: pts+=[3,9]
            steps=[1,2,3,7,mx] if ns else [1]
            if ns and t in("I8","Int","I16"): steps.append(0); steps.append(-1)
            if ns and t in("U8","U64"): steps.append(0)
            if ns and t=="U64": steps.append(2**63+5)
            for lo,hi in itertools.product(pts,pts):
                if abs(pts.index(lo)-pts.index(hi))>4 and (lo+hi)%3: continue
                for s in steps:
                    for s2 in ([1,4] if ns==2 else [1]):
                        if s<=0 and (lo+hi)%5: continue
                        call=f"f{k}({lit(t,lo)}, {lit(t,hi)}, {lit(t,s)}, {lit(t,s2)})"
                        if s<=0 or s>=2**63:
                            calls.append(f"  drop(expectBug {{ {call} }})\n  print(\"f{k} {lo} {hi} {s} {s2}: bug\")")
                        else:
                            calls.append(f"  print(\"f{k} {lo} {hi} {s} {s2}:\" + {call})")
# literal loops
lits=[]
for (a,b,sh) in [("0","4","{r}"),("0","0","{r}"),("5","2","{r}"),("1","10","({r}).by(4)"),("1","10","({r}).reverse"),
                 ("250","255","{r}"),("0","10","({r}).by(3).reverse"),("3","3","({r}).reverse.by(2)")]:
    for op in ["..","..="]:
        r=a+op+b
        lits.append(f"  o = \"\"\n  for i in {sh.format(r=r)}\n    o = o + \" {{i}}\"\n  print(\"lit {sh.format(r=r)}:\" + o)")
lits.append("  o = \"\"\n  let q: U8 = 250\n  for i in q..=255\n    o = o + \" {i}\"\n  print(o)")
lits.append("  o = \"\"\n  for _ in 0..3\n    o = o + \"x\"\n  print(o)")
lits.append("  o = \"\"\n  for (i, j) in [(1,2)]\n    for k in i..=j\n      for l in (0..k).reverse\n        o = o + \" {k}{l}\"\n  print(o)")
# loops with ends and steps written as numbers, of 0 to
# 10 rounds: those of up to eight are written out
known=[]
kn=0
for lo in [0,1,7]:
    for cnt in [0,1,2,3,4,5,7,8,9,10,17]:
        for op in ["..","..="]:
            for sh in ["{r}","({r}).by(2)","({r}).by(3)","({r}).reverse",
                       "({r}).reverse.by(2)","({r}).by(3).reverse",
                       "({r}).by(7)","({r}).reverse.by(5)","({r}).by(2).reverse"]:
                kn+=1
                r="%d%s%d"%(lo,op,lo+cnt)
                loop=sh.format(r=r)
                out.append(f"fn g{kn}(): Str =\n  var o = \"\"\n  var n = 0\n  for i in {loop}\n    n += 1\n    if n == 3 then continue\n    o = o + \" {{i + 1}}\"\n    if n >= 6 then break\n  o\n")
                known.append(f"  print(\"g{kn} {loop}:\" + g{kn}())")
calls=known+calls
# split mains
chunks=[calls[i:i+400] for i in range(0,len(calls),400)]
src="import std/test { expectBug }\nfn drop(b: Bug) = ()\n"+"\n".join(out)
for ci,c in enumerate(chunks):
    src+=f"\nfn part{ci}() =\n"+"\n".join(c)+"\n"
src+="\nfn main() =\n  var o = \"\"\n"+"\n".join(lits)+"\n"+"\n".join(f"  part{ci}()" for ci in range(len(chunks)))+"\n"
open(sys.argv[1],"w").write(src)
