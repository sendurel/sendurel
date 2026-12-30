# qr

QR codes, made as text for a terminal or as a picture. The package reads none.

```
import ext/qr { * }
import ext/qr.text { * }
import ext/qr.image { * }
```

```
// src/app/main.sndl
import ext/qr { Code, qrCode }
import ext/qr.text { toText }

fn main() =
  let c = qrCode("https://example.org/")
    on tooLong => return
  print(toText(c))
```

It is written in Sendurel, as ISO/IEC 18004 defines the symbols: all 40 versions and 4 levels of error correction.

## Contents

| Module | What it holds |
| --- | --- |
| `qr` | A symbol, from a text or from bytes |
| `qr.text` | A symbol as lines of text |
| `qr.image` | A symbol as an `Image` of `ext/image` |

## Making a symbol

```
pub data Level =
  | Low | Medium | Quartile | High

pub opaque data Code

pub fn qrCode(text: Str,
    level: Level = Level.Medium,
    version: Int = 0,
    mask: Int = -1): Code | tooLong
pub fn qrCodeBytes(data: Bytes,
    level: Level = Level.Medium,
    version: Int = 0,
    mask: Int = -1): Code | tooLong
```

- **`level`** is how much of the symbol may be lost and still be read: about 7, 15, 25 and 30 in a hundred codewords.
- **`version`** is the size, from 1 to 40. 0 takes the smallest that holds the data.
- **`mask`** is from 0 to 7. -1 takes the one the rules of the standard like best. A program seldom names one.
- A `version` or `mask` that does not exist is a `bug`.
- A text is held as UTF-8. No mark of the character set is written; readers find UTF-8 by themselves.
- Runs of digits, and of capitals and the signs `$%*+-./:` and space, take less room than other bytes. The package cuts the data where that pays. Data with a byte past ASCII is held whole as bytes.

```
pub fn size(c: Code): Int
pub fn version(c: Code): Int
pub fn level(c: Code): Level
pub fn mask(c: Code): Int
pub fn dark(c: Code, x: Int, y: Int): Bool
```

`size` is the modules of a side, 21 to 177. `dark` tells one module, counted from the top left; a place outside the symbol is light. With it a program draws a symbol in its own way.

## What fits

The most that version 40 holds:

| Level | Digits | Capitals and signs | Bytes |
| --- | --- | --- | --- |
| `Low` | 7089 | 4296 | 2953 |
| `Medium` | 5596 | 3391 | 2331 |
| `Quartile` | 3993 | 2420 | 1663 |
| `High` | 3057 | 1852 | 1273 |

A large symbol is hard to scan from a screen. A link of up to 100 bytes takes version 6 or less at `Medium`.

## As text

```
pub fn toText(c: Code, quiet: NonNegInt = 4,
    darkTerminal: Bool = true): Str
```

One character shows two modules, with `█`, `▀` and `▄`. Version 3 takes 37 columns and 19 lines.

A reader wants dark modules on light. So on a dark background the light modules are drawn. A program in a light terminal passes `darkTerminal: false`. `quiet` is the light edge; the standard asks for 4 modules, and most phones read 2.

## As a picture

```
pub fn toImage(c: Code, scale: Int = 8,
    quiet: NonNegInt = 4): Image
```

`scale` is the pixels of the side of one module, and one below 1 is a `bug`.

```
import ext/image.png as png

fs.writeBytes(path("code.png"),
  png.encode(toImage(c)))
```

## Exits

| Exit | Meaning |
| --- | --- |
| `tooLong` | The data does not fit in the version and level |

## Prelude

The imports with `{ * }` bring these names:

```
qr        Code Level qrCode
qr.text   toText
qr.image  toImage
```

## Checking against other programs

`scripts/check_qr.py` compares the modules with those of Project Nayuki's QR generator, and reads pictures back with zxing-cpp, zbar and OpenCV.

## License

Parts of the code follow the QR Code generator of Project Nayuki, which is under the MIT license. `NOTICE` has its text, and each program that uses the package carries it.
