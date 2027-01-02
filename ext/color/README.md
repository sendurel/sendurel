# color

Colors: the text CSS has for them, the spaces they are measured in, and what is done with them. Mixing, the nearest color a screen can show, the difference of two colors, and the contrast of WCAG.

```
import ext/color { * }
```

```
// src/app/main.sndl
import ext/color { *, hex, mix, rating,
  white }

fn main() =
  let brand = parseColor("#ff6347")
    on bad(e) => return print(e.message)
  let soft = mix(brand, white, 0.4)
  print(soft.hex)
  print("{rating(brand, white)}")
```

It is written in Sendurel, after CSS Color 4 and WCAG 2. It knows no pictures and no terminal; "With other packages" shows how it is used beside them.

## A color

```
pub data Color =
  (space: Space,
   parts: (Float, Float, Float),
   alpha: Float)

pub fn Color.of(space: Space, first: Float,
    second: Float, third: Float,
    alpha: Float = 1.0): Color
pub fn Color.rgb(red: U8, green: U8,
    blue: U8, alpha: Float = 1.0): Color
pub let white: Color
pub let black: Color
```

- A color is three parts in a space, and an alpha from 0, which is clear, to 1.
- A part may lie outside the range of its space. Such a color is one that a screen cannot show, and nothing is cut before it has to be.
- `==` compares the space and the parts. Two spaces may have the same color with other parts.

```
let c = Color.rgb(255, 99, 71)
let glass = c with (alpha: 0.5)
let (l, chroma, hue) = c.to(Oklch).parts
let dark = Color.of(Oklch,
  l * 0.8, chroma, hue)
```

## The spaces

```
pub data Space =
  | Srgb | SrgbLinear
  | DisplayP3 | DisplayP3Linear
  | A98Rgb | ProphotoRgb | Rec2020
  | XyzD50 | XyzD65
  | Hsl | Hsv | Hwb
  | Lab | Lch | Oklab | Oklch

pub fn to(c: Color, space: Space): Color
```

| Space | Its parts |
| --- | --- |
| `Srgb`, `DisplayP3`, `A98Rgb`, `ProphotoRgb`, `Rec2020` | red, green and blue, 0 to 1 |
| `SrgbLinear`, `DisplayP3Linear` | the same in linear light |
| `XyzD50`, `XyzD65` | X, Y and Z of the CIE; Y of white is 1 |
| `Hsl` | hue, saturation, lightness |
| `Hsv` | hue, saturation, value |
| `Hwb` | hue, whiteness, blackness |
| `Lab` | lightness 0 to 100, a and b about -125 to 125 |
| `Lch` | lightness 0 to 100, chroma 0 to about 150, hue |
| `Oklab` | lightness 0 to 1, a and b about -0.4 to 0.4 |
| `Oklch` | lightness 0 to 1, chroma 0 to about 0.4, hue |

- A hue is in degrees, from 0 up to 360. The other parts of `Hsl`, `Hsv` and `Hwb` go from 0 to 100.
- `Lab` and `Lch` have the white D50, as CSS and print have them.
- `Oklch` is the one to change a color in. The same step of lightness looks the same for each hue.

```
let red = Color.rgb(255, 0, 0)
red.to(Hsl).parts    // (0.0, 100.0, 50.0)
```

### A part that is missing

```
pub let missing: Float
```

A gray has no hue. After a conversion its hue is `missing`, which is a NaN and `none` in CSS. A conversion takes a missing part for 0, and `mix` takes the part of the other color. `x == missing` tells it.

## CSS

```
pub fn parseColor(text: Str): Color
    | bad: ColorError
pub fn css(c: Color,
    digits: NonNegInt = 5): Str
pub fn hex(c: Color): Str

pub open data ColorError =
  (message: Str, at: Int)
```

- **`parseColor`** reads what CSS Color 4 has: `#f63` and the longer forms, the 148 names, `transparent`, `rgb`, `hsl`, `hwb`, `lab`, `lch`, `oklab`, `oklch` and `color(..)`. Percentages, units of angles, comments, `none` and the older forms with commas are read too.
- The color is in the space of its function. A value past the range is cut where CSS cuts it: red, green and blue, lightness and alpha at both ends, and saturation and chroma at 0.
- What needs a page is `bad`: `currentcolor`, the system colors, `var()`. So are `calc()`, `color-mix()` and the other functions of CSS Color 5, and a function with no closing parenthesis.
- `at` is the byte where the text went wrong. For a wrong part of a function it is the start of the function's name.
- **`css`** writes the color in its own space, and `parseColor` reads it back. `digits` counts the digits after the point for a part that goes from 0 to 1. A part that goes to 100 or 360 gets two fewer. HSV is not in CSS and is written in sRGB.
- **`hex`** is `#ff6347`, or `#ff634780` when the color is partly clear. A color that sRGB does not have is fitted into it.

```
let c = parseColor("hsl(9 100% 64%)")
c.hex               // #ff6347
c.css               // hsl(9 100% 64%)
c.to(Oklch).css(2)  // oklch(0.7 0.2 32)
```

### In a file

A `Color` is a `Codec`, so it can be a field of a type that is read from JSON or TOML. It is its CSS text there. Any form is read, and a color of whole bytes is written as `#ff6347`.

```
data Theme =
  (text: Color, accents: List<Color>)
  derives Codec
```

### Names

```
pub let names: List<(Str, Color)>
pub fn cssName(c: Color): Str | none
```

`names` has the 148 names of CSS by the alphabet. `cssName` gives the name of a color, and the first one where a color has two, as `aqua` before `cyan`.

## Bytes and inks

