# jsonschema

Checking a JSON value against a JSON Schema, with every mistake and its place. It reads the drafts 7, 2019-09 and 2020-12.

```
import ext/jsonschema
```

The names read with the prefix: `jsonschema.parse`, `jsonschema.check`. The JSON values are those of `std/json`.

```
import std/json
import ext/jsonschema

let s = jsonschema.parse(r#"{
  "required": ["name"],
  "properties": {
    "age": {"minimum": 0}}}"#)
  on bad(e) => return "{e.path}: {e.message}"
let v = json.parse(r#"{"age": -1}"#)
  on bad(_) => return "not JSON"
let all = jsonschema.check(s, v)
  on limit(_) => return "stopped"
for m in all
  print("{m.at}: {m.message}")
// : the property "name" is missing
// /age: must be at least 0
```

## Reading a schema

```
pub fn schema(doc: Json,
    others: Map<Str, Json> = [:],
    options: Options = defaults): Schema
    | bad: SchemaError
pub fn parse(text: Str,
    others: Map<Str, Json> = [:],
    options: Options = defaults): Schema
    | bad: SchemaError

pub open data SchemaError =
  (message: Str, source: Str, path: Str)
```

- `schema` takes a JSON value, and `parse` its text. A `Schema` is a plain value: it is made once and used for many values.
- All that the three drafts check is there: references, anchors, dynamic references, vocabularies, and `unevaluatedProperties` and `unevaluatedItems`. `contentEncoding` and `contentMediaType` are notes and refuse nothing.
- A keyword of a check with a value that it cannot have is `bad`, and so is a reference to something that is not there. `path` is a JSON Pointer to the place. A keyword that the standard does not have is passed over.
- `$schema` says which draft a schema is of, and the option `draft` what one without it is. Each keyword means what it does in that draft: a list under `items` is for draft 7 and 2019-09, and `prefixItems` for 2020-12. In draft 7, what stands beside a `$ref` is passed over.
- A schema may refer to one of another draft. One whose `$schema` names a draft that is not among the three, such as draft 4, is `bad`.

**Nothing is ever fetched.** A schema that refers to another document gets it in `others`, by its id:

```
let id = "https://a.example/count.json"
let s = jsonschema.schema(main,
  [id: count])
  on bad(e) => return failed(e)
```

The schemas of the three standards, such as `https://json-schema.org/draft/2020-12/schema`, are always there. A schema of a dialect with vocabularies of its own is handed in the same way. `source` in an error is the key of the document in `others`, or empty for the schema itself.

## Checking

```
pub fn check(s: Schema, value: Json)
    : List<Mistake> | limit: Limit
pub fn fits(s: Schema, value: Json)
    : Bool | limit: Limit

pub data Mistake =
  (message: Str, at: Str, rule: Str,
   source: Str, causes: List<Mistake>)
pub data Limit = | Depth | Steps
```

- `check` gives every mistake, up to `maxMistakes`. The list is empty when the value fits.
- `fits` stops at the first mistake, so it is faster.
- `at` is a JSON Pointer to the place in the value, and `rule` one to the keyword in the schema. `json.lookup` finds what they point to. `source` says which document `rule` is in, as in a `SchemaError`.
- `causes` says why each choice of an `anyOf` or a `oneOf` failed, or why the name of a property did.
- `limit` means that the check was stopped, and nothing is known about the value. A program that lets a value in only when it fits refuses it then too.
- Numbers are compared by their value: `1`, `1.0` and `1e0` are the same, and each is an `integer`. `multipleOf` is exact in base ten, so `0.3` is a multiple of `0.1`.

## Options

```
pub open data Options =
  (formats: Bool,
   fullPatterns: Bool,
   maxDepth: Int,
   maxSteps: Int,
   maxMistakes: Int,
   draft: Draft,
   ownFormats: Map<Str, FormatCheck>,
   ownKeywords: Map<Str, KeywordCheck>)

pub alias FormatCheck = keep Str -> Bool
pub alias KeywordCheck =
  keep (Json, Json) -> Option<Str>

pub data Draft =
  | Draft7 | Draft2019 | Draft2020

pub let defaults: Options =
  Options(formats: false,
    fullPatterns: false,
    maxDepth: 1_000,
    maxSteps: 10_000_000,
    maxMistakes: 100,
    draft: Draft2020,
    ownFormats: [:],
    ownKeywords: [:])
```

| Field | Meaning |
| --- | --- |
| `formats` | `format` is checked. Without it a format is a note and refuses nothing, as the standard has it |
| `fullPatterns` | Patterns may have look-around and back references. Such a pattern can take very long on some texts, so it is for a program's own schemas |
| `maxDepth` | How many schemas may be at work inside each other |
| `maxSteps` | How much work one check may do, about one step for each schema and value it meets |
| `maxMistakes` | How many mistakes are told, causes included |
| `draft` | What a schema with no `$schema` is read as |
| `ownFormats` | Checks of `format` of a program's own, by name |
| `ownKeywords` | Checks of keywords of a program's own, by name |

