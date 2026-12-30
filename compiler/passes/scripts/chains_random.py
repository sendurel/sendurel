# compiler/passes/scripts/chains_random.py <out.sndl> [n] [seed]
# Writes a program of n random chains of core's walks,
# for check-chains.sh: sources and steps of four item
# types, with steps that may end in a bug, print, leave
# by an exit, or read or change a variable. Each chain
# prints its result, or `bug`: the pass `chains` may
# change which bug ends a chain, and nothing else.
import random
import sys

out, n, seed = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 400, \
    int(sys.argv[3]) if len(sys.argv) > 3 else 1
R = random.Random(seed)
INT, STR, PAIR, LIST = "Int", "Str", "(Int, Str)", "List<Int>"

# lambdas by the type of the item: (body, type of the
# result). `x` is the item, `xs` a list of Int, `k` a
# number, `v` a variable of the function.
MAPS = {
    INT: [("x ^ 3", INT), ("x & 7", INT), ("x + k", INT), ("x * 2", INT),
          ("12 / x", INT), ("xs[x & 3]", INT), ("said(x)", INT),
          ("half(x)", INT), ("x + v", INT), ('"<{x}>"', STR),
          ('(x, "p{x}")', PAIR), ("[x, k]", LIST), ("tell(x) + 1", INT),
          ("if x > 2 then x else k", INT), ("(x orElse k)", INT),
          ("[x, x + 1].map(y => y * x).sum", INT), ("same(x)", INT),
          ("(half(x) orelse 9)", INT)],
    STR: [('x + "!"', STR), ("x.byteSize", INT), ("x.upper", STR),
          ("(k, x)", PAIR), ("(x.byteSize, x)", PAIR),
          ("[x.byteSize]", LIST), ('told(x)', STR)],
    PAIR: [("x.0", INT), ("x.1", STR), ("x.0 + k", INT), ("x", PAIR),
           ('"{x.1}{x.0}"', STR), ("(x.0 + 1, x.1)", PAIR),
           ("said(x.0)", INT), ("[x.0, 1]", LIST)],
    LIST: [("x.size", INT), ("x.sum", INT), ("x.push(k)", LIST),
           ("x[0]", INT), ("x.map(y => y + k)", LIST), ("(x.size, \"l\")", PAIR)],
}
TESTS = {
    INT: ["x > 2", "x != k", "x & 1 == 0", "true", "said(x) > 1", "10 / x > 1",
          "x > v", "half(x) > 0", "x > 1 and x < 9", "xs.has(x)"],
    STR: ["x.byteSize > 2", 'x != "a"', 'told(x) != "b"', 'x.contains("b")'],
    PAIR: ["x.0 > 1", 'x.1 != "a"', "said(x.0) != 2"],
    LIST: ["x.size > 1", "not x.isEmpty", "x[0] > 1"],
}
SOURCES = [("xs", INT), ("ws", STR), ("(0..k)", INT), ("(1..=6).by(2)", INT),
           ("(0..5).reverse", INT), ("ps", PAIR), ("ls", LIST), ("ws.indexed", PAIR),
           ("xs.zip(ws)", PAIR), ("Set(xs)", INT), ("m", PAIR), ("none", INT)]
MAPS[INT] = [m for m in MAPS[INT] if "orElse" not in m[0]]


def lam(body):
    # sometimes a function by its name
    if body == "said(x)" and R.random() < 0.4:
        return "said"
    if body == "half(x)" and R.random() < 0.4:
        return "half"
    return "x => " + body


lets = []  # the lambdas of a chain that have a name


def pairs(t, body, u="Bool"):
    if t == INT and R.random() < 0.15:
        # a local function has no type written for its exit
        n = len(lets)
        lets.append(f"  fn f{n}(x: Int): {u} = {body}\n" if R.random() < 0.5
                    else f"  let f{n} = (x: Int) => {body}\n")
        return f"f{len(lets) - 1}"
    # sometimes the parts of a pair by a pattern
    if t == PAIR and R.random() < 0.5 and body != "x":
        return "((a, b)) => " + body.replace("x.0", "a").replace("x.1", "b")
    return lam(body)


def chain():
    s, t = R.choice(SOURCES)
    for _ in range(R.choice([0, 1, 1, 2, 2, 3, 4])):
        r = R.random()
        if r < 0.5:
            body, u = R.choice(MAPS[t])
            s, t = f"{s}\n    .map({pairs(t, body, u)})", u
        elif r < 0.75:
            s = f"{s}\n    .filter({pairs(t, R.choice(TESTS[t]))})"
        elif r < 0.8 and t == INT:
            s = f"{s}\n    .flatMap(x => [x, {R.choice(['k', 'x + 1', 'said(x)'])}])"
        elif r < 0.85 and t == STR:
            s, t = f"{s}\n    .indexed", PAIR
        elif r < 0.9 and t == INT and s not in ("xs", "none") and ".map" in s:
            s, t = f"{s}\n    .zip(ws)", PAIR
        elif ".map" in s or ".filter" in s:
            s = f"{s}\n    .{R.choice(['take', 'drop'])}({R.choice(['2', 'k', '0', '1'])})"
    return s, t


