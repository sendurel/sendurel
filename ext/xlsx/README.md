# xlsx

Excel workbooks, the files that end in `.xlsx`: the cells of their sheets, read and written.

```
import ext/xlsx
```

The names read with the prefix: `xlsx.open`, `xlsx.pack`.

- It reads texts, numbers, days, times, flags, errors and the results of formulas.
- It writes the same, with a bold header, widths and formats of the columns, frozen rows and columns, and a table with filters.
- It works out no formula, and has no charts, and no colors or borders but those of a table. A file that is there is not changed: a program reads one and writes another, and what a `Sheet` does not hold is not in the new one.
- The older `.xls`, the binary `.xlsb` and a file with a password take the exit `bad`.

The package has a function that opens a file, so a program's line for it allows `Fs`:

```
[dependencies]
"ext/xlsx" = { version = "0.1",
               allow = ["Fs"] }
```

## Rows as a data type

The first row has the names, and each row after it is a value.

```
data Item =
  (name: Str, count: Int,
   price: Option<Float>)
  derives Codec

fn items(p: Path): List<Item>
    | missing
    | io: IoError
    | bad: XlsxError
    | unfit: DecodeError
    needs Fs =
  use book = xlsx.open(p)
  let s = book.sheet("Items")
  xlsx.decode<Item>(s)
    on bad(e) => exit unfit(e)

fn save(p: Path, items: List<Item>)
    | io: IoError
    | bad: XlsxError
    needs Fs =
  let s = xlsx.toSheet(items, "Items")
  writeBytes(p, xlsx.pack([s]))
```

```
pub fn decode<T>(s: Sheet,
    options: CodecOptions = plainOptions)
    : List<T>
    | bad: DecodeError
    needs Codec<T>
pub fn toSheet<T>(values: List<T>,
    name: Str = "Sheet1",
    options: CodecOptions = plainOptions)
    : Sheet
    | bad: XlsxError
    needs Codec<T>
```

- The header is the first row that holds something. The order of the columns is free. A column that the type does not have, or that has no name, is left out.
- Core's annotations work as in every format: `@name("Unit price")`, `@omit`, `@alias`, `@flatten` and the others. So do the options, such as a rule for every name.
- A blank cell is `None` for an `Option`, and `bad` for any other field.
- Nothing is turned into another kind: a number does not read into a `Str`, nor a text into an `Int`. A whole number reads into a `Float`.
- A day or a time reads as its text in ISO 8601, such as `2026-12-24`.
- The path of the error is the name of the cell, such as `B3`. For a column that is missing it names the row.
- `toSheet` writes a bold header. A field that holds a list, a record or bytes is a `bug`.
- A cell keeps whole numbers up to 9,007,199,254,740,992 with every digit. `toSheet` takes `bad` for a larger one.

A large sheet does not have to be in memory. `decodeRows` gives the values one after another, and `addValue` writes them so:

```
fn raise(from: Path, to: Path)
    | missing
    | io: IoError
    | bad: XlsxError
    | unfit: DecodeError
    needs Fs =
  use book = xlsx.open(from)
  use f = create(to)
  let out = xlsx.writer(f.writer())
  out.sheet("Items")
  for item in xlsx.decodeRows<Item>(
      &book, "Items")
    xlsx.addValue(&out,
      item with (count: item.count + 1))
  out.finish()
```

```
pub fn decodeRows<T>(book: &Workbook,
    name: Str,
    options: CodecOptions = plainOptions)
    | missing
    | io: IoError
    | bad: XlsxError
    | unfit: DecodeError
    needs Codec<T>, Yield<T>
pub fn addValue<T>(book: &BookWriter,
    value: T,
    options: CodecOptions = plainOptions)
    | io: IoError
    | bad: XlsxError
    needs Codec<T>
```

- `decodeRows` finds a mistake when it comes to its row. The values before it have been given by then.
- The first `addValue` of a sheet writes the header. A later value with a field that the first one did not have is `bad`.

## Reading

```
pub fn open(p: Path,
    limits: Limits = defaultLimits)
    : Workbook
    | io: IoError
    | bad: XlsxError
    needs Fs
pub fn read(data: Bytes,
    limits: Limits = defaultLimits)
    : Workbook | bad: XlsxError

pub resource codata Workbook =
  .sheets(): List<SheetInfo>
  .sheet(name: Str): Sheet
      | missing
      | io: IoError
      | bad: XlsxError
  .rows(name: Str)
      | missing
      | io: IoError
      | bad: XlsxError
      needs Yield<Row>
  .close()

pub data SheetInfo =
  (name: Str, hidden: Bool)
```

- `open` reads the list of the sheets and the texts they share. The cells are read when they are asked for.
- `sheets` has the sheets in the order of their tabs. A sheet that is only a chart is not among them.
- `sheet` gives a sheet whole. `rows` gives one row after another and holds none, for a large sheet. What stays in memory is the texts that the sheets share.

