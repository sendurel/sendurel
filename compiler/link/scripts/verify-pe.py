#!/usr/bin/env python3
# compiler/link/scripts/verify-pe.py
#   verify-pe.py [--entry <name>]
#     <program.exe> <object>...
#   verify-pe.py --dlls <program.exe>
# Checks a program for Windows against the COFF
# objects it was linked from, with no help from
# the linker that wrote it, so it reads the own
# linker's program and lld's alike.
# - Each section of an object is found in the
#   program by its bytes.
# - Each relocation is decoded from the
#   program: the address it reaches.
# - A relocation to a symbol the object defines
#   must reach that symbol: its section, found
#   as above, plus its offset. A section with
#   no bytes (.bss) is placed by the first
#   relocation that reaches it, and every other
#   one must agree.
# - A relocation to an imported name must reach
#   that name's slot in the table of imports,
#   or a jump through it.
# - A relocation to a name another of the
#   objects defines must reach it there. Give
#   every object of the link, the routines
#   object of sndl.link too.
# - An object may be an ELF object, as the
#   proper compiler writes for both systems: it
#   is read as the own linker takes it
#   (coff.sndl), its addends in the bytes.
# - The program and its objects are of x64 or of
#   ARM64. There an address is made in two
#   steps: `adrp` gives its page, and `add` or a
#   load the rest. Each `adrp` must reach the
#   page of its symbol; each second step is put
#   together with the page of an `adrp` in the
#   same section for the same symbol, and must
#   reach the symbol. The instruction must be of
#   the kind its relocation is for, and its other
#   bits those of the object.
# - Each 64-bit address must be listed in the
#   base relocations, and nothing else is.
# - The table of functions (.pdata) is sorted,
#   and holds the entries of the objects whose
#   function is in the program, and no other:
#   its start, its end and its unwind
#   information. On ARM64 an entry has a start
#   and unwind information, which has the size.
# With --entry the ELF objects are those of a
# build with one section for each function,
# whose unreached sections are left out: the
# section of the entry is found by the entry
# of the program, each other one by the first
# relocation that reaches it, and the bytes of
# each must be those of the object. A section
# that nothing reached is not looked for.
# With --dlls it only prints the DLLs that the
# program imports, one a line.
# Exit code 0 when all agree.
import struct
import sys


def fail(text):
    print("verify-pe: " + text)
    sys.exit(1)


# ---- ARM64
#
# The relocations of an instruction, by the names
# used here: "branch", "page", "add" and "load".
# The others are as those of x64: 1 an address, 3
# one from the base, 4 an offset.

ARM = 0xaa64
COFF_ARM = {2: 3, 3: "branch", 4: "page", 6: "add", 7: "load",
            14: 1, 17: 4}
# of ELF, with the scale a load must have
ELF_ARM = {257: (1, None), 258: (3, None), 275: ("page", None), 277: ("add", None),
           278: ("load", 0), 284: ("load", 1), 285: ("load", 2),
           286: ("load", 3), 299: ("load", 4),
           282: ("branch", None), 283: ("branch", None),
           311: ("page", None), 312: ("load", 3)}


def word(b, at=0):
    return struct.unpack_from("<I", b, at)[0]


def xdata_size(x, at):
    # the bytes of the unwind information of a
    # stretch: one or two words, a word for each
    # end, and the words of the codes
    head = word(x, at)
    n, words, size = head >> 22 & 31, head >> 27, 4
    if n == 0 and words == 0:
        n, words, size = word(x, at + 4) & 0xffff, x[at + 6], 8
    if head >> 21 & 1:
        n = 0
    return size + 4 * n + 4 * words


def load_scale(w):
    # the scale of the offset of a load or a store
    # of one register: `ldr q` has size 0 and 128
    # bits
    if w >> 26 & 1 and w >> 30 == 0 and w >> 23 & 1:
        return 4
    return w >> 30


def arm_field(kind):
    # the bits of an instruction that its relocation
    # writes
    return {"branch": 0x3ffffff, "page": 0x60ffffe0,
            "add": 0xfff << 10, "load": 0xfff << 10}[kind]


