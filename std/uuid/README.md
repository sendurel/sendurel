# uuid

Identifiers of 128 bits: the type `Uuid`, its text forms, and new ones of version 4 and version 7. It follows RFC 9562.

```
import std/uuid
```

The names are called with the prefix, as `uuid.v7()`. The type `Uuid` and the effect `Uuids` are in the prelude.

```
import std/uuid { * }

data Order = (id: Uuid, item: Str)
  derives Eq, Codec

fn place(item: Str): Order
    needs Uuids =
  Order(uuid.v7(), item)
```

## The type

```
pub opaque data Uuid

pub let nil: Uuid
pub let max: Uuid
```

- A `Uuid` is a plain value of 128 bits. It has `Eq`, `Ord`, `Hash`, `Show` and `Codec`, so it is a key of a `Map` and a field of a record that derives.
- **Its order is the order of its 16 bytes,** the first byte first. That is also the order of its text. Version 7 starts with the time, so a list of such UUIDs sorts by when they were made.
- `nil` has every bit zero, and stands for "no value here". `max` has every bit one, and is greater than every other UUID.
- `Show` writes the form of the RFC, with small letters. The literal form reads back as code.

```
let id = uuid.of(
  "0190a6de-3c8b-7c5e-9a41-0242ac120002")
print("{id}")
// 0190a6de-3c8b-7c5e-9a41-0242ac120002
print("{id:?}")
// uuid.of("0190a6de-3c8b-7c5e-9a41-…")
assert uuid.nil < id and id < uuid.max
```

## What the bits say

```
pub data Variant =
  | Ncs | Rfc | Microsoft | Future

pub fn variant(u: Uuid): Variant
pub fn version(u: Uuid): Int
pub fn time(u: Uuid): Instant | none
```

- `variant` reads the highest bits of the ninth byte. `Rfc` is the layout of RFC 9562, and every UUID this package makes has it. `nil` reads as `Ncs` and `max` as `Future`.
- `version` is the high half of the seventh byte, 0 to 15. It says how the UUID was made only when the variant is `Rfc`: 4 is random, 7 starts with the time.
- `time` gives the time a version 7 UUID starts with, to the millisecond. Any other UUID takes `none`.

```
let id = uuid.v7()
assert id.version == 7
assert id.variant == Rfc
let made = id.time orelse return
```

## Text

```
pub data Form =
  | Hyphens | Digits | Braces
  | Parens | Urn

pub fn text(u: Uuid, form: Form): Str
pub fn hex(u: Uuid): Str
pub fn parse(text: Str): Uuid
    | bad: ParseError
pub fn parseAs(text: Str, form: Form)
    : Uuid | bad: ParseError
pub fn of(text: Str): Uuid
```

| Form | Text |
| --- | --- |
| `Hyphens` | `0190a6de-3c8b-7c5e-9a41-0242ac120002` |
| `Digits` | `0190a6de3c8b7c5e9a410242ac120002` |
| `Braces` | `{0190a6de-3c8b-7c5e-9a41-0242ac120002}` |
| `Parens` | `(0190a6de-3c8b-7c5e-9a41-0242ac120002)` |
| `Urn` | `urn:uuid:0190a6de-3c8b-7c5e-9a41-0242ac120002` |

- `text` writes small letters in every form. `Hyphens` is the form of `Show`.
- `hex` is the form `Digits`. It is the function behind the specifier `x`, so `"{id:x}"` is the 32 digits and `"{id:X}"` writes them with capitals.
- **`parse` reads any of the five forms.** A digit may be small or a capital, and so may `urn:uuid:`. Nothing else may stand before or after: a space is `bad`. It reads a UUID of any version and variant.
- `parseAs` reads one form only, for a protocol that allows one.
- `of` is for a UUID written in the program. A text that `parse` refuses is a `bug`.

```
let a = uuid.parse(input)
  orelse return usage()
let b = uuid.parseAs(header, Hyphens)
  on bad(e) => exit rejected(e)
print("{a:X}")
print(a.text(Urn))
```

