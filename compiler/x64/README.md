# x64

The instructions of x86-64 and their bytes. The back end builds a function as a list of items, and `assemble` gives its bytes, its relocations and the offset of each item. One table of forms drives the encoder and a small disassembler. It uses `sndl/asmtext` alone, to read text.

```
import sndl/x64
```

A function that returns 7:

```
// src/app/seven.sndl
import sndl/x64
import sndl/x64 { Insn, Item, Operand,
  Reg, Size, Op }

fn seven(): Bytes | bad: Str =
  let eax = OReg(Reg(0), B4)
  let c = x64.assemble([
    IInsn(Insn(Mov, [eax, OImm(7)])),
    IInsn(Insn(Ret, [])),
  ])
  c.bytes
```

Importing a type brings its cases.

## Operands

An instruction is an operation and its operands, the destination first, as in Intel's syntax.

```
pub data Operand =
  | OReg(r: Reg, size: Size)
  | OXmm(x: XReg)
  | OImm(v: Int)
  | OMem(m: Mem, size: Size)
  | ORip(sym: Str, addend: Int,
      size: Size)
  | OLabel(n: Int)
  | OSym(sym: Str)
```

- `Reg(n)` is a general register: 0 to 7 are rax, rcx, rdx, rbx, rsp, rbp, rsi and rdi, then r8 to r15. Its width is in the operand: `Size` is `B1`, `B2`, `B4` or `B8`.
- `Mem(base, index, scale, disp)` is `[base + scale*index + disp]`. A base or an index of -1 is none. The base `ripBase`, 16, is `rip` with no symbol.
- `ORip` is `[rip + sym + addend]`. Its field gets a relocation.
- `OLabel(n)` is a label of the same code, the target of `jmp`, a `j`cc or `call`. `OSym` is a symbol, called or jumped to through the PLT.
- The size of memory is the size the instruction reads or writes: `mov rax, qword ptr [rbp - 8]` takes `OMem(m, B8)`.

## Forms

Each operation has its forms in `forms(op)`, in the order the encoder tries them, which is the order llvm-mc prefers. A form says the kind of each operand, the prefix, REX.W, the opcode, the digit in ModRM, and which operand goes in ModRM.reg, ModRM.rm or the opcode.

- The encoder takes the first form whose operands fit. `add rax, 1` takes the form with a number of 8 bits, `add rax, 1000` the short form of `rax`.
- A number fits the width of its operation, read either way: a byte takes -128 to 255. In an operation of 2 or 4 bytes, a number is read at that width, so 65535 in `add ax` is -1.
- The disassembler takes the first form whose bytes match.

## Assembling

```
assemble(items: List<Item>)
    : Code | bad: Str
encode(i: Insn): Bytes | bad: Str
encodeRelocs(i: Insn)
    : (Bytes, List<Reloc>) | bad: Str
```

- An item is an instruction, `ILabel(n)`, which puts label `n` here, or `IAlign(n)`, which pads with no-ops to a multiple of `n`, or `IBytes(b)`, bytes as they are. The no-ops are those of llvm-mc.
- A jump to a label is short when it can be. Every jump starts short; one that cannot reach grows, until none grows. The same items give the same bytes.
- `Code` has the bytes, the relocations, the offset of each label, -1 when not defined, and the offset of each item.
- `JmpRow` jumps into the row of `RowEnt` right after it, by the number in rax: 0 is the first. A `RowEnt` is a jump to a label that is always 5 bytes. `JmpRow` writes rax, r11 and the flags.
- A relocation's addend counts the bytes from its field to the end of its instruction: `mov rax, [rip + x + 8]` gives `RPc32` with addend 4. A call of a symbol gives `RPlt32` with addend -4.
- A label used and not defined, or defined twice, is bad.
- A relocation's kind is `RPc32` (memory at `rip`), `RPlt32` (a call or a jump to a symbol), `RAbs64` (an address of 8 bytes) or `RGotPcRel` (a slot of the table of addresses). The assembler makes the first two.

A caller with many functions makes the table of forms once: `formTable()` gives it, `assembleWith(t, items)` assembles with it, and `formFrom(t, i)` finds the form of one instruction.

## Text

```
insnText(i: Insn): Str
disassemble(b: Bytes): List<Str>
```

- `insnText` writes the text llvm-mc prints: `mov rax, qword ptr [rbp - 8]`. A shift by 1 is written `shl rax`, and a number of 64 bits `movabs`.
- `disassemble` writes one line per instruction, as `llvm-mc --disassemble` does: a jump shows its distance, and memory at `rip` its displacement. A byte that starts no instruction gives `(bad)`.
- `decodeWith` reads one instruction back as its form and operands.

## Reading text

```
parse(text: Str, names: Map<Str, Str>)
    : List<Item> | bad: Str
```

`parse` gives the items of a text in the syntax that `insnText` writes. An instruction of the table can be written, and no other: the rest is bad, with its line.

```
  xor eax, eax
1:
  add rax, [rdi + rcx*8]  // the sum
  sub rcx, 1
  jnz 1b
  ret
```

- A label is a number, `1:`, and a jump goes to `1b` or `1f`. `sndl/asmtext` reads the lines, the labels, the numbers and the directives `.byte` and `.balign`.
- Memory says its size only where the registers do not: `add dword ptr [rdi], 1`.
- `names` has the operands of the block, each with its symbol: `lea rax, [rip + {k}]` gives the address of `k`.
- `jz` is `je`, `jc` is `jb`, and so on. `shl rax` is a shift by 1.

## Checks

`compiler/x64/scripts/check-encode.sh`, from the root, builds the tool of the library and:

- encodes a corpus made from every form of the table, over every register, width and kind of memory, and wants the text and the bytes llvm-mc gives;
- reads each text again and wants the same bytes;
- disassembles each and wants the text of `llvm-mc --disassemble`, and the form read back to give the same bytes;
- assembles whole functions with labels, alignment and relocations, and wants the bytes and relocations of llvm-mc's object.

`sndl test compiler/x64` runs the tests.
