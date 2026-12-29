# layout

Plain text in the columns of a terminal: wrapped lines, tables, lists in columns, and short sizes and times.

```
import ext/layout { * }
import ext/layout.units { * }
```

```
// src/app/main.sndl
import ext/layout { Align, Column, table }
import ext/layout.units { shortSize }

fn main() =
  let rows = [
    ["notes.md", shortSize(1430)],
    ["photo.png", shortSize(2_600_000)]]
  print(table(rows, [
    Column("file"),
    Column("size", align: Align.Right)]))
```

```
file         size
---------  ------
notes.md   1.4 kB
photo.png  2.6 MB
```

Every function gives a `Str`, with no color, so a program prints it, writes it to a file or sends it. Width is measured in terminal columns, as `columns` of `std/terminal` counts them: a Chinese character takes two, and a combining accent none. A program that draws a full screen has the tables of `ext/tui` instead.

## Contents

| Module | What it holds |
| --- | --- |
| `layout` | Padding, cutting, wrapping, lists in columns, tables |
| `layout.units` | Sizes, lengths of time and counts as short texts |

## Lines

```
pub data Align = | Left | Right | Center

pub fn pad(s: Str, width: Int,
    align: Align = Align.Left): Str
pub fn truncate(s: Str, width: NonNegInt,
    mark: Str = "…"): Str
pub fn wrap(text: Str, width: Int)
    : List<Str>
pub fn indent(text: Str, front: Str): Str
```

- `pad` fills a text with spaces. A text that is as wide already is given as it is.
- `truncate` cuts a text that is too wide and ends it in `mark`.
- `wrap` breaks between words, at spaces. A word wider than a line is cut. A line break in the text stays. The spaces at the start of a line are kept on each line made of it.
- A tab counts as one space.
- A control character stays in the text and has no width. For a text that others wrote, `harmless` of `std/terminal` puts `�` in its place.

```
wrap("  one two three", 7)
// ["  one", "  two", "  three"]
truncate("hello", 4)       // "hel…"
```

## Lists in columns

```
pub fn grid(items: List<Str>, width: Int,
    gap: NonNegInt = 2): Str
```

`grid` lists names as `ls` does: down the first column, then down the next, in as few rows as the width allows.

```
grid(["a", "bb", "ccc", "d", "ee"], 11)
// a   ccc  ee
// bb  d
```

## Tables

```
pub data Column =
  (title: Str = "",
   align: Align = Align.Left,
   maxWidth: Int = 0)

pub data Frame = | Plain | Ascii | Lines

pub fn table(rows: List<List<Str>>,
    columns: List<Column> = [],
    frame: Frame = Frame.Plain,
    width: NonNegInt = 0,
    gap: NonNegInt = 2): Str
```

- A column is as wide as its widest cell. `maxWidth` sets a limit, and a longer cell is wrapped.
- A cell may have line breaks.
- A table whose titles are all empty has no head.
- A short row has empty cells at its end.
- With `width`, the widest columns are made narrower until the table fits. 0 is no limit. A table with very many columns may still be wider.
- There is no line break after the last line.

```
table(rows, frame: Frame.Lines, width: 40)
// ┌──────┬──────┐
// │ one  │ two  │
// └──────┴──────┘
```

## Sizes, times and counts

```
pub fn shortSize(bytes: Int,
    binary: Bool = false): Str
pub fn shortTime(d: Duration): Str
pub fn grouped(n: Int, mark: Str = ","): Str
```

A number below 10 has one decimal, and from 10 on none. It is rounded to the nearest one.

| Call | Text |
| --- | --- |
| `shortSize(512)` | `512 B` |
| `shortSize(1_430_000)` | `1.4 MB` |
| `shortSize(1536, binary: true)` | `1.5 KiB` |
| `shortTime(micros(1400))` | `1.4 ms` |
| `shortTime(sec(125))` | `2 min 5 s` |
| `shortTime(hours(52))` | `2 d 4 h` |
| `grouped(1234567)` | `1,234,567` |

A kB is 1,000 bytes and a KiB 1,024. A time of a minute or more has two parts at most, and the second is left out when it is 0. `us` stands for microseconds, as `Duration` is shown.

## Prelude

`import ext/layout { * }` and `import ext/layout.units { * }` bring these names:

```
layout        Align Column wrap table
layout.units  shortSize shortTime grouped
```
