# json

Reading and writing JSON, as RFC 8259 has it.

```
import std/json
```

The names read with the prefix: `json.parse`, `json.encode`. There are these ways to work with a text.

| Way | For |
| --- | --- |
| A value of a data type, with `decode` and `encode` | A text whose shape the program knows |
| A document, a `Json` | A text whose shape is found while reading |
| A `Document` with its comments | A settings file that is changed and written back |
| Events | A text too large to hold |
| JSON Lines | Many values, one a line |

Two more work on a document: a pointer names one place in it, and a patch changes it.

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

`DecodeError` is core's, with `Codec`:

```
pub open data DecodeError =
  (message: Str, path: Str)
```

- A data type that derives `Codec` is read and written with no more code. Data formats has the layout.
- `bad(e)` says what was wrong and where: `e.path` is the way to the value, such as `user.tags[2]`. For a text that is not JSON the path is empty and the message names the line, as `line 3: `.
- Core's annotations tune the layout in every format: `@name("user_name")` gives a field or a case another name, and `@omit`, `@strict`, `@rest`, `@alias`, `@flatten` and `@tag` are on core's codec page.
- The keys of a record are written in the order of its fields.
- A field that is `None` is left out, unless the options write it as `null`. A missing field and `null` both read as `None`.
- A whole number reads into a `Float` field: JSON has one kind of number. One too large for a `Float` is `bad`.
- JSON has no bytes, so a value of `Bytes` is a text in base64, with the padding: `"3q0="`.

```
data User =
  (name: Str, age: Int,
   tags: List<Str>)
  derives Codec

let u = json.decode<User>(text)
  on bad(e) => return badRequest(e.path)
let s = json.encode(u)
```

## Options

The options of one run: those the derived `Codec` reads, and what JSON does alone on text.

```
pub open data Options =
  (codec: CodecOptions,
   indent: Int,
   reading: Reading,
   sortKeys: Bool = false,
   ascii: Bool = false)

pub data Reading =
  | Strict | Lenient | Exact
  derives Eq

pub let defaults: Options =
  Options(plainOptions, 0, Strict)
```

- `codec` is core's `CodecOptions`: a rule for every field name, how names are matched, what an unknown field does, and how `None` is written. Core's codec page has them.
- `indent` of 0 writes one line. A larger one writes a member on a line.
- `reading` is `Strict` by default. `Lenient` takes comments and a comma before a closing bracket. `Exact` is strict, and keeps the digits of every number with a fraction or an exponent: it is `Wide(text)`, so that a decimal loses nothing. `parseDecimal` of core reads it, and `encode` writes it back as it was.
- A field of type `Decimal` is written as a text, `"19.90"`. It is read from a text or a whole number. From a number with a fraction it is read only with `reading: Exact`.
- `sortKeys` writes the members of every object in the order of their names. A `Json` is in that order already.
- `ascii` writes every character past ASCII as an escape. `json.asciiOnly(text)` does the same to any JSON text.
- `decode` and `encode` install the provider of `Coding` from the options, so a provider in scope does not reach them. `json` always says that a whole number reads as a `Float`.

A program names its options once.

```
let api = json.defaults with (
  codec: json.defaults.codec with (
    names: Snake,
    unknown: RefuseUnknown))
let u = json.decode<User>(text, api)
  on bad(e) => return badRequest(e.path)
let s = json.encode(u, api)
```

## Values from a document or a stream

```
pub fn decode<T>(doc: Json,
    options: Options = defaults): T
    | bad: DecodeError
    needs Codec<T>
pub fn decodeItems<T>(r: &Reader,
    options: Options = defaults)
    | io: IoError
    | bad: DecodeError
    needs Codec<T>, Yield<T>
pub fn decodeLines<T>(r: &Reader,
    options: Options = defaults)
    | io: IoError
    | bad: DecodeError
    needs Codec<T>, Yield<T>
```

- `decode` of a `Json` reads a value from a document that is parsed already.
- `decodeItems` reads a document that is an array, and yields each item as it comes. Only one item is held.
- `decodeLines` does the same for JSON Lines.

## A document

```
pub data Json =
  | Null
  | Flag(Bool)
  | Whole(Int)
  | Wide(Str)
  | Number(Float)
  | Text(Str)
  | Items(List<Json>)
  | Fields(Map<Str, Json>)
  derives Eq

pub fn parse(text: Str,
    reading: Reading = Strict): Json
    | bad: ParseError
pub fn encode(doc: Json): Str
pub fn pretty(doc: Json,
              indent: NonNegInt = 2): Str
```

