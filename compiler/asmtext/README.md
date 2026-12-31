# asmtext

The text of an assembler as statements and tokens. `sndl/x64` and `sndl/arm64` read their instructions from it. What is the same for every processor is here: lines, comments, labels, numbers and the directives.

```
import sndl/asmtext
```

```
statements(text: Str)
    : List<Stmt> | bad: Str
operands(ts: List<Tok>)
    : List<List<Tok>>
```

- A comment runs from `//` to the end of its line. `;` splits two statements of one line.
- A label is a number: `1:`. `1b` is the last `1:` before it and `1f` the next one, so a number may be used again. `statements` gives each label its own number, from 0.
- A number is decimal, `0x1f` or `0b101`. One of 64 bits may use them all.
- `{k}` is an operand of the block by its name. Any other brace is a mark of the processor.
- `.byte 0x0f, 0x31` puts bytes, and `.balign 16` pads to a multiple of a power of 2. There is no other directive.
- A text that cannot be read is bad, with its line: `line 3 of the assembly: ...`.

`sndl test compiler/asmtext` runs the tests.
