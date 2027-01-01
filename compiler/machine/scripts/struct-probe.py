#!/usr/bin/env python3
# compiler/machine/scripts/struct-probe.py
# struct-probe.py <seed> <n> <folder>
# Writes `n` functions of C with random structs by
# value, as parameters and results (probe.c), the
# program that calls them and is called by them
# (probe.sndl), what it prints (probe.out), and the
# names of the functions (probe.h, for macho-run.c).
# check-cabi.sh builds and runs them.
#
# Each side makes its values from a number and folds
# what arrives into one, so the functions hold no data,
# and a part that arrives wrong shows. The numbers are
# worked out here a third time.
import random
import sys

# a type of a leaf: its name in C and in Sendurel, its
# size, whether it is a float, its value from 0 to 250
# in C and in Sendurel, and the same in Python
LEAF = {
    "i1": ("signed char", "I8", 1, "n % 100 - 50", "(n % 100 - 50).wrapI8",
           lambda n: n % 100 - 50),
    "u1": ("unsigned char", "U8", 1, "n", "n.wrapU8", lambda n: n),
    "b1": ("_Bool", "Bool", 1, "n % 2", "n % 2 == 1", lambda n: n % 2),
    "i2": ("short", "I16", 2, "(n - 125) * 200", "((n - 125) * 200).wrapI16",
           lambda n: (n - 125) * 200),
    "u2": ("unsigned short", "U16", 2, "n * 250", "(n * 250).wrapU16",
           lambda n: n * 250),
    "i4": ("int", "CInt", 4, "(n - 125) * 10000000",
           "((n - 125) * 10000000).wrapCInt", lambda n: (n - 125) * 10**7),
    "u4": ("unsigned", "CUInt", 4, "n * 10000000",
           "(n * 10000000).wrapCUInt", lambda n: n * 10**7),
    "i8": ("i64", "Int", 8, "(n - 125) * 1000000000000",
           "(n - 125) * 1000000000000", lambda n: (n - 125) * 10**12),
    "p8": ("char *", "Ptr<U8>", 8, "(char *)(n * 4096)",
           "unsafe Ptr.at<U8>((n * 4096).wrapUSize)", lambda n: n * 4096),
    "f4": ("float", "F32", 4, "(float)(n - 125) / 4",
           "((n - 125).toFloat / 4.0).toF32", lambda n: (n - 125) / 4),
    "f8": ("double", "Float", 8, "(double)(n - 125) / 8",
           "(n - 125).toFloat / 8.0", lambda n: (n - 125) / 8),
}


def mix(h, v):
    return (h * 31 + v) % 1000000007


def fold(h, leaves, s):
    for k, t in enumerate(leaves):
        v = LEAF[t][5]((s + k * 37) % 251)
        h = mix(h, int(v * 8) if t[0] == "f" else v)
    return h


class Maker:
    def __init__(self, seed):
        self.r = random.Random(seed)
        self.structs = {}
        # the arrays in them: the item and the number
        self.arrays = {}

    def fields(self, depth):
        r = self.r
        kind = r.random()
        n = r.choice([1, 2, 2, 3, 3, 4, 4, 5, 6])
        if kind < 0.35:
            t = r.choice(["f4", "f8"])
            if r.random() < 0.3:
                return [self.array(t, min(n, 5))]
            return [t] * min(n, 5)
        if kind < 0.45:
            return [r.choice(["f4", "f8"]) for _ in range(n)]
        out = [r.choice(list(LEAF)) for _ in range(n)]
        if depth < 2 and r.random() < 0.4:
            out[r.randrange(len(out))] = self.struct(depth + 1)
        if r.random() < 0.3:
            i = r.randrange(len(out))
            out[i] = self.array(out[i], r.randrange(1, 5))
        return out

    def array(self, t, n):
        name = f"A{n}{t}"
        self.arrays[name] = (t, n)
        return name

    def struct(self, depth=0):
        if self.structs and self.r.random() < 0.3:
            return self.r.choice(list(self.structs))
        while True:
            fs = self.fields(depth)
            if len(self.leaves(fs)) <= 9:
                break
        name = f"S{len(self.structs)}"
        self.structs[name] = fs
        return name

    def leaves(self, fs):
        out = []
        for f in fs:
            if f in self.arrays:
                t, n = self.arrays[f]
                out += self.leaves([t]) * n
            else:
                out += self.leaves(self.structs[f]) if f in self.structs else [f]
        return out

    def of(self, t):
        return self.leaves([t])

    def size(self, t):
        """The size and the alignment of a type."""
        if t in LEAF:
            return LEAF[t][2], LEAF[t][2]
        if t in self.arrays:
            of, n = self.arrays[t]
            size, align = self.size(of)
            return size * n, align
        at, most = 0, 1
        for f in self.structs[t]:
            size, align = self.size(f)
            at = (at + align - 1) // align * align + size
            most = max(most, align)
        return (at + most - 1) // most * most, most

    def splits(self, args):
        """Whether a struct finds only x7 left in a
        function with `...` of Windows on ARM64. Its
        convention splits it between x7 and the stack,
        but a function of Microsoft's compiler does not
        read what a call of the same compiler wrote, and
        clang puts it on the stack, so there is nothing
        to compare with."""
        words = 0
        for t in args:
            size = self.size(t)[0]
            two = 8 < size <= 16
            if two and words == 7:
                return True
            words += 2 if two else 1
        return False