- `parse` reads one document. Anything but blanks after it is `bad`, and so is an empty text. The error has the byte offset of the mistake.
- A number with no fraction and no exponent is a `Whole`, when it fits an `Int`, and a `Wide` when it does not: a `Wide` holds the digits as they were written, and is written back as a bare number. Every other number is a `Number`. One too large for a `Float` is `bad`.
- An object is a `Map`, so its keys are in order and each is there once. Of two equal keys in a text, the last wins.
- `Strict` reads only what the RFC has: no comments, no comma before a closing bracket, no `NaN`.
- `Lenient` also reads comments, `//` to the end of a line and `/* */`, and a comma before a closing bracket, as settings files have them. They are passed over: a `Document` keeps them.
- Arrays and objects nest at most `json.maxDepth` deep, which is 128. Deeper is `bad`.
- `encode` writes one line with no spaces. `pretty` writes one member on a line, indented by `indent` spaces.
- A text is written with the escapes it needs: the quote, the backslash and the control characters. Every other character is written as it is.
- A `Number` that is not finite cannot be written: `encode` of it is a `bug`.

```
let doc = json.parse(text)
  on bad(e) => return badRequest()
json.encode(Items([Whole(1), Null]))
// [1,null]
json.pretty(Fields(["a": Whole(1)]))
// {
//   "a": 1
// }
```

## Walking a document

```
pub fn str(j: Json): Str | none
pub fn int(j: Json): Int | none
pub fn float(j: Json): Float | none
pub fn bool(j: Json): Bool | none
pub fn items(j: Json): List<Json>
    | none
pub fn fields(j: Json)
    : Map<Str, Json> | none
pub fn isNull(j: Json): Bool
```

- Each reader gives the value when the document is of its kind, and takes the exit `none` when it is not. `float` reads a `Whole` and a `Wide` too. A `Wide` too large for a `Float`, such as 1 and 400 zeros, is no number for it: `none`.
- `doc["key"]` reads a field of an object, and `doc[2]` an item of a list. Both take `none` for a key or a place that is not there, and for a document of another kind.
- So a missing step at any depth falls through to one `else`.
- `doc with ["key": v]` stores a field. It gives a changed document, and is a `bug` on a document that is not an object.
- `doc with ["a": ["b": v]]` goes into the part under `"a"` and keeps the rest of it. It is a `bug` when `"a"` is not there.
- `match` on the cases does the rest.

```
let city =
  doc["user"]["address"]["city"].str
  orelse "unknown"

let renamed =
  doc with ["name": Text("Ann")]

fn depth(j: Json): Int =
  match j
    Items(xs) =>
      1 + (xs.map(depth).max orelse 0)
    Fields(m) =>
      1 + (m.values.map(depth).max
           orelse 0)
    _ => 0
```

## A document with its comments

```
pub data Document =
  (top: Entry, end: List<Str>)
pub data Entry =
  (comments: List<Str>, node: Node)
pub data Node =
  | Leaf(Json)
  | Elements(items: List<Entry>,
             end: List<Str>)
  | Members(
      members: List<(Str, Entry)>,
      end: List<Str>)

pub fn document(text: Str): Document
    | bad: ParseError
pub fn tree(d: Document): Json
pub fn render(d: Document,
              indent: PositiveInt = 2): Str
```

- `document` reads as `Lenient` does, and keeps every comment and the order of the keys.
- A comment belongs to the value after it, and is kept as written, with its `//` or `/* */`. A comment before a closing bracket is in `end`, and one after the whole value is in the document's `end`.
- `tree` gives the value as a `Json`, without the comments.
- `render` writes each comment on a line of its own, before what it stood before. A comma before a closing bracket is not written back.
- A comment between a key and its value is written before the key.

```
let d = json.document(text)
  on bad(e) => return
fs.writeText(path, json.render(d))
```

## Events

```
pub data Event =
  | StartObject
  | EndObject
  | StartArray
  | EndArray
  | Key(Str)
  | Value(Json)

pub fn events(r: &Reader,
    reading: Reading = Strict,
    limit: PositiveInt = maxPart)
    | io: IoError
    | bad: ParseError
    needs Yield<Event>
pub fn textEvents(text: Str,
    reading: Reading = Strict)
    | bad: ParseError
    needs Yield<Event>

pub let maxPart: Int = 16_777_216
```

- The events come in the order of the text, and no tree is built. The keys of an object come as they are written, also two that are equal.
- A `Value` holds a text, a number, a flag or `Null`. An array or an object comes as its start, its parts and its end.
- `events` reads its reader piece by piece. It holds the text or the number that it is reading and the last piece, so a file may be larger than the memory.
- A mistake is found when the reading gets there: the events before it have come by then. The error has the byte offset from the start of the text.
- A key, a text, a number or a comment of more than `limit` bytes is `bad`. The default is `json.maxPart`, 16 MiB. Without a limit, one quote that is never closed would take the rest of the file into memory.
- After the document `events` reads on to the end of the reader, since nothing but blanks may follow. For many documents in one stream there are JSON Lines.

