# The server

Answering web requests: the right `HttpServer`, a server over a listener, routes and layers.

```
// src/app/main.sndl
import std/http
import std/http { * }
import std/net
import std/net { * }

fn page(req: Request): Response =
  ok("hello from {req.target.path}")

fn main() =
  with Listen = net.incoming()
  with HttpServer = http.server()
  use l = http.listen(8080) orelse return
  http.serve(l, page) orelse ()
```

## Listening and serving

```
pub fn server(): HttpServer needs Listen
pub fn listen(port: PortNumber,
    at: Ip = net.loopback): Listener
    | net: NetError needs HttpServer
pub fn listen(at: Place): Listener
    | net: NetError needs HttpServer
pub fn serve<..E>(l: &Listener,
    handler: keep (Request -> Response
      | refuse: Response
      needs ..E),
    limits: ServerLimits
      = defaultServerLimits)
    | net: NetError
    needs Async, Clock, Log, ..E
```

- **`listen(port)` is for this machine only,** at `127.0.0.1`. A server for others names the address: `http.listen(80, at: net.anyV4)`. Port 0 gives a free one, which `l.at()` tells.
- **`serve` takes a listener,** so a test or a second service can wait until the port is open.
- **A handler is a function** from a request to an answer. It may take the exit `refuse` with an answer, to leave early.
- Each connection has a task of its own, and its requests are answered one after another.
- **A `bug` in a handler** is answered 500 and logged, and the server goes on.
- `serve` ends when it is canceled or the listener fails. The open connections are canceled then.
- **What can be no request is answered 400 at once:** a line that ends with a line feed alone, and a control byte before the empty line, as the start of TLS has. The server does not wait for the rest.

**What the server writes itself.** `Date`, unless the handler wrote one, `Content-Length`, and `Connection: close` on the last answer of a connection. An answer that the server gives for a request it refuses has no `Date`. A `Content-Length`, `Transfer-Encoding` or `Connection` of the handler's answer is left out, but `Connection: close` there ends the connection. The answer to `HEAD` has the length and no body. A status outside 200 to 599 becomes 500.

## Limits

```
pub data ServerLimits = (
  message: Limits,
  headTime: Duration,
  bodyTime: Duration,
  most: Int,
  second: H2Limits = H2Limits())
pub let defaultServerLimits: ServerLimits
```

| Limit | Default | Over it |
| --- | --- | --- |
| The first line and the headers | 16 KB | 431 |
| The number of headers | 100 | 431 |
| The address | 8,000 bytes | 414 |
| The body | 8 MB | 413 |
| The time until the headers are there | 30 seconds | 408 |
| The time for the body, and for the client to read the answer | 60 seconds | 408 |
| Connections at a time | 1,024 | the next one waits |

- `Limits` is on [Messages as bytes](wire.md).
- The time for the headers counts from the end of the answer before, so it is also how long a kept connection may wait.
- A request that is refused is answered with its status, and the connection is closed. The handler never sees it.
- With `Expect: 100-continue`, a body that is too large is refused before it is sent.

## HTTP/2

A client that starts with HTTP/2 on a connection without TLS is answered in HTTP/2. The server knows it by the first bytes, which RFC 9113 gives such a client. Every other client is answered in HTTP/1.1. A handler does not change.

- Each stream is a request, with a task of its own. So the requests of one connection are answered at the same time, at most `second.streams` of them.
- The request is as in HTTP/1.1: the method, the whole address from `:scheme`, `:authority` and `:path`, and the headers. `Host` is there, with the value of `:authority`. Several `cookie` fields are one `Cookie`.
- The names of the answer's headers are written in small letters. The headers of one connection of HTTP/1.1 are left out: `Connection`, `Keep-Alive`, `Proxy-Connection`, `Transfer-Encoding`, `Upgrade`.
- **A handler is canceled when the client resets its stream,** or the connection ends. So a client that opens streams and resets them at once gets no work done for answers that nobody reads. A stream counts against `second.streams` until its handler has ended.
- The limits of `message` hold as they do for HTTP/1.1, with the same statuses. `bodyTime` is the time for a body. A connection without a stream for `headTime` is closed, also when the client sends other frames meanwhile, as a `PING`.
- **One connection may hold many bodies.** `serve` keeps the whole body of each request, so a connection holds up to `second.streams` times `message.body`: 800 MB with the numbers of the start, where a connection of HTTP/1.1 holds 8 MB. A server for clients that are not trusted sets one of the two lower.
- `second` has the limits of the connection. They are on [HTTP/2](http2.md).

A request that is not in the form of RFC 9113, section 8, resets its stream with `PROTOCOL_ERROR`, and the handler never sees it:

- a name with a capital letter, or with a byte that a name may not have;
- a value with a space at an end, a line break or a zero byte;
- a pseudo-header that is unknown, comes twice, or comes after a header;
- no `:method`, `:scheme` or `:path`, or an empty `:path`;
- `connection`, `keep-alive`, `proxy-connection`, `transfer-encoding` or `upgrade`, and a `te` other than `trailers`;
- a `host` that differs from `:authority`;
- a body with more or fewer bytes than `content-length` says;
- a pseudo-header in the header list after the body.

`CONNECT` is answered 501. A scheme other than `http` and `https` is answered 400, and so is a request without `:authority` and `host`.

HTTP/2 over TLS is not built.

## The address of a request

```
pub fn address(head: RequestHead): Uri
    | bad: Fault
```

