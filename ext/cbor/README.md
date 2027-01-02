# cbor

Reading and writing CBOR, the binary data format of RFC 8949.

```
import ext/cbor
```

The names read with the prefix: `cbor.parse`, `cbor.encode`. There are two ways to work with bytes.

| Way | For |
| --- | --- |
| A value of a data type, with `decode` and `encode` | Bytes whose shape the program knows |
| A data item, a `Cbor` | Bytes whose shape is found while reading, tags, and keys that are no text |

CBOR holds what JSON does, and bytes, whole numbers of any size and tags. It is smaller than JSON, and no number goes through its digits. `ext/msgpack` has MessagePack, a format of the same kind.

## A value of a data type

```
pub fn encode<T>(value: T,
    options: Options = defaults): Bytes
    needs Codec<T>
pub fn decode<T>(b: Bytes,
    options: Options = defaults): T
    | bad: DecodeError
    needs Codec<T>
pub fn decode<T>(c: Cbor,
    options: Options = defaults): T
    | bad: DecodeError
    needs Codec<T>
pub fn toCbor<T>(value: T,
    options: Options = defaults): Cbor
    needs Codec<T>
```

- A data type that derives `Codec` is read and written with no more code. Core's annotations, `@name`, `@omit`, `@strict`, `@rest`, `@alias`, `@flatten` and `@tag`, tune the layout.
- `bad(e)` says what was wrong and where: `e.path` is the way to the value, such as `tags[2]`. For bytes that are not CBOR, the message has the offset of the byte.
- A `Bytes` is written as bytes. A `BigInt`, a `U128` and an `I128` of `std/numerics` are whole numbers of any size.
- A field that is `None` is left out, and `null`, `undefined` and a missing field read as `None`.
- A tag is passed over: `1(5)` reads as the number 5. A program that needs the tag reads a `Cbor`.
- A key that is a whole number reads as its digits, so `@name("1")` names the field under the key 1. A map with the key 1 and the key `"1"` is `bad`. So is a key of any other kind.
- `toCbor` gives the item of a value, to put into a larger one or under a tag.

```
data Reading =
  (sensor: Str, value: Float, raw: Bytes)
  derives Codec

let b = cbor.encode(
  Reading("t1", 21.5, b"\x01\xFF"))
// 27 bytes
let r = cbor.decode<Reading>(b)
  on bad(e) => return failed(e.path)
```

## Options

```
pub open data Options =
  (codec: CodecOptions,
   keys: Keys,
   order: KeyOrder)

pub data Keys = | TextKeys | NumberKeys
pub data KeyOrder = | AsGiven | Sorted

pub let defaults: Options = Options(
  plainOptions, TextKeys, AsGiven)
```

- `codec` is core's `CodecOptions`: a rule for every field name, how names are matched, what an unknown field does, and how `None` is written.
- A whole number reads into a `Float` field, whatever `wholeAsFloat` says: a program in JavaScript writes `2.0` as the whole number 2. One that a `Float` does not hold exactly is rounded. A `Float` is written as a float, and does not read into an `Int` field.
- `NumberKeys` writes a name that is a whole number, as `1` or `-2`, as that number. Signed messages (COSE) and web tokens (CWT) have such keys. Reading takes both forms with no option.
- `Sorted` writes the keys of each map in the order of their bytes, so equal values have the same bytes.

```
data Header =
  (@name("1") algorithm: Int,
   @name("4") key: Bytes)
  derives Codec

// import ext/cbor { Keys }
let o = cbor.defaults
  with (keys: NumberKeys)
let b = cbor.encode(Header(-7, b"11"), o)
// {1: -7, 4: h'3131'}
```

## A data item

```
pub data Cbor =
  | Null
  | Undefined
  | Flag(Bool)
  | Whole(Int)
  | Wide(BigInt)
  | Number(Float)
  | Text(Str)
  | Blob(Bytes)
  | Items(List<Cbor>)
  | Fields(List<(Cbor, Cbor)>)
  | Tagged(tag: U64, value: Cbor)
  | Simple(Int)

pub fn parse(b: Bytes): Cbor
    | bad: ParseError
pub fn next(b: Bytes, at: !Int): Cbor
    | bad: ParseError
pub fn parseAll(b: Bytes): List<Cbor>
    | bad: ParseError
pub fn encode(c: Cbor,
    order: KeyOrder = AsGiven): Bytes
pub fn isDeterministic(b: Bytes): Bool
pub let maxDepth: Int = 128
```

