# Packed answers

`packed` is a layer that packs the body of an answer with gzip. No server packs unless the program puts the layer on.

```
// src/app/main.sndl
import std/http
import std/http { * }
import std/http { embedded, packed }
import std/net
import std/net { * }

let site = embedDir("data/site")

fn main(args: List<Str>): U8 =
  with Listen = net.incoming()
  with HttpServer = http.server()
  use l = http.listen(8080) orelse return 1
  http.serve(l, packed(embedded(site)))
    orelse return 1
  0
```

```
pub fn packed<..E>(
    inner: keep (Request -> Response
      | refuse: Response needs ..E),
    least: Int = 1024)
    : (keep (Request -> Response
      | refuse: Response needs ..E))
```

**An answer is packed when all of this holds:**

- The request has `Accept-Encoding` with `gzip`, and not with `q=0`.
- The status is 200.
- The body has at least `least` bytes, and the packed body is smaller.
- The answer has no `Content-Encoding`.
- The type is a text (`text/...`), JSON, XML or JavaScript, or ends in `+json` or `+xml`.

**What changes in a packed answer:**

- `Content-Encoding: gzip` is set.
- A strong `ETag` becomes a weak one, `W/"..."`, since the bytes are others. A client that sends it back still gets 304 from `files` and `embedded`.
- `Accept-Ranges` is taken away.

Every answer that the layer could pack has `Vary: Accept-Encoding`, packed or not, so a cache keeps the two apart.

`within` puts the layer on a part of a table:

```
let pages = within(pageRoutes(),
  h => packed(h))
```

## Why it is off

A packed body is shorter when a text in it repeats. An answer that holds a secret, and beside it a text that the client chose, is shorter when the text guesses a part of the secret. Someone who can make a browser send requests and can see the lengths of the answers finds the secret byte by byte. The attack is named BREACH, and TLS does not stop it.

So an answer with a token against forged requests and an echo of the query should stay out of the layer. Files and answers without secrets are safe to pack.

## Not decided

- The name `packed`.
- Whether the layer should leave out an answer with `Set-Cookie`, or take a filter.
- Other codings (Brotli, Zstandard), a level, and packing in pieces.
- The body is packed at each request. Nothing keeps a packed file.
