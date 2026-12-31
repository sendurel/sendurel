# encoding.binary

Numbers as bytes, for binary formats: numbers of a fixed width in a byte order, and numbers of variable length.

```
import std/encoding.binary {
  ByteOrder,
  u32,
  uvarint,
}
```

A whole format, such as CBOR, is a package of its own, and uses this module.

## Numbers in a byte order

A number of a fixed width read from bytes, and a number as bytes.

```
pub data ByteOrder =
  | LittleEndian | BigEndian

pub fn u16(b: Bytes, at: Int,
           order: ByteOrder): U16
pub fn u32(b: Bytes, at: Int,
           order: ByteOrder): U32
pub fn u64(b: Bytes, at: Int,
           order: ByteOrder): U64
// i16, i32, i64, f32 and f64 alike

pub fn bytes(x: U16, order: ByteOrder)
    : Bytes
pub fn bytes(x: U32, order: ByteOrder)
    : Bytes
pub fn bytes(x: U64, order: ByteOrder)
    : Bytes
// and I16, I32, Int, F32 and Float
```

- `u32(b, at, order)` reads four bytes from the offset `at`. Bytes past the end are a `bug`.
- `x.bytes(order)` gives the bytes of the number, two, four or eight.
- `i16`, `i32` and `i64` read a signed number in two's complement, and `f32` and `f64` a float. `i64` gives an `Int`.

```
let magic = head.u32(0, LittleEndian)
let size  = head.u16(4, LittleEndian)
out = out + size.bytes(BigEndian)
```

## Numbers of variable length

A varint holds 7 bits in each byte, the low group first. The high bit of a byte says that another follows. A number of 64 bits takes one to ten bytes.

```
pub fn uvarint(b: Bytes, at: Int)
    : (U64, Int) | bad: ParseError
pub fn varint(b: Bytes, at: Int)
    : (I64, Int) | bad: ParseError
pub fn sleb(b: Bytes, at: Int)
    : (I64, Int) | bad: ParseError

pub fn uvarintBytes(x: U64): Bytes
pub fn varintBytes(x: I64): Bytes
pub fn slebBytes(x: I64): Bytes

pub fn zigzag(x: I64): U64
pub fn unzigzag(x: U64): I64
```

- A read gives the number and the offset after it.
- `bad` is taken for bytes that end early, and for bits past 64: a tenth byte above 1, or for `sleb` other than `0x00` and `0x7F`. Its offset is the byte at fault. So a read gives the number that was written or takes `bad`, and never another number.
- A number written longer than it needs is read: `80 00` is 0. Protocol buffers and Go read such a number too. A format that wants one form for each number compares the offset after the read with the size of `uvarintBytes`.
- `varint` is zigzag over `uvarint`: -1 is 1, 1 is 2, -2 is 3. Protocol buffers and Go write signed numbers this way.
- `sleb` is signed LEB128: the sign is the bit `0x40` of the last byte. WebAssembly and DWARF write signed numbers this way.
- `zigzag(x)` is `(x << 1) ^ (x >> 63)`, as an unsigned number.

```
let (len, at) = uvarint(msg, 0)
out = out + slebBytes(-65)  // BF 7F
```

### Many numbers

A format with many numbers adds them to one list, and reads them with an index that moves. These make no value for each number.

```
pub fn putUvarint(out: !List<U8>, x: U64)
pub fn putVarint(out: !List<U8>, x: I64)
pub fn putSleb(out: !List<U8>, x: I64)

pub fn nextUvarint(b: Bytes, at: !Int)
    : U64 | bad: ParseError
pub fn nextVarint(b: Bytes, at: !Int)
    : I64 | bad: ParseError
pub fn nextSleb(b: Bytes, at: !Int)
    : I64 | bad: ParseError
```

- `putUvarint(!out, x)` adds the bytes that `uvarintBytes(x)` gives.
- `nextUvarint(b, !at)` reads as `uvarint(b, at)` does, and `at` is the offset after the number then. `at` stays when `bad` is taken.

```
var out: List<U8> = []
putUvarint(!out, 300.toU64)
putVarint(!out, -2)
let b = Bytes(out)       // AC 02 03

var at = 0
let n = nextUvarint(b, !at)  // 300
let m = nextVarint(b, !at)   // -2
```

### From a reader

```
pub fn readUvarint(r: &Reader): U64
    | end
    | io: IoError
    | bad: ParseError
pub fn readVarint(r: &Reader): I64
    | end
    | io: IoError
    | bad: ParseError
```

- `readUvarint` and `readVarint` take one byte at a time from a reader. `end` is taken when the reader is at its end before the number, and `bad` when it ends inside one.

```
let n = readVarint(&r)
```

## Exits

| Exit | Meaning |
| --- | --- |
| `bad: ParseError` | The bytes are no number |
| `end` | The reader has nothing more to give |
| `io: IoError` | The reader failed |
