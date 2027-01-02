# Files

Two handlers answer with files: `files` with those of a folder, and `embedded` with files that are part of the program.

```
// src/app/main.sndl
import std/http
import std/http { * }
import std/http { embedded, router }
import std/net
import std/net { * }

let site = embedDir("data/site")

fn time(r: Request): Response = ok("now")

fn main(args: List<Str>): U8 =
  with Listen = net.incoming()
  with HttpServer = http.server()
  use l = http.listen(8080) orelse return 1
  let table = router([get("/api/time", time)],
    otherwise: Some(embedded(site)))
  http.serve(l, table) orelse return 1
  0
```

```
pub fn files(dir: Path,
    index: Str = "index.html",
    maxAge: Option<Duration> = None)
    : (keep (Request -> Response
      | refuse: Response
      needs Fs))
pub fn embedded(content: Map<Str, Bytes>,
    index: Str = "index.html",
    maxAge: Option<Duration> = None)
    : (keep (Request -> Response
      | refuse: Response))
pub fn contentType(name: Str): Str
```

- **The path of a request names the file.** `/css/site.css` is the file `css/site.css` of the folder, or the key `css/site.css` of the map that `embedDir` gives.
- **A folder gives its `index`.** `/` and `/docs/` give `index.html` there. A folder has no listing.
- A folder asked without the slash at its end, `/docs`, is answered 301 to `docs/`, so the links of its page lead to the right place. A file asked with a slash, `/a.txt/`, is 404.
- Only `GET` and `HEAD` are answered. Another method is 405 with `Allow`.
- What is not found is 404, through the exit `refuse`.
- `maxAge` writes `Cache-Control: max-age=`, in seconds.
- `router(routes, otherwise: Some(handler))` gives a path that no route fits to the handler, so a table and a folder share a server.
- A server with `files` provides `Fs`: `with Fs = fs.hostFs`.

## Nothing outside the folder

- `files` reads through `fs.rooted(dir)`. A `..` and a link that lead out of `dir` are refused there, whatever the path says. A link that stays inside is followed.
- `.` and `..` parts of a path are dropped before that, also as `%2e`.
- A part that starts with a dot is 404, so `.env` and `.git` are not served. `files` also looks at the real name of the file, with links followed: a link to a file or a folder under `.git` is 404, and so is a short name of Windows such as `ENV~1` for `.env`.
- On Windows, `files` answers 404 to a part with a colon. `a.txt:Zone.Identifier` and `a.txt::$DATA` name streams of a file there. On other systems a colon is a letter of a name.
- A part that ends with a dot or a space is 404. Windows drops both at the end of a name, so `a.txt.` would name `a.txt`.
- A part that holds a `/`, a `\` or a zero byte after decoding is 404, and so is an empty part in the middle.

## What an answer has

| Header | Value |
| --- | --- |
| `Content-Type` | by the ending of the name, with `charset=utf-8` for texts; `application/octet-stream` for an ending that is not known |
| `X-Content-Type-Options` | `nosniff`, so a browser does not guess another type |
| `ETag` | `files`: from the size and the time of the file. `embedded`: from a hash of the content, made once |
| `Last-Modified` | `files` only |
| `Accept-Ranges` | `bytes` |

`contentType` gives the type for a name. It knows about 30 endings of the web: pages, styles, scripts, JSON, images, fonts, sound and video.

**A client that has the file** gets 304 with no body: when `If-None-Match` names the tag, or, without that header, when `If-Modified-Since` is the text of `Last-Modified` that the server gave.

**A part of a file.** `Range: bytes=0-99`, `bytes=100-` and `bytes=-100` give 206 with `Content-Range`. A range that starts after the end gives 416. With `If-Range`, the part is cut only when the tag or the time is still the same. Several ranges in one request, and a range that cannot be read, give the whole file, which RFC 9110 allows.

## Not decided

- The names `files`, `embedded` and `otherwise`.
- A file is read whole for each request. Sending it in pieces waits for a route with a handler of pieces.
- Files packed beforehand (`site.css.gz`), a listing of a folder, and more types.
