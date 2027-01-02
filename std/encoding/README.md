# encoding

The package has two modules, and the module `encoding` itself holds nothing.

- `encoding.text`, on this page: bytes as text, and text made safe for a place. Hex, Base32, Base58, Base64, Base85, PEM, the percent encoding of a URL, the entities of HTML, and media types.
- `encoding.binary`: numbers as bytes, [binary](docs/binary.md).

A format of data, such as CSV or JSON, is a package of its own.

A function takes the whole text or the whole run of bytes, and gives its result whole. Base64 is also coded in pieces, through a writer and a reader. A `bad` of a decoder has the byte offset of the mistake; where the decoded bytes of a URL are not UTF-8, the offset is 0.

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

- Neither writes a line break, and neither reads one. A space or a line break takes `bad`. Lines have functions of their own.
- Reading takes `bad` for a character of the other alphabet, and for bits left over in the last character. So each run of bytes has one text.

```
base64(b"fo")      // "Zm8="
base64Url(b"fo")   // "Zm8"
fromBase64("Zm8")  // takes bad
```

## Base64 in lines

```
pub fn base64Lines(b: Bytes,
    width: PositiveInt = 76,
    lineEnd: Str = "\r\n"): Str
pub fn fromBase64Lines(s: Str): Bytes
    | bad: ParseError
```

- Each line has `width` characters but the last, and each ends with `lineEnd`. The defaults are those of mail.
- `fromBase64Lines` passes over spaces, tabs and line breaks. The padding is required.

## Base64 in pieces

```
pub unique codata Base64Writer =
  .write(data: Bytes) | io: IoError
  .flush() | io: IoError
  .finish() | io: IoError

pub fn base64Writer(to: Writer,
    width: NonNegInt = 0,
    lineEnd: Str = "\r\n"): Base64Writer
pub fn base64Reader(src: Reader): Reader
```

- The writer holds up to two bytes until the next ones come. `finish` writes them and the padding. With a `width` the text has lines.
- The reader passes over spaces and line breaks, and takes `io` with `Invalid` for a text that is not base64.

## PEM

```
pub data PemBlock =
  (label: Str, data: Bytes)

pub fn pem(label: Str, data: Bytes): Str
pub fn fromPem(s: Str): List<PemBlock>
    | bad: ParseError
```

- `pem` writes a `BEGIN` line, the base64 in lines of 64, and an `END` line, each ended by a line feed.
- `fromPem` gives every block, and passes over what stands outside them. The headers of the old encrypted keys are not read.

## Base85 and Base58

```
pub fn base85(b: Bytes): Str
pub fn fromBase85(s: Str): Bytes
    | bad: ParseError
pub fn base58(b: Bytes): Str
pub fn fromBase58(s: Str): Bytes
    | bad: ParseError
```

- `base85` has the alphabet of RFC 1924, as git writes it: five characters for four bytes.
- `base58` has the alphabet of Bitcoin, with no `0`, `O`, `I` or `l`. Its work grows with the square of the size, so it is for keys and ids.

## HTML

```
pub fn htmlEscape(s: Str): Str
pub fn htmlUnescape(s: Str): Str
```

- `htmlEscape` writes `&`, `<`, `>`, `"` and `'` as entities.
- `htmlUnescape` reads those, `&apos;`, `&nbsp;` and codes such as `&#65;`. Other entities stay as they are.

## Media types

```
pub fn mimeType(ending: Str): Option<Str>
pub fn endingOfType(mediaType: Str)
    : Option<Str>
```

The list has the common endings. `mimeType(".png")` is `Some("image/png")`.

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

## A float as Python writes it

```
pub fn pythonFloat(x: Float): Str
```

`pythonFloat`, of `std/encoding.text`, gives the shortest text of a float in the form of Python's `repr`: `2.0`, `1e+20`, `1.5e-07`, `inf`, `nan`. Use it for files that a Python program, or a test against one, compares byte for byte.

## Prelude

Both lists are empty: `import std/encoding.text { * }` and `import std/encoding.binary { * }` bring nothing.
