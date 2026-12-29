#!/usr/bin/env python3
# compiler/machine/scripts/verify-unwind-arm.py
#     [-v] <object.o>...
# Checks the unwind tables of ELF objects of ARM64
# made for Windows, with no Windows: what
# verify-unwind.py does for x64. It follows every
# path through every function and routine from
# its first instruction, and keeps where sp is,
# what x29 and x30 hold, and which words of the
# stack hold the x29 and the return address of
# the caller. At each instruction it unwinds by
# .pdata and .xdata as Windows does (a prologue
# and an end by the number of their codes, no
# entry as a function that calls nothing), and
# wants the caller's sp, x29 and return address,
# with its signature taken off. Code that no path
# reaches is where a bug lands: there the frame is
# on x29.
#
# What a path cannot tell is said here, by the
# name of the routine: a stack that waits has the
# segment and x29 on its top (WAITS), x29 is set
# to the frame of a caller (ENTERS), and sp goes
# to another stack while x29 keeps the frame
# (MOVES).
#
# Not seen: the code of the DLLs, and the calls of
# `sndl_k_redo` that return to it, where x29 is that
# of a frame above. Needs llvm-objdump.
# Exit code 0 when all agree.
import re
import struct
import subprocess
import sys

WAITS = {"sndl_gen_next", "sndl_gen_raise", "sndl_gen_yield", "sndl_perform",
         "sndl_gen_entry", "sndl_k_last"}
ENTERS = {"sndl_land_pad", "sndl_land_catch", "sndl_co_leave"}
MOVES = {"sndl_grow", "sndl_c_far", "sndl_k_redo", "sndl_tail", "sndl_land_pad",
         "sndl_land_catch"}

JUNK = "?"         # a value that is not known
CALLER = "caller"  # the x29 of the caller
RET = "ret"        # the return address
SIGNED = "signed"  # the return address, signed


