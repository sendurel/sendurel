# msgpack

Reading and writing MessagePack, a binary data format.

```
import ext/msgpack
```

The names read with the prefix: `msgpack.parse`, `msgpack.encode`. There are two ways to work with bytes.

| Way | For |
| --- | --- |
| A value of a data type, with `decode` and `encode` | Bytes whose shape the program knows |
| A `Msgpack` | Bytes whose shape is found while reading, extensions, and keys that are no text |

MessagePack holds what JSON does, and bytes, points in time and extensions. For a new format of a program's own, `ext/cbor` has a standard behind it, whole numbers of any size and a form for signing. MessagePack is for the programs that speak it already.

## A value of a data type

```
pub fn encode<T>(value: T,
    options: Options = defaults): Bytes
    needs Codec<T>
pub fn decode<T>(b: Bytes,
    options: Options = defaults): T
    | bad: DecodeError
    needs Codec<T>
pub fn decode<T>(m: Msgpack,
    options: Options = defaults): T
    | bad: DecodeError
    needs Codec<T>
pub fn toMsgpack<T>(value: T,
    options: Options = defaults): Msgpack
    needs Codec<T>
```

- A data type that derives `Codec` is read and written with no more code. Core's annotations, `@name`, `@omit`, `@strict`, `@rest`, `@alias`, `@flatten` and `@tag`, tune the layout.
- `bad(e)` says what was wrong and where: `e.path` is the way to the value, such as `tags[2]`. For bytes that are not MessagePack, the message has the offset of the byte.
- A `Bytes` is written as bytes. A field that is `None` is left out, and `nil` and a missing field read as `None`.
- A point in time reads as its text, as `2026-12-24T19:37:00Z`. An extension does not fit a data type and is `bad`.
- A key that is a whole number reads as its digits, so `@name("1")` names the field under the key 1. A map with the key 1 and the key `"1"` is `bad`. So is a key of any other kind.
- A whole number has 64 bits at most, from the least `Int` to the largest `U64`. `encode` of a `BigInt` past them is a `bug`.
- `toMsgpack` gives the `Msgpack` of a value, to put into a larger one.

```
data Reading =
  (sensor: Str, value: Float, raw: Bytes)
  derives Codec

let b = msgpack.encode(
  Reading("t1", 21.5, b"\x01\xFF"))
// 34 bytes
let r = msgpack.decode<Reading>(b)
  on bad(e) => return failed(e.path)
```

## Options

```
pub open data Options =
  (codec: CodecOptions, keys: Keys)

pub data Keys = | TextKeys | NumberKeys

pub let defaults: Options =
  Options(plainOptions, TextKeys)
```

- `codec` is core's `CodecOptions`: a rule for every field name, how names are matched, what an unknown field does, and how `None` is written.
- A whole number reads into a `Float` field, whatever `wholeAsFloat` says: a program in JavaScript writes `2.0` as the whole number 2. One that a `Float` does not hold exactly is rounded. A `Float` is written as a float, and does not read into an `Int` field.
- `NumberKeys` writes a name that is a whole number, as `1` or `-2`, as that number. Reading takes both forms with no option.

```
let o = msgpack.defaults with (
  codec: msgpack.defaults.codec
    with (names: Snake))
let b = msgpack.encode(user, o)
```

## A Msgpack

```
pub data Msgpack =
  | Nil
  | Flag(Bool)
  | Whole(Int)
  | Wide(U64)
  | Number(Float)
  | Text(Str)
  | Blob(Bytes)
  | Items(List<Msgpack>)
  | Fields(List<(Msgpack, Msgpack)>)
  | Stamp(Instant)
  | Extension(kind: Int, data: Bytes)

pub fn parse(b: Bytes): Msgpack
    | bad: ParseError
pub fn next(b: Bytes, at: !Int): Msgpack
    | bad: ParseError
pub fn parseAll(b: Bytes): List<Msgpack>
    | bad: ParseError
pub fn encode(m: Msgpack): Bytes
pub let maxDepth: Int = 128
```

