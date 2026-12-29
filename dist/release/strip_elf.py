#!/usr/bin/env python3
# dist/release/strip_elf.py <program>
# Takes the table of symbols (.symtab, .strtab) out
# of a linked ELF file of 64 bits, for any
# processor, so an archive for ARM64 can be made on
# x64 with no other binutils. The section headers
# are written again without them. What is loaded
# does not change by a byte.
import struct
import sys

path = sys.argv[1]
data = open(path, "rb").read()
if data[:6] != b"\x7fELF\x02\x01":
    sys.exit("strip_elf: %s is not an ELF file of 64 bits" % path)
shoff = struct.unpack_from("<Q", data, 40)[0]
phoff = struct.unpack_from("<Q", data, 32)[0]
phsize, phnum, shsize, shnum, shstr = struct.unpack_from("<5H", data, 54)
heads = [list(struct.unpack_from("<IIQQQQIIQQ", data, shoff + i * shsize))
         for i in range(shnum)]
SYMTAB, NOBITS = 2, 8
drop = set()
for i, h in enumerate(heads):
    if h[1] == SYMTAB:
        drop |= {i, h[6]}
if not drop:
    sys.exit(0)
if shstr in drop:
    sys.exit("strip_elf: the names of the sections are in the table")
# the end of what the loader reads
end = max([phoff + phsize * phnum]
          + [struct.unpack_from("<Q", data, phoff + i * phsize + 8)[0]
             + struct.unpack_from("<Q", data, phoff + i * phsize + 32)[0]
             for i in range(phnum)])
out = bytearray(data[:end])
number = {}
kept = []
for i, h in enumerate(heads):
    if i in drop:
        continue
    number[i] = len(kept)
    if i > 0 and h[1] != NOBITS and h[4] + h[5] > end:
        # a part that is not loaded moves down
        align = max(h[8], 1)
        out += bytes(-len(out) % align)
        body = data[h[4]:h[4] + h[5]]
        h[4] = len(out)
        out += body
    kept.append(h)
for h in kept:
    h[6] = number.get(h[6], 0)
out += bytes(-len(out) % 8)
at = len(out)
for h in kept:
    out += struct.pack("<IIQQQQIIQQ", *h)
struct.pack_into("<Q", out, 40, at)
struct.pack_into("<2H", out, 60, len(kept), number[shstr])
open(path, "wb").write(out)
print("strip_elf: %d bytes, from %d" % (len(out), len(data)))
