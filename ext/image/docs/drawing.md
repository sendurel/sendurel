# Drawing shapes

The module `image.draw` fills shapes and draws lines on a picture, with smooth edges. [The README](../README.md) has the pictures and their files.

```
import ext/image { * }
import ext/image.draw { *, image }

let red = Plain(Pixel(200, 0, 0, 255))

var c = Canvas.clear(200, 100)
c.fill(Shape.circle(50.0, 50.0, 40.0), red)
c.stroke(Shape.rect(100.0, 10.0, 80.0, 80.0,
  radius: 8.0), pen(3.0), red)
let picture = (&c).image
```

The types and the functions that make a shape come with `*`. `image`, `close`, `place` and the functions on transforms and masks are imported by name.

`x` grows to the right and `y` down. The pixel at column 0 and row 0 is the square from (0, 0) to (1, 1). So a rectangle at whole numbers has sharp sides, and a line one pixel wide is sharp when it runs at a half.

## Canvas

```
pub unique opaque data Canvas

pub fn Canvas.clear(width: Int, height: Int)
    : Canvas
pub fn Canvas.on(i: Image): Canvas
pub fn image(c: &Canvas): Image
pub fn width(c: &Canvas): Int
pub fn height(c: &Canvas): Int

pub fn fill(c: !Canvas, shape: Shape,
    paint: Paint,
    rule: Rule = NonZero,
    transform: Transform = still,
    opacity: Float = 1.0,
    mask: Option<Mask> = None)
pub fn stroke(c: !Canvas, shape: Shape,
    pen: Pen, paint: Paint,
    transform: Transform = still,
    opacity: Float = 1.0,
    mask: Option<Mask> = None)
pub fn place(c: !Canvas, i: Image,
    x: Int = 0, y: Int = 0,
    opacity: Float = 1.0,
    mask: Option<Mask> = None)
```

- A canvas is changed in place. `Canvas.on` begins with a picture, and `image` gives what the canvas shows.
- What is drawn later lies over what is there. What is outside of the canvas is left out.
- `transform` moves the shape together with its colors, and the width of the pen too.
- A side of 0 is a `bug`, and so is a mask of another size than the canvas.

## Shapes

```
pub data Shape = (steps: List<Step>)
pub data Point = (x: Float, y: Float)

pub data Step =
  | Move(to: Point)
  | Line(to: Point)
  | Quad(control: Point, to: Point)
  | Cubic(first: Point, second: Point,
      to: Point)
  | Close
```

A shape is a list of steps, and each goes on from where the last one ended. These functions make one:

```
let house = noShape
  .moveTo(10.0, 40.0)
  .lineTo(30.0, 20.0)
  .lineTo(50.0, 40.0)
  .close
```

| Function | What it does |
| --- | --- |
| `Shape.rect(x, y, width, height)` | a rectangle; `radius:` makes its corners round |
| `Shape.circle(x, y, radius)` | a circle around a point |
| `Shape.ellipse(x, y, rx, ry)` | an ellipse around a point |
| `Shape.polygon(points)` | a closed shape with straight sides |
| `s.moveTo(x, y)` | begins a new part |
| `s.lineTo(x, y)` | a line |
| `s.quadTo(cx, cy, x, y)` | a curve with one control point |
| `s.cubicTo(ax, ay, bx, by, x, y)` | a curve with two control points |
| `s.arcTo(rx, ry, turn, large, clockwise, x, y)` | a part of an ellipse, by the numbers of SVG, with the angle in radians |
| `s.close` | a line back to the start of the part |
| `s.add(other)` | two shapes as one |
| `s.moved(t)` | the shape with each place moved by a transform |

- On an empty shape the first line or curve begins at its own first point.
- `fill` closes each part with a line. `stroke` does not.
- Where the lines of a shape go around a place more than once, `rule` says whether it is inside. With `NonZero` it is, unless they go around as often one way as the other. With `EvenOdd` it is when they go around an odd number of times. So a hole is a part that goes the other way around, or any part with `EvenOdd`.

