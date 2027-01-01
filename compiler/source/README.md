# source

A file of source, a range of its bytes, lines and columns, and messages with their places. It is the first library of the compiler, and uses no other.

```
import sndl/source
```

A tool makes a `Source` from a file's name and text, and turns a byte offset into a line and a column when it prints a message.

```
// src/app/main.sndl
import sndl/source

fn main() =
  let s = source.source("a.sndl",
    "fn f() =\n  1\n")
  print(source.place(s, 11))
```

This prints `a.sndl:2:3`.

## Types

`Source` is a file: its name, its text, the offset where each line starts, and whether it starts with a byte order mark.

```
pub data Source = (
  name: Str,
  text: Str,
  lines: List<Int>,
  bom: Int,
)
```

- Offsets count bytes of UTF-8 from 0.
- `lines` has one entry per line. A text that ends with a line break has an empty last line.
- `bom` is 3 when the text starts with a byte order mark, else 0.

`Range` is a run of bytes, from `start` up to but not including `end`.

```
pub data Range = (start: Int, end: Int)
```

`LineCol` is a line and a column, each from 1.

```
pub data LineCol = (line: Int, col: Int)
```

- A column counts characters, not bytes.
- A byte order mark is not counted.

`Message` is what a library says about a source. A library gives its messages as values, and only a tool prints them.

```
pub data Message = (
  severity: Severity,
  rule: Str,
  range: Range,
  text: Str,
)
```

- `rule` is the number of the rule, such as `R07`, or empty.

`Severity` is how serious a message is. Only an `Error` stops a build.

```
pub data Severity =
  | Error
  | Warning
  | Note
```

## Functions

```
source(name, text): Source
size(s): Int
lineCount(s): Int
lineOf(s, at): Int
lineCol(s, at): LineCol
offsetOf(s, lc): Int
lineText(s, line): Str
lineEnd(s, line): Int
textOf(s, r): Str
place(s, at): Str
cover(a, b): Range
width(r): Int
error(range, text, rule): Message
warning(range, text, rule): Message
isError(m): Bool
render(s, m): Str
lasting(x): T
imageOf(xs): Bytes
openImage(b): List<T>
```

- `size` is the size of the text in bytes,
  and `lineCount` the number of lines.
- `place` gives `file:line:col`.
- `offsetOf` is the inverse of `lineCol`. A column past the end of its line gives the end of the line, and a line past the last one the end of the text.
- `error` and `warning` make a message, with no rule when `rule` is left out. A note is made with `Message(Note, ...)`.
- `render` gives `file:line:col: text [rule]`. A warning has `warning: ` before its text, and a note `note: `.
- `lasting` gives its argument back, marked as one that is never freed. Several threads then read it with no wait for each other. It is for values that live as long as the program.
- `imageOf` gives the value in a list as bytes, as it lies in memory, and `openImage` gives the list again. Only the same program may open an image, and the type must be the one it was made of. The value lies in the bytes, so they open once, and it is never freed. A value with a function or a `Shared` in it has no image, and the bytes are then empty. So they are in code from a compiler that does not know the two: a caller always has another way.

## Words of a message

```
counted(n, noun): Str
nearest(name, among): Str
meant(name, among): Str
```

- `counted` gives a count with its noun: `1 argument`, `2 arguments`.
- `nearest` gives the name that was likely meant by one that is not known, or an empty text. A name of up to five letters may differ by one letter, and a longer one by two. Two letters that changed places count as one. A name of three letters may only have one more, or two that changed places. A name of up to two letters has none.
- `meant` gives the end of a message that names it, or an empty text.

```
source.meant("coutn", ["count"])
    // ": did you mean `count`?"
```

## Names of files

The language has two endings for a source file, `.sndl` and `.sndl`. Each means the same.

```
isSourceFile(name): Bool
isTestFile(name): Bool
endingOf(name): Str
withoutEnding(name): Str
packageKey(name): Str
```

- `isTestFile` is for a test file beside the source, as `parse.test.sndl`.
- `endingOf` takes the name of a source file only.
- `withoutEnding` leaves any other name as it is.
- `packageKey` is the name a package goes by inside the compiler: `sndl/runtime` is `sndl/runtime`.

```
source.isTestFile("a.test.sndl")  // true
source.withoutEnding("x/a.sndl")  // "x/a"
source.withoutEnding("x/a.md")
    // "x/a.md"
```
