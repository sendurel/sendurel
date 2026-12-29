# compress

Packing and unpacking bytes. It is written in Sendurel and calls no C library.

| Module | Format |
| --- | --- |
| `compress.flate` | Deflate, the packing inside zip, gzip and zlib (RFC 1951) |
| `compress.gzip` | A `.gz` file (RFC 1952) |
| `compress.zlib` | Deflate with two bytes before and a check after (RFC 1950) |
| `compress` | What the three share |

```
import std/compress.gzip as gzip
```

The prefix of a module is its path, `compress.gzip`. The examples name it `gzip` with `as`.

## Bytes in memory

```
pub fn pack(data: Bytes,
    level: Level = defaultLevel): Bytes
pub fn unpack(data: Bytes,
    limit: Int = defaultLimit): Bytes
    | bad: CompressError
```

`gzip` and `zlib` both have the two. In `flate` they have the names of the format, `deflate` and `inflate`.

```
let small = gzip.pack(text.bytes)
let back = gzip.unpack(small)
  on bad(e) => return broken(e)
```

- `pack` has no exit and no effect, so it can run at compile time.
- `gzip.pack` writes no name and no time, so the same bytes always pack to the same bytes.
- `gzip.unpack` reads members that follow one another, and gives their bytes one after the other. Zero bytes after the last member are passed over, as the tool `gzip` does: tapes and some tools fill a file up with them. Other bytes there are `Corrupt`, also a member after zeros.
- `zlib.unpack` and `flate.inflate` stop where the data ends and pass over bytes after it.

## Level

```
pub data Level = Int where 0 <= it <= 9
pub let defaultLevel: Level = Level(6)
```

- Level 0 stores the bytes as they are. Level 1 is the fastest, and level 9 gives the smallest result.
- Each level searches as hard as the same level of zlib does.

```
let fast = gzip.pack(data, Level(1))
```

## Data from outside

Packed data that a program did not make itself may be broken, or made to do harm. Unpacking it takes the exit `bad` and never a `bug`.

```
pub data CompressError =
  | Corrupt(message: Str)
  | Truncated
  | TooLarge(limit: Int)
  | Checksum
```

- `Corrupt` is data that breaks the rules of its format. The message says which rule.
- `Truncated` is data that ends before its end mark.
- `Checksum` is data whose check at the end does not fit.
- `TooLarge` is data that unpacks to more than the limit.

**The limit.** A few bytes can unpack to gigabytes. So every function that unpacks takes `limit:`, the most bytes it gives. It is `defaultLimit` when left out, 1 GiB.

```
import std/compress { CompressError }

let page = gzip.unpack(body,
    limit: 10_000_000)
  on bad(TooLarge(_)) => return tooBig()
  on bad(_) => return broken()
```

## Streams

A stream is unpacked while it is read, and packed while it is written, so the data need not fit in memory.

```
pub unique codata Unpacker =
  .read(max: PositiveInt): Bytes
      | end
      | io: IoError
      | bad: CompressError

pub unique codata Packer =
  .write(data: Bytes) | io: IoError
  .flush() | io: IoError
  .finish() | io: IoError

pub fn reader(src: Reader,
    limit: Int = defaultLimit): Unpacker
pub fn writer(to: Writer,
    level: Level = defaultLevel): Packer

// compress
pub fn reader(u: Unpacker): Reader
pub fn readAll(u: &Unpacker): Bytes
    | io: IoError
    | bad: CompressError
pub fn text(e: CompressError): Str
```

Each of the three modules has `reader` and `writer`.

- An `Unpacker` reads as a `Reader` does, with one more exit, `bad`.
- After a read took `io` or `bad`, a later one takes an exit again. It never gives more bytes, or `end`.
- `u.reader()` gives a plain `Reader`, for code that takes one, such as `io.lines`. Broken data is then the exit `io` with `Invalid` and the text of the error, `e.text`.
- `compress.readAll(&u)` reads one to its end. `compress.text(e)` is an error as a sentence.
- A `Packer` writes as a `Writer` does. `finish()` writes the end of the stream, and a write after it takes `io` with `Closed`. Data with no `finish()` is `Truncated` to its reader.
- `flush()` packs what the packer holds and writes it on, so a reader on the other side can read everything written so far.
- A reader may take more bytes from its source than the packed data has.

```
fn save(log: Path, lines: List<Str>)
    | io: IoError needs Fs =
  use f = create(log)
  let out = gzip.writer(f.writer())
  for line in lines
    out.write(line.bytes + b"\n")
  out.finish()
```

## A method

A container such as zip names the packing of an entry by a number. Each algorithm gives itself as a value, and the container is handed the methods it may use.

```
pub data Method = (
  id: Int,
  name: Str,
  unpack: keep (Reader, Int) -> Unpacker,
  pack: keep (Writer, Level) -> Packer,
)

pub let stored: Method   // compress
pub let method: Method   // compress.flate
```

- `id` is the number in a zip archive: 0 for `compress.stored`, which keeps the bytes as they are, and 8 for `flate.method`.
- `unpack` takes the limit as its second argument.
- A package outside `std` adds an algorithm by giving a `Method`.

## The parts of a frame

`gzip` and `zlib` are built from these of `compress.flate`. A program that writes its own format around deflate data can use them.

```
pub data Frame = | Raw | Zlib | Gzip

pub fn unpacker(src: Reader,
    frame: Frame, limit: Int): Unpacker
pub fn packer(to: Writer, frame: Frame,
    level: Level): Packer
pub fn zlibHeader(level: Level): Bytes
pub fn gzipHeader(level: Level): Bytes
pub fn bytesLe32(x: Int): Bytes
pub fn bytesBe32(x: Int): Bytes
```

- `Raw` is the blocks alone, `Zlib` and `Gzip` have the header and the check of their format.
- `bytesLe32` and `bytesBe32` are four bytes of a number, the low byte first and the high byte first.

## Checks

The CRC-32 of gzip and zip and the Adler-32 of zlib are `crc32` and `adler32` of `std/crypto`.

## Code of others

`NOTICE` has the licenses of puff, which is part of zlib, and of miniz, which parts of `compress.flate` follow.
