# yaml

Reading and writing YAML, as YAML 1.2 has it.

```
import std/yaml
```

The names read with the prefix: `yaml.parse`, `yaml.encode`. There are four ways to work with a text.

| Way | For |
| --- | --- |
| A value of a data type, with `decode` and `encode` | A text whose shape the program knows |
| A value, a `Yaml` | A text whose shape is found while reading |
| A `Document` with its comments | A settings file that is changed and written back |
| Events | What a value does not keep: anchors, tags, quotes |

The reader is safe on a text from outside: see [Limits](#limits).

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
- `bad(e)` says what was wrong and where: `e.path` is the way to the value, such as `ports[2].number`. A mistake of YAML itself has its line in the message.
- The keys of a record are written in the order of its fields.
- A field that is `None` is left out, unless the options say otherwise. A missing field and `null` both read as `None`.
- A whole number reads into a `Float` field, since people write `rate: 1`.
- A number never reads into a `Str` field: `version: 1.10` is `bad` there, and `version: "1.10"` is right.
- A value of `Bytes` is a text in base64, with the padding, as in `std/json`: `3q0=`.

```
data Port = (number: Int, open: Bool)
  derives Codec

data Config =
  (name: Str,
   @name("max-size") maxSize: Int,
   ports: List<Port>)
  derives Codec

let c = yaml.decode<Config>(text)
  on bad(e) => return failed(e.path)
```

```
name: a
max-size: 10
ports:
  - number: 1
    open: true
```

## Options

```
pub open data Options =
  (codec: CodecOptions,
   tags: Tags,
   merge: Bool,
   copies: Int,
   indent: Int = 2,
   width: Int = 0)

pub data Tags = | RefuseTags | PassOver

pub let defaults: Options =
  Options(plainOptions, RefuseTags,
    true, 100_000)
```

- `codec` is core's `CodecOptions`: a rule for every field name, how names are matched, what an unknown field does, and how `None` is written.
- `tags` says what a tag does that YAML's core does not have, as `!Ref`. It is `bad`, or passed over.
- `merge` says whether `<<` merges another map.
- `copies` limits what aliases may add. 0 refuses every alias.
- `indent` and `width` lay out what is written. See [Indent and width](#indent-and-width).

```
let loose =
  yaml.defaults with (tags: PassOver)
let doc = yaml.parse(text, loose)
  on bad(e) => return failed()
```

`PassOver` and `RefuseTags` are cases of `Tags`, which is imported by its name: `import std/yaml { Tags }`.

## A value

```
pub data Yaml =
  | Null
  | Flag(Bool)
  | Whole(Int)
  | Number(Float)
  | Text(Str)
  | Items(List<Yaml>)
  | Fields(Map<Str, Yaml>)
  | Wide(Str)

pub fn parse(text: Str,
    options: Options = defaults): Yaml
    | bad: ParseError
pub fn parseAll(text: Str,
    options: Options = defaults)
    : List<Yaml>
    | bad: ParseError
pub fn encode(doc: Yaml,
    options: Options = defaults): Str
pub fn encodeAll(docs: List<Yaml>,
    options: Options = defaults): Str
pub fn inline(y: Yaml): Str
```

- `parse` reads one document. An empty text is `Null`, and a second document is `bad`. `parseAll` reads each document that `---` divides. The error has the byte offset of the mistake.
- A map is a `Map`, so its keys are in order. A key that is there twice is `bad`.
- **A key is a text, as it was written:** `1: a` has the key `"1"`, and `true: a` the key `"true"`. A key that is a list or a map is `bad`, and only the events show it.
- **A closing bracket may stand at the column of its key,** or of a dash before the key on its line. This is a step from YAML 1.2, which wants every line of a value in brackets further in than its key. Many files have the bracket there, and other readers take it. Everything else in the brackets is further in, or the text is `bad`.

```
ports: [
  80,
  443,
]
```

- **A text with no quotes** is a value by the core schema of YAML 1.2:

| Written | Read as |
| --- | --- |
| nothing, `~`, `null` | `Null` |
| `true`, `false` | `Flag` |
| `12`, `-3`, `0x1F`, `0o17` | `Whole` |
| `1.5`, `1e3`, `.inf`, `.nan` | `Number` |
| anything else | `Text` |

- `null`, `true` and `false` also read as `Null` and `NULL`, and so on. `yes`, `no`, `on`, `off`, `1_000`, `12:30` and `2024-01-01` are texts: only YAML 1.1 took them for something else.
- A whole number that an `Int` does not hold is a `Wide`, with its digits in base ten. A hex or octal one, and a number too large for a `Float`, is `bad`.
- `encode` writes blocks indented by two spaces, a text of several lines under `|`, and an empty list or map as `[]` or `{}`. `encodeAll` puts `---` before each document. `inline` writes one line with brackets.
- A text is quoted when a reader could take it for something else, also a reader of YAML 1.1: `"no"`, `"12:30"`.

```
let doc = yaml.parse("a: [1, no]")
  on bad(e) => return failed()
yaml.encode(doc)
// a:
//   - 1
//   - "no"
```

## Indent and width

```
let how = yaml.defaults with (
  indent: 4, width: 20)
yaml.encode(Fields(["a": Fields([
  "b": Text("one two three")])]), how)
// a:
//     b: >-
//         one two
//         three
```

- `indent` is the spaces of a level, 1 to 9. What follows a dash stands two columns in, whatever it is.
- `width` 0, the default, folds nothing. Else a text of one line that would pass the width is written under `>-`, broken at its spaces.
- A line may still pass the width: a long word is not cut, and a space beside another blank is no place to break. Keys, numbers, brackets and texts under `|` are not folded.
- An indent out of range and a negative width are a `bug`.

## Walking a value

```
pub fn str(y: Yaml): Str | none
pub fn int(y: Yaml): Int | none
pub fn float(y: Yaml): Float | none
pub fn bool(y: Yaml): Bool | none
pub fn items(y: Yaml): List<Yaml> | none
pub fn fields(y: Yaml)
    : Map<Str, Yaml> | none
pub fn isNull(y: Yaml): Bool
pub fn kind(y: Yaml): Str
```

- Each reader gives the value when it is of its kind, and takes the exit `none` when it is not. `float` reads a whole number too.
- `doc["key"]` reads a field of a map, and `doc[2]` an item of a list. Both take `none` for a key or a place that is not there.
- `doc with ["key": v]` stores a field, and is a `bug` on a value that is not a map.
- `doc with ["a": ["b": v]]` goes into the part under `"a"` and keeps the rest of it. It is a `bug` when `"a"` is not there.
- `kind` names the kind of a value, for a message.

```
let image =
  doc["services"]["web"]["image"].str
  orelse "none"
```

## Anchors, merges and tags

- `*name` gives the value that `&name` stands before, in the same document. A value that holds itself is `bad`.
- `<<: *base` puts the entries of another map into this one. The map's own entries win. `<<: [*a, *b]` takes several, and the first wins. It is no part of YAML 1.2, but many files use it. A quoted `"<<"` is a key.
- The tags of the core say the kind of a value: `!!str 12` is a `Text`. They are `!!str`, `!!null`, `!!bool`, `!!int`, `!!float`, `!!seq` and `!!map`. One that does not fit its value is `bad`.
- No tag ever makes a value of a type of the program.

## Limits

A reader of YAML can be made to use all of a machine's memory by a text of a few lines. This one has limits.

- **Depth.** Lists and maps nest at most `yaml.maxDepth` deep, which is 128.
- **Aliases.** The values that the aliases of a document stand for are counted, each again at every alias, and a text counts one more for each 100 bytes. Past `copies`, 100,000 by default, the text is `bad`.
- **Keys.** A key takes at most 1024 bytes, as YAML has it. After a question mark or inside braces it may be longer.
- **Tags.** The prefix that a `%TAG` line gives a handle takes at most 1024 bytes, since every tag holds it in full.
- **Time.** Reading takes time in proportion to the text.
- A control character is `bad`, as YAML says.

## A document with its comments

```
pub opaque data Document

pub fn document(text: Str): Document
    | bad: ParseError
pub fn documentAll(text: Str): Document
    | bad: ParseError
pub fn tree(d: Document): Yaml
pub fn trees(d: Document): List<Yaml>
pub fn render(d: Document): Str
pub fn set(d: Document,
    path: List<Str>, value: Yaml,
    at: Int = 0): Document
    | bad: ParseError
pub fn remove(d: Document,
    path: List<Str>,
    at: Int = 0): Document
    | bad: ParseError
pub fn places(d: Document, at: Int = 0)
    : List<(List<Str>, Int)>
```

- `document` reads a text of one document to change it. An unknown tag is passed over, and stays in the text.
- `documentAll` reads a text of any number of documents, as a file of Kubernetes has them. `at` says which one `set`, `remove` and `places` work on, from 0. One that is not there is a `bug`. No document is added or taken away.
- `render` gives the text. What was not changed is byte for byte as it was read.
- `set` changes the value at a path. A step is a key, or the place of an item, as `"0"`. The place after the last adds an item. A key that is not there goes after the last one of its map, with the maps on the way to it.
- `remove` takes an entry away with the comments on the lines right above it. Nothing changes when the entry is not there.
- Comments stay, but for those inside a list or a map that is replaced or taken away.
- The changed text is read again. When it does not hold the change and nothing else, the call is `bad`: the value of an anchor that an alias uses cannot be changed, and neither can a tagged value to one that its tag does not fit.
- `tree` gives the value of the first document as a `Yaml`, and `trees` that of each.

- `places` gives the path of each entry and the byte offset of its key or its dash, in the order of the text. What an alias or a merge brings is not there again.

```
let d = yaml.document(text)
  on bad(e) => return
let d2 = yaml.set(d,
  ["services", "web", "ports", "0"],
  Whole(8080))
  on bad(e) => return
writeText(path, yaml.render(d2))
```

```
let all = yaml.documentAll(
    "a: 1\n---\nb: 2\n")
  on bad(e) => return
let next = yaml.set(all, ["b"],
  Whole(3), at: 1)
  on bad(e) => return
yaml.render(next)  // a: 1, ---, b: 3
```

## Events

```
pub data Event =
  | StartDocument(explicit: Bool)
  | EndDocument(explicit: Bool)
  | StartSequence(props: Props,
      flow: Bool)
  | EndSequence
  | StartMapping(props: Props,
      flow: Bool)
  | EndMapping
  | Scalar(text: Str, style: Style,
      props: Props)
  | Alias(name: Str)

pub data Props =
  (anchor: Str, tag: Str)

pub data Style =
  | Bare
  | SingleQuoted
  | DoubleQuoted
  | LiteralBlock
  | FoldedBlock

pub fn textEvents(text: Str): List<Event>
    | bad: ParseError
```

- `textEvents` gives the events of every document, in the order of the text. It checks the form of the text and nothing else: no alias is looked up, no tag is refused, and a key may be there twice.
- `anchor` and `tag` are empty when there is none. A tag is in full: `!!str` is `tag:yaml.org,2002:str`.
- `flow` says that a list or a map stands in brackets, and `explicit` that a document has its `---` or its `...`.

```
for e in yaml.textEvents(text)
  match e
    Scalar(t, _, p) =>
      if p.tag == "!secret" then
        found(t)
    _ => ()
```

## What is not read

- YAML 1.1, where it differs: `yes` as a flag, `017` as an octal number, numbers of base 60. A text that says `%YAML 1.1` reads as 1.2.
- The types outside the core schema: `!!binary`, `!!timestamp`, `!!set`, `!!omap`, `!!pairs`. They are unknown tags. A date is a text, which `std/time` reads.
- A key that is a list or a map, but as events.
- Bytes in UTF-16 or UTF-32: a text is a `Str`.
- A text in steps: it is read whole.

## Prelude

`import std/yaml { * }` brings nothing.
