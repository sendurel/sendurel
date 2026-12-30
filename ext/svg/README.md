# svg

SVG drawings, read and turned into pictures of any size. A drawing is a tree of `std/xml`, so a program can change it before it is drawn, and write it again. [`ext/image`](../image/README.md) has the pictures and their files.

```
import ext/image
import ext/image.png as png
import ext/svg
```

```
// src/app/main.sndl
import std/fs { * }
import std/io { IoError }
import ext/image.png as png
import ext/svg

fn icon(from: Path, to: Path)
    | io: IoError
    | bad: ParseError
    | tooLarge
    needs Fs =
  let d = svg.decode(readBytes(from))
  let i = svg.image(d, width: 256)
  writeBytes(to, png.encode(i))
```

It is written in Sendurel and calls no C library.

## Reading

```
pub opaque data Drawing

pub fn parse(text: Str): Drawing
    | bad: ParseError
pub fn decode(data: Bytes): Drawing
    | bad: ParseError
pub fn width(d: Drawing): Float
pub fn height(d: Drawing): Float
pub fn notDrawn(d: Drawing): List<Str>
```

- `parse` reads a text, and `decode` the bytes of a file in any encoding that `std/xml` knows.
- `width` and `height` are the size that the drawing asks for, in pixels. An inch has 96. A side that is missing follows from the `viewBox`, and with no size at all they are 300 and 150.
- A text that is not XML, or a root that is not `svg`, leaves with `bad`. A mistake in an attribute is not an error: the attribute counts as missing, and a path is drawn up to its mistake.

## Drawing

```
pub fn image(d: Drawing, width: Int = 0,
    height: Int = 0,
    limits: Limits = defaultLimits): Image
    | tooLarge
pub fn draw(c: !Canvas, d: Drawing,
    x: Float, y: Float, width: Float,
    height: Float,
    limits: Limits = defaultLimits)
    | tooLarge
```

- `image` gives a picture on a clear ground. With one side given, the other follows. With none, the picture has the size that the drawing asks for.
- When both sides are given and do not fit, the drawing keeps its form and stands in the middle, unless its `preserveAspectRatio` says something else.
- `draw` puts the drawing on a [canvas](../image/docs/drawing.md) of `image.draw`, over what is there.

```
var c = Canvas.clear(400, 100)
svg.draw(!c, logo, 10.0, 10.0, 80.0, 80.0)
```

## What is drawn

- Paths, rectangles, circles, ellipses, lines and polygons, with fill, stroke, dashes, joins, ends and markers.
- Groups, `use`, `symbol`, `switch` and an `svg` inside of another.
- Colors by name, `#` and hex digits, `rgb`, `hsl` and `currentColor`, and gradients along a line and around a point.
- Clips, masks and opacity.
- Styles by attribute, by `style`, and by `style` elements with plain selectors: names of elements, classes and ids, also one inside of another.

What is not drawn is left out, and the rest of the drawing stays: text, pictures inside of the drawing, patterns, filters, blend modes, movement, and style files of their own. `notDrawn` says what a drawing has of these:

```
svg.notDrawn(d)  // ["text", "filter"]
```

It names an element, a property, or `style` for a selector that is not known.

Nothing is read from a file or the network. A drawing with a link to another file is drawn without it.

## Changing a drawing

```
pub fn root(d: Drawing): Xml
pub fn from(root: Xml): Drawing
    | bad: ParseError
pub let space: Str
```

`root` gives the tree, and `from` makes a drawing of one. The functions of [`std/xml`](../../std/xml/README.md) search, change and write it. `space` is the namespace of the elements of SVG.

```
import std/xml { withAttr }

fn red(d: Drawing): Drawing
    | bad: ParseError =
  svg.from(svg.root(d)
    .withAttr("fill", "red"))
```

The steps of a path are a `Shape` of `image.draw`:

```
pub fn readPath(text: Str): Shape
pub fn pathText(shape: Shape,
    digits: Int = 3): Str
```

```
let s = svg.readPath("M10 10h20v20z")
svg.pathText(s.moved(Transform.scale(2.0,
  2.0)))
// "M20 20L60 20L60 60Z"
```

`pathText` writes each point with at most `digits` digits after the point. Arcs become curves, and every step counts from the origin.

## Limits

```
pub data Limits =
  (parts: Int, pixels: Int)
pub let defaultLimits: Limits
```

A file of a few hundred bytes can ask for work without end, by using one part many times. So drawing stops with `tooLarge` above a limit:

- `parts` counts the steps of paths, and at least 4 for each element, as often as they are drawn. Long attributes and many rules of style count too. The default is 4,000,000.
- `pixels` counts the pixels that are painted, as often as they are. A mask or a group with an opacity counts as a whole picture, and a line as about 16 pixels for each row that it goes through. Curves count for the lines they are cut into, and each dash as 1,600 pixels. The default is 536,870,912.

With the default limits the worst drawing takes about 15 seconds. A server that draws the files of others should set smaller ones:

```
let small = Limits(100_000, 20_000_000)
svg.image(d, width: 64, limits: small)
```

Names that lead back to themselves are drawn as if they were missing. More than 100 names that lead from one to the next are `tooLarge`, and so is a picture of more than 268,435,456 pixels.

## Exits

| Exit | Meaning |
| --- | --- |
| `bad` | The text is not XML, its root is not `svg`, or it has far too many rules of style |
| `tooLarge` | The drawing is above a limit |

## Prelude

The import with `{ * }` brings `Drawing`. The functions are called by the name of the module, as `svg.parse`.

## Checking against another program

`scripts/check-svg.sh` draws the files of a folder and compares them with resvg.
