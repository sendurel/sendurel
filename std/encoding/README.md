# encoding

The package has two modules, and the module `encoding` itself holds nothing.

- `encoding.text`, on this page: bytes as text, and text made safe for a place. Hex, Base32, Base64, and the percent encoding of a URL.
- `encoding.binary`: numbers as bytes, [binary](docs/binary.md).

A format of data, such as CSV or JSON, is a package of its own.

Every function takes the whole text or the whole run of bytes, and gives its result whole. There is no coding in pieces. A `bad` of a decoder has the byte offset of the mistake; where the decoded bytes of a URL are not UTF-8, the offset is 0.

```
import std/encoding.text {
  hex, urlEncode,
}

let key = hex(digest)
let link = "/find?q="
  + urlEncode(query)
```

## Hex

```
pub fn hex(b: Bytes): Str
pub fn fromHex(s: Str): Bytes
    | bad: ParseError
```

- `hex` writes two lower-case digits for each byte, with no prefix and nothing between. It is the same text as the `Show` of `Bytes`.
- `fromHex` reads lower and upper case. It takes `bad` for another character, and for half a byte at the end.

```
hex(Bytes([0x0A, 0xFF]))  // "0aff"
fromHex("0AfF")
    // Bytes([0x0A, 0xFF])
```

## Base32

```
pub fn base32(b: Bytes): Str
pub fn fromBase32(s: Str): Bytes
    | bad: ParseError
```

- Base32 is from RFC 4648. Five bytes become eight characters, of `A` to `Z` and `2` to `7`.
- `base32` writes capitals, and `=` at the end to a multiple of eight.
- `fromBase32` reads either case, with the `=` or without. A code that a person types, such as the secret of a one-time password, is often written without.
- It takes `bad` for another character, a space too, and for bits left over.

```
base32(b"foo")       // "MZXW6==="
fromBase32("mzxw6")  // b"foo"
```

## Base64

```
pub fn base64(b: Bytes): Str
pub fn fromBase64(s: Str): Bytes
    | bad: ParseError

pub fn base64Url(b: Bytes): Str
pub fn fromBase64Url(s: Str): Bytes
    | bad: ParseError
```

Both are from RFC 4648. Three bytes become four characters.

| | `base64` | `base64Url` |
| --- | --- | --- |
| The last two digits | `+` and `/` | `-` and `_` |
| `=` at the end, written | always | never |
| `=` at the end, read | required | with or without |
| Where it is used | mail, PEM, data in JSON | a URL, a file name, a token |

- Neither writes a line break, and neither reads one. A space or a line break takes `bad`.
- Reading takes `bad` for a character of the other alphabet, and for bits left over in the last character. So each run of bytes has one text.

```
base64(b"fo")      // "Zm8="
base64Url(b"fo")   // "Zm8"
fromBase64("Zm8")  // takes bad
```

## The percent encoding

```
pub fn urlEncode(s: Str): Str
pub fn urlDecode(s: Str): Str
    | bad: ParseError
```

- `urlEncode` makes a text safe as one part of a URL: a segment of the path, or a name or a value of the query. It keeps letters and digits of ASCII and the four signs `-`, `.`, `_` and `~`. Every other byte of the UTF-8 becomes `%` and two upper-case digits.
- A space becomes `%20`, and `/`, `?`, `&` and `=` are encoded too. So it is not for a whole URL.
- `urlDecode` reads `%` and two digits of either case, and leaves a `+` as it is. It takes `bad` for a `%` without two digits, and for bytes that are not UTF-8, with the offset in the encoded text.

```
urlEncode("a b/c")  // "a%20b%2Fc"
urlEncode("á")      // "%C3%A1"
urlDecode("100%")   // takes bad
```

## Prelude

Both lists are empty: `import std/encoding.text { * }` and `import std/encoding.binary { * }` bring nothing.
