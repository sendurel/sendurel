# toml

Reading and writing TOML, as TOML 1.1 has it.

```
import std/toml
```

The names read with the prefix: `toml.parse`, `toml.encode`. There are three ways to work with a text.

| Way | For |
| --- | --- |
| A value of a data type, with `decode` and `encode` | A text whose shape the program knows |
| A table, a `Toml` | A text whose shape is found while reading |
| A `Document` with its comments | A settings file that is changed and written back |

TOML has no events: a table may be added to anywhere in a text, so a text is read whole.

## A value of a data type

```
pub fn decode<T>(text: Str,
    options: Options = defaults): T
    | bad: DecodeError
    needs Codec<T>
pub fn encode<T>(value: T,
    options: Options = defaults): Str
    needs Codec<T>
```

- A data type that derives `Codec` is read and written with no more code. Core's annotations, `@name`, `@omit`, `@strict`, `@rest`, `@alias`, `@flatten` and `@tag`, tune the layout.
- `bad(e)` says what was wrong and where: `e.path` is the way to the value, such as `ports[2].number`. A mistake of TOML itself has its line in the message, as `line 3: a value is expected`.
- The keys of a record are written in the order of its fields. A field that is a record is a table under a header, and a list of records an array of tables.
- A field that is `None` is left out, and a missing field reads as `None`. TOML has no null.
- A date or a time reads as its text, as TOML writes it.
- A value that is not a record cannot be a TOML text, and `encode` of it is a `bug`. So is a `Bytes`, and a `None` inside a list.

```
data Port = (number: Int, open: Bool)
  derives Codec

data Config =
  (name: Str,
   @name("max-size") maxSize: Int,
   ports: List<Port>)
  derives Codec

let c = toml.decode<Config>(text)
  on bad(e) => return failed(e.path)
```

```
name = "a"
max-size = 10

[[ports]]
number = 1
open = true
```

## Options

```
pub open data Options =
  (codec: CodecOptions,
   multiline: Bool = false)

pub let defaults: Options =
  Options(plainOptions)
```

- `codec` is core's `CodecOptions`: a rule for every field name, how names are matched, what an unknown field does, and how `None` is written.
- `multiline` writes a text with a line end as a string of several lines, in `encode` of a value and of a table. See below.
- TOML has two kinds of number. A whole number reads into a `Float` field only when `wholeAsFloat` says so.

```
let opts = toml.defaults with (
  codec: toml.defaults.codec with (
    names: Kebab,
    unknown: RefuseUnknown))
```

## A table

```
pub data Toml =
  | Text(Str)
  | Whole(Int)
  | Number(Float)
  | Flag(Bool)
  | Stamp(OffsetDateTime)
  | LocalDateTime(DateTime)
  | LocalDate(Date)
  | LocalTime(TimeOfDay)
  | Items(List<Toml>)
  | Table(Map<Str, Toml>)

pub fn parse(text: Str): Toml
    | bad: ParseError
pub fn encode(doc: Toml,
    options: Options = defaults): Str
pub fn inline(t: Toml): Str
pub let inlineWidth: Int = 80
```

- `parse` gives a `Table`. An empty text is an empty table. The error has the byte offset of the mistake.
- A table is a `Map`, so its keys are in order and each is there once.
- An array of tables, `[[name]]`, is an `Items` of `Table`s. An inline table is a `Table` too.
- The dates and times are those of `std/time`. A `Stamp` is a date and time with its offset, and the three local kinds have none. A fraction of a second below a nanosecond is cut, as TOML allows. A time may leave out its seconds, as TOML 1.1 allows: `07:32` is `07:32:00`. `std/time` reads each of them.
- A fraction is written in 3, 6 or 9 digits, as few as hold it.
- A whole number is an `Int`. One too large for it is `bad`, as TOML says.
- `inf` and `nan` are a `Number`. A number with a fraction or an exponent that is too large for a `Float` is `bad`.
- A value whose `Codec` writes a whole number past an `Int`, as a `U128` may, cannot be written: it is a `bug`.
- Every rule of TOML 1.1 is checked: a key or a table is defined once, a table of dotted keys takes no header, a table with a header takes no dotted keys, and an inline table is closed.
- Arrays and tables nest at most `toml.maxDepth` deep, which is 128. Each part of a dotted key and of the header above it counts as one: in `[a.b]`, the key `c.d` is four deep. Deeper is `bad`, also from `set`. `encode` stops with a bug on a deeper value made in code.
- `encode` writes the plain keys of a table first, then each table under its header, then each array of tables. A table that holds only tables gets no header of its own. A table inside a table of the top that holds plain values is written inline when its line fits in `inlineWidth`, 80 columns: `"x/y" = { path = "../y" }`. `encode` of a value that is not a table is a `bug`.
- `inline` writes one value as it stands after `=`, an array and a table on one line.
- With `multiline`, a text with a line end that is the value of a key stands between `"""`, each of its lines on a line. A text in an array or in an inline table stays on one line. A table that holds such a text is not written inline. The text reads back the same.

