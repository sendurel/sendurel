# tls

TLS 1.2 and 1.3 for a client or a server, and who trusts a certificate.

```
import std/tls
```

The names read with the prefix: `tls.client`, `tls.server`. `import std/tls { * }` brings the effect `Trust`. The package is built on rustls with the ciphers of aws-lc-rs, which `ext/sndltls` carries as a library. A program that uses it is native code, and carries the notices of that library.

A session holds the state of the protocol and no socket. The program carries the bytes between the session and the other end, over a socket, a pipe or a list in memory.

```
// src/app/main.sndl
import std/tls
import std/tls { * }
import std/tls { Session, TlsError }

fn hello(c: &Session, s: &Session)
    | tls: TlsError needs Trust =
  var more = true
  while more
    let x = c.take()
    let y = s.take()
    s.feed(x)
    c.feed(y)
    more = x.size + y.size > 0
```

## Sessions

```
pub fn client(host: Str,
    protocols: List<Str> = []): Session
    | tls: TlsError
pub fn server(own: &Identity,
    protocols: List<Str> = []): Session
    | tls: TlsError
pub data Identity =
  (chain: Str, key: Secret<Str>)
```

- A `Session` is a resource: hold it with `use`.
- `host` is the name that the certificate of the server must be for, or an address.
- `protocols` names what may be spoken inside, the dearest first, as `["h2", "http/1.1"]`. The two ends settle on the first that both have.
- An `Identity` has the certificates of a server as PEM text, its own first, and its private key as PEM text. The key is a `Secret` of `std/crypto`: it is not printed, and its text is wiped at its end.

```
let own = Identity(chainPem,
  crypto.secret(keyPem))
use s = tls.server(own)
  on tls(e) => bug("{e}")
```

```
pub resource codata Session =
  .feed(data: Bytes)
      | tls: TlsError needs Trust
  .take(): Bytes
  .write(data: Bytes): Int
      | tls: TlsError
  .read(most: Int = 16384): Bytes
      | tls: TlsError
      | closed
  .ended() | tls: TlsError
  .handshaking(): Bool
  .wantsRead(): Bool
  .wantsWrite(): Bool
  .protocol(): Str
  .version(): Str
  .peerChain(): List<Bytes>
  .shutdown()
  .close()
```

- `feed` takes what came from the other end, all of it. `take` gives what must go to the other end, and is empty when there is nothing.
- `write` takes the data of the program and gives how much of it was taken, 64 KB at most in one call. Before the check of the certificate and after `shutdown` it is the exit `tls`. `read` gives the data of the other end: an empty `Bytes` when none is there yet or the handshake still runs, and `closed` when the other end said that it is done.
- `ended` tells the session that the carrier below has ended. It is `tls` when the other end did not say that it was done, since somebody may have cut the data short.
- `shutdown` says to the other end that this one is done. `take` then has the message.
- `handshaking` holds until both ends agree on the keys. `wantsRead` and `wantsWrite` say what the session waits for.
- `protocol` is the one the ends settled on, or `""`. `version` is `"1.2"` or `"1.3"`. `peerChain` has the certificates of the other end as DER, its own first.

## Over a connection

```
pub fn over(c: PlainConn, host: Str,
    protocols: List<Str> = []): PlainConn
    | net: NetError needs Trust, Async
pub fn secure(
    protocols: List<Str> = []): Secure
    needs Trust, Async
pub fn accept(c: PlainConn, own: Prepared,
    within: Duration = 10.sec): PlainConn
    | net: NetError needs Async
pub fn listener(l: PlainListener,
    own: Prepared,
    within: Duration = 10.sec): PlainListener
    needs Async
```

- `over` speaks TLS as a client over a connection of `std/net`. The handshake runs and the certificate is checked before it gives the connection that carries the data of the program.
- `accept` is the server's side, for a connection that came in. It gives the connection at once, and the handshake runs at the first read or write, in the task that uses the connection. A slow client holds up nobody else. After `within` the read or write is `net(TimedOut)` and the connection is closed.
- `listener` gives each connection of a plain listener through `accept`.
- A connection through TLS is a plain value, as every `PlainConn`. One task may read while another writes, on any scheduler, and several may write: each write goes out whole. When one reads and one writes an accepted connection from the start, both wait for the one handshake.
- A task that reads never waits for one that writes, so two ends that both write much while both read do not wait for each other. `state` waits at no socket.
- After `close`, `read` and `write` are `net(Closed)` and `state` is `Gone`. `close` may be called twice.
- A failure of TLS is `net(Protocol(text))`. For a certificate the text begins with `certificate:` and names the doubt. The plain connection is closed then.
- `secure` gives TLS as a `Secure` of `std/net`. The client of `std/http` takes it for `https` unless it is given another. The trust is that of where `secure` is called, so a `Trust` given before `http.client()` is the one of its connections.

