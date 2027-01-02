# io

Reading and writing bytes. A `Reader` gives bytes, a `Writer` takes them, and `IoError` says what went wrong.

```
import std/io
```

Files, sockets, the standard streams and the format packages all meet here. A function that takes a `Reader` works on any of them, and on bytes in memory in a test.

```
// src/tools/count.sndl
import std/io { Reader, IoError }

fn countLines(r: &Reader): Int
    | io: IoError | bad: ParseError =
  var n = 0
  for line in r.lines()
    n += 1
  n

test "counts lines" {
  let r = io.reader(b"a\nb\n")
  assert (countLines(&r) orelse -1) == 2
}
```

## Reader

```
pub unique codata Reader =
  .read(max: PositiveInt): Bytes
      | end
      | io: IoError
  .readInto(into: ![U8]): Int
      | end
      | io: IoError
```

- `read(max)` gives at least one byte and at most `max`.
- It takes the exit `end` when nothing is left, and `io` when the source fails.
- A short answer does not mean the end. Only `end` does.
- `max` of zero or below is a `bug`.
- `else` after `read` would also swallow a failure, so the loop names the exit it means: `on end`.

```
var total = 0
loop
  let chunk = r.read(4096)
    on end => break
  total += chunk.size
```

`readInto(into)` puts the bytes at the start of a slice that is lent to it, and gives how many came. It makes no `Bytes`.

```
var buf = Array<U8>(4096)
var used = 0
loop
  let n = r.readInto(!buf[used..])
    on end => break
  used += n
```

- It gives at least one byte, at most the size of the slice, and takes the exits of `read`.
- A slice with no room is a `bug`: the loop above must empty `buf`, or leave, before it is full.
- A file, a connection and the standard input of Linux and macOS write into the array itself. A reader written by hand has `readInto` from its `read`, with the bytes copied.

A reader has a position, so a function that reads borrows it: `r: &Reader`.

## Writer

```
pub unique codata Writer =
  .write(data: Bytes) | io: IoError
  .writeFrom(data: &[U8]): ()
      | io: IoError =
    self.write(Bytes(data.toList))
  .flush() | io: IoError
```

- `write` takes all of `data`, or takes the exit `io`.
- `writeFrom` does the same for a slice, such as a part of an `Array`. Its default copies the slice into `Bytes` and calls `write`. A writer that can take a slice as it is replaces the default.
- A writer may keep what it was given. `flush` pushes it on to where it goes.

```
w.write(b"HTTP/1.1 200 OK\r\n")
w.flush()
```

## IoError

What the exit `io` carries.

```
pub open data IoError =
  | NotFound | Denied | Exists | Closed
  | Other(code: Int, message: Str)
  | Invalid(message: Str)
  derives Show

pub fn describe(e: IoError): Str
```

- A failure of the host becomes `NotFound`, `Denied` or `Exists` where it is one of them.
- `Closed` is a read or a write after the end of what it worked on.
- Any other failure is `Other`, with the host's own number and text. They differ by host, so a test does not compare them.
- `Invalid` is data that a reader could not make sense of, such as packed bytes that are broken. The host never gives it: a reader that turns bytes into other bytes does, as the readers of `std/compress`.
- `describe` gives the words for people, as `no such file or directory`. It is a part of a sentence. `Other` gives the text of the host, and `Invalid` its message.
- Its `Show` is the case as code writes it, for a log or for whoever runs the program.

```
let t = readText(path("notes.txt"))
  on io(e) =>
    print("notes: {io.describe(e)}")
    return
  on bad(_) => return print("no UTF-8")
// notes: no such file or directory
```

## Reading

```
pub fn readAll(r: &Reader): Bytes
    | io: IoError
pub fn readExactly(r: &Reader,
                   n: NonNegInt): Bytes
    | end
    | io: IoError
pub fn readText(r: &Reader): Str
    | io: IoError
    | bad: ParseError
pub fn lines(r: &Reader,
    limit: NonNegInt = 0)
    | io: IoError
    | bad: ParseError
    needs Yield<Str>
```

