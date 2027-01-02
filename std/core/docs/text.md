# core.text

`Str` and `Char`.

A `Str` is text in UTF-8. A `Char` is one Unicode code point. Text literals and insertions are part of the language.

## Size

```
pub fn isEmpty(s: Str): Bool
pub fn byteSize(s: Str): Int
pub fn charSize(s: Str): Int
pub fn byteSize(c: Char): Int
```

- A `Str` has no plain `size`.
- `byteSize` is the size in bytes, in constant time.
- `charSize` counts code points, and takes time in proportion to the text.
- What a reader sees as one character can be several code points. Counting those needs `graphemes`, in the `text` package.

```
"né".byteSize    // 3
"né".charSize    // 2
```

## Parts

```
pub fn chars(s: Str): Chars
pub fn offsets(s: Str): Offsets
pub fn bytes(s: Str): Bytes
pub fn charAt(s: Str, at: Int): Char | none
pub fn takeChars(s: Str, n: NonNegInt): Str
pub fn dropChars(s: Str, n: NonNegInt): Str
```

- `Chars` and `Offsets` are views of the text with a `Seq` given. A `for` loop walks them.
- `offsets` gives pairs `(Int, Char)`: a byte offset and the character that starts there.
- `charAt` gives the character that starts at the byte offset `at`. It takes `none` at the end of the text. An offset past the end or inside a character is a `bug`.
- `c.byteSize` is the width of a character in bytes, so `at += c.byteSize` steps to the next one.
- `takeChars` and `dropChars` count characters. A count past the end takes or drops everything.
- `s[a..b]` slices by byte offset in constant time. An offset off a character boundary is a `bug`.
- `Str(cs)` builds text from a list of characters, and `s.chars.toList` gives the list.

```
for (at, c) in line.offsets
  if c == '#' then return line[0..at]
```

## Searching

```
pub fn startsWith(s: Str, p: Str): Bool
pub fn endsWith(s: Str, p: Str): Bool
pub fn contains(s: Str, part: Str): Bool
pub fn indexOf(s: Str, part: Str,
               from: Int = 0): Int
    | none
pub fn lastIndexOf(s: Str, part: Str): Int
    | none
pub fn stripPrefix(s: Str, p: Str): Str
    | none
pub fn stripSuffix(s: Str, p: Str): Str
    | none
pub fn trimPrefix(s: Str, p: Str): Str
pub fn trimSuffix(s: Str, p: Str): Str
```

- `indexOf` gives the byte offset of the first match. With `from` it looks from that byte offset on, and the result still counts from the start of `s`. A `from` past the end or inside a character is a `bug`.
- The time of `indexOf`, `contains`, `split` and `replace` grows with the size of the text, and not with that size times the size of the part.
- `lastIndexOf` gives the byte offset of the last match.
- `stripPrefix` gives the rest after `p`, and takes `none` when the text does not start with `p`.
- `trimPrefix` and `trimSuffix` give the text without one `p` at that end, and the text itself when it is not there. They are for a caller who need not know which it was.
- An empty `part` is found at offset 0, or at `from`, and by `lastIndexOf` at the end.

```
"a,b,c".indexOf(",", from: 2)    // 3
"src/a.sndl".lastIndexOf("/")    // 3

let rest = line.stripPrefix("--")
    orelse return positional(line)
```

## Changing

```
pub fn trim(s: Str): Str
pub fn upper(s: Str): Str
pub fn lower(s: Str): Str
pub fn replace(s: Str, old: Str, new: Str)
    : Str
pub fn repeat(s: Str, n: NonNegInt): Str
pub fn padStart(s: Str, width: Int,
                fill: Char = ' '): Str
pub fn padEnd(s: Str, width: Int,
              fill: Char = ' '): Str
pub fn center(s: Str, width: Int,
              fill: Char = ' '): Str
pub fn zeroPad(s: Str, width: Int): Str
pub fn signed<T>(x: T): Str
    needs Show<T>
```

