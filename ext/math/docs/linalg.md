# math.linalg

A matrix whose sizes are in its type.

```
import ext/math.linalg as linalg
import ext/math.linalg { Mat }
```

`Mat<R, C>` has `R` rows and `C` columns of `Float` items. A sum or a product of shapes that do not fit is a compile error. The `Matrix` of `std/math` has its sizes when the program runs, and there the same mistake is a `bug`.

The module also takes a `Matrix` apart, for least squares, eigenvalues and singular values. [Decompositions](decompositions.md) has these functions.

```
let a: Mat<2, 3> = linalg.zeros()
let b: Mat<3, 4> = linalg.zeros()
let c = a * b   // a Mat<2, 4>
b * a
// error: no given
// `Mul<Mat<3, 4>, Mat<2, 3> => ?>`
```

## Making one

```
pub fn zeros<const R: Int, const C: Int>()
    : Mat<R, C>
pub fn filled<const R: Int, const C: Int>(
    x: Float): Mat<R, C>
pub fn identity<const N: Int>(): Mat<N, N>
pub fn mat<const R: Int, const C: Int>(
    rows: List<List<Float>>): Mat<R, C>
pub fn build<const R: Int, const C: Int>(
    f: (Int, Int) -> Float): Mat<R, C>
pub fn typed<const R: Int, const C: Int>(
    m: Matrix): Mat<R, C>
pub fn matrix<const R: Int, const C: Int>(
    a: Mat<R, C>): Matrix
```

- The sizes come from the type that is asked for, or are written: `linalg.zeros<2, 3>()`.
- `mat` takes the rows. Rows that are not `R` of `C` items are a `bug`: the sizes of a list are not known to the compiler.
- `typed` gives a `Matrix` of `std/math` its sizes, and is a `bug` when they are others. `matrix` gives the `Matrix` back.

```
let m: Mat<2, 2> =
  linalg.mat([[2.0, 1.0],
              [1.0, 3.0]])
let i = linalg.identity<3>()
```

## Items and operators

```
a[i, j]    a[i, j] = x
a + b    a - b    -a    a == b
a * 2.0  2.0 * a  a / 2.0
a * b
```

- `a + b` and `a - b` take two of one shape.
- `a * b` takes a `Mat<R, K>` and a `Mat<K, C>` and gives a `Mat<R, C>`.
- A row or a column outside is a `bug`.

## Functions

```
pub fn rows<const R: Int, const C: Int>(
    a: Mat<R, C>): Int
pub fn cols<const R: Int, const C: Int>(
    a: Mat<R, C>): Int
pub fn transpose<const R: Int,
                 const C: Int>(
    a: Mat<R, C>): Mat<C, R>
pub fn apply<const R: Int, const C: Int>(
    a: Mat<R, C>, v: Vector): Vector
pub fn trace<const N: Int>(a: Mat<N, N>)
    : Float
pub fn det<const N: Int>(a: Mat<N, N>)
    : Float
pub fn inverse<const N: Int>(a: Mat<N, N>)
    : Mat<N, N> | singular
pub fn solve<const N: Int>(a: Mat<N, N>,
                           b: Vector)
    : Vector | singular
```

- `trace`, `det`, `inverse` and `solve` take a square matrix: another does not compile.
- `apply(a, v)` is the matrix times a `Vector` of `std/math`. A vector of another size than `C` is a `bug`, as its size is known when the program runs.
- The sums have the fixed order of `std/math`, so the digits are the same on every machine.

```
let x = linalg.solve(m, Vector([3.0, 5.0]))
  on singular => return
x[0]             // 0.8
linalg.det(m)    // 5.0
```
