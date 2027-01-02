# The client

Calling web services: the right `Http`, the functions of a program that has it, and the client that provides it.

```
// src/app/main.sndl
import std/http
import std/http { * }
import std/net
import std/net { * }
import std/net.uri { * }

fn title(u: Uri): Str | net: NetError
    needs Http =
  let r = get(u)
  if r.status == 404 then return "none"
  r.ok().body.decodeLossy

fn main() =
  with Connect = net.outgoing()
  with Http = http.client()
  let u = uri("http://example.org/")
    orelse return
  print(title(u) orelse "no answer")
```

## An answer is an answer

```
pub fn get(to: Uri): Response
    | net: NetError needs Http
pub fn post(to: Uri, body: Bytes,
    type: Str = "application/octet-stream")
    : Response
    | net: NetError | bad: ParseError
    needs Http
pub fn put(to: Uri, body: Bytes,
    type: Str = "application/octet-stream")
    : Response
    | net: NetError | bad: ParseError
    needs Http
pub fn delete(to: Uri): Response
    | net: NetError needs Http
pub fn ok(r: Response): Response
    | net: NetError
```

- A call takes `net` when no answer came. A 404 is a `Response`.
- `r.ok()` gives the answer when its status is from 200 to 299, and takes `net(Status(code))` for any other.
- `bad` of `post` and `put` is a `type` that may not go into a header.
- `timeout` is the only limit on time: `timeout(5.sec) { get(u) }`. A cancel in the middle of a request closes its connection.

## Sending a request

```
pub fn send(req: Request,
            most: Int = bodyLimit,
            redirects: NonNegInt = 10)
    : Response
    | net: NetError needs Http
pub let bodyLimit: Int   // 32 MB
```

`send` sends any request and follows the redirects of its answers. `get`, `post`, `put` and `delete` call it.

- `most` is the largest body of an answer, in bytes after it is unpacked. A larger one is `net(Protocol(..))`.
- `redirects` is how many redirects are followed. One more is `net(Protocol(..))`. With 0 the redirect itself is the answer.

**A redirect** is an answer 301, 302, 303, 307 or 308 with `Location`.

- A step from `https` to `http` is refused, and so is a step to any other scheme.
- A step to another scheme, host or port loses the headers `Authorization`, `Cookie` and `Proxy-Authorization`, and the user and password of the address.
- After 303, and after 301 and 302 for a `POST`, the next request is a `GET` with no body. 307 and 308 keep the method and the body.
- Each step is a `fetch` of its own, so a layer sees every address that is asked.

## The client

```
pub fn client(
    idle: Duration = 60.sec,
    life: Duration = 5.minutes,
    perHost: PositiveInt = 32,
    inAll: PositiveInt = 100,
    proxy: Proxy = Found,
    through: Option<Place> = None,
    secure: Secure = noSecure(),
    limits: Limits = defaultLimits,
    second: Second = noSecond())
    : resource Http
    needs Connect, Clock, Env
```

It is one provider, made in `main`. Its `with` closes the connections that wait.

- **It keeps connections** for each scheme, host and port, and the requests of all tasks share them. At most `perHost` wait for one host, and at most `inAll` for all hosts: beyond that, the one that waited longest is closed.
- **`idle` and `life` end a connection.** One that waited longer than `idle`, or was opened longer ago than `life`, is closed. So a changed address of a host is seen.
- A connection goes back to the pool only when its answer was read to the end and nothing came after it.
- **A kept connection is looked at before it is used.** One that the server closed meanwhile, or that has bytes which no request asked for, is closed, and the request takes another.
- **`through`** sends every connection to one place, as a socket file. The host of an address then fills the header `Host` only.
- **`limits`** is the most that the first line and the headers of an answer may have.
- **`secure`** makes a connection safe for `https`. `noSecure()` refuses, with `net(Unsupported)`.

**What it writes itself.** `Host`, `Content-Length`, `Accept-Encoding: gzip` and `User-Agent: sendurel`, the last two unless the request names its own. A `Host`, `Content-Length`, `Transfer-Encoding` or `Connection` of the request is left out. The user and password of an address go as `Authorization: Basic`, unless the request has that header.

**gzip.** An answer that comes packed because the client asked is unpacked, and `most` counts the unpacked bytes. A request that names `Accept-Encoding` itself gets the bytes as they came.

**A request is sent once.** Only when a kept connection turns out to be closed in the moment of the request is it sent again, on a new one: always when its first line and headers did not go out whole, and after that only for the methods that are safe to repeat, when no byte of an answer came.

**An answer is read though the request could not be written whole.** A server that refuses a large body says so and closes, and the program gets that answer.

**Names are looked up by `Connect`.** To keep a server that fetches what its users name away from private addresses, narrow the right below: `net.outgoing(to: ranges)` checks each address after the name was looked up.

## HTTP/2

```
// src/main.sndl
with Http = http.client(
  second: http.priorKnowledge())
```

```
pub fn noSecond(): Second

pub fn priorKnowledge(
    limits: H2Limits = H2Limits())
    : Second
    needs Async, Clock, Connect
```

A client takes the way it speaks HTTP/2 as a value, `second`. `noSecond()` speaks none, and a program that hands in no other carries no code of HTTP/2. The client closes the value with its own connections.

