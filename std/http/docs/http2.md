# HTTP/2

The parts of HTTP/2 under the client and the server: the coding of headers by RFC 7541, the frames of RFC 9113, and a connection with its streams over any `PlainConn`. The server speaks HTTP/2 with them to a client that starts with it, which [The server](server.md) describes. The client does not speak HTTP/2 yet.

## The coding of headers

```
import std/http.hpack { * }
```

HTTP/2 sends the headers of a message as a list of fields, packed into a block of bytes. Each end keeps a table of the fields that went before, so a field that is sent again takes one byte. The table belongs to one direction of one connection: a block is read by the decoder that read every block before it, in the order they were sent.

```
pub data HeaderField = (
  name: Bytes, value: Bytes,
  secret: Bool = false)

pub fn encoder(most: NonNegInt = 4096)
    : Encoder
pub fn encode(e: Encoder,
    fields: List<HeaderField>,
    huffman: Huffman = Shorter)
    : (Encoder, Bytes)

pub fn decoder(limit: NonNegInt = 4096,
    listMost: NonNegInt = 65536): Decoder
pub fn decode(d: Decoder, block: Bytes)
    : Decoded | bad: CodingError

pub data Decoded = (
  fields: List<HeaderField>,
  next: Decoder, over: Bool)
```

An encoder and a decoder are values. Writing or reading a block gives the next one.

```
// src/app/headers.sndl
import std/http.hpack { * }

fn there(): List<HeaderField>
    | bad: CodingError =
  let list = [
    HeaderField(b":method", b"GET"),
    HeaderField(b":path", b"/")]
  let (_, block) = encoder().encode(list)
  decoder().decode(block).fields
```

- **A name is written as it is given.** HTTP/2 wants names in lower case; the coding does not look.
- **A secret field goes into no table.** It is written in the form that tells every program on the way not to keep it either. Mark a password or a token so, since a table that holds one can be guessed by its size.
- **A field that the table cannot hold is not put in.**
- **`huffman` says when a text is written in the Huffman code:** `Never`, `Shorter` for where that takes fewer bytes, or `Always`.

### The size of the table

The size of a table counts the bytes of each name and value and 32 more for each field. The reading end says the most it allows, 4096 at the start, and the writing end may use less.

```
pub fn sized(e: Encoder, most: NonNegInt)
    : Encoder
pub fn allowing(d: Decoder,
    limit: NonNegInt): Decoder
```

`sized` changes the size of an encoder's table, and the next block says so at its start. `allowing` changes the most a decoder allows. After a lower limit, the next block must start with a change to it or to less.

`entries` gives the fields of a table, the newest first, and `size` its size.

### What is refused

A block that is not what the standard allows ends with `bad`. The table is then no longer the other end's, so the connection cannot go on.

- an index of 0, or past the end of the table
- a number or a text that is cut off, and a number over 2,147,483,647 or of more than six bytes
- a change of the table's size after a field, or to more than the limit
- a block that lacks the change to a lower limit
- in the Huffman code: the sign of the end, more than seven bits of filling, and filling that is not all ones

### A list that is too large

A block of a few bytes can name a large field of the table many times. `listMost` limits the list that one block gives, counted as the table counts. A list over it is cut: `over` is true and `fields` holds its start. The rest of the block is still read, so the table stays right and the connection can go on.

### The Huffman code

```
import std/http.hpack { huffmanDecode,
  huffmanEncode, huffmanSize }

pub fn huffmanSize(t: Bytes): Int
pub fn huffmanEncode(t: Bytes, n: Int)
    : Bytes
pub fn huffmanDecode(b: Bytes): Bytes
    | bad: CodingError
```

The code is fixed by the standard. `huffmanEncode` takes the size that `huffmanSize` gave.

### The tables of the standard

`src/http/hpack/tables.sndl` holds the static table and the Huffman code. `scripts/hpack_tables.py` writes it, and the tests of the standard's examples, from the text of RFC 7541. `scripts/hpack_compare.py` compares this coding with the `hpack` package of Python.

## Frames

```
import std/http.h2 { * }
```

Everything on a connection of HTTP/2 is a frame: nine bytes of start, then a payload. The start holds the length of the payload, the kind, the flags and the number of the stream, which is 0 for the connection itself.

