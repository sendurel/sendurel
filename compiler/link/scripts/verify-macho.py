#!/usr/bin/env python3
# compiler/link/scripts/verify-macho.py
# Reads a program for macOS on arm64 and checks
# what dyld and the kernel check before they
# run it, as far as their sources say it:
#   - the segments: pages of 16 KB, in order,
#     none over another, __LINKEDIT last and up
#     to the end of the file; before it there
#     may be __DWARF, which is not loaded;
#   - the tables of __LINKEDIT in dyld's order;
#   - the chained fixups: every chain walked,
#     each address inside the program, each
#     import a name of a library loaded;
#   - the stubs: each jumps through the pointer
#     of the name that the indirect symbols
#     give it;
#   - the signature: each hash worked out again.
# It works on a program of ld64.lld too.
#   verify-macho.py <program>
#   verify-macho.py <program> --like <other>
# With --like the two must have the same
# structure: segments and their rights, kinds
# of load commands, libraries, imported names,
# marks, and an entry in the code; and the first
# must ask for the hardened runtime.
# It is no proof that a program runs on a Mac.
import hashlib
import struct
import sys

PAGE = 0x4000
BASE = 0x100000000
LC = {
    0x19: "SEGMENT_64", 0x2: "SYMTAB", 0xb: "DYSYMTAB",
    0xe: "LOAD_DYLINKER", 0x1b: "UUID", 0x32: "BUILD_VERSION",
    0x2a: "SOURCE_VERSION", 0x80000028: "MAIN", 0xc: "LOAD_DYLIB",
    0x26: "FUNCTION_STARTS", 0x29: "DATA_IN_CODE",
    0x1d: "CODE_SIGNATURE", 0x80000033: "DYLD_EXPORTS_TRIE",
    0x80000034: "DYLD_CHAINED_FIXUPS",
}


class Bad(Exception):
    pass


def need(ok, text):
    if not ok:
        raise Bad(text)


def cstr(b, at):
    return b[at:b.index(b"\0", at)].decode()


def uleb(b, at):
    x = shift = 0
    while True:
        c = b[at]
        at += 1
        x |= (c & 0x7f) << shift
        shift += 7
        if c < 0x80:
            return x, at


