# core.bytes

`Bytes`: a run of bytes that does not change.

```
let head = b"GET "
let data = Bytes([0x47, 0x45, 0x54])
```

- `b"..."` is the literal. `Bytes(xs)` builds one from a `List<U8>`.
- `Bytes(capacity: n)` is empty, with room for `n` bytes, so that adding them moves nothing. It is a hint: it changes no result.
- `data[i]` gives a `U8`, and `data[a..b]` a `Bytes`. An index out of range is a `bug`.
- `data with [i: v]` gives a copy with one byte changed.
- `a + b` joins two.
- Two `Bytes` are equal when they hold the same bytes.

## Functions

```
pub fn size(b: Bytes): Int
pub fn concat(a: Bytes, b: Bytes): Bytes
pub fn push(b: Bytes, x: U8): Bytes
pub fn take(b: Bytes, n: NonNegInt): Bytes
pub fn drop(b: Bytes, n: NonNegInt): Bytes
pub fn indexOf(b: Bytes, x: U8): Int | none
pub fn toArray(b: Bytes): Array<U8>
pub fn toBytes(a: &[U8]): Bytes
pub fn Bytes.repeat(x: U8, n: NonNegInt)
    : Bytes
pub fn mapBytes<..R>(b: Bytes,
    f: U8 -> U8 ..R)
    : Bytes ..R
```

- `size` is in constant time.
- `concat` is what `+` calls.
- `take` and `drop` with a count past the end take or drop everything.
- `indexOf` gives the place of the first byte equal to `x`.
- `toArray` copies the bytes into a new array, as one block. Foreign code gets the bytes that way.
- `a.toBytes` copies an array of bytes back, or a slice of one, as `(&a[..n]).toBytes`. That is the quick way to make `Bytes` byte by byte: fill an array, then copy it once.
- `Bytes.repeat(x, n)` gives `n` bytes equal to `x`, called on the type name as `List.repeat` is. A count below zero is a `bug`.

```
let line = data.take(
  data.indexOf(0x0A) orelse data.size)
```

`Bytes` has a `Seq` given, so `for b in data`, `data.map(f)` and the other functions of [seq](seq.md) work on it. They give a `List`. `mapBytes` gives `Bytes`.

Text becomes bytes with `s.bytes`, and bytes become text with `b.decode`. Both are in [text](text.md).

## How it is shown

`Bytes` has two forms of `Show`.

- The plain form is hex: lower case, two digits a byte, no prefix and no separators.
- The literal form is the literal, with an escape for each byte that is not a printable ASCII character. A line feed, a tab and a carriage return are written `\n`, `\t` and `\r`.

```
print(b"GET")        // 474554
[b"GET \x00"].show   // [b"GET \x00"]
```

A `Bytes` inside a list, or in the message of a failed `assert`, is shown in the literal form.

## Sizes in bytes

```
pub fn kb(n: Int): Int
pub fn mb(n: Int): Int
pub fn gb(n: Int): Int
```

- A size in bytes is an `Int`: `64.kb` is 65,536.
- Each step is 1024 of the one before.
- So a size compares with `size` of a `Bytes`.

```
if data.size > 1.mb then
  return tooLarge(path)
```