```
pub data Frame =
  | Data(stream: Int, data: Bytes,
         end: Bool, pad: Int = 0)
  | Headers(stream: Int, fragment: Bytes,
      end: Bool, endHeaders: Bool,
      dependency: Option<Dependency> = None)
  | Priority(stream: Int,
             dependency: Dependency)
  | ResetStream(stream: Int, code: ErrorCode)
  | SettingsFrame(ack: Bool,
      values: List<(Int, Int)>)
  | PushPromise(stream: Int,
      promised: Int, fragment: Bytes,
      endHeaders: Bool)
  | Ping(ack: Bool, data: Bytes)
  | GoAway(last: Int, code: ErrorCode,
           debug: Bytes = b"")
  | WindowUpdate(stream: Int, by: Int)
  | Continuation(stream: Int,
      fragment: Bytes, endHeaders: Bool)
  | Unknown(kind: Int, flags: Int,
      stream: Int, payload: Bytes)
```

- **`pad` of `Data`** counts the bytes of the payload that are no data: 0, or the byte that holds the length of the filling and the filling. The whole payload counts for flow control, so a connection needs it.
- **`Dependency`** is the old way to order streams. It is read and not used.
- **`Unknown`** is a kind that the standard does not have. An end passes it over.

### Reading

```
pub fn firstFrame(b: Bytes,
    most: Int = smallestFrameLimit)
    : (Frame, Int) | none | bad: H2Error

pub fn frameHead(b: Bytes): FrameHead
pub fn checkSize(h: FrameHead, most: Int)
    | bad: H2Error
pub fn readFrame(h: FrameHead, p: Bytes)
    : Frame | bad: H2Error
```

`firstFrame` reads the frame at the start of some bytes, and says how many bytes it took. It ends with `none` while the bytes do not hold a whole frame. A connection reads in three steps instead: `frameHead` of nine bytes, `checkSize` before it waits for the payload, then `readFrame`.

```
pub data H2Error =
  | ConnectionError(code: ErrorCode,
                    message: Str)
  | StreamError(stream: Int,
      code: ErrorCode, message: Str)
```

A fault is the whole connection's, or one stream's, which the connection outlives. `ErrorCode` has the fourteen codes of the standard, and `OtherError(code)` for any other number.

### What is refused

A frame is read as strictly as the standard allows. What the standard leaves open is refused too.

| The frame | The error |
|---|---|
| a payload over the limit, of any kind | connection, `FrameSizeError` |
| `DATA`, `HEADERS`, `PRIORITY`, `RST_STREAM`, `PUSH_PROMISE` or `CONTINUATION` on stream 0 | connection, `ProtocolError` |
| `SETTINGS`, `PING` or `GOAWAY` on a stream | connection, `ProtocolError` |
| filling as long as the payload or longer | connection, `ProtocolError` |
| filling with a byte that is not zero | connection, `ProtocolError` |
| a frame too small for what its flags say it holds | connection, `FrameSizeError` |
| `PRIORITY` that is not five bytes | stream, `FrameSizeError` |
| a stream that depends on itself | stream, `ProtocolError` |
| `RST_STREAM` or `WINDOW_UPDATE` that is not four bytes, `PING` that is not eight, `GOAWAY` under eight | connection, `FrameSizeError` |
| `SETTINGS` whose size is no multiple of six, or an answer with values | connection, `FrameSizeError` |
| the push setting with another value than 0 and 1, a frame limit under 16,384 or over 16,777,215 | connection, `ProtocolError` |
| a first window over 2,147,483,647 | connection, `FlowControlError` |
| `PUSH_PROMISE` of stream 0 or of an odd stream | connection, `ProtocolError` |
| `WINDOW_UPDATE` by 0 | stream, `ProtocolError`; on stream 0 the connection's |

Flags that a kind does not have are passed over, and so is the bit before a number of a stream.

### Writing

```
pub fn frameBytes(f: Frame): Bytes
pub fn headerFrames(stream: Int,
    block: Bytes, end: Bool, most: Int)
    : List<Frame>
```

`frameBytes` gives the bytes of a frame. A frame that may not be sent is a bug: a stream where none belongs, a number out of its range. `headerFrames` cuts a header block into `HEADERS` and as many `CONTINUATION` frames as the other end's limit needs.

### Settings