The exit `bad` carries core's `ParseError`: `Empty`, or `Invalid` with a message and the offset of the first character that is wrong.

## New UUIDs

Making a UUID is an effect, so a test can say which ones a program gets.

```
pub effect Uuids =
  .v4(): Uuid
  .v7(): Uuid

pub fn v4(): Uuid needs Uuids
pub fn v7(): Uuid needs Uuids

pub fn system(): unique Uuids
    needs Clock, Entropy
pub fn seeded(seed: U64): unique Uuids
    needs Clock
pub fn counting(from: NonNegInt = 1)
    : unique Uuids
```

- A function that makes a UUID says `needs Uuids`. `uuid.v4()` and `uuid.v7()` call the provider.
- **`v4` is 122 random bits.** Nothing can be read from it.
- **`v7` starts with the time.** Use it for a key of a database: new rows land at the end of the index.
- `Uuids` has a default provider, `system()`. `main` gets it without asking.

**`system()` is the provider for a program.** It takes the time from `Clock` and the random bits from `Entropy` of `std/crypto`, so nobody can guess the next UUID. Its version 7 UUID has this layout:

| Bits | Hold |
| --- | --- |
| 48 | The milliseconds since 1970 |
| 4 | The version, 7 |
| 12 | The part of the millisecond that has passed, in 4096 steps |
| 2 | The variant |
| 62 | Random bits |

- A step is about a quarter of a microsecond.
- **Each `v7` is greater than the one before.** The provider keeps the last one. When the clock is not past its time, as in one step or after the clock was set back, the new one keeps that time and adds a random step of up to 32 bits to the random part.
- The order holds between the tasks and threads of a program that share the provider. It does not hold between two programs.
- When the random part is full, the time moves one step on, ahead of the clock.
- The default provider is made once for a program, and remembers its last UUID from one test to the next. A test that looks at the UUIDs installs a provider of its own.
- A time before 1970 or past the year 10889 is a `bug`.

```
fn save(rows: List<Row>)
    needs Uuids, Db =
  for row in rows
    insert(row, id: uuid.v7())
  // the ids are in the order of the rows
```

**`counting()` is a provider for a test that counts.** Its UUIDs end in 1, 2, 3 and so on, and every other bit is zero but the version and the variant. They are easy to read in a failed test.

```
test "an order gets the next id" {
  with Uuids = uuid.counting()
  let a = place("tea")
  let b = place("milk")
  assert "{a.id}" ==
    "00000000-0000-7000-8000-000000000001"
  assert "{b.id}" ==
    "00000000-0000-7000-8000-000000000002"
}
```

- `v4` and `v7` share the count. `counting(from: 100)` starts at 100. A negative `from` is a `bug`.
- The time of such a version 7 UUID is 1970.

**`seeded(seed)` is a provider for a test that needs UUIDs as a program gets them.** They are made as `system()` makes them, with the random bits drawn from the seed. The same seed gives the same UUIDs on every machine. The time of a `v7` is still the time of `Clock`, so the test fixes that too.

```
test "an order keeps its time" {
  with Clock = fixed(date("2026-01-08"))
  with Uuids = uuid.seeded(1)
  let a = place("tea")
  let made = a.id.time
    orelse bug("no time")
  assert made == date("2026-01-08")
  assert a.id < place("milk").id
}
```

- The UUIDs of `seeded` and of `counting` can be guessed. They are for tests.

## From a name

```
pub fn v5(namespace: Uuid,
          name: Str): Uuid

pub let dns: Uuid
pub let url: Uuid
pub let oid: Uuid
pub let x500: Uuid
```