def read(path):
    b = open(path, "rb").read()
    if b[:4] != b"\x7fELF" or struct.unpack_from("<H", b, 18)[0] != 183:
        sys.exit(path + ": not an ELF object of ARM64")
    so = struct.unpack_from("<Q", b, 40)[0]
    n, ns = struct.unpack_from("<HH", b, 60)
    heads = [struct.unpack_from("<IIQQQQIIQQ", b, so + 64 * i)
             for i in range(n)]

    def text(at):
        return b[at:b.index(b"\0", at)].decode()
    secs = {}
    for i, h in enumerate(heads):
        secs[text(heads[ns][4] + h[0])] = (i, h, b[h[4]:h[4] + h[5]])
    st = secs[".symtab"]
    strs = heads[st[1][6]][4]
    syms = []
    for k in range(len(st[2]) // 24):
        nm, inf, _, sec, val, size = struct.unpack_from(
            "<IBBHQQ", st[2], 24 * k)
        syms.append((text(strs + nm), inf & 15, sec, val, size))

    def relas(name):
        out = {}
        if ".rela" + name in secs:
            d = secs[".rela" + name][2]
            for k in range(len(d) // 24):
                off, info, add = struct.unpack_from("<QQq", d, 24 * k)
                out[off] = (syms[info >> 32], add)
        return out
    return secs, syms, relas


class Ins:
    def __init__(self, at, text):
        self.at, self.end = at, at + 4
        p = text.split(None, 1)
        self.op = p[0]
        a = p[1] if len(p) > 1 else ""
        a = a.split("//")[0].split("<")[0].strip()
        self.text = a
        self.args = [x.strip() for x in re.split(r",\s*(?![^\[]*\])", a)] \
            if a else []


def disassemble(path):
    out = subprocess.run(
        ["llvm-objdump", "-d", "--section=.text", path],
        capture_output=True, text=True, check=True).stdout
    ins = {}
    for line in out.splitlines():
        m = re.match(r"\s*([0-9a-f]+):\s+[0-9a-f]{8}\s+(\S.*)$", line)
        if m:
            i = Ins(int(m[1], 16), m[2])
            ins[i.at] = i
    return ins


def num(s):
    return int(s.lstrip("#"), 0)


def mem(a):
    # the base, the offset and the kind of an
    # operand of memory: "" plain, "pre", "post"
    m = re.match(r"\[(\w+)(?:,\s*#(-?\w+))?\](!)?$", a)
    if m:
        return m[1], int(m[2] or "0", 0), "pre" if m[3] else ""
    return None


# A state: sp from the caller's sp, x29, x30, the
# words of the stack that are known, and the
# values kept in x16 and x17.
def state(sp, fp, lr, words=(), x16=None, x17=None):
    return (sp, fp, lr, frozenset(words), x16, x17)


START = state(0, CALLER, RET)


def frame(signs):
    return state(JUNK, -16, JUNK,
                 {(-16, CALLER), (-8, SIGNED if signs else RET)})


def waiting(signs):
    return state(-32, JUNK, JUNK,
                 {(-16, CALLER), (-8, SIGNED if signs else RET)})


def put(words, at, v):
    # a word that is not known is not kept
    rest = frozenset((k, w) for k, w in words if k != at)
    return rest if v == JUNK else rest | {(at, v)}


def get(words, at):
    for k, w in words:
        if k == at:
            return w
    return JUNK


def step(name, i, st, signs, before=None):
    sp, fp, lr, words, x16, was17 = st
    op, a = i.op, i.args
    # a number in x17 is kept for one instruction,
    # the one that moves sp by it
    x17 = None

    def val(r):
        return fp if r == "x29" else lr if r == "x30" else \
            x16 if r == "x16" and x16 in (RET, SIGNED) else JUNK

    def setreg(r, v):
        nonlocal fp, lr, x16, x17
        if r == "x29":
            fp = v
        elif r == "x30":
            lr = v
        elif r in ("x16", "w16"):
            x16 = v if v in (RET, SIGNED) else None
        elif r in ("x17", "w17"):
            x17 = v if isinstance(v, int) else None

    def lower(n):
        nonlocal sp, words
        if sp == JUNK:
            return
        sp += n
        words = frozenset((k, w) for k, w in words if k >= sp)

    if op == "pacibsp":
        lr = SIGNED if lr == RET else JUNK
    elif op == "autibsp":
        lr = RET if lr == SIGNED else JUNK
    elif op in ("stp", "str") and mem(a[-1]) and mem(a[-1])[0] == "sp":
        _, off, kind = mem(a[-1])
        if kind == "pre":
            lower(off)
            off = 0
        if sp != JUNK:
            for k, r in enumerate(a[:-1]):
                words = put(words, sp + off + 8 * k, val(r))
    elif op in ("ldp", "ldr") and len(a) >= 2 and (
            mem(a[-1]) and mem(a[-1])[0] == "sp" or
            len(a) >= 3 and a[-2] == "[sp]"):
        post = 0
        if a[-2] == "[sp]" and a[-1].startswith("#"):
            post = num(a[-1])
            regs, off = a[:-2], 0
        else:
            regs, off = a[:-1], mem(a[-1])[1]
            if mem(a[-1])[2]:
                return None
        for k, r in enumerate(regs):
            setreg(r, JUNK if sp == JUNK else get(words, sp + off + 8 * k))
        if post:
            lower(post)
    elif op in ("add", "sub") and a[0] == "sp":
        sign = 1 if op == "add" else -1
        if a[1] == "sp" and a[2].startswith("#"):
            n = num(a[2])
            if len(a) > 3 and a[3] == "lsl #12":
                n <<= 12
            lower(sign * n)
        elif a[1] == "sp" and a[2] == "x17" and was17 is not None:
            lower(sign * was17)
        elif a[1] == "x29" and a[2].startswith("#"):
            sp = fp + sign * num(a[2]) if isinstance(fp, int) else JUNK
        else:
            return other_stack(name, signs, st, before)
    elif op == "mov" and a[0] == "sp":
        if a[1] == "x29":
            sp = fp if isinstance(fp, int) else JUNK
        else:
            return other_stack(name, signs, st, before)
    elif op == "mov" and a == ["x29", "sp"]:
        fp = sp
    elif op in ("bl", "blr"):
        lr = JUNK
        x16 = x17 = None
    elif a and a[0] in ("x29", "x30", "x16", "w16", "x17", "w17") and \
            op not in ("cmp", "tst", "cbz", "cbnz", "tbz", "tbnz", "str",
                       "stp", "stur", "strb", "strh", "br", "prfm", "cmn",
                       "ccmp", "stlr", "stxr"):
        r = a[0]
        if op == "mov" and len(a) == 2 and a[1].startswith("#"):
            v = num(a[1])
            # a return address of 0 starts the stack
            # of a generator
            setreg(r, RET if r == "x30" and v == 0 else v)
        elif op == "mov" and len(a) == 2 and r in ("x16", "x30"):
            setreg(r, val(a[1]))
        elif r == "x29" and name in ENTERS and op in ("mov", "ldr"):
            return frame(signs)
        else:
            setreg(r, JUNK)
    elif op in ("ldp",) and any(r in ("x29", "x30") for r in a[:2]):
        for r in a[:2]:
            setreg(r, JUNK)
    return (sp, fp, lr, words, x16, x17)


def other_stack(name, signs, st, before):
    # a stack for its first run: nothing on it, and
    # the return address 0 in x30, set just before
    if before is not None and before.op == "mov" and \
            before.args == ["x30", "#0x0"]:
        return START
    if name in WAITS:
        return waiting(signs)
    if name not in MOVES:
        return None
    return (JUNK,) + st[1:]


CODES = {0xe1: 1, 0xe3: 1, 0xe4: 1, 0xe5: 1, 0xfc: 1}


def codes_at(x, at, end):
    # the codes from `at` to an end, each with its
    # first byte and its number
    out = []
    while at < end:
        c = x[at]
        if c == 0xe4 or c == 0xe5 and out:
            return out
        if c == 0xe5:
            out.append(("phantom", 0))
            at += 1
        elif c < 0x20:
            out.append(("alloc", 16 * c))
            at += 1
        elif 0x40 <= c < 0x80:
            out.append(("fplr", 8 * (c & 63)))
            at += 1
        elif 0x80 <= c < 0xc0:
            out.append(("fplr_x", 8 * (c & 63) + 8))
            at += 1
        elif 0xc0 <= c < 0xc8:
            out.append(("alloc", 16 * ((c & 7) << 8 | x[at + 1])))
            at += 2
        elif 0xd0 <= c < 0xd4:
            d = x[at + 1]
            out.append(("reg", (19 + ((c & 3) << 2 | d >> 6), 8 * (d & 63))))
            at += 2
        elif c == 0xe0:
            out.append(("alloc", 16 * int.from_bytes(x[at + 1:at + 4], "big")))
            at += 4
        elif c == 0xe1:
            out.append(("set_fp", 0))
            at += 1
        elif c == 0xe3:
            out.append(("nop", 0))
            at += 1
        elif c == 0xfc:
            out.append(("pac", 0))
            at += 1
        else:
            raise ValueError("unwind code %#x" % c)
    raise ValueError("codes with no end")


def info(x, at):
    # the size in bytes, the codes of the prologue,
    # whether it is a real one, and the ends
    head = struct.unpack_from("<I", x, at)[0]
    if head >> 18 & 15:
        raise ValueError("a version, a handler or a packed end")
    n, words, p = head >> 22 & 31, head >> 27, at + 4
    if n == 0 and words == 0:
        ext = struct.unpack_from("<I", x, p)[0]
        n, words, p = ext & 0xffff, ext >> 16 & 0xff, p + 4
    cs = p + 4 * n
    end = cs + 4 * words
    pro = codes_at(x, cs, end)
    real = not (pro and pro[0][0] == "phantom")
    if not real:
        pro = pro[1:]
    ends = []
    for k in range(n):
        w = struct.unpack_from("<I", x, p + 4 * k)[0]
        ends.append((4 * (w & 0x3ffff), codes_at(x, cs + (w >> 22), end)))
    return 4 * (head & 0x3ffff), pro, real, ends


def unwind(entry, at, st):
    # the sp, x29 and x30 that Windows finds
    sp, fp, lr, words, _, _ = st
    if entry is None:
        return sp, fp, lr
    begin, (size, pro, real, ends) = entry
    here = (at - begin) // 4
    run = pro
    if real and here < len(pro):
        run = pro[len(pro) - here:]
    else:
        for off, cs in ends:
            k = here - off // 4
            if 0 <= k < len(cs) + 1:
                run = cs[k:]
                break
    for what, v in run:
        if what == "alloc":
            sp = JUNK if sp == JUNK else sp + v
        elif what in ("fplr", "fplr_x"):
            o = v if what == "fplr" else 0
            fp = JUNK if sp == JUNK else get(words, sp + o)
            lr = JUNK if sp == JUNK else get(words, sp + o + 8)
            if what == "fplr_x" and sp != JUNK:
                sp += v
        elif what == "reg":
            r, o = v
            w = JUNK if sp == JUNK else get(words, sp + o)
            if r == 29:
                fp = w
            elif r == 30:
                lr = w
        elif what == "set_fp":
            sp = fp if isinstance(fp, int) else JUNK
        elif what == "pac":
            lr = RET if lr in (RET, SIGNED) else JUNK
    return sp, fp, lr


def check(path, verbose):
    secs, syms, relas = read(path)
    if ".text" not in secs:
        return 0, 0, 0, 0, 0
    tsec = secs[".text"][0]
    ins = disassemble(path)
    relocs = relas(".text")
    signs = any(i.op == "pacibsp" for i in ins.values())
    entries = []
    if ".pdata" in secs:
        rel, x = relas(".pdata"), secs[".xdata"][2]
        for k in range(len(secs[".pdata"][2]) // 8):
            a, c = rel[8 * k], rel[8 * k + 4]
            entries.append((a[0][3] + a[1], info(x, c[0][3] + c[1])))
    entries.sort(key=lambda e: e[0])
    bad = places = calls = fns = 0
    for u, v in zip(entries, entries[1:]):
        if u[0] + u[1][0] > v[0]:
            print("%s: two entries at %x" % (path, v[0]))
            bad += 1
    for name, kind, sec, start, size in sorted(set(syms), key=lambda s: s[3]):
        if kind != 2 or sec != tsec or size == 0:
            continue
        fns += 1
        end = start + size
        mine = [e for e in entries if e[0] < end and e[0] + e[1][0] > start]
        # nothing calls the start of a generator
        first = state(0, JUNK, RET) if name == "sndl_gen_entry" else START
        seen, todo = {}, [(start, first)]
        own, told = set(), False
        while True:
            while todo:
                at, st = todo.pop()
                if st in seen.setdefault(at, set()):
                    continue
                i = ins.get(at)
                if i is None or at >= end:
                    continue
                seen[at].add(st)
                own.add(at)
                nxt = step(name, i, st, signs, ins.get(at - 4))
                if nxt is None:
                    print("%s: %s+0x%x: `%s %s` is not known"
                          % (path, name, at - start, i.op, i.text))
                    bad += 1
                    continue
                to = None
                last = i.args[-1] if i.args else ""
                if i.at not in relocs and re.match(r"0x[0-9a-f]+$", last) \
                        and (i.op == "b" or i.op.startswith("b.") or
                             i.op in ("cbz", "cbnz", "tbz", "tbnz", "bl")):
                    to = int(last, 16)
                if i.op == "bl" and to is not None and start < to < end:
                    # a call of a place in the routine:
                    # it keeps the frame on x29
                    todo.append((to, (JUNK, nxt[1], JUNK) + nxt[3:]))
                elif to is not None and start <= to < end:
                    todo.append((to, nxt))
                if i.op not in ("ret", "b", "br", "brk"):
                    todo.append((i.end, nxt))
            # where a bug lands
            rest = [a for a in range(start, end, 4) if a not in own
                    and a in ins and ins[a].op != "nop"]
            if not rest:
                break
            todo = [(rest[0], frame(signs))]
        for at in sorted(seen):
            e = [m for m in mine if m[0] <= at < m[0] + m[1][0]]
            after = at - 4 in ins and ins[at - 4].op in ("bl", "blr")
            calls += after
            for st in seen[at]:
                places += 1
                sp, fp, lr = unwind(e[0] if e else None, at, st)
                fine = sp == 0 and lr == RET and \
                    (fp == CALLER or first[1] == JUNK)
                if not fine:
                    bad += 1
                    if verbose or not told:
                        print("%s: %s+0x%x%s: `%s %s`: sp %s, x29 %s, x30 %s,"
                              " by %s; it has sp %s, x29 %s, x30 %s, %s"
                              % (path, name, at - start,
                                 " (after a call)" if after else "",
                                 ins[at].op, ins[at].text, sp, fp, lr,
                                 "its entry" if e else "no entry",
                                 st[0], st[1], st[2], sorted(st[3])))
                    told = True
    return bad, fns, places, calls, len(entries)


def main():
    args = sys.argv[1:]
    verbose = args[:1] == ["-v"]
    if verbose:
        args = args[1:]
    if not args:
        sys.exit("usage: verify-unwind-arm.py [-v] <object.o>...")
    total = [sum(x) for x in zip(*(check(a, verbose) for a in args))]
    print("unwind tables: %d functions, %d entries, %d places, %d of them "
          "after a call, %d wrong"
          % (total[1], total[4], total[2], total[3], total[0]))
    sys.exit(1 if total[0] else 0)


main()