A limit below 1 is a `bug`.

**Schemas and values from anyone** are safe to use with the default options. A schema that refers to itself without end stops with `Depth`, and one whose work doubles at each step stops with `Steps`. A schema with very long keys and many schemas under them is `bad`.

The time of a pattern grows with the length of the text and with the size of the pattern, and the steps do not count the second. A pattern with counts near 1,000 can take seconds for a text of 10 KB. A program that takes schemas from strangers keeps their values short.

## Formats

With `formats: true` these are checked, and those of `ownFormats`. Any other name refuses nothing:

```
date-time  date  time  duration
email  hostname  ipv4  ipv6
uri  uri-reference  iri  iri-reference
uri-template  uuid  regex
json-pointer  relative-json-pointer
```

- `idn-email` and `idn-hostname` are not checked.
- A format of a program's own is a function in `ownFormats`. One with a built-in name goes before the built-in one.
- A `hostname` with a label in Punycode, `xn--…`, is checked for its letters and lengths, and the label is not decoded.

## Keywords of a program's own

A schema may have keywords that the standard does not have, and they are passed over. A function in `ownKeywords` makes one a check. It gets what the schema has under the keyword, and the value.

```
fn even(wanted: Json, v: Json)
    : Option<Str> =
  if wanted != Flag(true) then
    return None
  let n = v.int orelse return None
  if n % 2 == 0 then None
  else Some("must be even")

// import ext/jsonschema { Options }
let o = jsonschema.defaults
  with (ownKeywords: ["even": even])
let s = jsonschema.parse(
  r#"{"even": true}"#, options: o)
  on bad(e) => return
```

- `None` means that the value fits. A text is the message of a mistake, whose `rule` ends in the keyword.
- The function is asked for each value that the keyword's schema is put on, of any kind.
- It is not asked while the schema is read, so a value under the keyword that makes no sense is the function's to deal with.
- A keyword of one of the three drafts is a `bug` as a name.
- The steps of a check do not count the work of the function.

## Patterns

The patterns of a schema are those of JavaScript, and `std/text` runs them. Each is translated, so that `\d`, `\s`, `$` and `[^]` mean what they mean in JavaScript. These are `bad`:

- Look-around and back references, without `fullPatterns`.
- `\p{…}` for a class other than the letters, `\p{L}` and `\p{Letter}`.
- A count above 1,000, as in `a{2000}`.
- A `{` that starts no count, as in `a{b`. It is written `\{`.
- A pattern that grows too large, as counts inside counts do.

A few patterns that JavaScript refuses are taken here, such as `a*+` and a lone `}`. The format `regex` refuses them.

## The schema of a data type

```
pub fn schemaOf<T>(options: CodecOptions
    = plainOptions): Json
    needs Described<T>
```

- `schemaOf<T>()` is the schema, of draft 2020-12, for the JSON that `std/json` writes for a `T`. The type derives `Described` beside `Codec`.
- It follows `@name`, `@omit`, `@rest`, `@alias`, `@strict` and `@tag`, and the rules for names and unknown fields in the options. A type with `@flatten` does not compile.
- Each type stands under `$defs` by its name, so a type may hold itself.
- In a `comptime` block the schema is made while the program is built.

```
import ext/jsonschema { Described }

data Address =
  (street: Str, @name("zip_code") zip: Int)
  derives Codec, Described

let text: Str = comptime {
  json.encode(jsonschema.schemaOf<Address>())
}
// {"$schema": …,
//  "$ref": "#/$defs/Address",
//  "$defs": {"Address": {
//    "type": "object",
//    "properties": {
//      "street": {"type": "string"},
//      "zip_code": {"type": "integer"}},
//    "required":
//      ["street", "zip_code"]}}}
```

A field with a default is not `required`, since a derived `decode` takes the default.

A type with a `Codec` of its own needs a given for `Described` too:

```
import std/json { Json }

data Level = Level(Int)
given Described<Level> =
  .describe(_) => Fields([
    "type": Text("integer"),
    "maximum": Whole(9)])
```

## Large numbers

`std/json` reads a number with a fraction or an exponent as a `Float`. Two such numbers that differ after the 17th digit are the same number here. A whole number is exact at any size.

## Prelude

`import ext/jsonschema { * }` brings nothing.

## Data

`data/standard/` has the schemas of the three standards, under the BSD license in `NOTICE`. `data/suite.json` has the official test suite for the three drafts, under the MIT license in `data/suite-LICENSE`. No program that uses the package carries it. `scripts/suite.py` makes it from a checkout of the suite.
