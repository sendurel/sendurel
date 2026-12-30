#!/usr/bin/env python3
# compiler/machine/scripts/verify-unwind.py
#     [-v] <object.o>...
# Checks the unwind tables of ELF objects of x64
# made for Windows, with no Windows. It follows
# every path through every function and routine
# from its first instruction, and keeps where the
# return address and the rbp of the caller are.
# At each instruction it unwinds by .pdata and
# .xdata as Windows does (the epilogue by its
# form, no entry as a leaf), and wants the same
# caller. Code that no path reaches is where a bug
# lands: there the frame is on rbp.
#
# What a path cannot tell is said here, by the
# name of the routine: a stack that waits has the
# segment and rbp on its top (WAITS), rbp is set
# to the frame of a caller (ENTERS), and rsp goes
# to another stack while rbp keeps the frame
# (MOVES).
#
# Known and counted apart: the `jmp r11` of a tail
# call, after `pop rbp`, which Windows does not
# take for the end of a function.
#
# Not seen: the code of the DLLs, and the calls of
# `sndl_k_redo` that return to it, where rbp is that
# of a frame above. Needs objdump.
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

JUNK = "?"        # a value that is not known
CALLER = "caller"  # the rbp of the caller


def read(path):
    b = open(path, "rb").read()
    if b[:4] != b"\x7fELF" or struct.unpack_from("<H", b, 18)[0] != 62:
        sys.exit(path + ": not an ELF object of x64")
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
    def __init__(self, at, code, text):
        self.at, self.code, self.end = at, code, at + len(code)
        p = text.split(None, 1)
        self.op = p[0]
        self.args = p[1].split("#")[0].split("<")[0].strip() \
            if len(p) > 1 else ""


def disassemble(path):
    out = subprocess.run(
        ["objdump", "-d", "-w", "-M", "intel", "--section=.text", path],
        capture_output=True, text=True, check=True).stdout
    ins = {}
    for line in out.splitlines():
        m = re.match(r"\s*([0-9a-f]+):\t([0-9a-f ]+)\t(.*)$", line)
        if m:
            i = Ins(int(m[1], 16), bytes.fromhex(m[2]), m[3])
            ins[i.at] = i
    return ins


def number(s):
    v = int(s, 0)
    return v - (1 << 64) if v >> 63 else v


def frame_off(args):
    # the N of `rsp,[rbp+N]`, or None
    m = re.match(r"rsp,\[rbp([+-]0x[0-9a-f]+)?\]$", args)
    return None if not m else int(m[1] or "0", 0)


# A state: rsp, rbp and the places that hold the
# rbp of the caller. Places count from the address
# past the return address, which is at -8.
START = (-8, CALLER, frozenset())
FRAME = (JUNK, -16, frozenset([-16]))
WAITING = (-24, JUNK, frozenset([-16]))


def step(name, i, st):
    rsp, rbp, saved = st
    op, a = i.op, i.args

    def off(n):
        return JUNK if rsp == JUNK else rsp + n
    if op == "push":
        rsp = off(-8)
        if a == "rbp" and rbp == CALLER and rsp != JUNK:
            saved = saved | {rsp}
        elif rsp in saved:
            saved = saved - {rsp}
    elif op == "pop":
        if a == "rbp":
            rbp = CALLER if rsp in saved else JUNK
        rsp = off(8)
    elif op in ("add", "sub") and a.startswith("rsp,"):
        try:
            v = number(a[4:])
            rsp = off(v if op == "add" else -v)
        except ValueError:
            rsp = JUNK
    elif op == "mov" and a == "rbp,rsp":
        rbp = rsp
    elif op == "mov" and a == "rsp,rbp":
        rsp = rbp if isinstance(rbp, int) else JUNK
    elif op == "mov" and a.startswith("rsp,"):
        if name in WAITS:
            return WAITING
        if name not in MOVES:
            return None
        rsp = JUNK
    elif re.match(r"[a-z0-9]+$", op) and a.startswith("rbp") \
            and op not in ("cmp", "test"):
        if name in ENTERS and op == "mov":
            return FRAME
        rbp = JUNK
    elif op == "lea" and a.startswith("rsp,"):
        n = frame_off(a)
        rsp = rbp + n if n is not None and isinstance(rbp, int) else JUNK
    elif a.startswith("rsp,") and op not in ("cmp", "test"):
        rsp = JUNK
    return (rsp, rbp, saved)


def info(x, at):
    vf, prologue, n, fr = x[at:at + 4]
    codes, k = [], 0
    while k < n:
        o, u = x[at + 4 + 2 * k], x[at + 5 + 2 * k]
        op, arg = u & 15, u >> 4
        k += 1
        if op == 1:
            size = struct.unpack_from("<H", x, at + 4 + 2 * k)[0] * 8
            if arg:
                size = struct.unpack_from("<I", x, at + 4 + 2 * k)[0]
            k += 2 if arg else 1
            codes.append((o, 2, size))
        elif op == 2:
            codes.append((o, 2, 8 * arg + 8))
        elif op in (0, 3):
            codes.append((o, op, arg))
        else:
            raise ValueError("unwind code %d" % op)
    return vf >> 3, prologue, codes, fr & 15, (fr >> 4) * 16


def pop_words(rsp, rbp, saved, words):
    # words: whether each is rbp
    for is_rbp in words:
        if is_rbp:
            rbp = CALLER if rsp in saved else JUNK
        rsp = JUNK if rsp == JUNK else rsp + 8
    return rsp, rbp


