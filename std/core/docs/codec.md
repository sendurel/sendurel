# codec

`Codec`: the interface between a type and the formats, over a neutral tree. Data formats in the reference has the rule.

```
pub data Plain =
  | PNothing
  | PFlag(Bool)
  | PWhole(Int)
  | PNumber(Float)
  | PText(Str)
  | PBlob(Bytes)
  | PItems(List<Plain>)
  | PFields(List<(Str, Plain)>)
  | PTagged(name: Str, value: Plain)
  | PWide(Str)

pub open data DecodeError =
  (message: Str, path: Str)

pub codata Codec<T> =
  .encode(x: T): Plain
      needs Coding
  .decode(p: Plain): T
      | bad: DecodeError
      needs Coding
  .fieldNames(o: CodecOptions)
      : Option<List<Str>> = None
```

- `PWide` is a whole number that does not fit an `Int`: its digits in base ten, with a minus before them when it is negative. A number that fits an `Int` is always a `PWhole`. The wide integers and `BigInt` of `std/numerics` write it. A format with no such number refuses it.
- The cases have a P in front, which the reference does not write, so that they do not share a name with the cases of `Json` of `std/json`.
- `Bool`, `Int`, `Float`, `Str`, `Bytes`, `Plain` itself, and a `List`, an `Option` and a `Map` of types with a `Codec` have a given.
- `I8` to `I32` and `U8` to `U64` have a given. A number outside the type is the exit `bad`.
- `Decimal` has a given. It is written as a text, `"19.90"`, so that no reader rounds it. It is read from a text or a whole number. A number with a fraction is the exit `bad`, unless its digits were kept, as with `Reading.Exact` of `std/json`.
- `None` is `PNothing`, which a format leaves out or writes as its null. `PNothing` reads as `None`. So `Some(None)` of an `Option` inside an `Option` reads back as `None`.
- A map is a record of its keys, in the map's order. Its key type needs a given `CodecKey`, below.
- A `Float` refuses a whole number, unless the options say that the format has one kind of number.
- The operations need `Coding`, which has a default provider. A codec written by hand passes nothing along, and may ask `codecOptions()`.
- `decode` is chosen by the type that is asked for: `decode<Int>(p)`.
- `fieldNames` gives the names a value is written and read with, for `@flatten`. The derive writes it. A codec written by hand may leave it out, and then its type cannot be flattened.

```
pub fn plain<T>(x: T): Plain
    needs Codec<T>, Coding
pub fn fromPlain<T>(p: Plain): T
    | bad: DecodeError
    needs Codec<T>, Coding
```

A format is written over these two.

```
let p = plain(Point(1, 2))
// PFields([("x", PWhole(1)),
//          ("y", PWhole(2))])
let q = fromPlain<Point>(p)
  on bad(e) => return e.path
```

## The keys of a map

```
pub codata CodecKey<K> =
  .codecKey(k: K): Str
  .fromCodecKey(s: Str): K
      | bad: DecodeError
```

- `Str` and `Int` have a given. The key of an `Int` is its digits, with a `-` in front of a negative one.
- `derives CodecKey` writes the given for a data type whose cases have no fields. The key is the name of the case, or the one of `@name`. A type with a case that has fields is refused.
- A type of its own may give `CodecKey` by hand. Two keys must not have the same text.

## The derive

`derives Codec` writes the given.

- A record is `PFields`, its fields by name in their order. It is read by name, in any order, and a field the type does not have is passed over.
- A case with no fields is `PText` of its name. A case with fields is `PTagged` of its name and a `PFields`. A record with one field is read as a case too, for a format with no cases of its own.
- A field that encodes to `PNothing` is left out, unless the options write it. A missing field reads from `PNothing`, so only an `Option` takes it; any other is "the field x is missing".
- A case with one field that has no name is `PTagged` of its name and the value of the field. With more such fields it is `PTagged` of its name and a `PItems`, and a list of another length is bad. A record with fields that have no names is the value, or the `PItems`, alone.
- A case of a type with a backing type, as `data Status: U16`, is its number. One that no case has is "no case of Status has this number", or the rest case. `@tag` on such a type is refused.
- The fields of a case follow the options and the annotations as those of a record do.

The annotations the derive reads:

```
pub annotation name(text: Str)
  on field, case
pub annotation omit on field
pub annotation strict on type
pub annotation rest on field
pub annotation alias(..names: Str)
  on field, case
pub annotation flatten on field
pub annotation tag(key: Str,
                   content: Str = "")
  on type
```