def arm_is(kind, w):
    # whether the instruction is one for its
    # relocation: b or bl; adrp; add with no shift;
    # ldr or str with an offset
    if kind == "branch":
        return w & 0x7c000000 == 0x14000000
    if kind == "page":
        return w & 0x9f000000 == 0x90000000
    if kind == "add":
        return w & 0x7fc00000 == 0x11000000
    return w & 0x3b000000 == 0x39000000


def arm_value(kind, w):
    # what the field holds, in bytes: an addend in an
    # object, and in a program the way to go
    if kind == "branch":
        v = (w & 0x3ffffff) << 2
        return v - (1 << 28) if v >> 27 else v
    if kind == "page":
        v = w >> 29 & 3 | (w >> 5 & 0x7ffff) << 2
        return v - (1 << 21) if v >> 20 else v
    v = w >> 10 & 0xfff
    return v if kind == "add" else v << load_scale(w)


def arm_put(kind, w, v):
    # an instruction with its addend in it
    if kind == "branch":
        return w | v >> 2 & 0x3ffffff
    if kind == "page":
        return w | (v & 3) << 29 | (v >> 2 & 0x7ffff) << 5
    return w | (v if kind == "add" else v >> load_scale(w)) << 10


def width(kind):
    return 8 if kind == 1 else 2 if kind == 10 else 4


def read_exe(path):
    b = open(path, "rb").read()
    pe, = struct.unpack_from("<I", b, 0x3c)
    machine, nsec = struct.unpack_from("<HH", b, pe + 4)
    optsize, = struct.unpack_from("<H", b, pe + 20)
    opt = pe + 24
    base, = struct.unpack_from("<Q", b, opt + 24)
    dirs = [struct.unpack_from("<II", b, opt + 112 + 8 * i)
            for i in range(16)]
    secs = []
    at = opt + optsize
    for i in range(nsec):
        vsize, rva, rawsize, rawat = struct.unpack_from(
            "<IIII", b, at + 8)
        secs.append((rva, vsize, b[rawat:rawat + rawsize]))
        at += 40
    return b, base, dirs, secs, machine == ARM


def find_sections(path, osecs, secs):
    # find each section that has bytes
    for s in osecs:
        if not s["data"] or s["name"].startswith(".debug") \
                or s["flags"] & 0xa00 or s["name"] == ".pdata":
            continue
        covered = bytearray(len(s["data"]))
        for off, si, kind in s["rels"]:
            n = width(kind)
            covered[off:off + n] = b"\1" * n
        best, start, run = (0, 0), 0, 0
        for i, c in enumerate(covered):
            if c:
                run = 0
                start = i + 1
            else:
                run += 1
                if run > best[1]:
                    best = (start, run)
        start, run = best
        run = min(run, 256)
        sig = s["data"][start:start + run]
        hits = []
        for srva, vsize, data in secs:
            p = data.find(sig)
            while p >= 0:
                hits.append(srva + p - start)
                p = data.find(sig, p + 1)
        if len(hits) > 1:
            # the whole section must match, but
            # for the fields its relocations
            # patch: a section of zeros and
            # addresses is found by them
            keep = []
            for h in hits:
                for srva, vsize, data in secs:
                    n = len(s["data"])
                    if srva <= h and h + n <= srva + len(data):
                        got = data[h - srva:h - srva + n]
                        if all(c or a == b for a, b, c in
                               zip(got, s["data"], covered)):
                            keep.append(h)
            hits = keep
        if len(hits) == 1:
            s["at"] = hits[0]
        elif s["rels"]:
            fail(f"{path}: {s['name']} is found "
                 f"{len(hits)} times in the program")
        # else it is placed as .bss is, by the
        # first relocation that reaches it


