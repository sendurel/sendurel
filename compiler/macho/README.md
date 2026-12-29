# macho

Reading and writing Mach-O files: objects (`.o`), programs and dynamic libraries of macOS, of 64 bits and little endian, for x86-64 and AArch64; and new objects of both. `sndl.link` writes the header and the load commands of a program for macOS with it, and a tool that reads symbols can use it to read them. The compiler writes ELF objects for macOS too, and `sndl.link` makes the Mach-O program from them. It uses no other library of the compiler.

Its output is checked with LLVM's tools. Programs that `sndl.link` writes with it run on macOS.

```
import sndl/macho
```

A tool reads a file's bytes, looks at its parts, and writes it back.

```
// src/app/main.sndl
import sndl/macho

fn sections(b: Bytes): List<Str>
    | bad: Str =
  let f = macho.read(b)
    on bad(e) => exit bad(e.text)
  var out: List<Str> = []
  for s in macho.sections(f)
    out .= push(s.segment + "," + s.name)
  out
```

## What it reads

- Files of 64 bits, little endian, of any kind (`mhObject`, `mhExecute`, `mhDylib` and the others) and any CPU. The constants of relocations are those of x86-64 and AArch64.
- A universal file, a file of 32 bits and a big endian file are refused with a `FormatError`. A tool reads the parts of a universal file one at a time.
- `object` makes objects of `cpuTypeX86_64` and `cpuTypeArm64`.
- Each field has the width of the format: `U8`, `U16`, `U32` or `U64`.

## Types

`File` is a whole file: the fields of its header, its load commands, and the bytes that none of them hold.

```
pub data File = (
  cpu: U32,
  cpuSub: U32,
  kind: U32,
  flags: U32,
  reserved: U32,
  commandsSize: U32,
  commands: List<Command>,
  extra: List<Piece>,
  size: Int,
)
```

A load command is one of five cases.

```
pub data Command =
  | CmdSegment(s: Segment)
  | CmdSymtab(t: Symtab)
  | CmdDysymtab(d: Dysymtab)
  | CmdBuild(v: BuildVersion)
  | CmdOther(cmd: U32, data: Bytes)
```

- `CmdSegment` is `LC_SEGMENT_64`, with its sections. `CmdSymtab` is `LC_SYMTAB`, with the bytes of its entries and of its strings. `CmdDysymtab` is `LC_DYSYMTAB`, and `CmdBuild` is `LC_BUILD_VERSION`.
- Every other command keeps its bytes after `cmd` and `cmdsize` in `CmdOther`, and so does one of the four whose size is not the size of its fields.
- Each part keeps the offset it was read at. `write` puts it back there.
- `extra` holds the runs of bytes that no part holds, when they are not all zero: the information of the dynamic linker, the code signature and the other tables of `__LINKEDIT`, for some.

`Segment` holds no bytes itself. `Section` is a section header with its bytes in `data` and its relocations; a section of a zero fill kind has no bytes. Its `align` is a power of two, as in the file. `Symbol` is an `nlist_64`, and `Reloc` a relocation.

```
pub data Reloc = (
  address: U32,
  symbol: U32,
  pcrel: Bool,
  length: U8,
  external: Bool,
  kind: U8,
)
```

An external relocation's `symbol` is an index into the symbol table; any other names a section, counted from 1.

## Functions

```
read(b: Bytes): File | bad: FormatError
write(f: File): Bytes
sections(f: File): List<Section>
segments(f: File): List<Segment>
section(f: File, segment: Str,
    name: Str): Section | none
sectionNumber(f: File, segment: Str,
    name: Str): Int | none
symtab(f: File): Symtab | none
dysymtab(f: File): Dysymtab | none
buildVersion(f: File)
    : BuildVersion | none
symbols(f: File): List<Symbol>
relocations(b: Bytes): List<Reloc>
relocationBytes(rs: List<Reloc>): Bytes
stringTable(texts: List<Str>)
    : (Bytes, List<U32>)
version(major: Int, minor: Int,
    patch: Int): U32
object(cpu: U32, parts: List<Part>,
    syms: List<Symbol>,
    minos: U32 = macos11,
    whole: Bool = false): File
```

- `read` then `write` gives the bytes that were read.
- `sections` gives the sections of all segments in order, so a symbol's section `n` is `sections(f)[n - 1]`.
- `symbols` gives the symbol table in its order, so an external relocation's `symbol` is an index into it.
- `object` makes an object with one unnamed segment that holds the parts, as compilers write it, then `LC_BUILD_VERSION` for macOS `minos`, `LC_SYMTAB` and `LC_DYSYMTAB`. It puts the local symbols first, then the defined external ones, then the undefined ones, as the format asks, each group in the order given, and moves each external relocation's symbol with them.
- A linker may split the parts at their symbols and leave out what no one uses, unless they are `whole`.
- A symbol's value given to `object` is its offset in its part; `object` adds the part's address.

The names of C functions and variables carry a leading underscore in Mach-O: C's `main` is `_main`. The library does not add it; the caller writes the name the file holds.

```
// an object whose _main calls _exit(7)
let text = Part("__TEXT", "__text",
  macho.sAttrPureInstructions
    | macho.sAttrSomeInstructions,
  2, b"\xbf\x07\0\0\0\xe9\0\0\0\0", 0,
  [Reloc(6, 1, true, 2, true,
    macho.x86_64RelocBranch)])
let f = macho.object(
  macho.cpuTypeX86_64, [text], [
    Symbol("_main",
      macho.nSect | macho.nExt, 1, 0, 0),
    Symbol("_exit",
      macho.nUndf | macho.nExt, 0, 0, 0),
  ])
```

The constants of the format have the names of the format, written small at the start, and the width of their field: `lcSegment64` and `sZerofill` are `U32`, `nExt` and `arm64RelocBranch26` are `U8`, `nWeakDef` is a `U16`.

## Checks

`compiler/macho/scripts/check.sh`, from the root and with clang and LLVM's tools, reads and writes back clang's objects of x86-64 and AArch64 and a dynamic library that `ld64.lld` links from them; writes an object for each machine and checks it with `llvm-objdump` and `llvm-readobj`; and links it with `ld64.lld` against a stub of libSystem into a program, which it reads and writes back. The script runs no program, since it needs no Mac. `sndl test compiler/macho` runs the tests.