def epilogue(ins, at, begin, end, onrbp, relocs):
    # the instructions of an epilogue from `at` on,
    # by the forms Windows knows, or None
    out = []
    i = ins.get(at)
    if i and (i.op == "add" and i.args.startswith("rsp,") or onrbp and
              i.op == "lea" and frame_off(i.args) is not None):
        out.append(i)
        i = ins.get(i.end)
    while i and i.op == "pop":
        out.append(i)
        i = ins.get(i.end)
    if i is None:
        return None
    if i.op == "ret":
        return out
    if i.code[0] in (0xe9, 0xeb):
        if i.at + 1 in relocs:
            return out
        to = int(i.args, 16)
        return out if to < begin or to >= end or to == begin else None
    if i.code[:2] == b"\xff\x25" or i.code[0] & 0xf8 == 0x48 \
            and i.code[1] == 0xff and i.code[2] & 0x38 == 0x20:
        return out
    return None


def unwind(entry, ins, at, st, relocs):
    # the address past the return address that
    # Windows finds, and the rbp it gives
    rsp, rbp, saved = st
    if entry is None:
        return (JUNK if rsp == JUNK else rsp + 8), rbp
    begin, end, (_, prologue, codes, fr, froff) = entry
    here = at - begin
    if here >= prologue:
        e = epilogue(ins, at, begin, end, fr != 0, relocs)
        if e is not None:
            for i in e:
                rsp, rbp, saved = step("", i, (rsp, rbp, saved))
            return (JUNK if rsp == JUNK else rsp + 8), rbp
    for o, op, arg in codes:
        if here < prologue and o > here:
            continue
        if op == 3:
            rsp = rbp - froff if isinstance(rbp, int) else JUNK
        elif op == 0:
            rsp, rbp = pop_words(rsp, rbp, saved, [arg == 5])
        elif rsp != JUNK:
            rsp += arg
    return (JUNK if rsp == JUNK else rsp + 8), rbp


def check(path, verbose):
    secs, syms, relas = read(path)
    if ".text" not in secs:
        return 0, 0, 0, 0, 0
    tsec = secs[".text"][0]
    ins = disassemble(path)
    relocs = relas(".text")
    entries = []
    if ".pdata" in secs:
        rel, x = relas(".pdata"), secs[".xdata"][2]
        for k in range(len(secs[".pdata"][2]) // 12):
            a, b, c = (rel[12 * k + 4 * j] for j in range(3))
            entries.append((a[0][3] + a[1], b[0][3] + b[1],
                            info(x, c[0][3] + c[1])))
    entries.sort(key=lambda e: e[0])
    bad = places = calls = fns = known = 0
    for u, v in zip(entries, entries[1:]):
        if u[1] > v[0]:
            print("%s: two entries at %x" % (path, v[0]))
            bad += 1
    for name, kind, sec, start, size in sorted(set(syms), key=lambda s: s[3]):
        if kind != 2 or sec != tsec or size == 0:
            continue
        fns += 1
        end = start + size
        mine = [e for e in entries if e[0] < end and e[1] > start]
        # nothing calls the start of a generator
        first = (-8, JUNK, frozenset()) if name == "sndl_gen_entry" else START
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
                own.update(range(at, i.end))
                nxt = step(name, i, st)
                if nxt is None:
                    print("%s: %s+0x%x: `%s %s` is not known"
                          % (path, name, at - start, i.op, i.args))
                    bad += 1
                    continue
                to = None
                if i.op.startswith("j") and re.match(r"[0-9a-f]+$", i.args) \
                        and i.end - 4 not in relocs:
                    to = int(i.args, 16)
                if i.op == "call" and i.end - 4 not in relocs and \
                        re.match(r"[0-9a-f]+$", i.args) and \
                        start < int(i.args, 16) < end:
                    # a call of a place in the routine:
                    # it keeps the frame on rbp
                    todo.append((int(i.args, 16), (JUNK,) + nxt[1:]))
                if to is not None and start <= to < end:
                    todo.append((to, nxt))
                if i.op not in ("ret", "jmp", "ud2"):
                    todo.append((i.end, nxt))
            # where a bug lands
            rest = [a for a in range(start, end) if a not in own and a in ins
                    and ins[a].op not in ("nop", "int3", "xchg")]
            if not rest:
                break
            todo = [(rest[0], FRAME)]
        for at in sorted(seen):
            e = [m for m in mine if m[0] <= at < m[1]]
            after = any(ins.get(at - n) and ins[at - n].end == at and
                        ins[at - n].op == "call" for n in range(2, 8))
            calls += after
            for st in seen[at]:
                places += 1
                ret, rbp = unwind(e[0] if e else None, ins, at, st, relocs)
                fine = ret == 0 and (rbp == CALLER or first[1] == JUNK)
                if not fine and ins[at].code == b"\x41\xff\xe3" and \
                        ins.get(at - 1) and ins[at - 1].op == "pop":
                    known += 1
                elif not fine:
                    bad += 1
                    if verbose or not told:
                        print("%s: %s+0x%x%s: `%s %s`: %s, rbp %s, by %s"
                              % (path, name, at - start,
                                 " (after a call)" if after else "",
                                 ins[at].op, ins[at].args,
                                 "right" if ret == 0 else
                                 "the return address is %s" % (
                                     "not found" if ret == JUNK
                                     else "%d bytes off" % ret), rbp,
                                 "its entry" if e else "no entry"))
                    told = True
    return bad, fns, places, calls, known


def main():
    args = sys.argv[1:]
    verbose = args[:1] == ["-v"]
    if verbose:
        args = args[1:]
    if not args:
        sys.exit("usage: verify-unwind.py [-v] <object.o>...")
    total = [sum(x) for x in zip(*(check(a, verbose) for a in args))]
    print("unwind tables: %d functions, %d places, %d of them after a "
          "call, %d wrong, %d at the jump of a tail call"
          % (total[1], total[2], total[3], total[0], total[4]))
    sys.exit(1 if total[0] else 0)


main()