With `priorKnowledge()`, the client speaks HTTP/2 to every address with `http`, without asking first. It is for servers that are known to speak it, as one behind a proxy of the same system, and for tests. A server that speaks only HTTP/1.1 answers such a client with an error. The program does not change: `get`, `send`, `open` and `begin` are the same.

- **One connection for a host.** All requests to one scheme, host and port are streams of one connection, at the same time. `perHost` and `inAll` do not count it.
- **No task reads the connection.** A request that waits for its answer reads, also for the others. So a client that asks nothing reads nothing.
- **`idle` and `life`** are as above. A connection that is too old takes no new request, and is closed when its last answer has ended.
- **A server that leaves.** After its `GOAWAY` the next request opens a new connection. A request that the server says it did not start is sent again, up to three times, whatever its method.
- **A server that allows no more streams.** The request waits until another has ended.
- **A request that is canceled** resets its stream. The others go on.
- **What it writes.** The first line goes as `:method`, `:scheme`, `:authority` and `:path`, and the names of the headers in small letters. `authorization`, `proxy-authorization`, `cookie` and `set-cookie` never enter the table of the header coding.
- **What it refuses**, with `net(Protocol(..))` and a reset of the stream: an answer without `:status`, with another pseudo-header, with a header of a connection, with a name in capitals, or with a body that is not as long as its `content-length`.
- An answer with a status below 200 is passed over, as in HTTP/1.1.
- **`limits`** of `priorKnowledge` are those of a connection, as in [HTTP/2](http2.md).
- A request through a proxy, and one to an address with `https`, use HTTP/1.1.

## The proxy

```
pub data Proxy =
  | Found
  | Direct
  | Via(at: Uri)
```

- **`Found`** reads the variables `http_proxy`, `https_proxy`, `all_proxy` and `no_proxy` when the client is made, and the same in capitals. A program needs no `Env` of its own for it.
- **`Direct`** uses none, and **`Via(u)`** uses the one named, for every host.
- A request for `http` goes to the proxy with its whole address. One for `https` asks the proxy for a way through, with `CONNECT`, and TLS runs inside it.
- The user and password of the proxy's address go as `Proxy-Authorization: Basic`.
- `no_proxy` is a list with commas: `*`, a name, which also stands for the hosts under it, an address, or a range as `10.0.0.0/8`, each with or without a port.
- `HTTP_PROXY` in capitals is not read when `REQUEST_METHOD` is set: a CGI program gets the header `Proxy` of its caller under that name.
- A proxy with another scheme than `http`, as `socks5`, is not supported. A request that would go through it is `net(Protocol(..))`, and never goes out directly.

## Layers

A layer is a provider of `Http` that wraps the one in scope. The order of the lines is their order: the last one sees a request first.

```
pub fn only(hosts: List<Str>): Http
    needs Http
pub fn service(base: Uri,
    headers: Headers = Headers.empty())
    : Http needs Http
pub fn patient(times: PositiveInt = 3)
    : Http needs Http, Async, Random
pub fn once(r: Request): Request
    needs Uuids
```

**`only`** lets requests through to some hosts, and answers any other with `net(Denied)`, the step of a redirect too. A name stands for that host alone, without its case. `.example.org` stands for every host under `example.org`.

**`service`** is a client for one service. An address that is not whole is joined to `base`. `headers` go with each request to the scheme, host and port of `base`, and with no other, so a token stays with its service when an answer redirects elsewhere.

```
// src/app/github.sndl
import std/http
import std/http { * }
import std/net { NetError }
import std/net.uri { * }

pub effect GitHub =
  .issue(n: Int): Str | net: NetError

pub fn gitHub(base: Uri, token: Headers)
    : GitHub needs Http =
  let api = http.service(base, token)
  .issue(n) =>
    let u = uri("issues/{n}")
      orelse exit net(Denied)
    let r = api.fetch(request(Get, u))
    r.ok().body.decodeLossy
```

**`patient`** sends a request again, up to `times` in all.

| What happened | Sent again |
| --- | --- |
| No connection was made | every method |
| The answer 429 | every method |
| Sent, and no answer came | safe methods |
| The answer 408, 502, 503 or 504 | safe methods |
| Anything else | never |

- The safe methods are `GET`, `HEAD`, `PUT`, `DELETE` and `OPTIONS`, and any request with the header `Idempotency-Key`. `req.once()` sets one, the same for each try.
- It waits before each further try: what `Retry-After` asks in seconds, or else 200 ms that double up to 5 seconds, half of it random. When `Retry-After` asks for more than 30 seconds, the answer comes back at once.
- After the last try an answer is an answer, as without the layer.
- All requests of the layer share a store of further tries. While a service fails for long, the store runs dry and each request is sent once.

## Not decided

- Whether `client` shows `Env` in what it needs, or reads the variables in another way.
- The numbers: 60 seconds, 5 minutes, 32 connections, 32 MB, 10 redirects, and those of `patient`.
- Whether `perHost` should also limit the connections that are in use.
- The names `Second`, `noSecond` and `priorKnowledge`, and whether prior knowledge is for all hosts or a list of hosts.
- Whether the value that makes `https` also brings HTTP/2, so that a client with TLS speaks it by default.
- Whether a client has more than one connection of HTTP/2 to a host whose limit of streams is reached.
