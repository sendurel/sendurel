# image

Pictures as pixels, read from PNG, JPEG, WebP, GIF, BMP and ICO files and written as PNG or JPEG. They are resized, turned, blurred and changed in color. Shapes, lines and gradients can be drawn on them: [Drawing shapes](docs/drawing.md) has the module `image.draw`.

```
import ext/image { * }
import ext/image.png as png
import ext/image.jpeg as jpeg
```

```
// src/app/main.sndl
import std/fs { * }
import std/io { IoError }
import ext/image { *, decode, fit }
import ext/image.png as png

fn small(from: Path, to: Path)
    | io: IoError
    | bad: ImageError
    needs Fs =
  let i = decode(readBytes(from))
  writeBytes(to,
    png.encode(i.fit(200, 200)))
```

It is written in Sendurel and calls no C library.

## A picture

```
pub opaque data Image

pub data Pixel =
  (red: U8, green: U8, blue: U8,
   alpha: U8)

pub fn Image.rgba(width: Int, height: Int,
    pixels: Bytes): Image
pub fn Image.rgb(width: Int, height: Int,
    pixels: Bytes): Image
pub fn Image.make<..R>(
    width: Int, height: Int,
    f: (Int, Int) -> Pixel ..R)
    : Image ..R
```

- An `Image` is rows of pixels, from the top left on. Each pixel has 8 bits of red, green, blue and alpha.
- An alpha of 0 is clear, and one of 255 covers what is behind. The colors are not multiplied by it.
- `Image.make` calls `f` with the column and the row, both from 0.
- A side of 0, or bytes that do not fit the size, is a `bug`.

```
let red = Pixel(255, 0, 0, 255)
let dot = Image.make(8, 8, (_, _) => red)
```

```
pub fn width(i: Image): Int
pub fn height(i: Image): Int
pub fn pixels(i: Image): Bytes
pub fn pixel(i: Image, x: Int, y: Int)
    : Pixel
pub fn isOpaque(i: Image): Bool
```

`pixels` has four bytes for each pixel, row by row.

## Another size

```
pub data Filter =
  | Nearest | Box | Bilinear
  | Bicubic | Lanczos

pub fn resize(i: Image, width: Int,
    height: Int,
    filter: Filter = Bilinear): Image
pub fn fit(i: Image, width: Int,
    height: Int,
    filter: Filter = Bilinear): Image
pub fn cover(i: Image, width: Int,
    height: Int,
    filter: Filter = Bilinear): Image
```

- `resize` takes both sides as they are.
- `fit` keeps the shape, and gives the largest picture that is no larger than the two sides.
- `cover` keeps the shape too and gives just this size: what is too much at two sides is cut off, the same at both.

```
// a square for a list of people
let face = photo.cover(96, 96, Lanczos)
```

| Filter | For |
| --- | --- |
| `Nearest` | pixel art, and pictures whose colors must stay as they are |
| `Box` | the plain mean of what a new pixel covers |
| `Bilinear` | smooth and a little soft |
| `Bicubic` | photos, with sharper edges |
| `Lanczos` | photos, the sharpest; a strong edge can get a faint line beside it |

In a smaller picture each filter but `Nearest` counts all old pixels. A clear pixel adds no color to those beside it.

## Parts and turns

```
pub fn crop(i: Image, x: Int, y: Int,
    width: Int, height: Int): Image
pub fn turnRight(i: Image): Image
pub fn turnLeft(i: Image): Image
pub fn turn(i: Image, angle: Float,
    filter: Filter = Bilinear): Image
pub fn mirror(i: Image): Image
pub fn flip(i: Image): Image
```

- `crop` of a part that is not all inside is a `bug`.
- `turn` goes as a clock does, by an angle in radians. The new picture is as large as it must be, and its corners are clear.
- `mirror` changes left and right, and `flip` top and bottom.

## Blur and colors

