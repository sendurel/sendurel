# arm64

The instructions of ARM64 (AArch64) and their bytes. The back end builds a function as a list of items, and `assemble` gives its bytes, its relocations and the offset of each item. One table of forms drives the encoder and the text. It uses `sndl/asmtext` alone, to read text, and it is the ARM64 counterpart of `sndl/x64`.

```
import sndl/arm64
```

A function that returns 7:

```
// src/app/seven.sndl
import sndl/arm64
import sndl/arm64 { Insn, Item,
  Operand, Reg, Op }

fn seven(): Bytes | bad: Str =
  let x0 = OX(Reg(0))
  let c = arm64.assemble([
    IInsn(Insn(Movz,
      [x0, OImm(7), OImm(0)])),
    IInsn(Insn(Ret, [])),
  ])
  c.bytes
```

Importing a type brings its cases.

## Operands

An instruction is an operation and its operands, the destination first, as in the text of ARM.

- `Reg(n)` is a general register, 0 to 30. `Reg(31)` is the zero register and `Reg(32)` the stack pointer, which share a number in the word. `OX` names one at 8 bytes and `OW` at 4.
- `OXShl(r, n)` is a register shifted left, the last operand of an operation.
- `FReg(n)` is a register of floats: `OD` at 8 bytes, `OS` at 4. `OQ` is one at 16 bytes, whole or as lanes; the form says which. `OLane(f, k)` is one lane of it, `v0.s[2]`.
- `Vec(VAdd, S4)` is an operation on each lane, here `add v0.4s, v1.4s, v2.4s`. `VecOp` has the operations and `Lanes` the sizes. One for lanes it does not take has no form.
- `OMem(b, off)` is `[b, #off]`. `OPre` and `OPost` also change the base, for a pair. `OMemX(b, x, s)` is `[b, x, lsl #s]`.
- `OMemLow(b, sym, add)` is memory at the offset of a symbol in its page, and `OLow` the offset itself. `Adrp` with `OSym` gives the page.
- `Adr` with `OImm` gives the address that many bytes ahead of itself, a multiple of 4.
- `OLabel(n)` is a label of the same code. `OSym` is a symbol, called or jumped to.
- `OImm` is a number, and `OCond` a condition.

An operand that does not fit is bad. The encoder writes no second instruction: a number too large for `add` is the back end's to split.

## Assembling

```
assemble(items: List<Item>)
    : Code | bad: Str
encode(i: Insn): Bytes | bad: Str
encodeRelocs(i: Insn)
    : (Bytes, List<Reloc>) | bad: Str
insnText(i: Insn): Str
```

- An item is an instruction, `ILabel(n)`, which puts label `n` here, or `IAlign(n)`, which pads with no-ops to a multiple of `n`, or `IBytes(b)`, whole instructions as bytes. `n` is a multiple of 4; another is bad.
- A conditional branch reaches 1 MB. In a function longer than that, each is written as the contrary branch over a `b`.
- `Code` has the bytes, the relocations, the offset of each label, -1 when not defined, and the offset of each item.
- `insnText` writes the text that llvm-mc prints, as `ldur x0, [x29, #-8]`.
- A relocation's kind says what the field is: a call, a jump, a page, or an offset in a page for memory of 1, 2, 4, 8 or 16 bytes.

## Reading text

```
parse(text: Str, names: Map<Str, Str>)
    : List<Item> | bad: Str
```

`parse` gives the items of a text in the syntax that `insnText` writes. An instruction of the table can be written, and no other: the rest is bad, with its line.

```
  mov x9, #0
1:
  ldr x10, [x0, x9, lsl #3]  // next
  add x9, x9, #1
  cmp x9, x1
  b.lo 1b
  ret
```

- A label is a number, `1:`, and a branch goes to `1b` or `1f`. `sndl/asmtext` reads the lines, the labels, the numbers and the directives `.byte` and `.balign`.
- `names` has the operands of the block, each with its symbol: `adrp x0, {k}` and `add x0, x0, :lo12:{k}` give the address of `k`.
- `mov x9, #7` is `movz` for a number of 16 bits, `ldr` takes what `ldur` does, and `cs` and `cc` are `hs` and `lo`.

## Checks

`compiler/arm64/scripts/check-encode.sh`, from the root, builds the tool of the library. It writes the text of a corpus made from every form of the table, and wants llvm-mc to assemble each to the same word. It reads each text again and wants the same word. It does the same with a function of labels, branches and alignment.

`sndl test compiler/arm64` runs the tests.