```
pub data Rgba8 =
  (red: U8, green: U8, blue: U8,
   alpha: U8)
pub data Cmyk =
  (cyan: Float, magenta: Float,
   yellow: Float, black: Float)

pub fn rgba8(c: Color): Rgba8
pub fn cmyk(c: Color): Cmyk
pub fn toColor(c: Rgba8): Color
pub fn toColor(c: Cmyk): Color
```

- `rgba8` fits the color into sRGB and rounds. The first three bytes are not multiplied by the alpha.
- `Cmyk` is the plain way of CSS, with shares from 0 to 1. Real inks look different, and a print shop needs a color profile for them.

## Mixing

```
pub data HuePath =
  | Shorter | Longer
  | Increasing | Decreasing

pub fn mix(a: Color, b: Color,
    amount: Float = 0.5,
    space: Space = Oklab,
    hue: HuePath = Shorter): Color
pub fn steps(a: Color, b: Color,
    count: NonNegInt,
    space: Space = Oklab,
    hue: HuePath = Shorter): List<Color>
pub fn over(top: Color, below: Color)
    : Color
```

- **`mix`** goes from `a` at 0 to `b` at 1, by the rules CSS has for gradients. An `amount` outside them is taken for the nearer end.
- `Oklab` gives even steps. `Oklch` keeps the color strong on the way, and `hue` says which way round the circle it goes. `Srgb` is what older programs do.
- An alpha weighs: a clear color gives nothing of its red, green and blue.
- **`steps`** has both ends. Use it for the colors of a chart or a gradient.
- **`over`** is what is seen when one color lies on another. It is in sRGB, as browsers do it.

```
let red = Color.rgb(255, 0, 0)
let blue = Color.rgb(0, 0, 255)
mix(red, blue).hex         // #8c53a2
steps(black, white, 3, Srgb).map(hex)
// ["#000000", "#808080", "#ffffff"]
```

## What a screen can show

```
pub fn isIn(c: Color, space: Space): Bool
pub fn fit(c: Color, space: Space): Color
```

- `isIn` tells whether the space can show the color. `Hsl`, `Hsv` and `Hwb` show what `Srgb` does, and the XYZ, Lab and Oklab spaces have no limit.
- `fit` gives the color in the space. When the space cannot show it, chroma is taken away until the rest of the difference is no longer seen. The lightness and the hue stay. This is the method of CSS Color 4.
- `to` cuts nothing. `rgba8`, `hex`, `cmyk` and the contrast call `fit` themselves.

```
let green = Color.of(DisplayP3,
  0.0, 1.0, 0.0)
green.isIn(Srgb)    // false
green.fit(Srgb)     // what sRGB has for it
```

## Difference

```
pub data Measure =
  | Ciede2000 | Cie76 | OklabDistance

pub fn difference(a: Color, b: Color,
    measure: Measure = Ciede2000): Float
```

`Ciede2000` is the closest to the eye: about 1 is the least that is seen side by side. `Cie76` is the distance in Lab, and `OklabDistance` the one in Oklab, where about 0.02 is seen. The last two are faster. The alpha does not count.

## Contrast

```
pub data Rating = | Fails | AA | AAA

pub fn contrast(text: Color,
    background: Color): Float
pub fn rating(text: Color,
    background: Color,
    large: Bool = false): Rating
pub fn readableOn(background: Color)
    : Color
pub fn readable(text: Color,
    background: Color,
    ratio: Float = 4.5): Color | none
pub fn luminance(c: Color): Float
```

- **`contrast`** is the ratio of WCAG 2, from 1 to 21.
- **`rating`** is the level it reaches. The ratio is not rounded, so 4.499 fails.

| Text | `AA` from | `AAA` from |
| --- | --- | --- |
| usual | 4.5 | 7 |
| `large`: 24 CSS pixels, or 18.66 and bold | 3 | 4.5 |

- WCAG asks for a contrast of 3 for the parts of a control and for a chart.
- A text that is partly clear is laid over the background first, and such a background over white.
- **`readableOn`** is `black` or `white`, the one with more contrast.
- **`readable`** is the text's own color when its contrast is enough, or else the nearest lighter or darker shade that reaches the ratio. The hue stays. The exit is `none` when no shade does.

```
let gray = Color.rgb(119, 119, 119)
contrast(gray, white)    // 4.478...
rating(gray, white)      // Fails
rating(gray, white, large: true)  // AA
let sky = Color.rgb(90, 180, 255)
sky.readable(white)      // a darker blue
```

## With other packages

`Rgba8` has the fields of the `Pixel` of `ext/image`, in the same order. The `Color` of `std/terminal` is another type, so one of the two gets another name in the import.

```
import ext/image { Pixel }
import std/terminal {
  Color as Ink, color }

fn pixel(c: Color): Pixel =
  let p = c.rgba8
  Pixel(p.red, p.green, p.blue, p.alpha)

fn ink(c: Color): Ink =
  let p = c.rgba8
  Ink.Rgb(p.red, p.green, p.blue)

print("tomato".color(ink(c)))
```

## Exits

| Exit | Meaning |
| --- | --- |
| `bad` | The text is no color that CSS Color 4 has without a page |
| `none` | No name of CSS is this color, or no shade reaches the contrast |

## Prelude

`import ext/color { * }` brings these names:

```
Color  Space  ColorError  parseColor
```

The functions of a color are called with a dot and imported by name, as `import ext/color { *, hex, mix }`.

## Checking against other programs

`scripts/check_colorjs.mjs` compares random colors with colorjs.io, and `scripts/check_color.py` with coloraide and colour-science. The second also reads the public test cases of CSS parsing. `scripts/make_matrices.py` writes the matrices of the spaces.