```
pub fn blur(i: Image, radius: Float)
    : Image
pub fn sharpen(i: Image,
    amount: Float = 1.0,
    radius: Float = 1.0): Image

pub fn brightness(i: Image, by: Float)
    : Image
pub fn contrast(i: Image, by: Float)
    : Image
pub fn saturation(i: Image, by: Float)
    : Image
pub fn gray(i: Image): Image
pub fn invert(i: Image): Image
pub fn mapPixels<..R>(i: Image,
    f: Pixel -> Pixel ..R): Image ..R
```

- `blur` spreads each pixel as a bell curve (Gauss). `radius` is its standard deviation in pixels, the number that `blur()` takes in CSS. A wide blur takes no longer than a narrow one.
- `sharpen` adds to each pixel what a blur would take away from it.
- `brightness`, `contrast` and `saturation` do what the filters of CSS do: 1 changes nothing, less is weaker and more is stronger.
- `mapPixels` changes each pixel on its own. All of these keep the alpha but `blur` and `mapPixels`.
- A number that is not finite, or below 0, is a `bug`.

```
let old = photo.saturation(0.6)
  .contrast(1.2)
let red = photo.mapPixels(p =>
  p with (green: 0, blue: 0))
```

## A file of any format

```
pub fn decode(data: Bytes,
    limit: Int = defaultLimit): Image
    | bad: ImageError
```

`decode` of `ext/image` finds the format by the first bytes of the file, and never by a name. A file of another format is `Unsupported`. A program that wants one format calls the `decode` of its module.

| Module | Reads | Writes |
| --- | --- | --- |
| `image.png` | PNG | yes |
| `image.jpeg` | JPEG | yes |
| `image.webp` | WebP and its frames | no |
| `image.gif` | GIF and its frames | no |
| `image.bmp` | BMP | no |
| `image.ico` | ICO and CUR | no |

Each of them has `decode`, and each but `image.ico` has `header`, which gives the size without reading the pixels.

## Files that move

```
pub data Frame =
  (image: Image, time: Duration)

pub fn frames(data: Bytes,
    limit: Int = defaultLimit)
    : List<Frame> | bad: ImageError
```

- `gif.frames` and `webp.frames` give each frame as the whole picture that is seen at that time, and not only what the file changes. `decode` gives the first one.
- `time` is what the file says. Many files say 0, and browsers then take 100 ms.
- How often a film is repeated is not given.
- The limit counts the pixels of all frames together.

```
import ext/image.gif as gif

for f in gif.frames(data)
  show(f.image)
  sleep(f.time)
```

## PNG

```
pub fn decode(data: Bytes,
    limit: Int = defaultLimit): Image
    | bad: ImageError
pub fn encode(i: Image,
    level: Level = defaultLevel): Bytes
pub fn header(data: Bytes): Header
    | bad: ImageError
```

- **`decode`** reads each kind of PNG file, also interlaced ones. Parts of 16 bits get the nearest 8. The colors are given as the file has them: a color profile or a gamma value in it is not used. Of a moving picture it is the still one.
- **`encode`** loses nothing: `decode` gives the same picture back. It picks the kind of file that takes the least room, such as a table of colors when there are up to 256. It writes no time and no name, so one picture always gives the same bytes.
- `level` is that of `std/compress`, 6 when left out.
- **`header`** gives the size and the kind without reading the pixels. The first 33 bytes of the file are enough.

```
let h = png.header(data)
h.width     // 640
h.kind      // Rgb
```

## JPEG

```
pub fn decode(data: Bytes,
    limit: Int = defaultLimit): Image
    | bad: ImageError
pub fn encode(i: Image, quality: Int = 85,
    fullColor: Bool = false): Bytes
pub fn header(data: Bytes): Header
    | bad: ImageError
```

