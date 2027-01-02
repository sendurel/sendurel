# Data formats

A data type with a derived `Codec` is read and written by the format packages. This page shows the layout a derived `Codec` writes, then JSON and XML.

**`Codec`** is the interface between a type and the formats. It has two operations over a neutral tree, `Plain`.

```
pub data Plain =
  | Nothing
  | Flag(Bool)
  | Whole(Int)
  | Number(Float)
  | Text(Str)
  | Blob(Bytes)
  | Items(List<Plain>)
  | Fields(List<(Str, Plain)>)
  | Tagged(name: Str, value: Plain)

pub codata Codec<T> =
  .encode(x: T): Plain
  .decode(p: Plain): T
    | bad: DecodeError
```

- A format turns `Plain` into text and back. `json.encode<T>` is `encode`, then the writer of `json`.
- A codec written by hand is a `match` on `Plain`.
- Every value is built twice, once as a tree, so a large document takes twice the memory.

**What a derived `Codec` writes.** A record is a JSON object keyed by field name. A case is an object with one key, the name of the case. A case with no fields is its name as text.

```
User("Ann", 31, ["admin"])
// {"name": "Ann", "age": 31,
//  "tags": ["admin"]}

Circle(1.5)   // {"Circle": {"r": 1.5}}
Empty         // "Empty"
```

- A case with one field that has no name is written as the value of the field, and one with more such fields as a list. A record with fields that have no names is written the same way, without the name.

```
data Mark =
  | One(Int)
  | Two(Int, Str)
  derives Codec
data Id =
  | Id(Int)
  derives Codec

One(5)        // {"One": 5}
Two(1, "a")   // {"Two": [1, "a"]}
Id(5)         // 5
```

- A case of a type with a backing type is written as its number: `Ok` of `data Status: U16` is `200`. A number that no case has is the exit `bad`, or the rest case where the type has one.
- The keys of a record are written in the order of its fields.
- A field in the input that the type does not have is passed over. `@strict` on the type, or an option of the run, makes it the exit `bad`. `@rest` on a field of type `Map<Str, Plain>` keeps such fields and writes them back. A `@strict` type has no `@rest` field: that is a compile error.
- The fields of a case follow the same rules as the fields of a record.

**Tuning.** Formats are tuned in three places.

- A fact about the type, the same for every format, is an annotation of core that the derive reads.
- An option of one run is a value passed to the call of the format, as `json.decode<User>(text, options)`.
- A format with facts of its own, as the field numbers of protocol buffers, brings its own interface and its own derive.

```
data User =
  (@name("user_id") id: Int,
   @omit session: Option<Str>,
   @rest more: Map<Str, Plain>)
  derives Codec
```

| Annotation | On | Means |
| --- | --- | --- |
| `@name(text)` | a field, a case | Another name, in every format |
| `@omit` | a field of type `Option` | Not written, and reads as `None`, or as its default |
| `@strict` | a type | An unknown field is the exit `bad` |
| `@rest` | a field of type `Map<Str, Plain>` | Keeps the unknown fields and writes them back |
| `@alias(names)` | a field, a case | Old names it is read by |
| `@flatten` | a field | Its fields stand one level up |
| `@tag(key)`, `@tag(key, content)` | a type with cases | The name of the case is a field |

**`@tag` puts the name of a case in a field.** With one key, the fields of the case stand beside it. With two, what the case holds stands under the second.

```
@tag("type")
data Shape =
  | Empty
  | Circle(r: Float)
  derives Codec

Circle(1.5) // {"type":"Circle","r":1.5}
Empty       // {"type":"Empty"}

@tag("type", "data")
data Event =
  | Ping
  | Id(Int)
  | Move(x: Int, y: Int)
  derives Codec

Ping        // {"type":"Ping"}
Id(5)       // {"type":"Id","data":5}
Move(1, 2)  // {"type":"Move",
            //  "data":{"x":1,"y":2}}
```

- With one key, each field of a case has a name, and none is written as the key is. Both are compile errors, and so is `@tag` on a record.
- The keys are written as they stand, under any rule for names. The name of a case is the one of `@name`.
- The key may stand anywhere in the input. Without it, or with a name that is no case, the exit is `bad`, with the key as its path.

**`@alias` gives old names,** one or more. They are read and never written.

```
data User =
  (@alias("userId", "uid") id: Int)
  derives Codec
// reads {"uid":1}, writes {"id":1}
```

- When the input has the current name too, the current name wins. Of two old names, the first one in the input wins.
- An old name is written as it stands, under any rule for names. One that is also a name of another field or case is a compile error.

**`@flatten` writes the fields of a field one level up,** among those of the record.

```
data Address = (street: Str, city: Str)
  derives Codec
data Person =
  (name: Str, @flatten home: Address)
  derives Codec
// {"name":"Ann","street":"Elm",
//  "city":"Pest"}
```

- The type of the field is a record, a type with cases, or an `Option` of one. Any other type is a compile error: a map of unknown fields is `@rest`.
- An `Option` with none of its fields in the input is `None`.
- The type sees only the fields it names, so `@strict` and `@rest` on the outer type count what is left. An `@rest` field inside a flattened type stays empty.
- Two fields written under one name are a `bug` when the value is encoded.
- A case with no fields, of a type with no `@tag`, is written as `"Empty": {}`.