- `v5` gives the UUID of version 5 of a name in a namespace. The same two give the same UUID in every program and every language.
- `dns`, `url`, `oid` and `x500` are the namespaces of RFC 9562, for a domain name, a URL, an ISO OID and an X.500 name. A program may use a UUID of its own as a namespace.
- The name is taken as its UTF-8 bytes, as it stands. `Example.com` and `example.com` give two UUIDs.
- It draws nothing and reads no clock, so it needs no `Uuids`.
- It is made with SHA-1, which is broken: the name is not hidden, and two names with one UUID can be made on purpose.

```
uuid.v5(uuid.dns, "python.org")
// 886313e1-3b8a-5372-9b90-0c9aee199e5d
```

## Generated values

`Uuid` has a given of `Arbitrary` of `std/test`, so a property test makes UUIDs and the laws of givens are tried on them. A generated one is often `nil`, `max` or a small number, and else any 128 bits, of any version.

```
import std/test { Arbitrary }

test "a UUID reads back" {
  let u = arbitrary<Uuid>()
  let back = uuid.parse("{u}")
    orelse uuid.nil
  assert back == u
}
```

## ULID

A ULID is 128 bits too, written as 26 characters of Crockford's Base32. Here it is another text form of a `Uuid`.

```
pub fn ulid(u: Uuid): Str
pub fn parseUlid(text: Str): Uuid
    | bad: ParseError
```

- `ulid` writes capitals: `01J2KDWF4BFHF9MG828AP14002`.
- **A version 7 UUID written this way is a valid ULID.** It starts with the same 48 bits of time, and its text sorts as the UUID does.
- `parseUlid` reads small letters and capitals. The letters `I`, `L`, `O` and `U` are not in the alphabet, and a first character past `7` holds more than 128 bits: both are `bad`.
- The example of the ULID specification, `01ARZ3NDEKTSV4RRFFQ69G5FAV`, reads as `01563e3a-b5d3-d676-4c61-efb99302bd5b`.
- A ULID made elsewhere has random bits where a UUID has its version and variant. It reads into a `Uuid` with the same bits, and `version` and `variant` say nothing about it.

## Bytes

```
pub fn toBytes(u: Uuid): Bytes
pub fn fromBytes(b: Bytes): Uuid
pub fn toGuidBytes(u: Uuid): Bytes
pub fn fromGuidBytes(b: Bytes): Uuid
pub fn toU128(u: Uuid): U128
pub fn fromU128(x: U128): Uuid
```

- `toBytes` gives the 16 bytes in the order of the text, as the RFC has them and as a database keeps them.
- **Windows and .NET keep a `GUID` in another order:** the first three groups of the text have their bytes turned round. `toGuidBytes` and `fromGuidBytes` are for a file or a call of Windows that holds one.
- A `Bytes` of another size than 16 is a `bug`.
- `toU128` gives the UUID as one number of `std/numerics`, the first byte the highest. The order of the numbers is the order of the UUIDs.

```
let id = uuid.of(
  "00112233-4455-6677-8899-aabbccddeeff")
id.toBytes      // 00 11 22 33 44 55 66 77
                // 88 99 aa bb cc dd ee ff
id.toGuidBytes  // 33 22 11 00 55 44 77 66
                // 88 99 aa bb cc dd ee ff
```

## Codec

A `Uuid` in a record that derives `Codec` is written as its text.

```
json.encode(Order(id, "tea"))
// {"id":"0190a6de-3c8b-7c5e-9a41-…",
//  "item":"tea"}
```

- It is written in the form `Hyphens`, in JSON, TOML and every other format.
- It is read from a text in any form `parse` reads, or from 16 bytes in a format that has bytes. Anything else is the exit `bad`.
- As a key of a `Map` it is the same text.
- A field that needs another coding names a given.

```
import std/uuid { asUlid, asBytes }

data Row =
  (id: Uuid by asUlid,
   owner: Uuid by asBytes)
  derives Codec
```

| Given | Writes |
| --- | --- |
| `asUlid` | The 26 characters of `ulid` |
| `asBytes` | The 16 bytes of `toBytes` |

## Prelude

`Uuid` and `Uuids`. Everything else is called with the prefix.
