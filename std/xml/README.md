# xml

Reading and writing XML 1.0 with its namespaces.

```
import std/xml
```

The names read with the prefix: `xml.parse`, `xml.encode`. There are four ways to work with a text.

| Way | For |
| --- | --- |
| A value of a data type, with `decode` and `encode` | A text whose shape the program knows |
| An element, an `Xml` | A text whose shape is found while reading |
| A `Document` | A file that is changed and written back |
| Events, or one element at a time | A text too large to hold |

```
let doc = xml.parse("""
  <shop>
    <book lang="en"><title>A</title></book>
  </shop>
  """)
  on bad(e) => return failed()
let title =
  doc.child("book").child("title").text
  orelse "unknown"
```

## A value of a data type

```
pub fn decode<T>(text: Str,
    options: Options = defaults): T
    | bad: DecodeError
    needs Codec<T>
pub fn decode<T>(x: Xml,
    options: Options = defaults): T
    | bad: DecodeError
    needs Codec<T>
pub fn encode<T>(value: T, root: Str,
    options: Options = defaults): Str
    needs Codec<T>
pub fn toXml<T>(value: T, root: Str,
    options: Options = defaults): Xml
    needs Codec<T>
```

- A data type that derives `Codec` is read and written with no more code. Core's annotations tune the layout, as in every format.
- A field is an element of its name. A field named `@id` is the attribute `id`, and one named `#text` the element's own text. `@name` gives such a name.
- A list is one element for each item, all of the field's name. No element is an empty list, and one element a list of one.
- A field that is `None` is left out, and a missing one reads as `None`. An empty element is an empty text, not `None`.
- An element whose own text is empty has no `#text`, so a field for a text that may be empty is an `Option<Str>`.
- XML has only text, so a text is read as what the type asks for: `7` or `+7` as a whole number, `true` or `1` as a flag, `INF`, `-INF` or `NaN` as a `Float`, and Base64 as `Bytes`. Blanks around such a value are passed over, those of a `Str` kept.
- A `Str` or a number reads from an element with attributes too, and passes over them.
- A case with no fields is its name as text. Any other is an element of its name inside that of the field.
- `root` is the name of the element that holds all of it. `decode` takes any.
- A list inside a list, and a list alone, have no names for their items: `encode` of one is a `bug`.
- `bad(e)` says where: `e.path` is the way to the value, such as `line[1].@sku`. A mistake of XML itself has its line in the message, as `line 3: the end of a is expected`.

```
data Line =
  (@name("@sku") sku: Str, count: Int)
  derives Codec
data Invoice =
  (@name("@id") id: Int,
   @name("line") lines: List<Line>)
  derives Codec

let i = xml.decode<Invoice>(text)
  on bad(e) => return failed(e.path)
xml.encode(i, "invoice")
```

```
<invoice id="7">
  <line sku="a"><count>2</count></line>
  <line sku="b"><count>1</count></line>
</invoice>
```

The elements of a large text are read into a type one at a time:

```
for x in xml.elements(&file, "line")
  add(xml.decode<Line>(x))
```

## Options

```
pub open data Options =
  (codec: CodecOptions, indent: Int,
   declared: Bool, space: Str,
   spaces: List<(Str, Str)>,
   entities: Int = 0)
pub let defaults: Options
```