- An annotation states a fact about a field or a type, the same for every derive. It changes no value. How one field's value is coded is a given, not an annotation: a field that needs another coding names a given, as `placed: Instant by unixSeconds` (Givens), has a type of its own, or its record has a `Codec` written by hand.
- An option that only the derive can follow, as a rule for all names or what to do with an unknown field, reaches it through an effect of core with a default provider. The effect is `Coding`. Its operation `codecOptions()` gives a record `CodecOptions`, and the operations of `Codec` need it. A format installs a provider at every call, from the options passed or from its own defaults, so a provider in scope never reaches a format's call. A codec written by hand passes nothing along. The rule for all field names is one of a closed set of cases, as snake case, and it renames no case. Where an annotation and an option disagree, the annotation holds: `@name` is written as it stands under any rule.
- A `Float` field refuses a whole number in a format that tells the two apart. JSON has one kind of number, so both read there: a field of the options says so, and `json` sets it. `cbor` and `msgpack` set it too, since a program in JavaScript writes `2.0` as the whole number 2 in them.
- A format may have fewer kinds of value than a type asks for: XML has only text. `Coding` has a second operation for it, `codecFit(p, want)`. Each given of `Codec` hands it the value it is to read, with the kind it wants, such as `WantWhole` or `WantItems`. The format's provider turns the text into the number, or gives the value as it is. The default does the second, so a format with every kind says nothing.

The record has five fields. The first case of each is the default, and core's value `plainOptions` holds the defaults.

```
pub open data CodecOptions =
  (names: Naming,
   matching: Matching,
   unknown: Unknown,
   none: NoneAs,
   wholeAsFloat: Bool)

pub data Naming =
  | AsWritten | Snake | Kebab
  | Pascal | UpperSnake
pub data Matching =
  | CaseSensitive | IgnoreCase
pub data Unknown =
  | IgnoreUnknown | RefuseUnknown
pub data NoneAs =
  | OmitNone | WriteNull
```

`Coding`, the record and its types are in core's module `codec`, not in the prelude. A program that names them imports them; one that only changes a field of a format's options writes the cases, which the expected type finds.

```
let api = json.defaults with (
  codec: json.defaults.codec with (
    names: Snake,
    unknown: RefuseUnknown))
let u = json.decode<User>(text, api)
```

An `Option` field that is `None` is left out, and an option of the run writes it as the format's null. A null reads as `None`, and so does a missing field with no default.

**A missing field takes its default.** A field with no default is asked for, and the exit is `bad` without it.

```
data Page =
  (title: Str, tags: List<Str> = [])
  derives Codec
// {"title":"x"} reads as Page("x", [])
// {"tags":[]} is bad:
//   the field title is missing
```

- The default is worked out when the value is read, as at a call that leaves the field out. It may name an earlier field, which has the value read for it.
- A field that is there keeps its value, also an empty one: `""`, `[]`, and a null for an `Option`, which is `None`. A field that does not fit is `bad`. So is a null, for a type other than `Option`.
- An `Option` field with a default other than `None` is always written: a `None` in it is written as the format's null, so that it reads back as `None`.
- A format with no null cannot say this. In TOML and in XML such a field is left out, and reads back as its default. XML leaves out an empty list too.
- A `@flatten` field takes its default when none of its fields is there. A `None` in it writes no field, so it reads back as the default.
- A field marked `@omit` always takes its default.
- `decode` needs no effect but `Coding`. So a type with a default that needs one, as `at: Instant = now()`, derives no `Codec`: this is a compile error.

```
data Look =
  (id: Int,
   layout: Option<Str> = Some("page"))
  derives Codec
// {"id":1} reads as Look(1, Some("page"))
// {"id":1,"layout":null} is Look(1, None)
```

**The keys of a map.** A map is an object, and each key is written as text. The interface `CodecKey` says how. Core gives it for `Str` and `Int`. A data type whose cases have no fields derives it, and its key is the name of the case, as `@name` gives it. A map with a key of any other type has no `Codec`, so using it as one is a compile error.

```
data Color =
  | Red
  | @name("dark green") Green
  derives Eq, Ord, Codec, CodecKey

[1: "a", 2: "b"]   // {"1": "a", "2": "b"}
[Red: 1, Green: 2]
// {"Red": 1, "dark green": 2}
```

**JSON.** Typed decoding uses the derived `Codec`. Untyped navigation uses exits, so a missing key at any step falls through to one `orelse`. `json.Options` holds the codec's options, the indent, and the reading: `Strict` by default, or `Lenient`, which also takes comments and a comma before a closing bracket. `json.parse(text, Lenient)` reads the same way. A `json.Document` keeps the comments and the order of the keys, and writes them back.

```
let u = json.decode<User>(text)
  on bad(e) => return badRequest(e.path)
let s = json.encode(u)

let city =
  doc["user"]["address"]["city"].str
  orelse "unknown"

// streaming, no tree in memory
for ev in json.events(stream)
  match ev
    Key("id") => ...
    _         => ()
```

**XML.** The same `Codec` works with a different format: `xml.decode<Invoice>(text)`. A field named `@id` is an attribute, and `#text` the text of the element, as `@name("@id") id: Int`. Queries reuse search, because "any descendant" is a choice point.

```
fn titles(doc: Xml): List<Str> =
  search.all {
    let b = doc.descendant("book")
    require (b.attr("lang") orelse "")
      == "en"
    b.child("title").text orelse ""
  }
```

**A request handler** combining the pieces:

```
fn getInvoice(req: Request): Response =
  let id = parse(req.path[1])
    on bad(_) => return badRequest()
  let inv = find(id)
    on missing => return notFound()
  ok(json.encode(inv).bytes)
```

`json.encode` gives a `Str`, and `ok` takes `Bytes`, so `.bytes` converts it.