class Program:
    def __init__(self, path):
        self.b = b = open(path, "rb").read()
        magic, cpu, _, kind, ncmds, size, self.flags, _ = struct.unpack_from(
            "<8I", b, 0)
        need(magic == 0xfeedfacf and cpu == 0x0100000c, "not arm64 Mach-O")
        need(kind == 2, "not a program")
        self.segs = []
        self.sects = []
        self.cmds = []
        self.tables = {}
        self.libs = []
        self.entry = None
        at = 32
        for _ in range(ncmds):
            cmd, n = struct.unpack_from("<2I", b, at)
            need(n % 8 == 0 and n >= 8, "a command of an odd size")
            self.cmds.append(LC.get(cmd, hex(cmd)))
            if cmd == 0x19:
                name = b[at + 8:at + 24].rstrip(b"\0").decode()
                vm, vmsize, off, fsize, maxp, initp, ns, fl = \
                    struct.unpack_from("<4Q4I", b, at + 24)
                self.segs.append(dict(name=name, vm=vm, vmsize=vmsize,
                                      off=off, fsize=fsize, prot=initp,
                                      maxprot=maxp, flags=fl))
                for k in range(ns):
                    h = at + 72 + 80 * k
                    addr, sz, so, al, _, _, sfl, r1, r2 = \
                        struct.unpack_from("<2Q7I", b, h + 32)
                    self.sects.append(dict(
                        name=b[h:h + 16].rstrip(b"\0").decode(),
                        seg=name, addr=addr, size=sz, off=so, align=al,
                        flags=sfl, r1=r1, r2=r2))
            elif cmd in (0x80000034, 0x80000033, 0x26, 0x29, 0x1d):
                self.tables[LC[cmd]] = struct.unpack_from("<2I", b, at + 8)
            elif cmd == 0x2:
                so, ns, st, ss = struct.unpack_from("<4I", b, at + 8)
                self.tables["symbols"] = (so, 16 * ns)
                self.tables["strings"] = (st, ss)
            elif cmd == 0xb:
                f = struct.unpack_from("<18I", b, at + 8)
                self.dysym = f
                self.tables["indirect"] = (f[12], 4 * f[13])
            elif cmd == 0xc:
                self.libs.append(
                    cstr(b, at + struct.unpack_from("<I", b, at + 8)[0]))
            elif cmd == 0xe:
                self.dyld = cstr(b, at + 12)
            elif cmd == 0x80000028:
                self.entry, self.stack = struct.unpack_from("<2Q", b, at + 8)
            elif cmd == 0x1b:
                self.uuid = b[at + 8:at + 24]
            elif cmd == 0x32:
                self.build = struct.unpack_from("<3I", b, at + 8)
            at += n
        need(at == 32 + size, "the commands have another size")
        self.commands_end = at

    def seg(self, name):
        for s in self.segs:
            if s["name"] == name:
                return s
        return None

    def at(self, addr):
        for s in self.segs:
            if s["vm"] <= addr < s["vm"] + s["fsize"] and s["vm"]:
                return addr - s["vm"] + s["off"]
        raise Bad("address %x is in no bytes of the file" % addr)

    def segments(self):
        b, segs = self.b, self.segs
        need(segs[0]["name"] == "__PAGEZERO" and segs[0]["vm"] == 0
             and segs[0]["vmsize"] == BASE and segs[0]["prot"] == 0,
             "no __PAGEZERO of 4 GB")
        text = segs[1]
        need(text["name"] == "__TEXT" and text["off"] == 0
             and text["vm"] == BASE, "__TEXT does not start the file")
        need(text["prot"] == 5 and text["maxprot"] == 5, "__TEXT's rights")
        need(text["fsize"] >= self.commands_end, "the commands leave __TEXT")
        need(segs[-1]["name"] == "__LINKEDIT", "__LINKEDIT is not last")
        end_vm, end_off = BASE, 0
        for s in segs[1:]:
            need(s["vm"] % PAGE == 0 and s["off"] % PAGE == 0,
                 s["name"] + " is not at a page")
            # ld64.lld gives __LINKEDIT its size in the file
            need(s["vmsize"] % PAGE == 0 or s["name"] == "__LINKEDIT",
                 s["name"] + ": size in memory")
            need(s["vm"] >= end_vm and s["off"] >= end_off,
                 s["name"] + " lies over the one before")
            if s["name"] == "__DWARF":
                # for a debugger alone: in the file, with
                # no memory and no rights, before __LINKEDIT
                need(s["vmsize"] == 0 and s["prot"] == 0,
                     "__DWARF is loaded")
                need(s is segs[-2], "__DWARF is not before __LINKEDIT")
                end_off = s["off"] + s["fsize"]
                continue
            need(s["fsize"] <= s["vmsize"], s["name"] + ": more file than memory")
            need(s["vmsize"] > 0, s["name"] + " is empty")
            need(not (s["prot"] & 2 and s["prot"] & 4),
                 s["name"] + " is writable and executable")
            end_vm, end_off = s["vm"] + s["vmsize"], s["off"] + s["fsize"]
        need(end_off == len(b), "__LINKEDIT does not end the file")
        need(segs[-1]["prot"] == 1, "__LINKEDIT's rights")
        dc = self.seg("__DATA_CONST")
        if dc:
            need(dc["flags"] & 0x10, "__DATA_CONST is not made read only")
        for t in self.sects:
            g = self.seg(t["seg"])
            if g["name"] == "__DWARF":
                # no memory: only its place in the file
                need(t["flags"] == 0x02000000,
                     t["name"] + " is not marked for a debugger")
                need(g["off"] <= t["off"] and
                     t["off"] + t["size"] <= g["off"] + g["fsize"],
                     t["name"] + " leaves its segment's bytes")
                continue
            need(g["vm"] <= t["addr"] and
                 t["addr"] + t["size"] <= g["vm"] + g["vmsize"],
                 t["name"] + " leaves its segment")
            need(t["addr"] % (1 << t["align"]) == 0, t["name"] + ": alignment")
            # a section of zeros, also one of a thread,
            # has no bytes in the file
            if t["flags"] & 0xff not in (1, 0x12):
                need(t["off"] == t["addr"] - g["vm"] + g["off"],
                     t["name"] + ": its place in the file")
                need(t["off"] + t["size"] <= g["off"] + g["fsize"],
                     t["name"] + " leaves its segment's bytes")
        need(self.flags & 0x200000, "not MH_PIE")
        need(self.flags & 0x85 == 0x85, "the header's flags")
        need(self.dyld == "/usr/lib/dyld", "no dyld")
        need("/usr/lib/libSystem.B.dylib" in self.libs, "no libSystem")
        need(any(self.uuid), "no number (LC_UUID)")
        need(self.build[0] == 1, "not for macOS")
        tx = [t for t in self.sects if t["name"] == "__text"][0]
        e = BASE + self.entry
        need(tx["addr"] <= e < tx["addr"] + tx["size"] and e % 4 == 0,
             "the entry is not in the code")

    def linkedit(self):
        le = self.segs[-1]
        order = ["DYLD_CHAINED_FIXUPS", "DYLD_EXPORTS_TRIE",
                 "FUNCTION_STARTS", "DATA_IN_CODE", "symbols", "indirect",
                 "strings", "CODE_SIGNATURE"]
        end = le["off"]
        for name in order:
            if name not in self.tables:
                continue
            off, size = self.tables[name]
            if size == 0:
                continue
            need(off >= end, name + " lies over the table before")
            need(off % (16 if name == "CODE_SIGNATURE" else
                        4 if name == "indirect" else 8) == 0,
                 name + ": alignment")
            end = off + size
        need(end == le["off"] + le["fsize"], "the tables do not fill __LINKEDIT")
        for name in ("DYLD_CHAINED_FIXUPS", "symbols", "strings",
                     "CODE_SIGNATURE"):
            need(name in self.tables, "no " + name)

    def symbols(self):
        b = self.b
        so, n = self.tables["symbols"]
        st, ss = self.tables["strings"]
        out = []
        for k in range(n // 16):
            x, kind, sect, desc, value = struct.unpack_from(
                "<IBBHQ", b, so + 16 * k)
            need(x < ss, "a symbol's name is outside the strings")
            out.append((cstr(b, st + x), kind, sect, desc, value))
        f = self.dysym
        need(f[0] == 0 and f[2] == f[1] and f[4] == f[2] + f[3]
             and f[4] + f[5] == len(out), "the groups of the symbols")
        for k, (name, kind, sect, desc, value) in enumerate(out):
            if k >= f[4]:
                need(kind == 1, name + " is not undefined")
                need(1 <= desc >> 8 <= len(self.libs), name + ": its library")
            else:
                need(kind & 0xe == 0xe and 1 <= sect <= len(self.sects),
                     name + ": its section")
                need((kind & 1 == 1) == (k >= f[2]), name + ": its group")
        return out

    def fixups(self):
        """Walks the chains. Gives {address: name or target}."""
        b = self.b
        off, size = self.tables["DYLD_CHAINED_FIXUPS"]
        ver, starts, imps, syms, nimp, fmt, sfmt = struct.unpack_from(
            "<7I", b, off)
        need(ver == 0 and fmt == 1 and sfmt == 0, "another form of fixups")
        need(starts + 4 <= size and imps + 4 * nimp <= syms <= size,
             "the fixups' parts")
        names = []
        for k in range(nimp):
            x = struct.unpack_from("<I", b, off + imps + 4 * k)[0]
            lib = x & 0xff
            need(1 <= lib <= len(self.libs), "an import of no library")
            need(off + syms + (x >> 9) < off + size, "an import's name")
            names.append(cstr(b, off + syms + (x >> 9)))
        s = off + starts
        count = struct.unpack_from("<I", b, s)[0]
        need(count == len(self.segs), "starts for another count of segments")
        image_end = self.segs[-1]["vm"] + self.segs[-1]["vmsize"]
        found = {}
        for k in range(count):
            so = struct.unpack_from("<I", b, s + 4 + 4 * k)[0]
            if so == 0:
                continue
            g = s + so
            gsize, page, form, segoff, maxp, pages = struct.unpack_from(
                "<IHHQIH", b, g)
            seg = self.segs[k]
            need(page == PAGE, "a page of another size")
            need(form in (2, 6), "pointers of another form")
            need(segoff == seg["vm"] - BASE, "starts at another segment")
            need(gsize == (22 + 2 * pages + 7) // 8 * 8,
                 "the size of a segment's starts")
            need(pages * PAGE <= seg["vmsize"], "more pages than the segment")
            need(seg["prot"] & 2, seg["name"] + " has fixups and is not writable")
            for p in range(pages):
                first = struct.unpack_from("<H", b, g + 22 + 2 * p)[0]
                if first == 0xffff:
                    continue
                addr = seg["vm"] + p * PAGE + first
                while True:
                    need(addr + 8 <= seg["vm"] + p * PAGE + PAGE,
                         "a chain leaves its page")
                    need(addr not in found, "a chain meets itself")
                    v = struct.unpack_from("<Q", b, self.at(addr))[0]
                    nxt = (v >> 51) & 0xfff
                    if v >> 63:
                        need(v & 0xffffff < nimp, "a pointer to no import")
                        found[addr] = names[v & 0xffffff]
                    else:
                        to = v & 0xfffffffff
                        if form == 6:
                            to += BASE
                        need(BASE <= to <= image_end,
                             "a pointer to outside the program: %x" % to)
                        found[addr] = to
                    if nxt == 0:
                        break
                    addr += 4 * nxt
        return found, names

    def stubs(self, found, syms):
        b = self.b
        ind_off, ind_size = self.tables["indirect"]
        ind = struct.unpack_from("<%dI" % (ind_size // 4), b, ind_off)
        got = [t for t in self.sects if t["flags"] & 0xff == 6]
        for t in got:
            need(t["seg"] == "__DATA_CONST",
                 "the pointers to names are not in __DATA_CONST")
            for k in range(t["size"] // 8):
                x = ind[t["r1"] + k]
                addr = t["addr"] + 8 * k
                if x & 0x80000000:
                    need(not isinstance(found.get(addr, 0), str),
                         "a local pointer is bound to a name")
                else:
                    need(found.get(addr) == syms[x][0],
                         "pointer %x is not bound to %s" % (addr, syms[x][0]))
        n = 0
        for t in self.sects:
            if t["flags"] & 0xff != 8:
                continue
            need(t["r2"] == 12 and t["size"] % 12 == 0, "the size of a stub")
            for k in range(t["size"] // 12):
                p = t["addr"] + 12 * k
                a, l, br = struct.unpack_from("<3I", b, self.at(p))
                need(a & 0x9f00001f == 0x90000010, "a stub: no adrp x16")
                need(l & 0xffc003ff == 0xf9400210, "a stub: no ldr x16")
                need(br == 0xd61f0200, "a stub: no br x16")
                imm = ((a >> 29) & 3) | ((a >> 3) & 0x1ffffc)
                if imm & 0x100000:
                    imm -= 0x200000
                slot = ((p >> 12) + imm << 12) + ((l >> 10) & 0xfff) * 8
                name = syms[ind[t["r1"] + k]][0]
                need(found.get(slot) == name,
                     "the stub of %s jumps through %x" % (name, slot))
                n += 1
        return n

    def exports(self):
        if "DYLD_EXPORTS_TRIE" not in self.tables:
            return {}
        off, size = self.tables["DYLD_EXPORTS_TRIE"]
        b = self.b[off:off + size]
        out = {}

        def walk(at, name, depth):
            need(depth < 64 and at < len(b), "the exports: a broken tree")
            n, p = uleb(b, at)
            if n:
                flags, q = uleb(b, p)
                out[name], _ = uleb(b, q)
            p += n
            kids = b[p]
            p += 1
            for _ in range(kids):
                label = cstr(b, p)
                p += len(label) + 1
                child, p = uleb(b, p)
                walk(child, name + label, depth + 1)
        if size:
            walk(0, "", 0)
        return out

    def signature(self):
        b = self.b
        off, size = self.tables["CODE_SIGNATURE"]
        need(off + size == len(b), "the signature does not end the file")
        magic, length, count = struct.unpack_from(">3I", b, off)
        need(magic == 0xfade0cc0 and length <= size, "no super blob")
        cd = None
        for k in range(count):
            kind, at = struct.unpack_from(">2I", b, off + 12 + 8 * k)
            if kind == 0:
                cd = off + at
        need(cd is not None, "no code directory")
        (magic, length, version, flags, hash_off, ident_off, nspecial,
         ncode, limit, hsize, htype, platform, pshift) = struct.unpack_from(
            ">9I4B", b, cd)
        need(magic == 0xfade0c02, "no code directory")
        need(version >= 0x20400, "an old code directory")
        need(flags & 2, "not ad hoc")
        need(hsize == 32 and htype == 2, "not SHA-256")
        if flags & 0x10000:
            need(version >= 0x20500 and ident_off >= 96 and
                 struct.unpack_from(">I", b, cd + 88)[0] >= 0xa0000,
                 "the hardened runtime has no version")
        need(limit == off, "the signature covers another size")
        page = 1 << pshift
        need(ncode == (limit + page - 1) // page, "the count of hashes")
        need(hash_off + 32 * ncode <= length, "the hashes leave the blob")
        base, lim, fl = struct.unpack_from(">3Q", b, cd + 64)
        text = self.seg("__TEXT")
        need(base == text["off"] and lim == text["fsize"] and fl & 1,
             "the signature names another segment of code")
        ident = cstr(b, cd + ident_off)
        for k in range(ncode):
            piece = b[k * page:min((k + 1) * page, limit)]
            want = hashlib.sha256(piece).digest()
            got = b[cd + hash_off + 32 * k:cd + hash_off + 32 * k + 32]
            need(got == want, "hash %d of the signature is wrong" % k)
        return ident, flags, ncode

    def check(self):
        self.segments()
        self.linkedit()
        syms = self.symbols()
        found, names = self.fixups()
        nstubs = self.stubs(found, syms)
        ex = self.exports()
        need(ex.get("__mh_execute_header") == 0, "the start is not exported")
        ident, flags, ncode = self.signature()
        return dict(fixups=len(found), imports=sorted(set(names)),
                    stubs=nstubs, hashes=ncode, ident=ident,
                    sign_flags=flags, symbols=len(syms))


def like(a, b):
    """What the structure of `a` lacks against `b`."""
    out = []

    def same(what, x, y):
        if x != y:
            out.append("%s: %s, the other %s" % (what, x, y))
    # lld writes no lines for a debugger
    same("segments", [(s["name"], s["prot"], s["maxprot"], s["flags"])
                      for s in a.segs if s["name"] != "__DWARF"],
         [(s["name"], s["prot"], s["maxprot"], s["flags"])
          for s in b.segs if s["name"] != "__DWARF"])
    same("commands", sorted(set(a.cmds)), sorted(set(b.cmds)))
    same("libraries", a.libs, b.libs)
    same("flags", hex(a.flags), hex(b.flags))
    same("dyld", a.dyld, b.dyld)
    same("platform and system", a.build[:2], b.build[:2])
    same("stack", a.stack, b.stack)
    fa, na = a.fixups()
    fb, nb = b.fixups()
    same("imports", sorted(set(na)), sorted(set(nb)))
    same("sections of pointers and stubs",
         sorted((t["seg"], t["name"], t["flags"]) for t in a.sects
                if t["flags"] & 0xff in (6, 8)),
         sorted((t["seg"], t["name"], t["flags"]) for t in b.sects
                if t["flags"] & 0xff in (6, 8)))
    # the own linker asks for the hardened runtime
    # (CS_RUNTIME), which lld cannot
    sa, sb = a.signature()[1], b.signature()[1]
    same("signature's flags", hex(sa & ~0x10000), hex(sb & ~0x10000))
    if not sa & 0x10000:
        out.append("the signature does not ask for the hardened runtime")
    return out


def main():
    args = sys.argv[1:]
    if not args:
        print(__doc__ or "usage: verify-macho.py <program> [--like <other>]")
        return 2
    try:
        p = Program(args[0])
        r = p.check()
        if len(args) == 3 and args[1] == "--like":
            q = Program(args[2])
            q.check()
            d = like(p, q)
            if d:
                for line in d:
                    print("differs: " + line)
                return 1
    except Bad as e:
        print("%s: %s" % (args[0], e))
        return 1
    print("%s: ok, %d addresses set at start, %d imports, %d stubs, "
          "%d hashes, %d symbols" % (args[0], r["fixups"], len(r["imports"]),
                                     r["stubs"], r["hashes"], r["symbols"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
