# math.matrix

Matrices and vectors over any number type.

```
import ext/math.matrix as matrix
import ext/math.matrix { Matrix, Vector }
```

`Matrix<T>` has items of the type `T`: a `Float`, an `F32`, a whole number, a `Decimal`, and a `Rational` or a `Complex` of `std/numerics`. A number type of your own works too, once it has a given of `Number`.

```
import std/numerics { rational }

let h = Matrix.build(3, 3, (i, j) =>
  rational(1, i + j + 1))
h.det           // 1/2160, exactly
```

Three matrices share the names of their functions:

| Type | Package | Use it for |
| --- | --- | --- |
| `Matrix` | `std/math` | `Float`, where speed counts |
| `Mat<R, C>` | `ext/math.linalg` | `Float`, with the sizes in the type |
| `Matrix<T>` | `ext/math.matrix` | any other number type |

A module that needs two of them imports one with its prefix, as `math.Matrix`.

## Making one

```
pub fn Matrix.zeros<T>(rows: Int,
                       cols: Int)
    : Matrix<T> needs Number<T>
pub fn Matrix.filled<T>(rows: Int,
    cols: Int, x: T): Matrix<T>
pub fn Matrix.identity<T>(n: Int)
    : Matrix<T> needs Number<T>
pub fn Matrix.of<T>(
    rows: List<List<T>>): Matrix<T>
pub fn Matrix.from<T>(rows: Int,
    cols: Int, items: List<T>)
    : Matrix<T>
pub fn Matrix.build<T>(rows: Int,
    cols: Int, f: (Int, Int) -> T)
    : Matrix<T>

pub data Vector<T> = (items: List<T>)
pub fn Vector.zeros<T>(n: Int)
    : Vector<T> needs Number<T>
pub fn Vector.filled<T>(n: Int, x: T)
    : Vector<T>
```

- `of` takes the rows, and `from` the items row after row.
- The item type comes from the items, from the type that is asked for, or is written: `Matrix.zeros<I32>(2, 3)`.
- Rows of two sizes, a size below zero, and a wrong number of items are a `bug`.

```
let a: Matrix<F32> =
  Matrix.of([[2.0, 1.0],
             [1.0, 3.0]])
let v = Vector([1, 2, 3])
```

## Items and operators

```
m[i, j]    m[i, j] = x
v[i]       v[i] = x
a + b    a - b    -a    a == b
a * k    k * a    a / k
a * b    a * v
```

- `m[i, j]` is row `i` and column `j`, counted from 0. One outside is a `bug`.
- `+`, `-` and `*` ask for `Number<T>`. `/` asks for `Field<T>`, so a matrix of whole numbers has none.
- `a * b` is the product of mathematics, and `a * v` that of a matrix and a vector. Shapes that do not fit are a `bug`.
- Each item of a product is added up from the first term to the last. `std/math` adds in another order, so the last digits over `Float` may differ.

## Functions

```
m.rows    m.cols    m.items
m.row(i)  m.col(j)  m.transpose
m.map(f)  m.sum     m.trace
a.times(b)          m.norm

v.size    v.items   v.map(f)
v.sum     v.norm    v.normalized
a.dot(b)  a.times(b)
a.distance(b)       a.zip(b, f)
```

- `times` multiplies item by item.
- `map` and `zip` may give another type: `m.map(x => x.toFloat)` is a `Matrix<Float>`.
- `norm`, `normalized` and `distance` need a root, so they ask for `Floating<T>` of `std/math`: a `Float` or an `F32`.

## Equations

```
pub fn solve<T>(a: Matrix<T>,
                b: Vector<T>)
    : Vector<T> | singular
    needs Field<T>, Pivot<T>
pub fn inverse<T>(m: Matrix<T>)
    : Matrix<T> | singular
    needs Field<T>, Pivot<T>
pub fn det<T>(m: Matrix<T>): T
    needs Field<T>, Pivot<T>
pub fn lu<T>(m: Matrix<T>)
    : Lu<T> | singular
    needs Field<T>, Pivot<T>
pub fn solve<T>(f: Lu<T>, b: Vector<T>)
    : Vector<T> needs Field<T>
```

- `solve` gives the `x` with `a * x == b`. Over a `Rational` it is exact. Over a type that rounds it is right but for rounding.
- `lu` keeps the factors of a matrix, to solve for many right sides.
- The exit is `singular` when there is no inverse. `det` is 0 then.
- A matrix that is not square, or a right side of another size, is a `bug`.

```
let x = a.solve(Vector([3.0, 5.0]))
  on singular => return
```

## A number type of your own

`solve` has to choose an item of each column to divide by. `Pivot<T>` says how good one is:

```
pub codata Pivot<T> =
  .weight(x: T): Float
```

The item with the largest weight is taken, and never one that is 0. For a type that rounds, the weight is the size of the number. An exact type may give every number one weight:

```
given Pivot<Mod7> =
  .weight(x) =>
    if x.n == 0 then 0.0 else 1.0
```

The number types of core and of `std/numerics` that have a `Field` have one.

## Speed

- The code is written once for each item type, so a `Matrix<F32>` works on numbers and not through the interfaces.
- The product of two matrices of 200 by 200 takes about 20 ms over a `Float` or an `F32`. That of `std/math` takes 3 ms, with several items in one instruction.
