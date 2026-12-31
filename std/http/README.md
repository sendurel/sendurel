# http

The headers of HTTP: names and values that are safe to send, and their lines in a message of HTTP/1.1.

```
import std/http { * }

let h = headers([
  ("Content-Type", "text/plain"),
  ("X-Request", id)])
h.get("content-type")   // text/plain
```

There is no client and no server in it yet.

## The type

```
pub opaque data Headers

pub fn Headers.empty(): Headers
pub fn headers(pairs: List<(Str, Str)>)
    : Headers | bad: ParseError
```

- Names compare without case, and keep the letters they were given in.
- The order is kept, and a name may come twice, as `Set-Cookie` does.
- `==` compares the names without case, and the values and the order as they are.

**Every name and value is checked when it goes in.** A line break in a value would end the line, and what follows would be a header of its own. So a text from outside cannot add one.

- A name is one or more letters, digits and the signs of a token of RFC 9110, as `-` and `_`.
- A value has no line break, no zero byte and no other control character but the tab.
- Spaces and tabs around a value are left out.
- Anything else is `bad`. Its place counts in the name or in the value, whichever is wrong.

## Reading and changing

```
pub fn get(h: Headers, name: Str): Str
    | none
pub fn all(h: Headers, name: Str)
    : List<Str>
pub fn has(h: Headers, name: Str): Bool
pub fn entries(h: Headers)
    : List<(Str, Str)>
pub fn size(h: Headers): Int
pub fn isEmpty(h: Headers): Bool

pub fn add(h: Headers, name: Str,
           value: Str): Headers
    | bad: ParseError
pub fn set(h: Headers, name: Str,
           value: Str): Headers
    | bad: ParseError
pub fn remove(h: Headers, name: Str)
    : Headers
```

- `get` gives the first value of a name, and `all` every one. Where two different values would be a mistake, as for `Content-Length`, look at `all`.
- `add` puts one at the end and keeps those of the same name. `set` leaves one value for the name.
- Each gives new headers, and `h` stays as it was.

```
let h = Headers.empty()
  .add("Set-Cookie", "a=1")
  .add("Set-Cookie", "b=2")
h.all("set-cookie")      // ["a=1", "b=2"]
h.set("Set-Cookie", "c=3").size   // 1
```

**A log does not show secrets.** `Show` writes `***` for the value of `Authorization`, `Proxy-Authorization`, `Cookie` and `Set-Cookie`. `entries` and `toBytes` give them.

## The lines of HTTP/1.1

```
pub fn readHeaders(lines: Bytes,
                   most: NonNegInt = 100)
    : Headers | bad: ParseError
pub fn toBytes(h: Headers): Bytes
```

- `readHeaders` takes the lines between the first line of a message and the empty line, each with its CR LF. `toBytes` writes them so.
- **It is strict,** because two programs that read one message in two ways are open to attack. A line that does not end with CR LF, a space before the colon, and a line that goes on in the next one are `bad`.
- A value that is not UTF-8 is `bad`.
- More than `most` lines are `bad`. The caller limits the bytes.

## Prelude

`Headers` and `headers`. `readHeaders` is imported by its name.