`req.target` is a whole address. The first line names a path, which is joined to the one `Host` of the request, or a whole address with `http` or `https`, or `*` for `OPTIONS`. Refused with 400: no `Host` in HTTP/1.1, a second `Host`, a `Host` that is no host, a fragment, and a user in the address. `serve` calls `address` for each request.

## Routes

```
// src/app/notes.sndl
import std/http
import std/http { * }
import std/http { Route, intArg }

fn show(r: Request): Response
    | refuse: Response =
  ok("note {r.intArg("id")}")

fn add(r: Request): Response =
  response(201)

fn notes(): List<Route<>> = [
  get("/notes/:id", show),
  post("/notes", add)]
```

A route is plain data, and a table is a list. `http.serve(l, http.router(notes()))` serves it.

The brackets of `Route` hold what the handlers need. `Route<>` is for handlers that need nothing. A handler that needs an effect gives a `Route<needs Db>`:

```
fn front(req: Request): Response needs Db =
  ok("{visits()} visits")

fn pages(): List<Route<needs Db>> = [
  get("/", front)]
```

```
pub fn route<..E>(m: Method, pattern: Str,
    handler: keep (Request -> Response
      | refuse: Response
      needs ..E)): Route<..E>
pub fn router<..E>(
    routes: List<Route<..E>>,
    headAsGet: Bool = true,
    plainPath: Bool = true,
    otherwise: Option<keep (Request
      -> Response | refuse: Response
      needs ..E)> = None)
    : (keep (Request -> Response
      | refuse: Response
      needs ..E))
pub fn under<..E>(
    routes: List<Route<..E>>,
    prefix: Str): List<Route<..E>>
pub fn arg(r: Request, name: Str): Str
pub fn intArg(r: Request, name: Str): Int
    | refuse: Response
```

`get`, `post`, `put` and `delete` with a pattern are `route` with that method.

- **A pattern** is a path from the root. A part that starts with a colon is a name, and stands for any one part of a path. `r.arg("id")` gives it, decoded, and `r.intArg("id")` as a number, or refuses with 400.
- **The most special route wins,** whatever the order: a text wins over a name, from the left. So `/notes/latest` goes before `/notes/:id`.
- Two routes with one method that fit the same paths are a `bug` when `router` is called.
- A path that only routes of other methods fit is answered 405, with `Allow`. A path that none fits is answered 404.
- `HEAD` goes to the route of `GET` when it has none of its own. With `headAsGet: false` it does not, and is answered 405.
- With `otherwise: Some(handler)`, a path that no route fits goes to that handler in place of the 404. [Files](files.md) uses it.
- The parts are those of the normal path, so `/a/../notes/7` is `/notes/7`. With `plainPath: false`, a path with a `.` or `..` part, written or as `%2e`, fits no route and is answered 404. A part may hold a `/` after it is decoded: check it before it becomes part of a file's path.
- `routes.under("/api")` puts a table under a path.

**Handlers that need an effect.** The type of the table names it after `needs`: `Route<needs Db>` for an effect `Db` of the program, and `Route<>` for none.

```
// src/notes.sndl
fn stored(r: Request): Response
    needs Db =
  ok(Db.note(r.arg("id")))

fn notes(): List<Route<needs Db>> = [
  get("/notes/:id", stored)]
```

## Layers

A layer is a function from a handler to a handler.

```
pub fn within<..E, ..F>(
    routes: List<Route<..E>>,
    layer: (keep (Request -> Response
        | refuse: Response
        needs ..E))
      -> (keep (Request -> Response
        | refuse: Response
        needs ..F)))
    : List<Route<..F>>
pub fn logged<..E>(
    inner: keep (Request -> Response
      | refuse: Response
      needs ..E))
    : (keep (Request -> Response
      | refuse: Response
      needs Log, ..E))
pub fn limited<..E>(limit: Duration,
    inner: keep (Request -> Response
      | refuse: Response
      needs ..E))
    : (keep (Request -> Response
      | refuse: Response
      needs Async, ..E))
```

- `routes.within(layer)` puts each handler of a table inside a layer. The order is the order of the calls: the layer put on last sees a request first.
- `logged` logs a line for each request: the method, the path and the status. The query is left out, since it may hold a secret.
- `limited` gives a handler a limit on its time. When it passes, the handler is canceled and the answer is 503.

```
// src/app/own.sndl
import std/http
import std/http { * }
import std/http { Route, under, within }

fn signedIn(inner: keep (Request -> Response
      | refuse: Response))
    : (keep (Request -> Response
      | refuse: Response)) =
  req =>
    if not req.headers.has("Authorization")
    then exit refuse(response(401))
    inner(req)

fn all(open: List<Route<>>,
        own: List<Route<>>): List<Route<>> =
  open + own.within(signedIn).under("/me")
```

## Both ends in memory

```
pub codata Loopback =
  .http: Http
  .server: HttpServer
pub fn loopback(): Loopback
    needs Async, Clock
```

`http.loopback()` gives the two rights over a network in memory, for a test. A server listens there as on a real one, and the client reaches every port at `localhost`. It runs on the interpreter and under `deterministic`.

## Not decided

- The form of a name in a pattern. `:id` is used, since braces in a text put a value in.
- Whether a layer may give a handler an effect that the route then needs not name.
- The numbers of the limits.
- Whether `serve` may need `Clock`. It needs it to count the frames of a client of HTTP/2 by the second.
- The names `headAsGet` and `plainPath` of `router`, and whether a path with dots should rather be matched as it is written.