```
pub data Settings = (
  tableSize: Int = 4096,
  push: Bool = true,
  streams: Int = -1,
  window: Int = 65535,
  frameSize: Int = 16384,
  listSize: Int = -1)

pub fn changed(s: Settings,
    values: List<(Int, Int)>)
    : Settings | bad: H2Error
pub fn values(s: Settings)
    : List<(Int, Int)>
```

`Settings()` has the values each end starts with; -1 is no limit. `changed` applies the values of a `SETTINGS` frame in their order, and passes over a setting that the standard does not have. `values` gives what differs from the start, for a frame to send.

`clientPreface` holds the 24 bytes a client starts with.

`src/http/h2/numbers.sndl` holds the numbers of the kinds, flags, settings and error codes. `scripts/h2_numbers.py` writes it from the text of RFC 9113. `scripts/h2_frames_compare.py` compares the frames with the `hyperframe` package of Python.

## A connection

```
// src/ask.sndl
import std/http.h2 { * }
import std/http.hpack { HeaderField }
import std/net { PlainConn }

fn ask(c: PlainConn): Bytes
    needs Async, Clock =
  let fields = [
    HeaderField(b":method", b"GET"),
    HeaderField(b":scheme", b"http"),
    HeaderField(b":path", b"/"),
    HeaderField(b":authority", b"test")]
  let one = (conn: H2) =>
    use st = conn.open(fields, end: true)
      orelse return b""
    var body = b""
    loop
      let e = st.next() orelse break
      if e is Piece(d) then body = body + d
    body
  h2(c, Client, one) orelse b""
```

`h2` speaks HTTP/2 over any `PlainConn` while a block runs. It sends the start of its end, and one task reads the frames. When the block ends, this end says that it leaves. The caller closes the connection.

```
pub data Role = Client | Server

pub fn h2<T, ..R>(c: PlainConn, role: Role,
    body: H2 -> T ..R,
    limits: H2Limits = H2Limits())
    : T ..R | lost: Lost
    needs Async, Clock

pub codata H2 =
  .open(fields: List<HeaderField>,
        end: Bool = false)
      : H2Stream | full | lost: Lost
  .accept(): H2Stream | end
  .ping(): Duration | lost: Lost
  .leave(code: ErrorCode = NoError)
  .theirs(): Settings
  .streams(): Int
  .ended(): Option<Lost>
  .start(fields: List<HeaderField>,
         end: Bool = false)
      : PlainStream | full | lost: Lost
  .catchUp()
  .end()
```

- `open` starts a stream with a header list. It exits `full` when the other end allows no more streams, or has said that it leaves.
- `accept` waits for a stream that the other end opened. It exits `end` when the connection is over.
- `ping` gives the time until the answer came.
- `leave` sends `GOAWAY`. Streams that are open go on, and no new one is taken.
- `theirs` gives the settings of the other end, `streams` the number of open streams, and `ended` why the connection is over.

Any task may use an `H2`.

### A connection that is kept

```
pub fn h2Client(c: PlainConn,
    limits: H2Limits = H2Limits())
    : H2 | lost: Lost
    needs Async, Clock
```

`h2Client` gives a client's end that lives as long as its owner keeps it, with no block around it. The pool of `http.client` keeps one for each host.

- **No task reads it.** A task that waits for its stream, for room in a window or for the answer of a ping reads the frames, also those of the other streams. When its own event has come, the next task that waits reads on.
- **Nothing is read while nobody waits.** `catchUp` reads what has come, without waiting for more. Call it before a stream is opened on a connection that was quiet, so that a `GOAWAY` which waited is seen.
- **`start`** opens a stream as `open` does and gives a `PlainStream`. Its owner calls `close()` on it, which resets the stream unless both ends have ended it.
- **`end`** says that this end leaves and ends the connection for all who wait. The owner closes the `PlainConn` after it.
- A task that is canceled while it reads loses no byte: the next one goes on in the middle of the frame.
- `accept` exits `end` at once: a client turns push off.
- A write waits at most `stallTime` for the other end to take the bytes. Then the connection is over.

### A stream

```
pub resource codata H2Stream =
  .id(): Int
  .next(): StreamEvent
      | end | lost: Lost
  .head(fields: List<HeaderField>,
        end: Bool = false,
        body: Bytes = b"") | lost: Lost
  .write(data: Bytes, end: Bool = false)
      | lost: Lost
  .reset(code: ErrorCode)
  .plain(): PlainStream
  .close()

pub data StreamEvent =
  | Fields(fields: List<HeaderField>,
           over: Bool)
  | Piece(data: Bytes)

pub data Lost = (
  code: ErrorCode, message: Str,
  whole: Bool, untouched: Bool)
```

