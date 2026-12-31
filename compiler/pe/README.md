# pe

Reading and writing PE images and COFF objects: the programs and DLLs of Windows and the objects their linkers read, PE32 and PE32+, for any machine; new objects for any machine, and new programs of x64. `sndl.link` uses it to read objects and write programs and import libraries for Windows. The compiler writes ELF objects, which `sndl.link` makes into COFF. It uses no other library of the compiler.

```
import sndl/pe
```

```
// src/app/main.sndl
import sndl/pe

fn importSize(b: Bytes): U32
    | bad: Str =
  let f = pe.read(b)
    on bad(e) => exit bad(e.text)
  f.opt.dirs[pe.dirImport].size
```

## What it reads

- COFF objects of either form, the usual one and the large one (`bigobj`) for more than `maxSections` (65,279) sections: `object` picks it, and `File.big` says which a file has.
- PE32 and PE32+ images, of any machine, and COFF objects of the machines it names (`machineI386`, `machineX64`, `machineArm64` and others).
- A file that starts with `MZ` is an image; any other is an object.
- `object` makes an object for the `machine` given, x64 unless said. `program` makes a program of x64 only.
- Each field has the width of the format: `U8`, `U16`, `U32`, and `I32` for a symbol's section, which has 16 bits in the file, signed only above 0xFEFF, and 32 bits in the large form. A field whose width differs between PE32 and PE32+ is a `U64`.

## Types

`File` is a whole file: the MS-DOS header and stub of an image, the COFF header, the optional header, the sections, the symbol table and its strings, and the bytes that none of them hold.

```
pub data File = (
  dos: Bytes,
  machine: U16,
  timestamp: U32,
  symbolsAt: U32,
  symbolCount: U32,
  optSize: U16,
  characteristics: U16,
  opt: Optional,
  sections: List<Section>,
  symbolData: Bytes,
  strings: Bytes,
  extra: List<Piece>,
  size: Int,
)
```

- An object has no `dos`, and `optSize` 0.
- Each part keeps the offset it was read at. `write` puts it back there.
- `extra` holds the runs of bytes that no part holds, when they are not all zero: a signature at the end of an image, for one.

`Optional` is the optional header of PE32 or PE32+, told apart by `magic`, with its data directories in `dirs`. `Section` is a section header with its bytes and relocations. `Symbol` is a symbol with its auxiliary records as bytes, and `Reloc` a relocation of an object.

```
pub data Reloc = (
  offset: U32,
  symbol: U32,
  kind: U16,
)
```

A relocation's `symbol` counts records of the table, auxiliary records included. `recordIndexes` gives the record of each symbol.

## Functions

```
read(b: Bytes): File | bad: FormatError
write(f: File): Bytes
layout(f: File): File
symbols(f: File): List<Symbol>
readSymbols(b: Bytes, strings: Bytes)
    : List<Symbol>
symbolBytes(syms: List<Symbol>)
    : (Bytes, Bytes)
recordIndexes(syms: List<Symbol>)
    : List<Int>
section(f: File, name: Str)
    : Section | none
isImage(f: File): Bool
isPlus(o: Optional): Bool
object(parts: List<Part>,
    syms: List<Symbol>,
    machine: U16 = machineX64): File
dosHeader(): Bytes
emptyOptional(): Optional
sectionName(field: Bytes,
    strings: Bytes): Str
knownMachine(m: U16): Bool
scnAlign(n: Int): U32
imports(place: U32,
    libs: List<Import>): Imports
slot(imp: Imports, name: Str)
    : U32 | none
program(entry: U32, loads: List<Load>,
    imp: Imports): File
```

- `read` then `write` gives the bytes that were read.
- `layout` works out the offsets afresh. In an image, the bytes of each section start at a multiple of the file alignment and fill one, and the sizes of the optional header are worked out again. For programs and DLLs of GNU ld, it gives the bytes ld wrote.
- `object` makes an object from parts and symbols. A relocation names a symbol by its place in the list, and `object` turns it into a record.
- `imports` makes the table of imports of a program at an address, with the slot of each function, so that code can call through the slot before the program is made.
- `program` makes a console program at the base `imageBase`, with the table of imports as a section `.idata`.

```
let imp = pe.imports(0x2000, [
  Import("KERNEL32.dll",
    ["ExitProcess"]),
])
let quit = pe.slot(imp, "ExitProcess")
  on none => 0
```

The constants of the format have the names of the format, written small at the start, and the width of their field: `scnCode` is a `U32`, `relRel32` a `U16`, `classExternal` a `U8`. The indexes of the directories, such as `dirImport`, are `Int`.

## Unwind information

Windows walks the stack by two tables: `.pdata` has the start, the end and the unwind information of each function, and `.xdata` says how to undo a prologue.

```
functionTable(fs: List<FunctionEntry>)
    : Bytes
readFunctions(b: Bytes)
    : List<FunctionEntry>
unwindBytes(u: Unwind): Bytes | bad: Str
readUnwind(b: Bytes): Unwind | bad: Str
```

```
// push rbp; mov rbp, rsp; sub rsp, 32
let u = Unwind(8, 5, 0, [
  UnwindCode(1, PushReg(5)),
  UnwindCode(4, SetFrame),
  UnwindCode(8, Alloc(32)),
])
```

- The codes of an `Unwind` are in the order of the prologue. Each has the offset after its instruction. The bytes have them last first, as the format does.
- `functionTable` sorts by address, since Windows searches the table by halves. The table goes in the directory `dirException`.
- `unwindBytes` is `bad` for what the format cannot hold, as a prologue over 255 bytes.
- A handler and a chain to another entry are not written, and `readUnwind` refuses them.

ARM64 has tables of its own. An entry of `.pdata` has the start of a stretch of code and its unwind information, which has the size, the codes of the prologue and the ends of the function.

```
armFunctionTable(
    fs: List<ArmFunctionEntry>): Bytes
readArmFunctions(b: Bytes)
    : List<ArmFunctionEntry>
armUnwindBytes(u: ArmUnwind)
    : Bytes | bad: Str
readArmUnwind(b: Bytes)
    : ArmUnwind | bad: Str
```

```
// pacibsp; stp x29, x30, [sp, -16]!
// mov x29, sp; ...; ldp x29, x30, [sp], 16
// autibsp; ret
let u = ArmUnwind(28, true,
  [SetFp, SaveFpLrPre(16), SignLr],
  [ArmEpilogue(16,
    [SaveFpLrPre(16), SignLr])])
```

- Every instruction of a prologue has one code. The codes of an `ArmUnwind` are last instruction first, the order they are undone in.
- An `ArmEpilogue` has the offset of an end and one code for each of its instructions but the last, the return. An end whose codes are the last codes of another list shares them.
- With `prologue` false the stretch has none: the codes hold from its first instruction on. A function that moves `sp` in its middle is cut into such stretches.
- `SignLr` says the return address is signed, so the walk takes the signature off.
- `armUnwindBytes` is `bad` for what the format cannot hold. The bytes are those clang writes for the same codes.

## Checks

`compiler/pe/scripts/check.sh`, from the root and with MinGW, reads and writes back MinGW's objects and programs and Wine's DLLs of x64 and i386; lays out each program afresh and wants ld's bytes; and writes a program and an object. With `--run`, in WSL on Windows, it runs them. `sndl test compiler/pe` runs the tests.
