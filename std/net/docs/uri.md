# net.uri

A URI by RFC 3986: reading it strictly, its parts, and new ones out of others.

```
import std/net.uri { * }

let u = uri("https://a.org/x/y?q=a+b#c")
u.host          // a.org
u.path          // /x/y
u.params        // [("q", "a b")]
u.join(uri("../z"))
                // https://a.org/z
```

## Reading

```
pub opaque data Uri

pub fn uri(text: Str): Uri
    | bad: ParseError
```

- **`uri` repairs nothing.** A space, a `\`, a control character, a letter outside ASCII, and a `%` without two hex digits are `bad`. A browser takes some texts that are `bad` here.
- A port over 65535 is `bad`, and so is an address in brackets that is not IPv6.
- A text with no scheme is a relative reference, as `/a?b=c`. So is `example.org/a`, which is a path. The empty text is one too.
- A `Uri` keeps its text: `Show` gives back what was read, and `Codec` writes it.
- `==` compares the text. It is also a key of a `Map` and has an order.

## The parts

```
pub fn scheme(u: Uri): Str | none
pub fn userInfo(u: Uri): Str | none
pub fn host(u: Uri): Str | none
pub fn port(u: Uri): Int | none
pub fn path(u: Uri): Str
pub fn query(u: Uri): Str | none
pub fn fragment(u: Uri): Str | none
```

Each gives the text as it was written, still percent encoded. A part that is not there is `none`, and one that is there may be empty: `file:///a` has the host `""`.

`host` gives an IPv6 address without its brackets.

These give the parts ready to use:

```
pub fn server(u: Uri,
              port: Option<Int> = None)
    : ip.Host | bad: ParseError
pub fn segments(u: Uri): List<Str>
    | bad: ParseError
pub fn params(u: Uri): List<(Str, Str)>
    | bad: ParseError
```

- **`server` is the host to connect to,** with the port. The argument is the port for a URI that names none. RFC 3986 allows hosts that no connection should use, as `http://127.1/` and `http://a%00.org/`. They are `bad` here, by the rules of `host` in [net.ip](ip.md).
- **`segments` decodes the parts of the path.** `/a/b%2Fc` gives `["a", "b/c"]`. For a path that starts with `/`, it first takes out `.` and `..`, also when they are written as `%2e%2e`.
- A segment may hold a `/` or a zero byte after it is decoded. So a program does not put segments together to a path of a file. `fs.rooted` of `std/fs` keeps such a path inside a folder.
- `params` reads the query as a form writes it. A `+` is a space, the order is kept, and a name may come twice.
- `segments` and `params` are `bad` when the decoded bytes are not UTF-8.

## New ones

```
pub fn join(base: Uri, to: Uri): Uri
pub fn normal(u: Uri): Uri
pub fn withPath(u: Uri, path: Str): Uri
    | bad: ParseError
pub fn withQuery(u: Uri, query: Str): Uri
    | bad: ParseError
pub fn withParams(u: Uri,
                  pairs: List<(Str, Str)>)
    : Uri
pub fn withFragment(u: Uri, fragment: Str)
    : Uri | bad: ParseError
```

- **`join`** gives the place that a reference names inside a document, by section 5 of the RFC. A base without a scheme is a `bug`.
- **`normal`** gives one spelling for texts that name one place, by section 6.2.2. The scheme and the host become small, `%41` becomes `A`, and `.` and `..` leave a path that starts with `/`. The rules of one scheme are not applied, so port 80 of `http` stays.
- **`withParams` encodes the names and the values itself,** so any text is safe there.
- `withPath`, `withQuery` and `withFragment` take a text that is encoded already. A text that would change another part, as a `#` in a query, is `bad`. An empty query or fragment takes the part away.
- No path turns into a host. Where a path would start with `//` and there is no host, it is written with `/.` before it.

```
let u = uri("https://a.org/find")
u.withParams([("q", "a&b")])
  // https://a.org/find?q=a%26b
uri("HTTP://A.org/%7eb/../c").normal
  // http://a.org/c
```

`urlEncode` of `std/encoding` encodes one part by hand.