def end(s, t):
    r = R.random()
    if r < 0.25:
        # a `for` that walks it
        x = {INT: "x", STR: "x.byteSize", PAIR: "x.0", LIST: "x.size"}[t]
        body = R.choice([
            f"    v += {x}\n", f"    print({x})\n    v += 1\n",
            f"    if {x} == 3 then break\n    v += {x}\n",
            f"    if {x} > 3 then return {x} + v\n    v = v ^ {x}\n",
            f"    if {x} & 1 == 0 then continue\n    v += {x}\n",
            f"    v += half({x})\n"])
        return f"  for x in ({s})\n{body}  v\n", "Int"
    ends = [("", f"List<{t}>")]
    test = R.choice(TESTS[t])
    ends += [(f".any({pairs(t, test)})", "Bool"),
             (f".all({pairs(t, test)})", "Bool"),
             (f".count({pairs(t, test)})", "Int"),
             (f".find({pairs(t, test)}) orelse none", None),
             (".first orelse none", None),
             (".size", "Int"), (".isEmpty", "Bool")]
    if t == INT:
        ends += [(".sum", "Int"), (".max orelse none", None),
                 (".min orelse none", None),
                 (".fold(k, (a, x) => a * 2 + x)", "Int"),
                 (".fold(k, (a, x) => a + said(x))", "Int"),
                 (".fold([k], (a, x) => a.push(x))", "List<Int>")]
    if t == STR:
        ends += [('.fold("", (a, x) => x + a)', "Str"), ('.join("-")', "Str")]
    e, u = R.choice(ends)
    if u is None:
        d = {INT: "77", STR: '"-"', PAIR: '(7, "-")', LIST: "[7]"}[t]
        e, u = e.replace("orelse none", "orelse " + d), t
    if e == ".join(\"-\")" and ".map" not in s and ".filter" not in s:
        e, u = ".size", "Int"
    return f"  let r = ({s})\n    {e}\n  v += 1\n  r\n" if e else \
        f"  let r = {s}\n    .map(x => x)\n  r\n", u


o = [f"""// {n} random chains, seed {seed}
import std/test {{ expectBug }}

fn said(x: Int): Int =
  print("s{{x}}")
  x

fn told(x: Str): Str =
  print("t" + x)
  x

fn tell(x: Int): Int =
  if x == 3 then print("three")
  x

fn same(x: Int): Int = x & 255

fn half(x: Int): Int | odd =
  if x & 1 == 1 then exit odd
  x / 2
"""]
calls = []
for i in range(n):
    lets.clear()
    s, t = chain()
    body, u = end(s, t)
    named = "".join(lets)
    leaves = (named + body).count("half") > (named + body).count("orelse 9")
    x = " | odd" if leaves else ""
    o.append(f"""fn c{i}(xs: List<Int>, ws: List<Str>, ps: List<(Int, Str)>,
    ls: List<List<Int>>, m: Map<Int, Str>, none: List<Int>, k: Int): {u}{x} =
  var v = 1
{named}{body}""")
    args = "xs, ws, ps, ls, m, none, k"
    if leaves:
        run = f"""    let r = show(c{i}({args})) orelse "left"
    print("c{i} {{k}} {{r}}")"""
    else:
        run = f"""    print("c{i} {{k}} {{show(c{i}({args}))}}")"""
    calls.append(f"""fn r{i}(xs: List<Int>, ws: List<Str>, ps: List<(Int, Str)>,
    ls: List<List<Int>>, m: Map<Int, Str>, none: List<Int>, k: Int) =
  supervise
    on bug(_) => print("c{i} {{k}} bug")
{run}
""")
o += calls
for j in range(0, n, 50):
    o.append(f"""fn g{j}(xs: List<Int>, ws: List<Str>, ps: List<(Int, Str)>,
    ls: List<List<Int>>, m: Map<Int, Str>, none: List<Int>, k: Int) =""")
    for i in range(j, min(n, j + 50)):
        o.append(f"  r{i}(xs, ws, ps, ls, m, none, k)")
    o.append("")
o.append("fn main() =\n  for k in 0..4")
for j in range(0, n, 50):
    o.append(f"""    g{j}([1, 2, 3, 4], ["a", "bcd", "b"], [(1, "a"), (2, "xy")],
      [[1], [2, 3], []], [1: "a", 5: "e"], [], k)
    g{j}([4, 6, 8, 6], ["zz", "a"], [(4, "q")], [[8, 2]], [2: "b"], [], k)""")
open(out, "w").write("\n".join(o) + "\n")