```
use book = xlsx.open(path("sales.xlsx"))
let first = book.sheets()[0].name
for row in book.rows(first)
  info("{row.number}: {row.cells.size}")
```

## A sheet

```
pub data Sheet =
  (name: Str,
   rows: List<Row>,
   widths: List<Float> = [],
   boldHeader: Bool = false,
   frozenRows: Int = 0,
   frozenColumns: Int = 0,
   formats: List<Str> = [],
   table: Option<Table> = None)
pub data Row =
  (number: Int, cells: List<Cell>)

pub data Cell =
  | Blank
  | Text(Str)
  | Number(Float)
  | Flag(Bool)
  | LocalDate(Date)
  | LocalDateTime(DateTime)
  | LocalTime(TimeOfDay)
  | Elapsed(Duration)
  | Failure(Str)
  | Formula(formula: Str, result: Cell)
```

- A row has its number, from 1, and its cells from column A on. A row with nothing in it is left out, and so are the blank cells at the end of a row.
- `widths` has the width of each column from A on, in characters. 0 is the usual width.
- `frozenRows` at the top and `frozenColumns` at the left stay in view when the rest is scrolled.
- `boldHeader`, `formats` and `table` are for writing, and a sheet that was read has none. The cells of a table are read as any others. [How a sheet looks](#how-a-sheet-looks) has the rules.
- A sheet has one kind of number, a `Float`. What makes a day of it is only the format of the cell, so a number with such a format is read as a `LocalDate`, a `LocalDateTime`, a `LocalTime` or, for hours that go past 24, an `Elapsed`. They are kept to the millisecond, and have no time zone.
- A number that such a format cannot show stays a `Number`: one below the first day, and the day 60, which is 29 February 1900. Excel has that day, and the calendar does not.
- `Failure` holds an error of the sheet, such as `#N/A`.
- `Formula` has the formula without its `=`, and the result that the file has for it. The program that wrote the file may have left none: the result is then `Blank`. Excel writes the formula of a filled range only once, so in the other cells of the range it is `""`.
- Of merged cells the first one has the value.

```
pub fn cell(s: Sheet, row: Int,
    column: Int): Cell
pub fn number(c: Cell): Float | none
pub fn date(c: Cell): Date | none
pub fn text(c: Cell): Str
pub fn position(name: Str)
    : (Int, Int) | none
pub fn cellName(row: Int, column: Int)
    : Str
pub fn columnName(column: Int): Str
pub let maxRows: Int = 1_048_576
pub let maxColumns: Int = 16_384
```

- `sheet["B3"]` is a cell by its name, and `cell(s, 3, 2)` the same one by its row and column, both from 1. A cell that is not there is `Blank`. `sheet["B"]` is a `bug`.
- `number` and `date` look into the result of a formula too.
- `text` gives any cell as a text: a number in its shortest form, a day as ISO 8601. It does not use the format that the sheet shows.
- `position("B3")` is `(3, 2)`: the row, then the column. `cellName` goes the other way.

## Writing

```
pub fn pack(sheets: List<Sheet>): Bytes
    | bad: XlsxError
pub fn sheetOf(name: Str,
    rows: List<List<Cell>>,
    boldHeader: Bool = false): Sheet
pub fn isSheetName(name: Str): Bool
```

```
let s = xlsx.sheetOf("Sales", [
  [Text("day"), Text("sum")],
  [LocalDate(day), Number(12.5)],
  [Text("all"),
   Formula("SUM(B2:B2)", Blank)]],
  boldHeader: true)
let file = xlsx.pack([
  s with (widths: [12.0, 10.0])])
```

- `pack` gives the bytes of the file. The same sheets give the same bytes.
- A `Text` is always a text. One that starts with `=` does not become a formula.
- Days and times are written with the formats `yyyy-mm-dd`, `yyyy-mm-dd hh:mm:ss`, `hh:mm:ss` and `[h]:mm:ss`.
- A formula is written with its result. The file asks the program that opens it to work out all formulas.
- `bad` with `Unwritable` says what no file can hold, and where:
  - no sheet at all, or two whose names differ only in case
  - a name that is not 1 to 31 characters long, has one of `\ / ? * [ ] :`, starts or ends with `'`, or is `History`. `isSheetName` asks first
  - rows out of order, or past row 1,048,576 or column XFD
  - a text of more than 32,767 characters, or a formula of more than 8,192 or with `=` before it
  - a format or a name of a table that is none, two tables of one name, or a first row that cannot name the columns of a table
  - more frozen rows or columns than a sheet has
  - a number that is infinite or no number, a day outside the years 1900 to 9999, an error that no sheet has, a width above 255

### How a sheet looks

```
let s = xlsx.toSheet(sales, "Sales") with (
  frozenRows: 1,
  widths: [12.0, 14.0],
  formats: ["dd/mm/yyyy", "#,##0.00"],
  table: Some(Table("Sales")))
```

```
pub data Table =
  (name: Str = "",
   style: TableStyle = Medium(2),
   striped: Bool = true)
pub data TableStyle =
  | NoStyle
  | Light(Int)
  | Medium(Int)
  | Dark(Int)

pub fn isTableName(name: Str): Bool
pub fn isFormat(format: Str): Bool
```

- `formats` has the format of each column from A on, as Excel writes them: `#,##0.00`, `0.0%`, `dd/mm/yyyy`, `0 "kg"`. `""` is the usual one.
- A format for numbers is used for the numbers of the column, and one for days or times for its days and times. So a cell is read back as the kind it was. A formula with a `Blank` result takes either.
- A letter that stands for itself needs quotes in a format: `0 kg` is `bad`, since Excel would call the file damaged. A workbook has at most 200 formats.
- `table` makes a table of all rows of the sheet. Its first row has the names of the columns, with buttons to filter and sort. A formula can use its name, as `SUM(Sales[sum])`.
- The names in the first row are texts, none is `""`, and no two differ only in case. A cell to the right of them is outside the table. A sheet with no rows has no table.
- With no name a table is `Table1`, or the next one that is free. `Tab1` is no name for a table, because it is a cell.
- The styles have the numbers they have in Excel: 1 to 21 for `Light`, 1 to 28 for `Medium`, 1 to 11 for `Dark`.

### Row by row

`pack` holds all sheets and the whole file. A `BookWriter` holds none of the rows, so a sheet can be as large as a sheet may be.

```
pub fn writer(to: Writer): BookWriter

pub unique codata BookWriter =
  .sheet(name: Str,
      widths: List<Float> = [],
      boldHeader: Bool = false,
      frozenRows: Int = 0,
      frozenColumns: Int = 0,
      formats: List<Str> = [],
      table: Option<Table> = None)
      | io: IoError
      | bad: XlsxError
  .add(cells: List<Cell>)
      | io: IoError
      | bad: XlsxError
  .put(row: Row)
      | io: IoError
      | bad: XlsxError
  .addNamed(fields: List<(Str, Cell)>)
      | io: IoError
      | bad: XlsxError
  .finish()
      | io: IoError
      | bad: XlsxError
```

```
use f = create(path("log.xlsx"))
let out = xlsx.writer(f.writer())
out.sheet("Log", boldHeader: true)
out.add([Text("n"), Text("square")])
for i in 1..=500_000
  out.add([Number(i.toFloat),
    Number((i * i).toFloat)])
out.finish()
```

- `sheet` starts a sheet, and the rows that follow are its rows. The next `sheet` or `finish` ends it. A row before the first `sheet` is a `bug`.
- `add` writes the next row. `put` writes a row at its own number, such as one that `rows` gave.
- `addNamed` writes a row by the names of its columns. The first one of a sheet writes a bold row with the names before it.
- Without `finish` the bytes are no file. After an exit the file is not whole, and is thrown away.
- What no file can hold is `bad`, as with `pack`.
- Each cell has its text in itself, and no text is shared. So a file with the same texts many times is larger than one of `pack` before it is compressed.

## A file from outside

A file may come from anyone. Reading it takes `bad` and never a `bug`.

```
pub open data XlsxError =
  | Package(ArchiveError)
  | Corrupt(message: Str, part: Str)
  | TooLarge(what: Str, limit: Int)
  | Unwritable(message: Str, place: Str)

pub fn text(e: XlsxError): Str

pub data Limits =
  (package: archive.Limits,
   cells: Int,
   text: Int)
pub let defaultLimits: Limits
```

- `Package` is a mistake of the archive: the file is no package, is damaged, or is above a limit of `std/archive`. `Corrupt` is one in a part of it, with the name of the part.
- A file with more than 65,536 number formats is refused, whatever the limits say.
- `package` has the limits of the archive: 256 MiB for one part, 2 GiB for all, 65,535 parts. A sheet is read in steps, so only the limit of all holds for it.
- `cells` is the most cells of one sheet, 10 million. The blank cells before the last one of a row count, so a cell far to the right costs what it takes in memory. It is also the most texts that the sheets share.
- `text` is the most bytes of text in one sheet, and in the texts that the sheets share: 256 MiB. It counts while a text comes. One tag or one unbroken text is at most 16 MiB, the limit of `std/xml`.
- `cells` and `text` hold for `rows` and `decodeRows` too. A program that reads larger sheets row by row raises them.
- A row or a cell whose name is wrong, goes back, or lies past the end of a sheet is `Corrupt`, and so is a cell inside a cell. One with no name follows the one before it.
- No link in a file is followed, and no entity of XML is used.

## Prelude

`import ext/xlsx { * }` brings nothing. A program that names the cases imports the type: `import ext/xlsx { Cell, Table, TableStyle }`.

## Checks

`scripts/check-files.sh <folder>` compares the package with openpyxl, XlsxWriter and LibreOffice, both ways.