- `parse` reads bytes that hold one value. The error has the offset of the byte that is wrong.
- `next` reads the value at an index and moves the index past it. `parseAll` reads values that stand one after another.
- A whole number that an `Int` holds is a `Whole`, and a larger one a `Wide`.
- A map is a list of pairs in the order of the bytes, since a key may be of any kind. Two maps are equal when their pairs are, in the same order. `encode` does not look for a key that is there twice.
- `Stamp` is a point in time, the extension of the kind -1, to the nanosecond. An `Extension` has a kind and bytes that a program gives a meaning to. Its own kinds are 0 to 127. `encode` of a kind that a byte does not hold, or of -1, is a `bug`.
- `encode` writes each whole number, length and point in time in the shortest form. A float always takes 64 bits, and one of 32 bits is read.

**Bytes from anyone** are safe to read.

- A length or a count is compared with the bytes that are left before it is used, so a short message cannot ask for much memory.
- Arrays and maps nest at most `maxDepth` deep.
- A text is checked to be UTF-8, and a map with the same key twice is `bad`; `0.0` and `-0.0` are one key. An old program that writes its bytes as a text, from before the format had bytes, is refused when they are not UTF-8.

## Reading from a reader

```
pub data Event =
  | StartItems
  | EndItems
  | StartFields
  | EndFields
  | Value(Msgpack)

pub fn values(r: &Reader,
    limit: PositiveInt = maxPart)
    | io: IoError
    | bad: ParseError
    needs Yield<Msgpack>
pub fn events(r: &Reader,
    limit: PositiveInt = maxPart)
    | io: IoError
    | bad: ParseError
    needs Yield<Event>
pub let maxPart: Int = 16_777_216
```

- `values` yields the values that stand one after another, as their bytes come. It holds one value at a time.
- `events` builds no tree, so one array or map may be larger than the memory. A map comes as `StartFields`, then each key and its value, then `EndFields`. A key that is there twice is not looked for.
- `limit` is the most bytes of one value for `values`, and of one value that holds no others for `events`. Without it, one length in a few bytes could take the rest of the reader into memory.
- A mistake is found when the reading gets there: what came before it has come by then. The error has the offset from the start.

```
var total = 0
for e in msgpack.events(&stream)
  match e
    Value(Whole(n)) => total += n
    _ => ()
```

## Walking a Msgpack

```
pub fn str(m: Msgpack): Str | none
pub fn int(m: Msgpack): Int | none
pub fn float(m: Msgpack): Float | none
pub fn bool(m: Msgpack): Bool | none
pub fn blob(m: Msgpack): Bytes | none
pub fn items(m: Msgpack)
    : List<Msgpack> | none
pub fn fields(m: Msgpack)
    : List<(Msgpack, Msgpack)> | none
pub fn instant(m: Msgpack)
    : Instant | none
pub fn isNil(m: Msgpack): Bool
pub fn kind(m: Msgpack): Str
```

- Each reader gives the value when it is of its kind, and takes the exit `none` when it is not. `float` reads a whole number too.
- `m["key"]` is the value of a key of a map. `m[2]` is an item of an array, or the value of the key 2 of a map. `m[k]` takes any `Msgpack` as the key.
- `m with ["key": v]` sets a key: in its place, or after the others when it is new. It is a `bug` on a value that is not a map.
- `kind` names the kind of a value for a message.

```
let m = msgpack.parse(b)
  on bad(_) => return
let city =
  m["user"]["city"].str orelse "none"
```

## Prelude

`import ext/msgpack { * }` brings nothing. A program that names the cases imports their type: `import ext/msgpack { Msgpack, Keys }`.

## Checks

`scripts/check-vectors.sh <folder>` downloads the examples of `kawanet/msgpack-test-suite` and compares each with this package, in every form a value may be written in.