- **`decode`** reads the JPEG files that cameras, phones and the web have: in one pass or progressive, in color, in gray, or in the four inks of a printer. Files with 12 bits for each part, with arithmetic packing or without loss are `Unsupported`.
- A picture is turned as the camera was held, when the file says how. `header` gives the sides as they are after that.
- Four inks become red, green and blue in the plain way. A color profile is not used.
- **`header`** gives the size and the kind without reading the pixels. It needs the file up to that place, which the notes of a camera can put 64 KiB or more after the start.
- **`encode`** writes a file in one pass. It loses some of the picture each time, so a file that will be changed again is better kept as PNG.
- `quality` goes from 1 to 100. A higher one keeps more and makes a larger file. Another number is a `bug`.
- The color is kept once for four pixels, which photos bear well. `fullColor = true` keeps it for each one, for sharp colored lines and text. A picture that is all gray is written in gray.
- JPEG has no alpha. A pixel is written as it looks over white.
- A side of more than 65,535 pixels is a `bug`.

```
let h = jpeg.header(data)
h.kind         // Color
h.progressive  // true

let small = jpeg.encode(i, quality = 70)
```

## WebP

`decode` reads files with loss and without, with alpha, still and moving. A color profile and the notes of a camera are not used, so a picture is not turned.

## GIF

`decode` reads the first frame and looks no further. A place that no frame covers is clear, also when the file names a color for the ground, as browsers do it.

## BMP and ICO

```
pub fn images(data: Bytes,
    limit: Int = defaultLimit)
    : List<Image> | bad: ImageError
```

- `bmp.decode` reads 1 to 32 bits for each pixel, with a table, with masks and in runs. A BMP file that holds a JPEG or PNG file is `Unsupported`. An alpha that is 0 in all pixels does not count.
- `ico.decode` gives the largest picture of the file, and `ico.images` all of them, in the order of the file. Pictures in PNG are read too, and so are cursor files.

## Files from outside

A file that a program did not make itself may be broken, or made to do harm. Reading it takes the exit `bad` and never a `bug`.

```
pub open data ImageError =
  | Corrupt(message: Str)
  | Truncated
  | TooLarge(limit: Int)
  | Unsupported(message: Str)
```

- **The limit** is the most pixels a picture may have. It is `defaultLimit` when left out, 67,108,864 pixels, which take 256 MiB. A program that reads pictures of others gives a lower one.
- The size in the header is compared with the limit first. In PNG, JPEG and most BMP files it is then compared with the size of the packed data, so a small file that claims a large picture takes no memory. A small GIF or WebP file can rightly be a large picture of one color. There the limit alone holds.
- Each check in a PNG file is compared, so one that was damaged on its way is refused.
- The other formats have no checks. A file that ends too early or cannot be unpacked is refused, but a damaged one may also give a wrong picture.
- A JPEG file with more than 100 scans is refused, since it is made to take time. One with 100 can still take several seconds at the default limit.
- A WebP file without loss can have codes of its own for each few pixels. In a file of 2 MB they can take 700 MB beside the pixels. A program that reads WebP files of others limits their bytes too.
- `e.text` is the error as a sentence.

```
let i = decode(upload,
    limit: 4_000_000)
  on bad(TooLarge(_)) => return tooBig()
  on bad(_) => return broken()
```

## In a terminal

`std/terminal` draws a `Picture`, which is made from the same bytes.

```
import std/terminal {
  Picture, drawPicture, moveTo }

let p = Picture.rgba(i.width, i.height,
  i.pixels)
let size = drawPicture(p,
  rows: 20, columns: 60)
```

Make a large photo smaller with `fit` before it is drawn more than once.

## Exits

| Exit | Meaning |
| --- | --- |
| `bad` | The file is broken, has more pixels than the limit, or is of a kind that is not read |

## Prelude

`import ext/image { * }` brings these names:

```
Image  Pixel  ImageError  Filter
```

The functions of a picture are called with a dot and imported by name, as `import ext/image { *, fit }`.

## The data

The files in `data/` hold the pictures that the tests read. `scripts/make_data.py`, `make_jpeg.py`, `make_formats.py` and `make_draw.py` make them. `scripts/check-images.sh <folder>` reads each picture of a folder and compares it with what ImageMagick and Pillow make of it. `scripts/check-draw.sh` compares random drawings with those of Skia.

The WebP reader follows the code of libwebp. The JPEG reader is based in part on the work of the Independent JPEG Group. `NOTICE` has their licenses, and `LICENSE-IJG` the whole text of the second.