- `parse` reads bytes that hold one item. The error has the offset of the byte that is wrong.
- `next` reads the item at an index and moves the index past it. `parseAll` reads items that stand one after another, a CBOR sequence.
- A whole number that an `Int` holds is a `Whole`, and a larger one a `Wide`. The tags 2 and 3, for whole numbers of any size, are read and written this way and are never a `Tagged`.
- A map is a list of pairs in the order of the bytes, since a key may be of any kind. Two maps are equal when their pairs are, in the same order. `encode` does not look for a key that is there twice.
- What comes in parts, with no length before it, is read as one value. It is never written.
- `encode` writes each number and length in the shortest form, a float too: `1.5` takes 3 bytes and `1.1` takes 9. No bits of a number are lost. Every NaN is written as the same one.
- `Simple` is a value with no meaning yet, 0 to 19 or 32 to 255. `encode` of another is a `bug`.
- `isDeterministic` says whether bytes are one item in the one form that RFC 8949 names for comparing and signing: shortest forms, nothing in parts, and sorted keys. `encode(c, Sorted)` writes that form.

**Bytes from anyone** are safe to read.

- A length or a count is compared with the bytes that are left before it is used, so a short message cannot ask for much memory.
- Arrays, maps and tags nest at most `maxDepth` deep.
- A text is checked to be UTF-8, and a map with the same key twice is `bad`. `0.0` and `-0.0` are one key.
- A value of a data type takes whole numbers of at most 16,384 bits. A `Cbor` takes any.

## Reading from a reader

```
pub data Event =
  | StartItems
  | EndItems
  | StartFields
  | EndFields
  | Tag(U64)
  | Value(Cbor)

pub fn items(r: &Reader,
    limit: PositiveInt = maxPart)
    | io: IoError
    | bad: ParseError
    needs Yield<Cbor>
pub fn events(r: &Reader,
    limit: PositiveInt = maxPart)
    | io: IoError
    | bad: ParseError
    needs Yield<Event>
pub let maxPart: Int = 16_777_216
```

- `items` yields the items that stand one after another, a CBOR sequence, as their bytes come. It holds one item at a time.
- `events` builds no tree, so one array or map may be larger than the memory. A map comes as `StartFields`, then each key and its value, then `EndFields`. A `Tag` comes before its item. A large number, the tags 2 and 3, is a `Value`. A key that is there twice is not looked for.
- `limit` is the most bytes of one item for `items`, and of one number or text for `events`. Without it, one length in a few bytes could take the rest of the reader into memory.
- A mistake is found when the reading gets there: what came before it has come by then. The error has the offset from the start.

```
var total = 0
for e in cbor.events(&stream)
  match e
    Value(Whole(n)) => total += n
    _ => ()
```

## Walking an item

```
pub fn str(c: Cbor): Str | none
pub fn int(c: Cbor): Int | none
pub fn float(c: Cbor): Float | none
pub fn bool(c: Cbor): Bool | none
pub fn blob(c: Cbor): Bytes | none
pub fn items(c: Cbor): List<Cbor> | none
pub fn fields(c: Cbor)
    : List<(Cbor, Cbor)> | none
pub fn isNull(c: Cbor): Bool
pub fn untagged(c: Cbor): Cbor
pub fn kind(c: Cbor): Str
```

- Each reader gives the value when it is of its kind, and takes the exit `none` when it is not. `float` reads a whole number too. `isNull` is true for `Undefined` too.
- `c["key"]` is the value of a key of a map. `c[2]` is an item of an array, or the value of the key 2 of a map. `c[k]` takes any `Cbor` as the key.
- `c with ["key": v]` sets a key: in its place, or after the others when it is new. It is a `bug` on a value that is not a map.
- `untagged` takes the tags off, and `kind` names the kind of a value for a message.

```
let c = cbor.parse(b)
  on bad(_) => return
let city =
  c["user"]["city"].str orelse "none"
```

## Times

```
pub fn instant(c: Cbor): Instant | none
pub fn stamp(t: Instant): Cbor
```

- `instant` reads the two forms RFC 8949 has for a point in time: the tag 0 before a text, and the tag 1 before the seconds since 1970.
- Seconds more than 9,000,000,000,000 from 1970, about 285,000 years, tell no time.
- `stamp` writes the first form, which keeps the nanoseconds.

## As a text

```
pub fn diagnostic(c: Cbor): Str
```

- `diagnostic` writes an item in the notation of RFC 8949, on one line, for a log or a test: `{1: -7, "a": h'01ff'}`. A `Cbor` in a text is shown so. Nothing reads it back.

## Prelude

`import ext/cbor { * }` brings nothing. A program that names the cases imports their type: `import ext/cbor { Cbor, Keys, KeyOrder }`.

## Checks

`scripts/check-vectors.sh <folder>` downloads the examples of Appendix A of the RFC from the repository `cbor/test-vectors`, and compares each with this package.
