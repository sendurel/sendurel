# Text and bytes

How text is stored and read, and how `Bytes` relates to it. The literal forms are described under Literals.

## How text is stored

- `Str` is UTF-8 in memory, and this is checked when the value is made. No operation can produce invalid text.
- `Char` is a scalar value. There are no surrogate halves, so no half of a character can appear on its own.
- No single character is read by index. A `Str` has no plain `size`, so that every count names its unit: `s.byteSize` is the number of bytes, the unit of an offset, and `s.charSize` is the number of characters, counted as code points. A `Str` is read as `.bytes`, `.chars` or `.graphemes`, the last from `std/text`.
- A position in text is a byte offset. `text[a..b]` slices by byte offset in constant time. `text[a..]` and `text[..b]` leave out one side, as Operators describes. An offset that is out of range or not on a character boundary is a `bug`.
- `text.offsets` walks the text as pairs `(Int, Char)`: a byte offset, then the character that starts there. This is how a lexer finds its positions.
- `s.charAt(at)` gives the character that starts at the byte offset `at`. It takes the exit `none` at the end of the text. An offset past the end or inside a character is a `bug`, as it is for a slice. `c.byteSize` is the width of a character in bytes, so `at += c.byteSize` steps to the next one.
- `s.chars.toList` gives a `List<Char>`, and `Str(cs)` builds text from characters.
- `s.takeChars(n)` and `s.dropChars(n)` count characters, so they walk the text. The name says the unit, as `charSize` does.

```
let cs = "héllo".chars.toList
let s  = Str(cs)

var starts = [0]
for (at, c) in text.offsets
  if c == '\n' then
    starts .= push(at + 1)

let word = text[start..end]
// byte offsets, constant time
```

- Files, network formats and C libraries use UTF-8, so reading and writing text needs no conversion.

Conversions are explicit.

```
// an exit if not UTF-8
let s = bytes.decode
// replaces the bad parts
let t = bytes.decodeLossy
let b = s.bytes
```

## Bytes

`Bytes` is its own type and behaves like a list of `U8`.

```
let head = b"GET " + path.bytes
let kind: U8 = data[0]
let body = data[4..]
let out  = Bytes([0x01, 0xFF])

var sum = 0
for b in data
  sum += b.toInt
```

- `data[i]` gives a `U8`, and `data[a..b]` a `Bytes`. A bad index is a `bug`.
- `+` joins two values, and `with [i: v]` changes one byte.
- It has a given for `Seq`, so `for`, `size`, `map` and the other walking functions work. They give a `List<U8>`, and `Bytes(xs)` turns one back.
- The functions that keep the shape give `Bytes`: `push`, `take`, `drop` and `indexOf`, beside the slice, `+` and `with`. `data.mapBytes(f)` maps each byte to a byte and gives `Bytes`.
- `data.toArray` copies the bytes into an `Array<U8>`, and `a.toBytes` copies such an array, or a slice of it, into `Bytes`.
- `Bytes.repeat(x, n)` gives `n` bytes equal to `x`, as `List.repeat(x, n)` gives a list.
- It stays separate from `List<U8>` so that it can have givens of its own: it is shown as hex and encoded as base64.

## Other encodings

- Other encodings, such as UTF-16 and the older single-byte code pages, are conversions between `Bytes` and `Str` in the `text` package.
- The `os` package converts at the boundary where a system interface needs UTF-16, as on Windows. Programs never hold UTF-16 text themselves.