```
var ids: List<Int> = []
var isId = false
for ev in json.events(stream)
  match ev
    Key(k) => isId = k == "id"
    Value(Whole(n)) =>
      if isId then ids .= push(n)
    _ => ()
```

**Writing events.**

```
pub unique codata EventWriter =
  .write(event: Event) | io: IoError
  .finish() | io: IoError

pub fn eventWriter(to: Writer,
    indent: NonNegInt = 0): EventWriter
```

The writer writes the text of a document as its events come, so the document need not be held. An event that does not fit where it stands is a `bug`, and so is `finish` before the document is whole.

## JSON Lines

One value a line, as logs and data sets are often written. The reading holds one line at a time.

```
pub fn readLines(r: &Reader,
    reading: Reading = Strict)
    | io: IoError
    | bad: ParseError
    needs Yield<Json>
pub fn textLines(text: Str,
    reading: Reading = Strict)
    | bad: ParseError
    needs Yield<Json>
pub fn writeLine(w: &Writer, doc: Json)
    | io: IoError
pub fn encodeLines(docs: List<Json>)
    : Str
```

- A line ends at a line feed, or at a carriage return and a line feed. The last line may have no line end.
- A line of blanks is passed over.
- Each other line holds one whole document, read as `parse` reads it.
- A mistake is `bad`. Its message starts with the line, such as `line 3: a value is expected`, and its offset is the byte in that line. The values before it have come by then.
- `writeLine` writes what `encode` gives and a line feed. `encodeLines` does so for a list.

```
for j in json.readLines(input)
  let name = j["name"].str
    orelse continue
  names .= push(name)

json.writeLine(out, Fields([
  "id": Whole(7)]))
// {"id":7}
```

## Pointers

A JSON Pointer (RFC 6901) is a text that names one place in a document.

```
pub fn lookup(doc: Json, path: Str)
    : Json
    | none
    | bad: ParseError
pub fn pointer(text: Str): List<Str>
    | bad: ParseError
pub fn pointerText(
    names: List<Str>): Str
```

- A pointer is empty, which is the whole document, or names one step after each `/`.
- In a name, `~1` stands for `/` and `~0` for `~`.
- In a list, a name is an index from zero, with no leading zero. `-` is the place after the last item: nothing is there to read.
- `lookup` takes `none` where the document has nothing, and `bad` for a text that is no pointer.
- `pointer` gives the names, and `pointerText` makes the text from names.

```
// {"users":[{"name":"Ann"}]}
json.lookup(doc, "/users/0/name")
// Text("Ann")
json.pointerText(["a/b", "0"])
// /a~1b/0
```

## Patches

A JSON Patch (RFC 6902) is a list of changes to a document.

```
pub data Change =
  | Add(path: Str, value: Json)
  | Remove(path: Str)
  | Replace(path: Str, value: Json)
  | Move(from: Str, path: Str)
  | Copy(from: Str, path: Str)
  | Test(path: Str, value: Json)
  derives Eq

pub open data PatchError =
  (change: Int, message: Str)
  derives Eq

pub fn changes(doc: Json)
    : List<Change>
    | bad: PatchError
pub fn changes(text: Str)
    : List<Change>
    | bad: PatchError
pub fn patch(doc: Json,
    list: List<Change>): Json
    | bad: PatchError
pub fn patchDocument(
    list: List<Change>): Json
```

- `changes` reads a patch document, and `patchDocument` writes one. A member that an operation does not use is passed over.
- A `Json` keeps the last of two members with one name. So read a patch from outside with `changes(text)`, which refuses a change with two `op`, `path`, `from` or `value` members.
- `patch` applies the changes in order and gives the new document. When one fails, the whole patch fails: the document that went in is not changed.
- `change` of the error is the place of the change, from zero, and -1 when the patch is not a list.
- `Add` puts a member into an object, over one that is there, or puts an item into a list before the index. `-` adds at the end.
- `Remove` and `Replace` need the place to be there. The whole document can be replaced, not removed.
- `Move` cannot move a value into itself.
- `Test` holds when the two values are the same. Numbers are the same when their values are, so `1` is `1.0`.
- A patch from outside can make a document far larger than itself, by copying a value many times. A program that takes such patches limits how many changes it accepts.

```
let list = json.changes(body)
  on bad(e) => return badRequest()
let next = json.patch(doc, list)
  on bad(e) => return conflict()
```

## Prelude

`import std/json { * }` brings nothing.