```
let how = toml.defaults with (
  multiline: true)
toml.encode(Table([
  "note": Text("one\ntwo\n")]), how)
// note = """
// one
// two
// """
```

```
let doc = toml.parse(text)
  on bad(e) => return failed()
toml.encode(Table([
  "a": Whole(1),
  "t": Table(["b": Flag(true)])]))
// a = 1
//
// [t]
// b = true
```

## Walking a table

```
pub fn str(t: Toml): Str | none
pub fn int(t: Toml): Int | none
pub fn float(t: Toml): Float | none
pub fn bool(t: Toml): Bool | none
pub fn items(t: Toml): List<Toml> | none
pub fn table(t: Toml)
    : Map<Str, Toml> | none
pub fn isTable(t: Toml): Bool
pub fn kind(t: Toml): Str
```

- Each reader gives the value when it is of its kind, and takes the exit `none` when it is not. `float` reads a `Whole` too.
- `doc["key"]` reads a field of a table, and `doc[2]` an item of a list. Both take `none` for a key or a place that is not there.
- `doc with ["key": v]` stores a field, and is a `bug` on a value that is not a table.
- `doc with ["a": ["b": v]]` goes into the part under `"a"` and keeps the rest of it. It is a `bug` when `"a"` is not there.
- `kind` names the kind of a value, for a message.

```
let name =
  doc["package"]["name"].str
  orelse "unnamed"
```

## A document with its comments

```
pub data Document =
  (lines: List<Line>, end: List<Str>,
   bom: Bool = false,
   crlf: Bool = false)
pub data Line =
  | Header(comments: List<Str>,
      key: List<Str>, array: Bool,
      text: Str, note: Str)
  | Pair(comments: List<Str>,
      key: List<Str>, value: Toml,
      head: Str, text: Str, note: Str)

pub fn document(text: Str): Document
    | bad: ParseError
pub fn tree(d: Document): Toml
pub fn render(d: Document): Str
pub fn set(d: Document,
    table: List<Str>, key: Str,
    value: Toml): Document
    | bad: ParseError
pub fn remove(d: Document,
    table: List<Str>,
    key: Str): Document
```

- `document` reads a text as its lines, and checks it as `parse` does.
- The comments and blank lines before a line are in its `comments`, a blank line as an empty text. Those after the last line are in `end`.
- A line keeps how it was written: `text` is the header or the value, `head` is what stands before a value, as `name    = `, and `note` what follows it, as ` # its name`.
- `render` gives the text back as it was read. The lines end as the first line of the text did, in LF or CR LF, and a mark of the byte order stays.
- `set` changes the value of a key of a table and keeps the line's comments. A new key goes after the last key of its table, and a new table at the end. `table` is `[]` for the keys before the first header. A table is found by its header or by the dotted keys that make it, and in an array of tables the last row is meant. It is `bad` when the result would not be TOML, as for a key of an inline table, or would nest too deep.
- `remove` takes a key away with the comments directly above it. A comment above an empty line stays. It finds the table as `set` does.
- `tree` gives the value as a `Toml`.

```
let d = toml.document(text)
  on bad(e) => return
let d2 = toml.set(d, ["package"],
  "version", Text("0.2.0"))
  on bad(e) => return
writeFile(path, toml.render(d2))
```

## Prelude

`import std/toml { * }` brings nothing.
