# Cookies

A request brings cookies in `Cookie`, and an answer sets one with `Set-Cookie`, by RFC 6265.

```
// src/app/session.sndl
import std/http { * }
import std/http { cookie, withCookie }

fn signIn(r: Request): Response
    | refuse: Response =
  let old = toOption { r.cookie("sid") }
  if old is Some(_) then
    return ok("already in")
  ok("in").withCookie(Cookie("sid", "abc",
    maxAge: Some(1.hours)))
    orelse exit refuse(response(500))
```

## Reading

```
pub fn cookies(r: Request)
    : List<(Str, Str)>
pub fn cookie(r: Request, name: Str): Str
    | none
```

- `cookies` gives every cookie of a request in its order, and `cookie` the first of a name. Names differ by capitals.
- A value in quotes is given without them. A piece without `=` is passed over.
- A cookie comes from the client, so its value is checked as any other input.

## Setting

```
pub data SameSite = Strict | Lax | AnySite

pub data Cookie = (
  name: Str, value: Str,
  path: Str = "/",
  domain: Option<Str> = None,
  maxAge: Option<Duration> = None,
  expires: Option<Instant> = None,
  httpOnly: Bool = true,
  secure: Bool = true,
  sameSite: SameSite = Lax)

pub fn withCookie(r: Response, c: Cookie)
    : Response | bad: ParseError
pub fn withoutCookie(r: Response, name: Str,
    path: Str = "/",
    domain: Option<Str> = None,
    secure: Bool = true): Response
    | bad: ParseError
```

`Cookie("sid", "abc")` is written as `sid=abc; Path=/; HttpOnly; Secure; SameSite=Lax`.

- **The attributes are the safe ones when left out.** `httpOnly` hides the cookie from the scripts of the page. `secure` sends it over `https` only. `Lax` sends it with a request from another site only when that follows a link.
- **A program for plain `http`,** as on a developer's machine, writes `secure: false`. A browser keeps a `Secure` cookie from `http://localhost`, but not from another plain address.
- `AnySite` is written `SameSite=None`. It needs `secure`, as browsers drop it otherwise.
- With neither `maxAge` nor `expires`, the browser drops the cookie when it closes. `maxAge` counts in whole seconds.
- Each `withCookie` adds one `Set-Cookie`. `withoutCookie` sets an empty value with `Max-Age=0`; the `path` and the `domain` must be the ones the cookie was set with. A cookie that was set with `secure: false` over plain http is taken away with `secure: false` too: a browser refuses a `Secure` cookie that comes over plain http.

**Nothing is escaped in silence.** `withCookie` exits `bad` for:

- a name that is no token;
- a value with a space, a quote, a comma, a semicolon, a backslash, a control byte or a byte outside ASCII;
- a path or a domain with a semicolon or a control byte;
- `AnySite` without `secure`.

A value that may hold such bytes is encoded first, as with `base64Url`.

## Not decided

- The names `AnySite`, `withCookie` and `withoutCookie`.
- Whether the safe values are the defaults, where other libraries leave every attribute out.
- Signed and sealed cookies, and a store of cookies for the client.
