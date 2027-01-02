# Bodies in pieces

A `Request` and a `Response` hold their whole body, which is right for most calls. A body that is large, or that has no end yet, is written and read piece by piece. Nothing of it is kept in memory but the piece at hand.

## An answer that is read in pieces

```
pub resource codata Incoming =
  .status(): Int
  .headers(): Headers
  .read(max: PositiveInt): Bytes
      | end
      | net: NetError
  .reader(): Reader
  .close()

pub fn open(req: Request,
    redirects: NonNegInt = 10): Incoming
    | net: NetError
    needs Http
pub fn whole(a: Incoming,
    most: Int = bodyLimit): Response
    | net: NetError
```

```
// src/mirror/fetch.sndl
import std/fs { Fs, Path }
import std/http
import std/http { * }
import std/io { IoError, copy }
import std/net { NetError }
import std/net.uri { Uri }

fn save(from: Uri, to: Path)
    | net: NetError
    | io: IoError
    needs Http, Fs =
  use a = http.open(request(Get, from))
  if a.status() != 200 then
    exit net(Status(a.status()))
  use f = Fs.create(to)
  let _ = copy(a.reader(), f.writer())
```

- `open` sends a request with its whole body and gives the answer when its headers are there. Redirects are followed as `send` follows them.
- `read` gives at least one byte and at most `max`, and `end` after the last. `reader()` gives the same bytes to the functions of `std/io`.
- The body is as the service sent it. The client asks for no gzip here and unpacks nothing.
- No limit counts the bytes. The program reads as far as it wants.
- `close` gives the connection back to the client when the whole body was read, and closes it otherwise.
- `whole` reads the rest into a `Response`.

## A request that is written in pieces

```
@finish
pub resource codata Sending =
  .writer(): Writer
  .finish(): Incoming | net: NetError
  .close()

pub fn begin(req: Request,
    size: Option<Int> = None): Sending
    | net: NetError
    needs Http
pub fn done(s: Sending): Incoming
    | net: NetError
```

```
// src/backup/put.sndl
import std/http
import std/http { * }
import std/io { Reader }
import std/net { NetError }
import std/net.uri { Uri }

fn put(to: Uri, from: &Reader): Int
    | net: NetError
    needs Http =
  use s = http.begin(request(Put, to))
  loop
    let piece = from.read(65536)
      on end => break
      on io(_) => exit net(Closed)
    s.writer().write(piece)
      on io(_) => exit net(Closed)
  use a = s.done()
  a.status()
```

- `begin` sends the first line and the headers. With a `size` the body has exactly so many bytes. Without one it is sent in chunks.
- **A `Sending` must be finished.** `done` ends the body and waits for the answer. A function that forgets it does not compile, and neither does a `return` that leaves it.
- When an exit, a bug or a cancel leaves a `Sending`, the connection is broken off. The service sees that the body was cut, and never takes a half for the whole.
- `done` with fewer bytes than `size` is `net(Protocol(..))`. More bytes than `size` are a bug. So is a `size` below zero.
- A writer that is kept until after `done` writes no more: its `write` is `io(Closed)`.
- A body that `req` has is sent as the first piece.
- Such a request is sent once, on a connection of its own. No redirect is followed, and `patient` does not send it again.

## A provider with whole requests

`begin` is the second operation of `Http`. A provider that has whole requests only, as one of a test, gives `buffered` there.

```
pub fn buffered(req: Request,
    answer: keep (Request -> Response
      | net: NetError)): Sending
pub fn given(r: Response): Incoming
```

```
// tests/fake.sndl
import std/http
import std/http { * }

fn fake(): Http =
  .fetch(req, most) => ok("hello")
  .begin(req, size) =>
    http.buffered(req, r => ok("hello"))
```

- `buffered` keeps the pieces, and `answer` gets the request with its whole body.
- `given` makes an `Incoming` of an answer that is there already.
- A layer passes `begin` on as it passes `fetch`. `only` and `service` do.

## A server that reads and writes in pieces

```
pub codata Reply =
  .start(status: Int, headers: Headers,
      size: Option<Int> = None): Outgoing
      | net: NetError

@finish
pub resource codata Outgoing =
  .writer(): Writer
  .finish() | net: NetError
  .close()

pub fn done(o: Outgoing) | net: NetError
pub fn reply(to: Reply, r: Response)
    | net: NetError
pub fn servePieces<..E>(l: &Listener,
    handler: keep (
      (Request, Reader, Reply) -> ()
      | refuse: Response
      needs ..E),
    limits: ServerLimits
      = defaultServerLimits)
    | net: NetError
    needs Async, Clock, Log, ..E
```

```
// src/feed/main.sndl
import std/http
import std/http { * }
import std/http { Reply }
import std/io { Reader }

fn feed(req: Request, body: Reader,
        to: Reply) | refuse: Response =
  if req.target.path != "/feed" then
    exit refuse(response(404))
  use o = to.start(200, Headers.empty())
    on net(_) => exit refuse(response(500))
  for k in 0..100
    o.writer().write("line {k}\n".bytes)
      on io(_) => exit refuse(response(500))
  o.done() orelse ()
```

- The handler gets the request with an empty `body`, a reader of the body, and the way to answer.
- It answers once: with `start`, with `reply` for a whole answer, or by the exit `refuse`. A second `start` is a bug. A handler that ends with no answer, or has a bug before one, gives 500.
- With a `size` the answer carries `Content-Length`. Without one it is sent in chunks, and to a client of HTTP/1.0 until the connection closes.
- **An `Outgoing` must be finished** with `done`, as a `Sending`. After it, a writer that was kept is `io(Closed)`. When the handler leaves it by an exit or a bug, the connection is broken off, and the client sees that the body was cut. A `refuse` after `start` sends nothing more.
- `100 Continue` is sent when the handler first reads. A handler that refuses by the headers never gets the body.
- The size of a body is not limited. The handler counts, or reads through `io.limited`.
- Each read and each write may take `bodyTime`. The time for the headers is as in `serve`.
- A connection whose request was not read to its end is closed after the answer.
- Routes hold handlers of whole requests. A server with both kinds looks at the path first and answers the rest with `reply(to, app(req))`.

## Not decided

- The names `Incoming`, `Sending`, `Reply`, `Outgoing`, `begin`, `open`, `whole` and `servePieces`.
- Whether `Http` has two operations, or one that `fetch` is built on.
- Whether a request in pieces may take a kept connection. It takes a new one, since it cannot be sent again.
- Whether `open` should unpack gzip.
- Whether a route may hold a handler of pieces.