- `next` gives what came, in its order: a header list or a piece of the body. It exits `end` after the last frame of the other end. `over` says that the list was cut at `listSize`.
- `head` sends a header list, and `write` a piece of the body. `end` marks the last frame of this end.
- A `body` given to `head` goes out after the list, in the same write as far as the windows have room. `end` then ends the stream after the body. So a short answer is one write.
- `write` waits while the other end's windows are full. After `stallTime` without room it resets the stream with `CANCEL`.
- A stream that is closed before both ends have sent their last frame is reset.
- `Lost` says why a stream or the connection is over. `whole` is true when the connection is over. `untouched` is true when the other end did nothing with the stream, so its request may be sent again.

`plain()` gives the same operations as a plain value, `PlainStream`, for a reader and a writer that live inside the `use` of the stream. Nothing closes it. It has one more operation, `gone()`, which waits until the stream is lost. A server puts it in a `race` with the work for the answer:

```
let a = race
  Some(answer(req))
  lostOf(p)
```

One task uses a stream. A stream checks no header names: the pseudo-headers and the rules of a request and an answer belong to the client and the server above it.

### Windows

What came and was not read yet is kept, at most `window` bytes a stream and `connectionWindow` bytes in all. A reader that takes pieces gives the window back, when half of it was taken. So a slow reader slows the sender, and no more is kept than the windows.

### Limits

```
pub data H2Limits = (
  streams: Int = 100,
  window: Int = 262144,
  connectionWindow: Int = 1048576,
  frameSize: Int = 16384,
  tableSize: Int = 4096,
  listSize: Int = 65536,
  blockSize: Int = 65536,
  controls: Int = 500,
  controlsPerSecond: Int = 50,
  resets: Int = 200,
  resetsPerSecond: Int = 20,
  settingsTime: Duration = 10.sec,
  stallTime: Duration = 30.sec,
  idleTime: Option<Duration> = None)
```

| Limit | What it holds against | Over it |
|---|---|---|
| `streams` | More streams than this end serves. A stream that the other end reset counts until this end let it go. | The stream is refused with `REFUSED_STREAM`. |
| `blockSize` | A header block with no end. | The connection ends with `ENHANCE_YOUR_CALM`. |
| `listSize` | A block that unpacks to far more. | The list is cut, and `over` is true. |
| `controls`, `controlsPerSecond` | Floods of `SETTINGS`, `PING`, `PRIORITY`, empty `DATA`, empty `CONTINUATION`, `WINDOW_UPDATE` of less than 1,024 bytes, unknown frames and stream faults. | The connection ends with `ENHANCE_YOUR_CALM`. |
| `resets`, `resetsPerSecond` | Streams that are opened and reset again and again. | The connection ends with `ENHANCE_YOUR_CALM`. |
| `settingsTime` | Settings that get no answer. | The connection ends with `SETTINGS_TIMEOUT`. |
| `stallTime` | A window held at zero. | The stream is reset with `CANCEL`. |
| `idleTime` | A connection that stays without a stream. The server sets it to its `headTime`. | The connection ends with `NO_ERROR`. |

`controls` frames may come at once, and `controlsPerSecond` more each second. `resets` counts the same way.

### What ends a connection

The connection ends with `GOAWAY` and the error code of the standard when the other end:

- does not start with the preface and a `SETTINGS` frame;
- sends a frame for a stream that was never opened, or a stream number lower than one before;
- sends a frame on a stream that is closed for it, or that it reset itself;
- cuts a header block with another frame or another stream;
- sends a block that the header coding refuses;
- sends more data than the window of the connection, or makes a window larger than 2^31 - 1;
- answers settings that were not sent;
- sends a header list with a priority that depends on its own stream;
- sends `PUSH_PROMISE`. This end turns push off as a client and never pushes as a server.

A fault of one stream resets that stream, and the connection goes on: more data than the stream's window, data after its last frame, a second header list of a request that does not end it.

Priorities are read and not used.

`scripts/h2_serve.sndl` is a small server over a socket for tools that test from outside, such as h2spec and curl. It is `http.serve` with one handler.
