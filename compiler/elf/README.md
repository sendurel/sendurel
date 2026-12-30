# elf

Reading and writing ELF files: objects (`.o`), programs and shared objects of any class, byte order and machine, new objects for any processor, and new programs of x86-64. It is the library the back end uses to write its objects, and a debugger or a tool that reads symbols uses to read them. It uses no other library of the compiler.

```
import sndl/elf
```

A tool reads a file's bytes, looks at its parts, and writes it back.

```
// src/app/main.sndl
import sndl/elf

fn sections(b: Bytes): List<Str>
    | bad: Str =
  let f = elf.read(b)
    on bad(e) => exit bad(e.text)
  var out: List<Str> = []
  for s in f.sections
    out .= push(s.name)
  out
```

## What it reads

- ELF32 and ELF64, little and big endian, for any machine. A file is written back in its own class and byte order.
- `object` and `emptyFile` make ELF64, little endian, for the `machine` given, x86-64 unless said (`emX64`, `emAarch64`). `program` makes a program of x86-64 only.
- Each field has the width of the format: `U16`, `U32` or `U64`, and `I64` for an addend. A field whose width differs between ELF32 and ELF64 is a `U64`.
- `Form` is the class and byte order, worked out by `form(f)` from the identification bytes.

## Types

`File` is a whole file: the fields of its header, its segments, its sections, and the bytes that none of them hold.

```
pub data File = (
  ident: Bytes,
  kind: U16,
  machine: U16,
  version: U32,
  entry: U64,
  flags: U32,
  phoff: U64,
  shoff: U64,
  ehsize: U16,
  phentsize: U16,
  shentsize: U16,
  shstrndx: U32,
  segments: List<Segment>,
  sections: List<Section>,
  extra: List<Piece>,
  size: Int,
)
```

- `sections` starts with the null section, as in the file, so a section's index is its place in the list.
- A file may have more than 65,279 sections. The header has no room for such a number, so `write` puts it in the null section, and `read` takes it from there.
- Each part keeps the offset it was read at. `write` puts it back there.
- `extra` holds the runs of bytes that no header and no section hold, when they are not all zero.

`Segment` is a program header. `Section` is a section header with its bytes in `data`; a section of kind `shtNobits` has no bytes. `Symbol` is an entry of a symbol table, and `Rela` a relocation; one of a section of kind `shtRel` has addend 0. A symbol's `section` is a `U32`: the file has 16 bits for it, and `object` adds a section `.symtab_shndx` when a number has no room there. A number with a meaning of its own, as `shnAbs`, has its high 16 bits set.

```
pub data Rela = (
  offset: U64,
  symbol: U32,
  kind: U32,
  addend: I64,
)
```

## Functions

```
read(b: Bytes): File | bad: FormatError
write(f: File): Bytes
form(f: File): Form
layout(f: File): File
symbols(f: File): List<Symbol>
relocations(f: File, s: Section)
    : List<Rela>
readSymbols(fm: Form, b: Bytes,
    names: Bytes): List<Symbol>
symbolBytes(syms: List<Symbol>,
    nameAt: List<U32>): Bytes
relaBytes(rs: List<Rela>): Bytes
section(f: File, name: Str): Section | none
sectionIndex(f: File, name: Str)
    : Int | none
stringTable(texts: List<Str>)
    : (Bytes, List<U32>)
object(parts: List<Part>,
    syms: List<Symbol>,
    machine: U16 = emX64): File
emptyFile(kind: U16, entry: U64,
    machine: U16 = emX64): File
headerSizeOf(fm: Form): Int
segmentSizeOf(fm: Form): Int
sectionSizeOf(fm: Form): Int
symbolSizeOf(fm: Form): Int
relaSizeOf(fm: Form): Int
relSizeOf(fm: Form): Int
program(entry: U64, loads: List<Load>)
    : File
```

- `read` then `write` gives the bytes that were read.
- `layout` works out the offsets afresh and writes the table of section names again. A file with segments keeps the offsets of the sections it maps, and the others go after them.
- `symbols` gives the first symbol table, its null entry included, so a relocation's `symbol` is an index into it.
- `object` makes a relocatable object from parts and symbols. It puts the local symbols first, as ELF asks, and moves each relocation's symbol with them.
- `program` makes a program at fixed addresses, with one segment for each load.

```
// a program that only returns
let f = elf.program(0x401000, [
  Load(".text", elf.pfR | elf.pfX,
    0x401000,
    b"\xb8\x3c\0\0\0\x31\xff\x0f\x05",
    0),
])
```

The constants of the format have the names of the format, written small at the start, and the width of their field: `shtProgbits` is a `U32`, `shfAlloc` a `U64`, `stbGlobal` a `U8`.

## Checks

`compiler/elf/scripts/check.sh`, from the root, reads and writes back the tool, gcc's objects and programs, some files of the system, and objects and programs of i686, MIPS, s390x and AArch64 when their binutils are there; lays out an object and a static program afresh and runs them; writes a program and an object, which run; and writes an object of 132,008 sections, which readelf reads and gcc and the own linker link. `sndl test compiler/elf` runs the tests.