## Pens

```
pub data Pen = (
  width: Float,
  join: Join,        // Miter, Round, Bevel
  cap: Cap,          // Butt, Round, Square
  miterLimit: Float,
  dashes: List<Float>,
  dashStart: Float,
)
pub fn pen(width: Float): Pen
```

`pen` gives sharp corners up to 4 times the width, straight ends and no dashes. `with` changes the rest:

```
let dotted = pen(2.0) with (
  cap: Cap.Round,
  dashes: [0.0, 5.0],
)
```

- `dashes` has the lengths of dashes and gaps by turns. An odd number of them is taken twice. A number below 0, only zeros, or more than 20,000 dashes on one shape give a line without gaps.
- A line without a length is drawn as its ends are: a dot or a square, or nothing with `Butt`.
- A width of 0 draws nothing.

## Paints

```
pub data Paint =
  | Plain(color: Pixel)
  | Linear(from: Point, to: Point,
      blend: Blend)
  | Radial(from: Circle, to: Circle,
      blend: Blend)

pub data Circle =
  (middle: Point, radius: Float)
pub data Stop = (at: Float, color: Pixel)
pub data Blend = (
  stops: List<Stop>,
  spread: Spread,   // Pad, Reflect, Repeat
  transform: Transform,
)
pub fn blend(stops: List<Stop>): Blend
```

```
let sky = Linear(Point(0.0, 0.0),
  Point(0.0, 100.0), blend([
    Stop(0.0, Pixel(20, 60, 200, 255)),
    Stop(1.0, Pixel(200, 220, 255, 255)),
  ]))
```

- `Linear` changes from one point to the other, and is the same across.
- `Radial` changes from one circle to the other. A `from` with a radius of 0 is a point, and it need not be in the middle. A place that no circle between or beyond the two passes over stays clear.
- Two colors at one place change at once. With one color it is plain, and with none nothing is drawn.
- The red, green, blue and alpha of two colors are mixed each on its own, as SVG does it.

## Transforms

```
pub data Transform = (a: Float, b: Float,
  c: Float, d: Float, e: Float, f: Float)
```

`x` becomes `a * x + c * y + e`, and `y` becomes `b * x + d * y + f`. This is the order of SVG.

| Function | What it does |
| --- | --- |
| `still` | leaves all in place |
| `Transform.move(x, y)` | moves |
| `Transform.scale(x, y)` | makes larger or smaller, seen from (0, 0) |
| `Transform.turn(angle)` | turns around (0, 0) as a clock does, in radians |
| `Transform.skew(x, y)` | leans over, by two angles in radians |
| `t.before(next)` | first `t`, then `next` |
| `t.apply(p)` | where a point goes |
| `t.inverse` | the way back, or the exit `singular` |

```
// around the middle of a picture of 100
let t = Transform.move(-50.0, -50.0)
  .before(Transform.turn(0.5))
  .before(Transform.move(50.0, 50.0))
```

## Masks

A mask says how much of each pixel may be drawn on.

```
pub opaque data Mask

pub fn Mask.shape(width: Int, height: Int,
    shape: Shape, rule: Rule = NonZero,
    transform: Transform = still): Mask
pub fn Mask.light(i: Image): Mask
pub fn both(a: Mask, b: Mask): Mask
```

`Mask.shape` lets through what is inside of a shape. `Mask.light` lets through what is bright in a picture. `both` lets through what two masks do.

A group with one opacity is drawn on a canvas of its own, which `place` then puts on the other one.

## Numbers from outside

- A shape, a pen or a transform with a number that is not finite draws nothing, and is no `bug`. So does one that becomes too large on its way.
- No other number is refused. A shape far larger than the canvas is cut at its sides.
- Memory grows with the steps of a shape and the dashes of a line, and not with its size.
- Time grows with the steps times the rows they cross. A program that draws what others send it should limit the steps.
