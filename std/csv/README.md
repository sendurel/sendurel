# csv

Rows of text fields, separated by commas or by another character.

```
import std/csv
```

The names are called with the prefix, as `csv.rows(r)`.

```
// name,note
// Ann,"likes a, b"
for fields in csv.rows(r)
  fields[1]     // note, then likes a, b

csv.line(["Ann", "likes a, b"])
    // Ann,"likes a, b"
```

## Reading

```
pub fn rows(r: &Reader,
            separator: Char = ',',
            quotes: Bool = true,
            limit: PositiveInt = maxRow,
            comment: Option<Char> = None)
    | io: IoError
    | bad: ParseError
    needs Yield<List<Str>>

pub let maxRow: Int = 16_777_216
```

- `rows` yields each row as its fields, as RFC 4180 writes them. The text is UTF-8.
- It reads piece by piece and yields a row as soon as it is whole. Only that row and the last piece are held, so a file may be larger than the memory.
- It may have read past the row it yields. A loop that stops early leaves the reader at some place after that row.
- A row ends at a line feed, or at a carriage return and a line feed. The last row may have no line end.
- A field in double quotes may hold the separator, line ends, and a quote written twice.
- Nothing is trimmed, and nothing is a number: every field is text as it stands.
- The first row is a row like the others. For a file with a header, `records` reads by name.
- An empty line is a row of one empty field.
- With `comment: Some('#')`, a line that starts with `#` is no row. Inside a quoted field it is text.
- It takes `bad` for a quote in the middle of a plain field, for text after a closing quote, for a quote that is not closed, and for bytes that are not UTF-8. The error has the byte offset from the start of the text. The rows before the mistake have come by then.
- A row of more than `limit` bytes, with its line end, is `bad` too. The default is `csv.maxRow`, 16 MiB. Without a limit, one quote that is never closed would take the rest of the file into memory.

## Columns by name

```
pub data Row = (
  names: List<Str>,
  fields: List<Str>,
)

pub fn records(r: &Reader,
               separator: Char = ',',
               quotes: Bool = true,
               limit: PositiveInt = maxRow,
               comment: Option<Char> = None,
               anyLength: Bool = false)
    | io: IoError
    | bad: ParseError
    needs Yield<Row>

pub fn get(row: Row, name: Str): Str
    | none
```

`records` takes the first row as the header and yields each row after it. It reads piece by piece, as `rows` does.

```
// name,note
// Ann,"likes a, b"
for row in csv.records(r)
  row["name"]             // Ann
  row.get("age") orelse "?"
```

- `row["name"]` is the field of a column. A name the header does not have is a `bug`.
- `row.get("name")` takes `none` for such a name instead.
- `row.names` keeps the order of the header, and `row.fields` has the fields in that order.
- A name is matched as written: case and spaces count.
- Every row must have as many fields as the header. Another number takes `bad`. With `anyLength: true`, missing fields are empty and more fields stay at the end of `row.fields`.
- Where there is more than one column, an empty line is skipped.
- A name written twice takes `bad`. An empty name may stand more than once.
- A byte order mark before the first name is dropped. Spreadsheets often write one.
- A text that is empty, or a header alone, gives no rows.

## Rows as a data type

```
pub open data Options = (
  codec: CodecOptions,
  separator: Char,
  quotes: Bool,
  comment: Option<Char> = None,
  anyLength: Bool = false,
)

pub fn decode<T>(text: Str,
    options: Options = defaults): List<T>
    | bad: DecodeError
    needs Codec<T>
pub fn decode<T>(row: Row,
    options: Options = defaults): T
    | bad: DecodeError
    needs Codec<T>
pub fn encodeRows<T>(values: List<T>,
    options: Options = defaults): Str
    needs Codec<T>
pub unique codata RowWriter<T> =
  .write(value: T) | io: IoError
pub fn rowWriter<T>(to: Writer,
    options: Options = defaults)
    : RowWriter<T>
    needs Codec<T>
```

A data type that derives `Codec` is one row. Its fields are the columns, matched by name.

```
data Item =
  (name: Str, count: Int,
   size: Option<Int>)
  derives Codec

let items = csv.decode<Item>(text)
  on bad(e) => return report(e.path)
let back = csv.encodeRows(items)
```

- The order of the columns is free. A column that the type does not have is ignored.
- A field is read as the type of its column asks: a text, a whole number, a `Float`, a flag or a case with no fields.
- A flag is `true`, `false`, `1` or `0`, in any case of the letters.
- A number has no spaces around it: nothing is trimmed.
- An empty field is `None` for an `Option`, and `""` for a `Str`. So a `Some("")` reads back as `None`.
- A column that is missing is `None` for an `Option`, and `bad` for any other field.
- `bad(e)` names the row and the column, as `[1].count`. The first row after the header is `[0]`. For a text that is not CSV the path is empty and the message names the line of the text, as `line 3: `.
- `decode` of a `Row` reads one row, so a program can go through a large file with `records`.
- `encodeRows` writes the header, then a row for each value. Each line ends with a carriage return and a line feed. An empty list gives an empty text.
- A field of bytes is written in base64, and read from it.
- A field that holds a list or a record is a `bug` in `encodeRows`, and `bad` in `decode`.
- `rowWriter` writes one value at a time, so a table of any size is written without holding it. The header comes from the first value. A later value with a column that the header does not have is a `bug`.
- Core's annotations work as in every format: `@name`, `@omit`, `@alias`, `@flatten` and the others.

`Options` sets the separator, the quotes and core's `CodecOptions`, such as a rule for every name.

```
let o = csv.Options(
  plainOptions with (names: Snake),
  ';', true)
csv.encodeRows(users, o)     // user_name;age
```

## Writing

```
pub fn line(fields: List<Str>,
            separator: Char = ',',
            quotes: Bool = true): Str

pub fn writeLine(w: &Writer,
    fields: List<Str>,
    separator: Char = ',',
    quotes: Bool = true)
    | io: IoError
```

- `line` gives one row as a text with no line end. It quotes a field that holds the separator, a quote or a line end.
- `writeLine` writes what `line` gives, then a carriage return and a line feed. The row goes to the writer at once, so a table of any size is written without holding it.
- A header is a row too: it is written first.
- Many small rows are faster through `buffered` of `io`, with a `flush` at the end.

```
let w = buffered(file.writer())
csv.writeLine(&w, ["name", "note"])
for row in csv.records(r)
  csv.writeLine(&w, row.fields)
w.flush()
```

## Other separators, and files without quotes

A separator is any character but `"`, a carriage return and a line feed. One of those is a `bug`, in reading and in writing.

```
// from a Hungarian spreadsheet
csv.rows(r, separator: ';')

// tab-separated, written by a spreadsheet
csv.rows(r, separator: '\t')

// tab-separated, plain
csv.rows(r, separator: '\t',
         quotes: false)
```

- A spreadsheet writes a tab-separated file with the same quotes as CSV. Only the separator differs.
- A plain tab-separated file has no quotes: a `"` is a character like another, and a field cannot hold a tab or a line end. `quotes: false` reads and writes that. `line` is then a `bug` for a field that holds the separator or a line end.

## Prelude

The list is empty: `import std/csv { * }` brings nothing.
