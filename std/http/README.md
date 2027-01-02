# http

HTTP/1.1 and HTTP/2 without TLS: a client and a server, routes and layers, and the headers, requests and answers they carry.

```
// src/app/main.sndl
import std/http
import std/http { * }
import std/net
import std/net { * }
import std/net.uri { * }

fn main() =
  with Connect = net.outgoing()
  with Http = http.client()
  let u = uri("http://example.org/")
    orelse return
  let r = get(u) orelse return
  print("{r.status} {r.body.size}")
```

| Page | What it holds |
| --- | --- |
| [The client](docs/client.md) | `Http`, `get`, `send`, redirects, `client` and its pool, the proxy, the layers `only`, `service` and `patient` |
| [Bodies in pieces](docs/pieces.md) | `open`, `begin` and `done` for a client, `servePieces` and `Reply` for a server |
| [The server](docs/server.md) | `HttpServer`, `listen`, `serve` and its limits, routes, layers, `loopback` |
| [Cookies](docs/cookies.md) | `cookie` and `cookies` of a request, `Cookie` and `withCookie` for an answer, with safe attributes |
| [Files](docs/files.md) | `files` for a folder and `embedded` for the files of the program: types, `ETag`, ranges, and nothing outside the folder |
| [Packed answers](docs/gzip.md) | `packed`, a layer that packs answers with gzip, and why no server packs without it |
| [Messages as bytes](docs/wire.md) | `Request`, `Response`, `Method`, and how HTTP/1.1 is read and written |
| [Headers](docs/headers.md) | `Headers`: names and values that are safe to send |
| [HTTP/2](docs/http2.md) | the coding of headers of HTTP/2, `std/http.hpack`, and its frames and a connection with streams, `std/http.h2`; the server speaks it to a client that starts with HTTP/2, and the client when it is told to |

## Two rights

```
pub effect Http =
  .fetch(req: Request,
         most: Int = bodyLimit): Response
      | net: NetError
  .begin(req: Request,
         size: Option<Int> = None): Sending
      | net: NetError
pub effect HttpServer =
  .serveAt(at: Place): PlainListener
      | net: NetError
```

- A function that calls a web service needs `Http`. It can open no socket and serve nobody.
- A function that serves needs `HttpServer`. It can call nobody.
- `main` gives each right from the one below it: `http.client()` needs `Connect`, and `http.server()` needs `Listen`.
- A right is narrowed by a layer, a provider that wraps the one in scope: `http.only(hosts)` lets requests through to some hosts only.

## What is not there yet

- **`https`.** The client takes the way to make a connection safe as a value, `secure`. Until `std/tls` provides it, an address with `https` is `net(Unsupported)`.
- **HTTP/2 over TLS,** WebSocket and server-sent events.
- **The proxy that Windows and macOS are set to.** The client reads the variables of the environment.
- **A route with a handler of pieces,** and gzip for an answer that is read in pieces.
- **Signed cookies,** and the layer for CORS.
- A server does not cancel a handler when its client of HTTP/1.1 leaves.

## Text from outside

Both ends read bytes that a stranger may have written.

- **A message is read strictly.** What two programs could read in two ways is refused, since that is how a request is smuggled past the first of them: two lengths, a length with `chunked`, a line that ends in another way than CR LF, a space before a colon. [Messages as bytes](docs/wire.md) has the list.
- **Nothing from outside can start a header.** A name and a value are checked when they go into `Headers`, and the first line is written from a `Uri` and a method that is checked.
- **Everything has a limit:** the headers, their number, the address, the body, the body after it is unpacked, the time of a request, and the connections at a time.
- A message that is refused is an answer with its status on a server, and `net(Protocol(..))` in a client. No bytes are a `bug`.

`scripts/compare.py` gives damaged requests to this package and to three other readers, and counts where two of them find a different end of one request. `scripts/interop.sh` tries the client and the server with other programs.

## Prelude

`Headers`, `headers`, `Method`, `Request`, `Response`, `Http`, `HttpServer`, `request`, `response`, `send`, `get`, `post`, `put`, `delete`, `ok`. Every other name is imported by its name, or read with the prefix: `http.client`.