- `trim` removes white space from both ends.
- `upper` and `lower` follow Unicode's simple case mapping, with no locale. Each character becomes one character: `ß` stays `ß`, and `Σ` becomes `σ` at the end of a word too.
- `replace` replaces every match, left to right. An empty `old` is a `bug`.
- `repeat` with `n` below zero is a `bug`.
- `padStart` and `padEnd` count characters, and leave a longer text as it is.
- `center` puts the extra fill on the right when the count is odd.
- `zeroPad` puts the zeros after a sign. `signed` puts a plus before a value that has no sign.
- A format spec of a template calls these: `{n:06}` is `zeroPad`, `{n:+}` is `signed`.

```
n.digits.padStart(5, '0')    // "00042"
```

## Splitting and joining

```
pub fn split(s: Str, sep: Str): List<Str>
pub fn splitOnce(s: Str, sep: Str): (Str, Str)
    | none
pub fn lines(s: Str): List<Str>
pub fn join(parts: List<Str>, sep: Str): Str
pub fn joinNumbered(parts: List<Str>,
                    mark: Str): Str
```

- `split` keeps empty parts: `"a,,b".split(",")` has three. An empty `sep` is a `bug`.
- `splitOnce` splits at the first `sep` only and gives the two sides. It takes `none` when there is no `sep`, and an empty one is a `bug`.
- `lines` splits at a line feed and drops a carriage return before it. A carriage return alone ends no line. A line feed at the very end adds no empty last line.
- `join` puts `sep` between the parts.
- `joinNumbered` puts the mark and a number from 1 between the parts: `["a", "b", "c"]` with `"$"` gives `a$1b$2c`.

```
"a,b".split(",").join(" + ")    // "a + b"

let (key, value) = line.splitOnce("=")
  orelse return
```

## Bytes and text

```
pub fn decode(b: Bytes): Str
    | bad: ParseError
pub fn decodeLossy(b: Bytes): Str
```

- `decode` reads UTF-8. It takes `bad` with the offset where the first bad character starts.
- `decodeLossy` puts U+FFFD for each byte that is not part of a character. Many other libraries put one for a character that is cut short, however many bytes it has.
- Any other encoding is in the `text` package.

## Char

```
pub fn char(code: U32): Char | invalid
pub fn code(c: Char): U32
pub fn isDigit(c: Char): Bool
pub fn isLetter(c: Char): Bool
pub fn isWhitespace(c: Char): Bool
```

- `char` takes `invalid` for a number that is not a code point, such as a surrogate.
- `isDigit` is true for `0` to `9` only.
- `isLetter` is Unicode's category L, and `isWhitespace` its property White_Space.

## ParseError

What the exit `bad` carries.

```
pub open data ParseError =
  | Empty
  | Invalid(message: Str, at: Int)
  derives Show

pub fn describe(e: ParseError): Str
```

- `at` is a byte offset into the text that was read.
- `describe` gives the words for people, as `not a digit, at offset 3`. `"{e}"` shows the case and its fields, for a log.

## Template

What a prefixed text literal passes to its function. [Templates](../../../docs/spec/03-literals.md#templates) has the rules.

```
pub data TemplateOf<V> =
  (parts: List<Str>, values: List<V>)

pub alias Template = TemplateOf<Shown>
```

- `parts` has the text between the insertions, so it has one more item than `values`.
- `V` is the type of the values. A function that takes a `TemplateOf<Value>` gets each insertion as a `Value`.
- `Template` names the type in a signature. A value made by hand, and a pattern, is written `TemplateOf(parts, values)`, since an alias makes no value.
- `Shown` is a value of an insertion of a `Template`. It holds the text the value's `Show` writes, and `"{v}"` gives that text. A function that escapes or quotes its values reads them so.

```
pub codata TemplateValue<T, V> =
  .templateValue(x: T): V
```

- A given of `TemplateValue<T, V>` makes a `T` a value of the templates with values of `V`. The compiler calls `templateValue` at each insertion of a `T`.
- A `V` itself needs no given.

```
given TemplateValue<Int, Value> =
  .templateValue(x) => Integer(x)
```

```
pub annotation checked(by: TemplateCheck)
  on fn
```

- `@checked(f)` on a template function names the check of its fixed parts: a function of the same module that takes a `List<Str>`, gives nothing and needs no effect.
- The compiler runs `f` at each literal of the template function when the program is built. An exit or a `bug` of `f` is a compile error at the literal.
- `TemplateCheck` is the type of such a name. A program writes no value of it.