def read_elf_obj(o, arm):
    # the sections that are loaded, as COFF's:
    # (name, data, relocations, flags); the
    # symbols by their place, as COFF's
    if struct.unpack_from("<H", o, 18)[0] != (183 if arm else 62):
        fail("an object is of another machine")
    shoff, = struct.unpack_from("<Q", o, 0x28)
    shnum, shstr = struct.unpack_from("<HH", o, 0x3c)
    # section 0 has what the header has no room for
    if shnum == 0:
        shnum, = struct.unpack_from("<Q", o, shoff + 32)
    if shstr == 0xffff:
        shstr, = struct.unpack_from("<I", o, shoff + 40)
    sh = [struct.unpack_from("<IIQQQQIIQQ", o, shoff + 64 * i)
          for i in range(shnum)]
    names = sh[shstr][4]
    keep = {}
    osecs = []
    for i, (nm, kind, flags, addr, off, size, link, info, al,
            es) in enumerate(sh):
        if flags & 2 and kind in (1, 8) and size > 0:
            keep[i] = len(osecs) + 1
            data = bytearray(o[off:off + size]) if kind == 1 else \
                bytearray()
            name = ".pdata" if o[names + nm:names + nm + 6] == \
                b".pdata" else "elf%d" % i
            osecs.append(dict(name=name, data=data, rels=[],
                              flags=0x80 if kind == 8 else 0, at=None))
    syms = {}
    elfsym = {}
    for i, (nm, kind, flags, addr, off, size, link, info, al,
            es) in enumerate(sh):
        if kind != 2:
            continue
        stroff = sh[link][4]
        # the sections of symbols past 16 bits
        far = [s[4] for s in sh if s[1] == 18 and s[6] == i]
        for k in range(1, size // 24):
            n, inf, oth, shn, val, sz = struct.unpack_from(
                "<IBBHQQ", o, off + 24 * k)
            name = o[stroff + n:o.index(b"\0", stroff + n)].decode()
            if inf & 15 in (3, 4) or name == "":
                continue
            cls = 3 if inf >> 4 == 0 else 2
            is_abs = shn == 0xfff1
            if shn == 0xffff:
                shn, = struct.unpack_from("<I", o, far[0] + 4 * k)
            sec = -1 if is_abs else keep.get(shn, 0)
            if shn != 0 and not is_abs and shn not in keep:
                continue
            elfsym[k] = len(syms)
            syms[len(syms)] = (name, val, sec, cls)
    imps = {}
    for i, (nm, kind, flags, addr, off, size, link, info, al,
            es) in enumerate(sh):
        if kind != 4 or info not in keep:
            continue
        osec = osecs[keep[info] - 1]
        for k in range(size // 24):
            at, inf, add = struct.unpack_from("<QQq", o, off + 24 * k)
            si, t = inf >> 32, inf & 0xffffffff
            if t in ((311, 312) if arm else (9,)):
                n = "__imp_" + syms[elfsym[si]][0]
                if n not in imps:
                    imps[n] = len(syms)
                    syms[len(syms)] = (n, 0, 0, 2)
                target = imps[n]
            else:
                target = elfsym[si]
            if arm:
                if t not in ELF_ARM:
                    fail("relocation %d of ELF is not known" % t)
                kind, scale = ELF_ARM[t]
                if kind == 1:
                    struct.pack_into("<q", osec["data"], at, add)
                elif kind == 3:
                    struct.pack_into("<i", osec["data"], at, add)
                else:
                    w = word(osec["data"], at)
                    if scale is not None and (
                            not arm_is(kind, w) or load_scale(w) != scale):
                        fail("%s+%#x: relocation %d of ELF is on another "
                             "instruction" % (osec["name"], at, t))
                    struct.pack_into("<I", osec["data"], at,
                                     arm_put(kind, w, add))
                osec["rels"].append((at, target, kind))
            elif t == 1:
                struct.pack_into("<q", osec["data"], at, add)
                osec["rels"].append((at, target, 1))
            elif t in (2, 4, 9):
                struct.pack_into("<i", osec["data"], at, add + 4)
                osec["rels"].append((at, target, 4))
            elif t == 10:
                struct.pack_into("<i", osec["data"], at, add)
                osec["rels"].append((at, target, 3))
            else:
                fail("relocation %d of ELF is not known" % t)
    for s in osecs:
        s["data"] = bytes(s["data"])
    return osecs, syms


def same_bytes(s, have):
    # the bytes of a section but for the fields
    # its relocations patch
    want = bytearray(s["data"])
    have = bytearray(have)
    for off, si, kind in s["rels"]:
        n = width(kind)
        want[off:off + n] = have[off:off + n] = bytes(n)
    return want == have


def main():
    args = sys.argv[1:]
    entry = None
    only_dlls = args[0] == "--dlls"
    if only_dlls:
        args = args[1:]
    if args[0] == "--entry":
        entry = args[1]
        args = args[2:]
    b, base, dirs, secs, arm = read_exe(args[0])

    def mem(rva, n):
        for srva, vsize, data in secs:
            if srva <= rva < srva + max(vsize, len(data)):
                d = data[rva - srva:rva - srva + n]
                return d + bytes(n - len(d))
        return None

    # the names of the slots of the imports
    def text(rva):
        n = b""
        while mem(rva, 1) != b"\0":
            n += mem(rva, 1)
            rva += 1
        return n.decode()

    slots = {}
    irva, isize = dirs[1]
    at = irva
    while irva:
        lookup, _, _, name, iat = struct.unpack("<IIIII", mem(at, 20))
        if lookup == 0 and iat == 0:
            break
        if only_dlls:
            print(text(name))
        k = 0
        while True:
            hint, = struct.unpack("<Q", mem(lookup + 8 * k, 8))
            if hint == 0:
                break
            slots[iat + 8 * k] = text(hint + 2)
            k += 1
        at += 20

    if only_dlls:
        return 0

    # the 64-bit addresses the loader moves
    listed = set()
    rrva, rsize = dirs[5]
    at = rrva
    while at < rrva + rsize:
        page, size = struct.unpack("<II", mem(at, 8))
        if size < 8:
            break
        for i in range((size - 8) // 2):
            e, = struct.unpack("<H", mem(at + 8 + 2 * i, 2))
            if e >> 12 == 10:
                listed.add(page + (e & 0xfff))
        at += size

    def import_at(rva):
        # the slot itself, or a jump through it
        if rva in slots:
            return slots[rva]
        if arm:
            # adrp x16; ldr x16, [x16, n]; br x16
            code = mem(rva, 12)
            if not code:
                return None
            a, l, j = struct.unpack("<III", code)
            if a & 0x9f00001f != 0x90000010 or \
                    l & 0xffc003ff != 0xf9400210 or j != 0xd61f0200:
                return None
            return slots.get((rva & ~4095) + (arm_value("page", a) << 12)
                             + arm_value("load", l))
        code = mem(rva, 6)
        if code and code[:2] == b"\xff\x25":
            d, = struct.unpack("<i", code[2:])
            return slots.get(rva + 6 + d)
        return None

    wanted = set()
    count = 0
    parsed = []
    for path in args[1:]:
        o = open(path, "rb").read()
        if o[:4] == b"\x7fELF":
            osecs, syms = read_elf_obj(o, arm)
            if entry is None:
                find_sections(path, osecs, secs)
            parsed.append((path, osecs, syms))
            continue
        nsec, = struct.unpack_from("<H", o, 2)
        symat, nsym = struct.unpack_from("<II", o, 8)
        strs = symat + 18 * nsym
        osecs = []
        for i in range(nsec):
            h = 20 + 40 * i
            name = o[h:h + 8].rstrip(b"\0").decode()
            if name.startswith("/"):
                p = strs + int(name[1:])
                name = o[p:o.index(b"\0", p)].decode()
            (vsize, va, rawsize, rawat, relat, _, nrel, _,
             flags) = struct.unpack_from("<IIIIIIHHI", o, h + 8)
            data = o[rawat:rawat + rawsize] if rawat else b""
            if nrel == 0xffff and flags & 0x01000000:
                # the first one holds the number
                nrel = struct.unpack_from("<I", o, relat)[0] - 1
                relat += 10
            rels = [struct.unpack_from("<IIH", o, relat + 10 * j)
                    for j in range(nrel)]
            if arm:
                for r in rels:
                    if r[2] not in COFF_ARM:
                        fail(f"{path}: relocation {r[2]} is not known")
                rels = [(r[0], r[1], COFF_ARM[r[2]]) for r in rels]
            osecs.append(dict(name=name, data=data, rels=rels,
                              flags=flags, at=None))
        if struct.unpack_from("<H", o)[0] != (ARM if arm else 0x8664):
            fail(f"{path} is of another machine")
        syms = {}
        i = 0
        while i < nsym:
            e = symat + 18 * i
            if o[e:e + 4] == b"\0\0\0\0":
                off, = struct.unpack_from("<I", o, e + 4)
                end = o.index(b"\0", strs + off)
                name = o[strs + off:end].decode()
            else:
                name = o[e:e + 8].rstrip(b"\0").decode()
            value, sec, _, cls, naux = struct.unpack_from(
                "<IhHBB", o, e + 8)
            syms[i] = (name, value, sec, cls)
            i += 1 + naux

        find_sections(path, osecs, secs)
        parsed.append((path, osecs, syms))

    # the names that the objects define
    defined = {}
    for path, osecs, syms in parsed:
        for name, value, sec, cls in syms.values():
            if cls == 2 and sec > 0:
                defined[name] = (osecs[sec - 1], value)

    # where each section belongs, and those to
    # check: with an entry, a section is checked
    # once something reached it
    home = {}
    todo = []
    for path, osecs, syms in parsed:
        for s in osecs:
            home[id(s)] = (path, osecs, syms, s)
    if entry is not None:
        s, value = defined[entry]
        rva, = struct.unpack_from(
            "<I", b, struct.unpack_from("<I", b, 0x3c)[0] + 40)
        s["at"] = rva - value
    for h in home.values():
        if h[3]["at"] is not None:
            todo.append(h)

    late = []
    while todo:
        path, osecs, syms, s = todo.pop()
        # the pages that the `adrp`s reach, by the
        # symbol and the addend
        pages = {}
        for off, si, kind in s["rels"]:
            if kind != "page":
                continue
            w = word(mem(s["at"] + off, 4))
            key = (si, arm_value(kind, word(s["data"], off)))
            page = (s["at"] + off & ~4095) + (arm_value(kind, w) << 12)
            if pages.setdefault(key, page) != page:
                fail(f"{path}: {s['name']}+{off:#x} to {syms[si][0]}: "
                     f"two pages for one address")
        for off, si, kind in s["rels"]:
            name, value, sec, cls = syms[si]
            p = s["at"] + off
            where = f"{path}: {s['name']}+{off:#x} to {name}"
            if kind in ("branch", "page", "add", "load"):
                w, was = word(mem(p, 4)), word(s["data"], off)
                rest = 0xffffffff ^ arm_field(kind)
                if not arm_is(kind, w) or w & rest != was & rest:
                    fail(f"{where}: the instruction is {w:08x}, and "
                         f"{was:08x} in the object")
                inplace = arm_value(kind, was)
                if kind == "branch":
                    target = p + arm_value(kind, w)
                elif kind == "page":
                    # checked with the step after it, or
                    # below when the symbol is placed
                    late.append((where, s, si, syms, osecs, inplace,
                                 pages[si, inplace]))
                    count += 1
                    continue
                elif (si, inplace) not in pages:
                    fail(f"{where}: no adrp for it")
                else:
                    target = pages[si, inplace] + arm_value(kind, w)
            elif kind == 1:
                have, = struct.unpack("<Q", mem(p, 8))
                inplace, = struct.unpack_from("<q", s["data"], off)
                target = have - base
                if sec != -1:
                    wanted.add(p)
            elif kind == 3:
                target, = struct.unpack("<I", mem(p, 4))
                inplace, = struct.unpack_from("<i", s["data"], off)
            elif 4 <= kind <= 9:
                d, = struct.unpack("<i", mem(p, 4))
                inplace, = struct.unpack_from("<i", s["data"], off)
                target = p + kind + d
            else:
                fail(f"{where}: relocation {kind} is not known")
            count += 1
            target -= inplace
            if sec == 0 and name in defined:
                t, value = defined[name]
                sec = 1
            elif sec > 0:
                t = osecs[sec - 1]
            if sec > 0:
                if t["at"] is None:
                    t["at"] = target - value
                    if entry is not None:
                        if t["data"] and not same_bytes(
                                t, mem(t["at"], len(t["data"]))):
                            fail(f"{where}: the bytes there are "
                                 f"not the section's")
                        todo.append(home[id(t)])
                if target != t["at"] + value:
                    fail(f"{where}: reaches {target:#x}, and "
                         f"the symbol is at {t['at'] + value:#x}")
            elif sec == 0:
                plain = name[6:] if name.startswith("__imp_") \
                    else name
                got = import_at(target)
                if name.startswith("__imp_"):
                    if slots.get(target) != plain:
                        fail(f"{where}: not the slot of {plain}")
                elif got is not None:
                    if got != plain:
                        fail(f"{where}: reaches the import {got}")
                elif name == "__ImageBase":
                    if target != 0:
                        fail(f"{where}: not the base")
                else:
                    fail(f"{where}: no object defines it and "
                         f"it reaches no import")
    # each `adrp`, now that the sections are placed
    for where, s, si, syms, osecs, add, page in late:
        name, value, sec, cls = syms[si]
        if sec == 0 and name in defined:
            t, value = defined[name]
        elif sec > 0:
            t = osecs[sec - 1]
        elif name.startswith("__imp_"):
            if not any(at & ~4095 == page and n == name[6:]
                       for at, n in slots.items()):
                fail(f"{where}: not the page of the slot")
            continue
        elif sec == 0:
            # the address of an imported function,
            # for a call on the system's stack: that
            # of the jump through its slot, which the
            # step after the `adrp` was checked to
            # reach
            if not any(import_at(at) == name
                       for at in range(page, page + 4096, 4)):
                fail(f"{where}: no object defines it, and the "
                     f"page has no jump to the import")
            continue
        else:
            fail(f"{where}: no object defines it")
        if t["at"] is None:
            fail(f"{where}: nothing says where it is")
        if t["at"] + value + add & ~4095 != page:
            fail(f"{where}: reaches the page {page:#x}, and the "
                 f"address is {t['at'] + value + add:#x}")
    # the table of functions
    # an entry of ARM64 has no end: the size of the
    # stretch is in its unwind information
    prva, psize = dirs[3]
    esize = 8 if arm else 12
    table = {}
    last = 0
    for k in range(psize // esize):
        if arm:
            start, info = struct.unpack("<II", mem(prva + 8 * k, 8))
            if info & 3:
                fail(f"entry {k} of .pdata is packed")
            end = start + 4 * (word(mem(info, 4)) & 0x3ffff)
        else:
            start, end, info = struct.unpack("<III", mem(prva + 12 * k, 12))
        if start < last or end <= start:
            fail(f"entry {k} of .pdata is out of order")
        last = end
        table[start] = (end, info)
    if len(table) * esize != psize:
        fail("two entries of .pdata start at one address")
    for path, osecs, syms in parsed:
        for s in osecs:
            if s["name"] != ".pdata":
                continue
            if len(s["rels"]) != len(s["data"]) // 4:
                fail(f"{path}: an entry of .pdata has no relocation")
            for off in range(0, len(s["data"]), esize):
                got = []
                three = [r for r in s["rels"] if off <= r[0] < off + esize] \
                    if len(s["data"]) < 1200 else \
                    s["rels"][off // 4:off // 4 + esize // 4]
                for at, si, kind in sorted(three):
                    name, value, sec, cls = syms[si]
                    add, = struct.unpack_from("<I", s["data"], at)
                    got.append((osecs[sec - 1], value + add))
                fn, start = got[0]
                if fn["at"] is None:
                    continue
                have = table.pop(fn["at"] + start, None)
                if have is None:
                    fail(f"{path}: an entry of .pdata is not in the table")
                if not arm and have[0] != fn["at"] + got[1][1]:
                    fail(f"{path}: an entry of .pdata has another end")
                x, xoff = got[-1]
                n = xdata_size(x["data"], xoff) if arm else \
                    4 + (x["data"][xoff + 2] + 1) // 2 * 4
                if mem(have[1], n) != x["data"][xoff:xoff + n]:
                    fail(f"{path}: an entry of .pdata names other "
                         f"unwind information")
                count += 1
    if table:
        fail(f"{len(table)} entries of .pdata are of no object")
    if wanted - listed:
        fail(f"{len(wanted - listed)} addresses are not in the "
             f"base relocations")
    if listed - wanted:
        fail(f"{len(listed - wanted)} base relocations name "
             f"no address")
    if count == 0:
        fail("no relocation was checked")
    return 0


sys.exit(main())