- `codec` is core's `CodecOptions`. Core's codec page has them.
- `indent` of 0 writes one line. `declared` writes the declaration first, as a file has it.
- `space` is the namespace of the elements that are written.
- `entities` is the limit of [declared entities](#declared-entities) when `decode` reads a text.
- `spaces` gives prefixes for the names of fields: with `("r", rel)`, the field `@r:id` is the attribute `id` of the namespace `rel`, whatever prefix the text has for it.
- An element of a namespace that is not in `spaces` goes by its local name alone, and an attribute by both: `@{urn:x}id`.

## Text from outside

A text may come from anyone.

- Nothing is fetched. A `DOCTYPE` is read past: no default or file that it names is used.
- The five entities of XML are known, `&lt;`, `&gt;`, `&amp;`, `&quot;` and `&apos;`, and references by number. Any other is `bad`, unless the call allows declared entities. So what is read is never larger than the text, or than the text and the limit.
- Elements nest at most `xml.maxDepth` deep, which is 256. Deeper is `bad`.
- A namespace has at most 4,096 bytes.
- The size of a text is the program's to limit. `events` and `elements` limit the size of one tag, comment or text.

What stands inside a `DOCTYPE` is not checked, but for the declarations of entities when they are read. Everything else that the standard calls not well-formed is `bad`.

## Declared entities

A `DOCTYPE` may declare entities of its own, as old SVG files do. They are read when a call sets a limit.

```
let text = """
  <!DOCTYPE p [<!ENTITY co "Acme">]>
  <p>&co;</p>
  """
let p = xml.parse(text, entities: 10000)
  on bad(e) => return
p.text    // "Acme"
```

- `entities` is the most bytes that all the uses in one text may stand for. Each use counts its replacement text and one byte more, also the uses inside an entity. Past the limit the text is `bad`, so a few lines cannot fill the memory.
- 0, the default, reads none.
- `parse`, `document`, `textEvents`, `events` and `elements` take it, and `decode` by its options.
- An entity may use others, at most 32 deep. One that holds itself is `bad`.
- An entity stands for text. A use of one that holds markup, a `<`, is `bad`.
- An external entity, `SYSTEM` or `PUBLIC`, is never read, and a use of it is `bad`.
- Parameter entities are not read, and no declaration after a use of one is.

## An element

```
pub data Xml =
  (name: Name, attrs: List<Attr>,
   nodes: List<Node>,
   spaces: List<(Str, Str)>)
pub data Node =
  | Element(Xml)
  | Text(Str)
  | Comment(Str)
  | Instruction(target: Str, text: Str)
  | Doctype(Str)
pub data Attr = (name: Name, value: Str)
pub data Name =
  (local: Str, space: Str, prefix: Str)

pub fn parse(text: Str,
    entities: NonNegInt = 0): Xml
    | bad: ParseError
```

- `parse` gives the root element. The error has the byte offset of the mistake.
- The attributes and the nodes are in the order of the text. Blanks between two elements are a `Text`.
- References and CDATA sections are read: a `Text` holds the characters they stand for, in one piece with the text around them. A line end reads as `\n`.
- `spaces` has the namespaces that the element declares: a prefix, or `""` for the default one, and the namespace. A declaration is not in `attrs`.
- Two `Name`s are equal when `local` and `space` are. The prefix is only how a name was written.
- A `Doctype` stands only before the root of a `Document`.

## Walking an element

```
pub fn child(x: Xml, name: Str,
    space: Str = ""): Xml | none
pub fn children(x: Xml, name: Str = "",
    space: Str = ""): List<Xml>
pub fn descendant(x: Xml, name: Str,
    space: Str = ""): Xml
    needs Search
pub fn attr(x: Xml, name: Str,
    space: Str = ""): Str | none
pub fn text(x: Xml): Str
pub let xmlSpace: Str
```

- `child` gives the first element right inside `x` with the name, and `children` all of them. With no name, `children` gives every element.
- An element is found in any namespace, unless `space` names one: `doc.child("title")` finds `<title>` and `<dc:title>`. The name has no prefix, since each text may choose its own.
- `attr` with no `space` finds only an attribute with no prefix. `sheet.attr("id")` is not `r:id`: that is `sheet.attr("id", space: rel)`.
- `descendant` is a choice of `std/search`, at any depth.
- `text` is all the text inside, at any depth, with its blanks.
- `xmlSpace` is the namespace of `xml:lang` and `xml:space`.

```
fn titles(doc: Xml): List<Str> =
  search.all {
    let b = doc.descendant("book")
    require (b.attr("lang") orelse "")
      == "en"
    b.child("title").text orelse ""
  }
```

## Paths

```
pub fn query(x: Xml, path: Str)
    : List<Xml>
```

`query` gives the elements that a path leads to, in the order of the text.

```
let ids = doc.query("book/author[@id]")
  .map(a => a.attr("id") orelse "")
```

- A step is a name, or `*` for any element. `/` goes one level down, from the element asked.
- `[@id]` keeps the elements that have the attribute, and `[@id='7']` those whose value is that. Several may follow one step.
- The names have no prefix. An element is found in any namespace, and an attribute only with none.
- That is all of it: no `//`, no places and no text tests. `descendant` searches at any depth.
- A path of another form is a `bug`. A value from outside is not to be put into a path: compare it with `attr`.

## Making and changing an element

```
pub fn element(name: Str,
    attrs: List<(Str, Str)> = [],
    nodes: List<Node> = [],
    space: Str = ""): Xml
pub fn withAttr(x: Xml, name: Str,
    value: Str, space: Str = ""): Xml
pub fn withoutAttr(x: Xml, name: Str,
    space: Str = ""): Xml
```

- `withAttr` keeps the place of an attribute that is there. A new one goes last.
- `with` changes the rest: `x with (nodes: x.nodes.push(Text("a")))`.

```
let b = xml.element("book",
  [("lang", "en")],
  [Element(xml.element("title",
     nodes: [Text("A & B")]))])
xml.encode(b)
// <book lang="en"><title>A &amp; B</title>
// </book>, on one line
```

## Writing

```
pub fn encode(x: Xml): Str
pub fn pretty(x: Xml,
    indent: NonNegInt = 2): Str
pub fn isText(s: Str): Bool
```

- `encode` writes the element as it is, with no declaration before it. What `parse` reads, `encode` writes so that it reads as the same element.
- `pretty` puts each element on a line of its own. An element that holds text stays on its line, and so does one with `xml:space="preserve"`.
- A namespace that nothing around declares is declared where it is needed. An element keeps its prefix, and with none gets the default namespace. An attribute takes a prefix that is there, or a new one, `ns1`.
- XML cannot hold most control characters, not even as a reference. `encode` of such a text is a `bug`, and `isText` asks first.
- A name that is not one, an attribute that stands twice, and a comment with `--` in it are a `bug` too.

## A document

```
pub data Document =
  (root: Xml, before: List<Node>,
   after: List<Node>, declared: Bool,
   standalone: Option<Bool>)

pub fn document(text: Str,
    entities: NonNegInt = 0): Document
    | bad: ParseError
pub fn render(d: Document): Str
pub fn wrap(root: Xml): Document
pub fn decodeBytes(data: Bytes): Str
    | bad: ParseError
```

- `document` reads as `parse` does, and keeps the comments, the instructions and the `Doctype` around the root.
- `render` writes a text for a file in UTF-8. The declaration, and each part around the root, is on a line of its own.
- `wrap` puts a declaration before a root and nothing else.
- What is not kept: the blanks inside a tag, which quote a value has, how a character was written, and the blanks around the root.
- `decodeBytes` gives the text of a file by its byte order mark or its declaration. It knows UTF-8, UTF-16, ISO-8859-1, ISO-8859-2, Windows-1250 and Windows-1252. A byte that Windows-1250 leaves empty is `bad`. `parse` and `document` do not look at the encoding that a declaration names.

```
let data = readBytes(path)
let d = xml.document(xml.decodeBytes(data))
  on bad(e) => return
let root = d.root.withAttr("version", "2")
writeText(path,
  xml.render(d with (root: root)))
```

## Events

```
pub data Event =
  | Start(Xml)
  | End(Name)
  | Part(Node)

pub fn textEvents(text: Str,
    entities: NonNegInt = 0)
    | bad: ParseError
    needs Yield<Event>
pub fn events(r: &Reader,
    limit: PositiveInt = maxPart,
    entities: NonNegInt = 0)
    | io: IoError
    | bad: ParseError
    needs Yield<Event>
pub fn elements(r: &Reader, name: Str,
    space: Str = "",
    limit: PositiveInt = maxPart,
    entities: NonNegInt = 0)
    | io: IoError
    | bad: ParseError
    needs Yield<Xml>

pub let maxPart: Int = 16_777_216
```

- The events come in the order of the text, and no tree is built. The `Xml` of a `Start` has no nodes. `<a/>` is a `Start` and an `End`.
- `events` reads its reader in steps. It holds only the piece it is reading: a tag, a comment, or a text up to the next tag. A text in another encoding than UTF-8 is turned into UTF-8 piece by piece, and the offset of a mistake counts the bytes in UTF-8.
- A tag, a comment or a text of more than `limit` bytes is `bad`. The default is `xml.maxPart`, 16 MiB. Without a limit, a comment that is never closed would take the rest of the file into memory.
- `elements` gives each element with the name as a tree, one after another, and reads past the rest. One inside another is only a part of it. The tree of one element is held, whatever its size: `limit` holds for its parts.
- A mistake is found when the reading gets there: what is before it has come by then.

```
var total = 0
for row in xml.elements(&file, "row")
  total += row.children("c").size
```

## Writing events

```
pub fn writeEvents<..R>(w: &Writer,
    body: {() ..R needs Yield<Event>})
    : () ..R
    | io: IoError
```

`writeEvents` writes each event as the block yields it, so a large text is written with no tree. A large file is changed like this:

```
xml.writeEvents(&out) {
  for ev in xml.events(&file)
    match ev
      Part(Comment(_)) => ()
      _ => yield(ev)
}
```

- A `Part` may also be an `Element`, which is written with all it holds.
- The text is the one `encode` gives for the same tree. A comment, an instruction or a `Doctype` around the root has a line of its own.
- No declaration is written. Write it first, when the file has one.
- Each event is one write. `io.buffered` gathers them. The writer is not flushed.
- Events that make no XML are a `bug`: an end that does not fit, a second root, a text outside it, no root, or an element open when the block ends.

## Prelude

`import std/xml { * }` brings nothing.