- `@name(text)` gives a field or a case another name in every format. No rule of the options changes it.
- `@omit` stands on a field of type `Option`. The field is not written, and reads as `None`.
- `@rest` stands on a field of type `Map<Str, Plain>`. It keeps the fields no other field names, and writes them back after the others.
- `@strict` stands on the type. A field the type does not have is the exit `bad`, whatever the options say. A `@strict` type has no `@rest` field.
- `@alias(names)` gives a field or a case old names. It is read by them and never written so. The current name wins, then the first old name in the input.
- `@flatten` writes the fields of a field among those of the record. Its type is a record, a type with cases, or an `Option` of one. A name written twice is a `bug`. A type whose codec has no `fieldNames` is a `bug` too, where the compiler cannot see it.
- `@tag(key)` stands on a type with cases. The name of the case is the field `key`, beside the fields of the case. With `@tag(key, content)` what the case holds stands under `content`.
- Data formats in the reference has the rules of the last three.
- A field that needs another coding names a given, as `placed: Instant by unixSeconds` (Givens), has a type of its own, or its record has a `Codec` written by hand.

```
data Account =
  (@name("user_id") id: Int,
   nick: Option<Str>,
   @omit session: Option<Str>,
   @rest more: Map<Str, Plain>)
  derives Codec
```

## The options of a run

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

pub let plainOptions: CodecOptions

pub effect Coding =
  .codecOptions(): CodecOptions
  .codecFit(p: Plain, want: Want)
      : Plain = p
pub fn coding(o: CodecOptions): Coding
pub fn renamed(name: Str, rule: Naming)
    : Str
```

- The first case of each is the default, and `plainOptions` holds the defaults. It is also the default provider: `given Coding = coding(plainOptions)`.
- `names` renames every field, and no case: `Snake` writes `userId` as `user_id`. Each capital starts a word, so `userID` is `user_i_d`. `renamed` is the rule as a function.
- `matching` says how a field is found when reading. When a record has a name twice, the first one counts.
- `unknown` makes a field the type does not have the exit `bad`, unless a field is marked `@rest`.
- `none` writes a `None` field as `PNothing`, which a format writes as its null.
- `wholeAsFloat` is set by a format with one kind of number, as `json`. A program does not set it.
- A format installs a provider at every call, from the options passed or its own defaults. Where an annotation and an option disagree, the annotation holds.

```
with Coding = coding(plainOptions
    with (names: Snake))
plain(Login(1, true))
// PFields([("user_id", PWhole(1)),
//   ("keep_signed_in", PFlag(true))])
```

## A format with fewer kinds

```
pub data Want =
  | WantFlag | WantWhole | WantNumber
  | WantText | WantBytes
  | WantItems | WantOption
  | WantFields | WantCase
```

XML has only text, and one item of a list looks there like the item alone. Such a format gives a provider of `Coding` whose `codecFit` turns a value into the kind that a type reads.

- Each given of `Codec` calls `codecFit` with its value before it looks at it, and so does the derive: `WantFields` for a record and a map, `WantItems` for a list and for fields with no names, `WantCase` for the name of a case, alone or with what the case holds.
- An `Option` asks with `WantOption` first, and then the type inside it asks for its own kind. `PNothing` is `None`.
- A value that cannot be turned is given as it is, and the type refuses it.
- The default gives every value as it is.
- A codec written by hand asks too, when a format of text should be able to write its type: `match codecFit(p, WantWhole)`.

```
fn texts(o: CodecOptions): Coding =
  .codecOptions() => o
  .codecFit(p, want) =>
    match (p, want)
      (PText(s), WantWhole) =>
        PWhole(s.parseInt
          orelse return p)
      _ => p
```

## The module

`Codec`, `CodecKey`, `Plain` and `DecodeError` are in the prelude. The rest is in the module `codec` of core, and a file imports what it uses: the options, `Coding`, `Want` and the helpers below.

```
import std/core.codec {
  Coding, coding, plainOptions,
}
```

## For a codec written by hand

```
pub fn kind(p: Plain): Str
pub fn under(e: DecodeError, part: Str)
    : DecodeError
pub fn member(p: Plain, key: Str,
    matching: Matching = CaseSensitive)
    : Plain | bad: DecodeError
pub fn tagged(p: Plain): (Str, Plain)
    | bad: DecodeError
```

- `kind` names a value in a message: "a text".
- `under` gives the error of a part as seen from the whole: `under(e, "tags")` turns the path `[2]` into `tags[2]`.
- `member` is the value of a field of a record, and `tagged` the name of a case with what it holds.
- `partOf`, `missing`, `itemsOf`, `checkKnown`, `current`, `fieldFrom`, `upFields`, `upNames`, `once`, `caseTo`, `caseFrom` and `inContent` are public, and are for the derived code only. A program has no use for them.
