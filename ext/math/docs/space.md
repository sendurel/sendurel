# math.space

Vectors, matrices and turns for 3D graphics, over `F32`.

```
import ext/math.space {
  Mat4, Quaternion, Vec3, Vec4
}
```

## Conventions

- A vector is a column: `m * v` changes `v`, and `a * b * v` does `b` first.
- A `Mat4` is four columns. `m[i, j]` is row `i` and column `j`, and `m.items` gives the items column after column.
- The axes are right-handed: x to the right, y up, and z towards you.
- A camera looks along -z.
- An angle is in radians. Seen with the axis towards you, one above 0 turns against the clock.
- Near has the depth 0 and far 1, as in Vulkan, Direct3D, Metal and WebGPU. `MinusOneToOne` gives the -1 to 1 of OpenGL.

## Vectors

```
pub data Vec3 =
  (x: F32, y: F32, z: F32)
pub data Vec4 =
  (x: F32, y: F32, z: F32, w: F32)
```

```
a + b    a - b    -a    a == b
a * k    k * a    a / k

a.dot(b)       a.norm
a.normalized   a.distance(b)
a.lerp(b, t)   v.xyz
a.cross(b)     // Vec3

a.times(b)     // part by part
a.min(b)       a.max(b)
v[i]           v[i] = k
```

- The vector type of `std/math` is `Vec2` and `Vec4` of `Float`. Those here are of `F32`, as graphics cards take them.
- `times`, `min` and `max` work on each part: `color.times(light)` is the color under a light, and `a.min(b)` and `a.max(b)` are the corners of the box around two points.
- `v[0]` is `x`, and `v[2]` is `z`. A number that is no part is a `bug`.
- `normalized` of the zero vector gives NaNs.

## Matrices

```
Mat4.identity()
Mat4.translation(by)
Mat4.scaling(by)
Mat4.rotation(axis, angle)
Mat4.lookAt(eye, at, up)
Mat4.perspective(fovY, aspect,
  near, far, depth)
Mat4.orthographic(left, right,
  bottom, top, near, far, depth)
```

`depth` may be left out: it is `ZeroToOne` then.

```
a * b          m * v
m.point(p)     m.direction(v)
m.project(p)   m.transpose
m.det          m.inverse
```

- `point` takes `w` as 1, and `direction` as 0, so a move does not change a direction.
- `project` divides by `w` at the end. Use it with a projection.
- `inverse` exits with `singular` when the determinant is 0.
- `det` and `inverse` are worked out in `Float`.

```
let view = Mat4.lookAt(
  Vec3(0.0, 2.0, 5.0),
  Vec3(0.0, 0.0, 0.0),
  Vec3(0.0, 1.0, 0.0))
let lens = Mat4.perspective(
  1.0, 16.0 / 9.0, 0.1, 100.0)
let place = (lens * view)
  .project(Vec3(1.0, 0.0, 0.0))
```

## Turns

A `Quaternion` of length 1 is a turn. It is four numbers, and two can be blended.

```
Quaternion.identity()
Quaternion.rotation(axis, angle)

q * v          a * b
q.conjugate    q.toMat4
a.slerp(b, t)  q.normalized
a.dot(b)       q.norm
```

- `a * b` turns by `b` first.
- `conjugate` is the turn back.
- `slerp` goes the shorter way, with an even speed.
- After many products, `normalized` takes away what rounding added.