```
with Trust = tls.onlyRoots(roots)
with Http = http.client()
let r = get(uri("https://example.org/")
  orelse bug("an address"))
```

A server of `std/http` shows its certificate so:

```
// src/app/server.sndl
fn shown(own: Prepared): HttpServer
    needs Listen, Async =
  let below = Listen
  .serveAt(place) =>
    let l = below.open(place)
      on net(e) => exit net(e)
    tls.listener(l, own)
```

## A prepared identity

```
pub data Version = Tls12 | Tls13
pub opaque data Prepared
pub fn prepare(own: &Identity,
    protocols: List<Str> = [],
    only: Option<Version> = None): Prepared
    | tls: TlsError
pub fn server(own: Prepared): Session
    | tls: TlsError
pub fn forget(own: Prepared)
```

- `prepare` reads the certificates and the key once. The key then stays inside the library, and the `Identity` with its `Secret` may end.
- A `Prepared` is a plain value: a listener holds it, and every connection uses it.
- With `only`, the server speaks that version alone.
- `forget` frees the certificates and the key. Sessions made of it go on. A session or a connection asked of it later is refused, and a second `forget` does nothing. A program that serves until it ends needs no `forget`.

## Who is trusted

A client checks the certificate of the server when the handshake ends, before the session gives or takes any data. The check is the effect `Trust`.

```
pub effect Trust =
  .check(chain: List<Bytes>, host: Str)
      | untrusted: Distrust
pub data Distrust = (why: Doubt, text: Str)
pub data Doubt =
  | Expired
  | WrongName
  | UnknownIssuer
  | Withdrawn
  | OtherDoubt
```

- With no provider named, the system decides: `systemTrust()`. Windows and macOS are asked. On Linux the chain is checked against the list of the system.
- A chain that is not trusted ends `feed` with `tls(Certificate(why, text))`, and the session stays closed for data.

```
pub fn systemTrust(
    also: List<Cert> = []): Trust
pub fn onlyRoots(roots: List<Cert>): Trust
pub fn unchecked(): Trust
pub fn uncheckedFor(hosts: List<Str>,
    others: Trust = systemTrust()): Trust
```

- `systemTrust(also: [c])` trusts `c` beside the system's own. It is accepted when a chain ends in it, or when the server shows exactly this certificate. Its name and its dates still count. This is the way for a certificate that signed itself.
- macOS gives `OtherDoubt` where the others give `UnknownIssuer`: it says no more than that it does not trust the chain. It also refuses a server's certificate that holds for more than 825 days, under a certificate of `also` too.
- `onlyRoots` trusts the certificates named and nothing of the system.
- `unchecked()` accepts any certificate, with no chain, no name and no dates. The data is encrypted, but anybody in between can pretend to be the server.
- `uncheckedFor(hosts)` leaves the check out for the hosts named, and `others` checks the rest. With an empty list every host is checked.

```
let mine = tls.certificate(pem)
  on bad(t) => bug(t)
with Trust = tls.systemTrust(also: [mine])
use c = tls.client("nas.local")
  on tls(e) => bug("{e}")
```

A program may write its own provider, for a test or for a pinned key.

```
// src/app/trust.sndl
import std/tls { * }
import std/tls { Distrust, Doubt }

fn pinned(known: Bytes): Trust =
  .check(chain, host) =>
    if chain[0] != known then
      exit untrusted(Distrust(OtherDoubt,
        "not the pinned one"))
```

## Certificates

```
pub data Cert = (der: Bytes)
pub fn certificates(pem: Str): List<Cert>
    | bad: Str
pub fn certificate(pem: Str): Cert
    | bad: Str
pub fn parts(): Str
```

- `certificates` gives every certificate of a PEM text, in order, and `certificate` the first.
- `parts` names the parts of the carried library with their versions, a line each.

## Errors

```
pub open data TlsError =
  | Certificate(why: Doubt, text: Str)
  | Tls(text: Str)
```

After a `tls` exit of `feed` or `ended` the session is over: `read` gives what had arrived before and then the exit `tls`, and `feed` and `write` are the exit `tls`. `take` may still hold a last message for the other end.

When the certificate is not trusted, that last message says that this end is done.

## What is not here

- A ready server for `std/http`: a program writes the few lines above.
- Certificates of clients.
- On macOS a fault inside the library ends the program, since the tables for unwinding are not linked.