def main():
    seed, n, folder = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]
    m = Maker(seed)
    r = m.r
    cases = []
    for i in range(n):
        args = [m.struct() if r.random() < 0.55 else r.choice(list(LEAF))
                for _ in range(r.randrange(1, 10))]
        back = m.struct() if r.random() < 0.8 else r.choice(list(LEAF))
        dots = []
        if r.random() < 0.15:
            dots = [r.choice(["i4", "i8", "f8"])
                    for _ in range(r.randrange(1, 6))]
        if m.splits(args):
            dots = []
        cases.append((args, back, dots))

    cn = lambda t: LEAF[t][0] if t in LEAF else t

    def sn(t):
        if t in m.arrays:
            return f"Array<{sn(m.arrays[t][0])}, {m.arrays[t][1]}>"
        return LEAF[t][1] if t in LEAF else t

    def parts(t):
        if t in m.arrays:
            return [m.arrays[t][0]] * m.arrays[t][1]
        return m.structs[t]

    c = ["// made by struct-probe.py", "#include <stdarg.h>",
         "#ifdef _WIN32", "#define API __declspec(dllexport)",
         "#ifdef __clang__", "int _fltused = 0;", "#endif", "#else",
         "#define API __attribute__((visibility(\"default\")))", "#endif",
         "typedef long long i64;",
         "#if defined(_MSC_VER) && !defined(__clang__)",
         "#define IN static __forceinline", "#else",
         "#define IN static inline __attribute__((always_inline))", "#endif",
         "IN i64 mix(i64 h, i64 v) { i64 r = (h * 31 + v) % 1000000007; "
         "return r < 0 ? r + 1000000007 : r; }"]
    s = ["// made by struct-probe.py", ""]
    for t, (ct, st, _, cv, sv, _) in LEAF.items():
        # `n` in C is an i64, so nothing wraps
        c.append(f"IN {ct} v_{t}(i64 s, int k) "
                 f"{{ i64 n = ((s + k * 37) % 251 + 251) % 251; return ({ct})({cv}); }}")
        val = {"f": "(i64)(x * 8)", "p": "(i64)x"}.get(t[0], "x")
        c.append(f"IN i64 f_{t}(i64 h, {ct} x) {{ return mix(h, {val}); }}")
        s.append(f"fn v{t}(s: Int, k: Int): {st} =\n"
                 f"  let n = ((s + k * 37) % 251 + 251) % 251\n  {sv}")
        val = {"f": "whole(x * 8.0)" if t == "f8" else
               "whole(x.toFloat * 8.0)", "p": "x.address.toInt",
               "b": "(if x then 1 else 0)"}.get(t[0], "x.toInt")
        if t == "i8":
            val = "x"
        s.append(f"fn f{t}(h: Int, x: {st}): Int = mix(h, {val})")
    s.append("fn whole(x: Float): Int = x.truncate orelse -1")
    s.append("fn mix(h: Int, v: Int): Int = (h * 31 + v) % 1000000007")

    def makec(t, k):
        if t in LEAF:
            return f"v_{t}(s, {k})", k + 1
        out = []
        for f in parts(t):
            x, k = makec(f, k)
            out.append(x)
        return "{" + ", ".join(out) + "}", k

    def makes(t, k):
        if t in LEAF:
            return f"v{t}(s, {k})", k + 1
        out = []
        for f in parts(t):
            x, k = makes(f, k)
            out.append(x)
        if t in m.arrays:
            return "[" + ", ".join(out) + "]", k
        return f"{t}(" + ", ".join(out) + ")", k

    # each after what it holds
    order = []

    def visit(t):
        if t in LEAF or t in order:
            return
        for f in parts(t):
            visit(f)
        order.append(t)

    for name in list(m.structs):
        visit(name)
    for name in order:
        if name in m.arrays:
            t, k = m.arrays[name]
            c.append(f"typedef {cn(t)} {name}[{k}];")
            c.append(f"IN i64 f_{name}(i64 h, {cn(t)} *x) {{ "
                     f"for (int i = 0; i < {k}; i++) h = f_{t}(h, x[i]); "
                     "return h; }")
            s.append(f"fn f{name}(h: Int, x: &{sn(name)}): Int =\n"
                     f"  var a = h\n  for i in 0..{k}\n"
                     f"    a = f{t}(a, x[i])\n  a")
            continue
        fs = m.structs[name]
        c.append("typedef struct { " + " ".join(
            f"{cn(f)} m{j};" for j, f in enumerate(fs)) + f" }} {name};")
        c.append(f"IN {name} v_{name}(i64 s, int k) {{ (void)k; {name} x = "
                 + makec(name, 0)[0] + "; return x; }")
        c.append(f"IN i64 f_{name}(i64 h, {name} x) {{ " + " ".join(
            f"h = f_{f}(h, x.m{j});" for j, f in enumerate(fs))
            + " return h; }")
        s.append(f"@layout(C)\ndata {name} = (" + ", ".join(
            f"m{j}: {sn(f)}" for j, f in enumerate(fs)) + ")")
        s.append(f"fn v{name}(s: Int, k: Int): {name} = {makes(name, 0)[0]}")
        s.append(f"fn f{name}(h: Int, x: &{name}): Int =\n  "
                 + "var a = h\n  " + "\n  ".join(
                     f"a = f{f}(a, x.m{j})" for j, f in enumerate(fs))
                 + "\n  a")

    ext, exp, calls = [], [], []
    for i, (args, back, dots) in enumerate(cases):
        ps = ", ".join(f"{cn(t)} a{j}" for j, t in enumerate(args))
        body = "i64 h = 0; " + " ".join(
            f"h = f_{t}(h, a{j});" for j, t in enumerate(args))
        if dots:
            # the last named one is no small type
            ps += ", int last, ..."
            body += " h = mix(h, last); va_list l; va_start(l, last); "
            body += " ".join(f"h = f_{t}(h, va_arg(l, {cn(t)}));"
                             for t in dots) + " va_end(l);"
        c.append(f"API {cn(back)} probe{i}({ps}) {{ {body} "
                 f"return v_{back}(h, 0); }}")
        ext.append(f"  fn probe{i}(" + ", ".join(
            f"a{j}: {sn(t)}" for j, t in enumerate(args))
            + (", last: CInt, ..." if dots else "") + f"): {sn(back)}")
        s0 = i * 101
        h = 0
        for j, t in enumerate(args):
            h = fold(h, m.of(t), s0 + j * 13)
        given = [f"v{t}({s0 + j * 13}, 0)" for j, t in enumerate(args)]
        hc = h
        if dots:
            hc = mix(hc, 5)
            given.append("5")
            for j, t in enumerate(dots):
                hc = fold(hc, [t], s0 + 7 * j)
                given.append(f"v{t}({s0 + 7 * j}, 0)")
        line = f"{i} {fold(0, m.of(back), hc)}"
        call = f"f{back}(0, unsafe probe{i}({', '.join(given)}))"
        if dots:
            calls.append(f"  print(\"{i} {{{call}}}\")")
        else:
            types = ", ".join(cn(t) for t in args)
            c.append(f"API i64 via{i}({cn(back)} (*cb)({types}), i64 s) {{ "
                     f"return f_{back}(0, cb(" + ", ".join(
                         f"v_{t}(s + {j * 13}, 0)"
                         for j, t in enumerate(args)) + ")); }")
            stypes = ", ".join(sn(t) for t in args)
            ext.append(f"  fn via{i}(cb: Ptr<({stypes}) -> {sn(back)}>, "
                       "s: Int): Int")
            s.append(f"export \"C\" fn back{i}(" + ", ".join(
                f"a{j}: {sn(t)}" for j, t in enumerate(args))
                + f"): {sn(back)} =\n  var h = 0\n  " + "\n  ".join(
                    f"h = f{t}(h, a{j})" for j, t in enumerate(args))
                + f"\n  v{back}(h, 0)")
            line += f" {fold(0, m.of(back), h)}"
            calls.append(f"  print(\"{i} {{{call}}} "
                         f"{{unsafe via{i}(back{i}, {s0})}}\")")
        exp.append(line)
    s.append("extern \"C\" lib \"cprobe\"\n" + "\n".join(ext))
    s += [f"fn call{i}() =\n{x}" for i, x in enumerate(calls)]
    s.append("fn main() =\n" + "\n".join(f"  call{i}()" for i in range(n)))
    names = [f"probe{i}" for i in range(n)]
    names += [f"via{i}" for i in range(n) if not cases[i][2]]
    h = ["#define PROBES(X) " + " ".join(f"X({x})" for x in names)]
    for name, lines in (("h", h), ("c", c), ("sndl", s), ("out", exp)):
        with open(f"{folder}/probe.{name}", "w") as f:
            f.write("\n".join(lines) + "\n")


main()