- `readAll` reads to the end.
- `readExactly(n)` gives `n` bytes, where one `read(n)` may give fewer. With nothing left it takes `end`. When the input ends inside the `n` bytes, it takes `io` with `Invalid`, so a cut file is not taken for a whole one.
- `readText` reads to the end and decodes UTF-8. It takes `bad` when the bytes are not UTF-8.
- `lines` is a generator. It yields each line without its break, and accepts a carriage return before the line feed. A last line with no break is yielded too.
- `lines` does not read everything first. It yields a line when it has one.
- `lines(n)` takes `io` with `Invalid` for a line of more than `n` bytes, its break not counted. 0, the default, is no limit. Give a limit for input from a stranger: a line that never ends would take all the memory.

```
for line in r.lines()
  if line.startsWith("#") then continue
  process(line)
```

## Writing

```
pub fn writeText(w: &Writer, text: Str)
    | io: IoError
pub fn copy(from: &Reader, to: &Writer)
    : Int
    | io: IoError
```

- `writeText` writes the text as UTF-8. It adds no line break.
- `copy` reads `from` to its end and writes everything to `to`. It gives the number of bytes. It does not flush.

## In memory

```
pub fn reader(data: Bytes): Reader
pub fn collect<..R>(
    body: Writer -> () ..R): Bytes ..R
```

- `reader(data)` reads from bytes.
- `collect` calls `body` with a writer that keeps what it is given, and gives it all back as `Bytes`.

```
let page = io.collect(w => render(w, doc))

test "render writes the title" {
  let out = io.collect(w => render(w, doc))
  assert out.decode.contains("<h1>")
}
```

These two are what a test uses in place of a file or a socket.

## Joining and limiting

```
pub fn joined(first: Reader,
              second: Reader): Reader
pub fn limited(r: Reader,
               n: NonNegInt): Reader
```

- `joined` reads `first` to its end, and then `second`.
- `limited` gives at most `n` bytes of `r` and then ends. It asks `r` for no byte past those.

## Seeking

```
pub unique codata SeekReader =
  .read(max: PositiveInt): Bytes
      | end
      | io: IoError
  .seek(offset: NonNegInt) | io: IoError
  .position(): Int
  .size(): Int | io: IoError

pub fn seekReader(data: Bytes): SeekReader
pub fn reader(s: SeekReader): Reader
```

- `seekReader(data)` reads from bytes, from any position.
- `seek` past the end is allowed, and a read there ends.
- For a file, `readAt` of `std/fs` reads at any offset.

## Between tasks

`channelReader` and `channelWriter` of `std/sync` make a reader and a writer over a channel of chunks, so that one task writes what another reads.

## Buffering

```
pub fn buffered(r: Reader,
                size: PositiveInt = 8192)
    : BufferedReader
pub fn buffered(w: Writer,
                size: PositiveInt = 8192)
    : Writer

pub fn reader(b: BufferedReader): Reader

pub unique codata BufferedReader =
  .read(max: PositiveInt): Bytes
      | end
      | io: IoError
  .peek(n: NonNegInt): Bytes
      | io: IoError
```

- A buffered reader asks its source for `size` bytes at a time and answers small reads from what it has.
- A buffered writer keeps small writes and passes them on `size` bytes at a time, and at `flush`. When a write to the writer behind it fails, it takes `io` and keeps the error: each later `write` and `flush` takes `io` with the same error and writes nothing. The bytes that were not written are gone.
- Each takes the reader or the writer it wraps. The caller uses the buffered one from then on.
- A `BufferedReader` is a type of its own. `reader(b)` makes it a `Reader`, for a function that takes one, and what was read ahead comes first.
- `peek(n)` gives the next bytes and takes none: the next `read` gives them again. It gives at most `n` bytes and at most `size`, the size of the buffer. Near the end it gives the bytes that are left, which may be fewer than `n`, and at the end it gives no bytes. It takes `io` when the source fails, and `n` below zero is a `bug`.

```
let r = io.buffered(file.reader())
if r.peek(2) == b"PK" then
  readZip(io.reader(r))
```

## Exits

| Exit | Meaning |
| --- | --- |
| `end` | The reader has nothing more to give |
| `io: IoError` | The source or the destination failed |
| `bad: ParseError` | The bytes are not UTF-8 |

## Limits

- `readAll`, `readText` and `collect` keep everything in memory. `lines` and `copy` do not.
- Without a limit a line has any length, so `lines` over input from a stranger may take much memory.
- There is no time limit.

## Prelude

`import std/io { * }` brings these names:

```
Reader  Writer  IoError  BufferedReader
```

The functions are called with a dot, as `r.readAll()`, or with the prefix, as `io.reader(data)`.
