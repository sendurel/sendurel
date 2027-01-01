# Messages as bytes

A request and an answer as values, and HTTP/1.1 as bytes, by RFC 9112. The client and the server are built on these functions. A program that speaks HTTP over something else, as a proxy does, can use them too.

## Requests and answers

```
pub data Method =
  | Get
  | Head
  | Post
  | Put
  | Delete
  | Patch
  | Options
  | Other(name: Str)

pub data Request = (
  method: Method, target: Uri,
  headers: Headers, body: Bytes,
  args: List<(Str, Str)> = [])

pub data Response = (
  status: Int, headers: Headers,
  body: Bytes)
```

```
pub fn request(m: Method, to: Uri): Request
pub fn response(status: Int,
    body: Str = "",
    type: Str = plainText): Response
pub fn ok(body: Str,
    type: Str = plainText): Response
pub fn withHeader(r: Request, name: Str,
    value: Str): Request | bad: ParseError
pub fn withBody(r: Request, body: Bytes,
    type: Str): Request | bad: ParseError
pub fn path(r: Request): List<Str>
    | bad: ParseError
pub fn text(r: Request): Str
    | bad: ParseError
pub fn name(m: Method): Str
pub fn method(name: Str): Method
pub fn isSafeToRepeat(m: Method): Bool
pub fn reason(status: Int): Str
```

- `withHeader` and `text` are there for a `Response` too.
- `ok(text)` is the answer 200 with a text, and `response(404)` an answer with no body.
- `r.path` is `segments` of the address: the parts of the path, each decoded.
- The names of methods count with their case: `method("get")` is `Other("get")`.
- `isSafeToRepeat` holds for every method but `POST`, `PATCH` and `Other`.
- `args` has the named parts of the path that a route found.

## What is refused

A message is read strictly. Two programs that read one message in two ways are open to attack: the first lets a request through that the second reads as two.

| In a message | Status |
| --- | --- |
| A line that ends with LF alone, or has a CR alone | 400 |
| More or less than one space in the first line, or space around it | 400 |
| A control character or a byte outside ASCII in the address | 400 |
| A space before the colon of a header, or a line that goes on in the next | 400 |
| Both `Transfer-Encoding` and `Content-Length` | 400 |
| Two `Content-Length`, or one that is not just digits | 400 |
| `Transfer-Encoding` in HTTP/1.0 | 400 |
| A `Transfer-Encoding` other than `chunked` alone | 501 |
| A version other than 1.0 and 1.1 | 505 |
| A chunk whose size has a sign, a space, `0x` or more than 15 digits | 400 |
| A chunk with no CR LF after its data | 400 |
| A message that ends before its body does | 400 |

```
pub open data Fault =
  | Malformed(what: Str)
  | HeadTooLarge
  | TargetTooLong
  | BodyTooLarge
  | NotSupported(what: Str)
  | BadVersion
pub fn status(f: Fault): Int
pub fn describe(f: Fault): Str

pub data Limits = (head: Int, headers: Int,
                   target: Int, body: Int)
pub let defaultLimits: Limits
```

- `status` is what a server answers a fault with: 400, 431, 414, 413, 501 and 505, in the order of the cases.
- `Limits` has the most bytes of the first line and the headers together, the most headers, the most bytes of the address, and the most bytes of the body. `defaultLimits` is 16 KB, 100, 8,000 and 8 MB.

## Reading

```
pub fn readRequestHead(head: Bytes,
    limits: Limits = defaultLimits)
    : RequestHead | bad: Fault
pub fn readResponseHead(head: Bytes,
    limits: Limits = defaultLimits)
    : ResponseHead | bad: Fault
pub fn framing(r: RequestHead): Framing
    | bad: Fault
pub fn framing(r: ResponseHead,
    to: Method): Framing | bad: Fault

pub data Version =
  | Http10
  | Http11
pub data RequestHead = (
  method: Method, target: Str,
  version: Version, headers: Headers)
pub data ResponseHead = (
  version: Version, status: Int,
  headers: Headers)
pub data Framing =
  | NoBody
  | Sized(size: Int)
  | Chunked
  | UntilClose
```

- A head is the bytes up to the first empty line, with it.
- `framing` says where the body ends. An answer to `HEAD`, and the statuses below 200, 204 and 304, have none. An answer that names no length goes on until the connection closes.
- An answer may leave out the words after its status.

```
pub codata Inbox =
  .head(limit: Int): Bytes
      | end
      | net: NetError
      | bad: Fault
  .line(limit: Int): Bytes
      | net: NetError
      | bad: Fault
  .exactly(n: Int): Bytes
      | net: NetError
      | bad: Fault
  .upTo(max: Int): Bytes
      | end
      | net: NetError
  .rest(limit: Int): Bytes
      | net: NetError
      | bad: Fault
  .waiting(): Int

pub codata Body =
  .read(max: Int): Bytes
      | end
      | net: NetError
      | bad: Fault
  .ended(): Bool

pub fn inbox(c: PlainConn): Inbox
pub fn bodyOf(src: Inbox, f: Framing,
    limits: Limits = defaultLimits): Body
pub fn readBody(src: &Inbox, f: Framing,
    limits: Limits = defaultLimits): Bytes
    | net: NetError
    | bad: Fault
```

- An `Inbox` holds the bytes that came over a connection and were not used yet. It does not close the connection.
- `head` is `end` when the connection closed before a byte came.
- `waiting` is the number of bytes that came and were not taken. After the last message of a connection it must be 0.
- `bodyOf` gives a body of any of the four kinds piece by piece, and `ended` says whether it was read to its end. `readBody` reads it whole. The lines after the last chunk are read as headers and dropped.

```
// src/proxy/read.sndl
import std/http { * }
import std/http { Fault, framing, inbox,
  readBody, readRequestHead }
import std/net { NetError, PlainConn }

fn next(c: PlainConn): Bytes
    | end
    | net: NetError
    | bad: Fault =
  let src = inbox(c)
  let head = readRequestHead(
    src.head(16384))
  readBody(&src, framing(head))
```

## Writing

```
pub fn requestBytes(m: Method,
    target: Str, h: Headers, body: Bytes)
    : Bytes | bad: Fault
pub fn responseBytes(status: Int,
    h: Headers, body: Bytes): Bytes
pub fn chunk(data: Bytes): Bytes
pub let lastChunk: Bytes
```

- The caller puts `Host` and `Content-Length` among the headers.
- `requestBytes` is `bad` for a method that is no token, and for an address with a space, a control character or a byte outside ASCII.
- A body is written with its length, or in chunks: each piece as `chunk(data)`, then `lastChunk`. A chunk with no data is a bug, since it would end the body.

## Not decided

- Whether the extension of a chunk is allowed. It is read and dropped, up to 256 bytes in the line.
- Whether an empty line before a request is passed over, as RFC 9112 allows. It is refused.
