#!/usr/bin/env python3
# compiler/link/scripts/verify-relocations.py
#   verify-relocations.py <program> <map> <object>...
# Works out again each relocation of the objects
# of a link, and compares it with the bytes of
# the program that the own linker of sndl.link
# wrote. The map of the link (SNDL_LINK_MAP)
# says where each section went, the address of
# each symbol and the slot of each one that has
# one. The address of a symbol that its own
# object defines is not taken from the map: it
# is its section's address and its value, and
# must agree with the map. Shares no code with
# the linker. Exit code 0 when all agree.
import struct
import sys

R_64, R_PC32, R_PLT32, R_GOTPCREL = 1, 2, 4, 9
R_32, R_32S, R_PC64 = 10, 11, 24
R_GOTPCRELX, R_REX_GOTPCRELX = 41, 42
GOT = (R_GOTPCREL, R_GOTPCRELX, R_REX_GOTPCRELX)
# out of the range of a section's number
SHN_ABS = -1


def sections(b):
    shoff, = struct.unpack_from("<Q", b, 0x28)
    shentsize, shnum = struct.unpack_from("<HH", b, 0x3a)
    # section 0 has what the header has no room for
    if shnum == 0 and shoff > 0:
        shnum, = struct.unpack_from("<Q", b, shoff + 32)
    out = []
    for i in range(shnum):
        (name, kind, flags, addr, off, size, link, info,
         align, entsize) = struct.unpack_from(
            "<IIQQQQIIQQ", b, shoff + i * shentsize)
        out.append(dict(kind=kind, flags=flags, addr=addr,
                        off=off, size=size, link=link,
                        info=info))
    return out


def symbols(b, secs):
    for i, s in enumerate(secs):
        if s["kind"] == 2:
            out = []
            # the sections of symbols past 16 bits
            far = [t["off"] for t in secs
                   if t["kind"] == 18 and t["link"] == i]
            for at in range(s["off"], s["off"] + s["size"], 24):
                name, info, other, shndx, value, size = \
                    struct.unpack_from("<IBBHQQ", b, at)
                if shndx == 0xffff:
                    shndx, = struct.unpack_from(
                        "<I", b, far[0] + 4 * len(out))
                elif shndx == 0xfff1:
                    shndx = SHN_ABS
                out.append((shndx, value))
            return out
    return []


def main():
    prog = open(sys.argv[1], "rb").read()
    kind, = struct.unpack_from("<H", prog, 16)
    pie = kind == 3
    phoff, = struct.unpack_from("<Q", prog, 0x20)
    phentsize, phnum = struct.unpack_from("<HH", prog, 0x36)
    loads = []
    for i in range(phnum):
        t, fl, off, vaddr, paddr, filesz, memsz, align = \
            struct.unpack_from("<IIQQQQQQ", prog,
                               phoff + i * phentsize)
        if t == 1:
            loads.append((vaddr, off, filesz))

    def read(addr, n):
        for vaddr, off, filesz in loads:
            if vaddr <= addr and addr + n <= vaddr + filesz:
                return prog[off + addr - vaddr:
                            off + addr - vaddr + n]
        return None

    # the addresses the loader sets
    relative = {}
    psecs = sections(prog)
    for s in psecs:
        if s["kind"] == 4 and s["flags"] & 2:
            for at in range(s["off"], s["off"] + s["size"], 24):
                o, info, add = struct.unpack_from("<QQq", prog, at)
                if info & 0xffffffff == 8:
                    relative[o] = add

    sec_at, sym_at, slot_at = {}, {}, {}
    for line in open(sys.argv[2]):
        p = line.split()
        if len(p) != 4:
            continue
        key = (int(p[1]), int(p[2]))
        val = int(p[3], 16)
        {"S": sec_at, "Y": sym_at, "G": slot_at}[p[0]][key] = val

    bad = 0
    count = 0

    def fail(text):
        nonlocal bad
        bad += 1
        if bad <= 20:
            print("verify-relocations: " + text)

    for n, path in enumerate(sys.argv[3:], 1):
        b = open(path, "rb").read()
        secs = sections(b)
        syms = symbols(b, secs)

        def value(si):
            shndx, v = syms[si]
            mapped = sym_at.get((n, si))
            if shndx == 0:
                return mapped, True
            if shndx == SHN_ABS:
                return v, False
            base = sec_at.get((n, shndx))
            if base is None:
                return mapped, True
            if mapped != base + v:
                fail(f"{path}: symbol {si} is at {mapped:#x} in "
                     f"the map, and its section says {base + v:#x}")
            return base + v, True

        for rs in secs:
            if rs["kind"] != 4:
                continue
            base = sec_at.get((n, rs["info"]))
            if base is None:
                continue
            alloc = secs[rs["info"]]["flags"] & 2 != 0
            for at in range(rs["off"], rs["off"] + rs["size"], 24):
                off, info, a = struct.unpack_from("<QQq", b, at)
                k = info & 0xffffffff
                si = info >> 32
                s, moves = value(si)
                if s is None:
                    fail(f"{path}: symbol {si} has no address")
                    continue
                p = base + off
                if k in (R_64, R_PC64):
                    want, size = s + a - (p if k == R_PC64 else 0), 8
                elif k in (R_PC32, R_PLT32):
                    want, size = s + a - p, 4
                elif k in (R_32, R_32S):
                    want, size = s + a, 4
                elif k in GOT:
                    g = slot_at.get((n, si))
                    if g is None:
                        fail(f"{path}: symbol {si} has no slot")
                        continue
                    want, size = g + a - p, 4
                    slot = read(g, 8)
                    held = None if slot is None else \
                        struct.unpack("<Q", slot)[0]
                    # an imported name's slot is
                    # filled by the loader
                    if held not in (s, 0):
                        fail(f"{path}: the slot at {g:#x} holds "
                             f"{held:#x}, not {s:#x}")
                elif k == 0:
                    continue
                else:
                    fail(f"{path}: relocation {k} is not known")
                    continue
                count += 1
                if not alloc:
                    # not loaded: read by its place in
                    # the file, which the map lacks
                    continue
                got = read(p, size)
                if got is None:
                    fail(f"{path}: {p:#x} is not in the program")
                    continue
                mask = (1 << (8 * size)) - 1
                have = int.from_bytes(got, "little")
                if have != want & mask:
                    fail(f"{path}: at {p:#x}, relocation {k}: the "
                         f"program has {have:#x}, and "
                         f"{want & mask:#x} is right")
                if k == R_64 and pie and moves and s != 0:
                    if relative.get(p) != want:
                        fail(f"{path}: at {p:#x} the loader is "
                             f"not told to add the base")
    if bad:
        print(f"verify-relocations: {bad} of {count} are wrong")
        return 1
    return 0


sys.exit(main())
