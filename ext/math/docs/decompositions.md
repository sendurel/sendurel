# Decompositions

What a matrix is made of, and what can be solved with the parts.

```
import std/math { Matrix, Vector }
import ext/math.linalg as linalg
```

The functions are in `math.linalg` and take the `Matrix` of `std/math`. For a `Mat<R, C>`, `linalg.matrix(a)` gives the `Matrix`.

| To | Take |
| --- | --- |
| solve `a * x == b`, `a` square | `solve` of `std/math` |
| the same, `a` symmetric with eigenvalues above zero | `cholesky` |
| fit: more equations than unknowns | `leastSquares` |
| fit, when columns may depend on each other | `svd`, then `solve` |
| the axes of a covariance | `eigenSymmetric` |
| how fast a system grows or turns | `eigenvalues` |
| the rank, or how far to trust a solution | `svd`, then `rank` or `condition` |

## Least squares

```
pub fn leastSquares(a: Matrix, b: Vector)
    : Vector | dependent
```

- It gives the `x` that makes the sum of the squares of `a * x - b` smallest. `a` has a row for each equation and a column for each unknown.
- `dependent` means that no one `x` is the nearest: a column is a sum of the others up to rounding, there are fewer rows than columns, or an item is a NaN or an infinity.
- It works on `a` and not on `transpose(a) * a`, which would lose half the digits.
- The unit of a column makes no difference to what counts as dependent.

```
// the line through (0, 1), (1, 3), (2, 5)
let a = Matrix.of([[1.0, 0.0],
                   [1.0, 1.0],
                   [1.0, 2.0]])
let b = Vector([1.0, 3.0, 5.0])
let x = linalg.leastSquares(a, b)
  on dependent => return
// near 1.0 and 2.0
```

## Singular values

```
pub data Svd =
  (u: Matrix, values: Vector, v: Matrix)

pub fn svd(a: Matrix): Svd | noConverge
pub fn rank(s: Svd,
            tolerance: Float = 0.0): Int
pub fn condition(s: Svd): Float
pub fn solve(s: Svd, b: Vector,
             tolerance: Float = 0.0): Vector
pub fn pseudoInverse(
    s: Svd, tolerance: Float = 0.0): Matrix
```

- `a` is `u * s * transpose(v)`, where `s` has `values` on its diagonal. The columns of `u` and `v` have the length 1 and stand at right angles.
- `values` has the largest first, and none is below 0. There are as many as the smaller size of `a`.
- `v` has its vectors in columns. NumPy gives `transpose(v)`.
- `condition` is the largest value by the smallest. With 1e10, about 10 of the 16 digits of a solution are lost.
- `solve` gives the shortest of the `x` that are nearest, so it has an answer for each matrix. `pseudoInverse` is the matrix that does the same for any `b`.
- A value counts as 0 when it is not above `tolerance` times the largest. The tolerance is never less than the larger size of `a` times 2.2e-16. For data with an error of one in a thousand, give `1e-3`.
- `rank` compares all columns on one scale. A column in a very small unit may count as 0 here, and not in `leastSquares`.
- Small singular values keep their digits when only the sizes of the rows or the columns differ much.

```
let s = linalg.svd(Matrix.of(
    [[1.0, 2.0], [2.0, 4.0]]))
  on noConverge => return
linalg.rank(s)   // 1
```

## Eigenvalues

```
pub data Eigen =
  (values: Vector, vectors: Matrix)

pub fn eigenSymmetric(a: Matrix): Eigen
    | noConverge
pub fn eigenvalues(a: Matrix)
    : List<Complex> | noConverge
```

- `eigenSymmetric` reads only the items on and below the diagonal. The smallest eigenvalue comes first, and column `k` of `vectors` belongs to `values[k]`.
- `eigenvalues` takes any square matrix. The results are `Complex` numbers of `std/numerics`, by their real part and then by the other. Those that are not real come in pairs.
- Eigenvalues that are nearly the same may lose half their digits in `eigenvalues`. This is in the matrix, and no method avoids it.
- `noConverge` means that an item is a NaN or an infinity, or that the steps were used up.

```
let e = linalg.eigenSymmetric(Matrix.of(
    [[2.0, 1.0], [1.0, 2.0]]))
  on noConverge => return
// near 1.0 and 3.0
```

## QR and Cholesky

```
pub data Qr = (q: Matrix, r: Matrix)
pub data Cholesky = (l: Matrix)

pub fn qr(a: Matrix): Qr
pub fn cholesky(a: Matrix): Cholesky
    | notPositive
pub fn solve(c: Cholesky, b: Vector): Vector
```

- `a` is `q * r`. The columns of `q` have the length 1 and stand at right angles, and `r` is 0 below its diagonal. The diagonal may have items below zero.
- `a` is `l * transpose(l)`, and `l` is 0 above its diagonal. Only the items of `a` on and below the diagonal are read.
- `notPositive` means that an eigenvalue is zero or below, up to rounding, or that an item is a NaN.
- One factor of Cholesky solves for any number of right sides.

```
let c = linalg.cholesky(Matrix.of(
    [[4.0, 2.0], [2.0, 5.0]]))
  on notPositive => return
let x = linalg.solve(c, Vector([8.0, 8.0]))
// 1.5 and 1.0
```

## Digits

- The sums have a fixed order and no step is fused, so the digits are the same on every machine.
- Items near the largest and the smallest `Float` do no harm: each function brings the matrix near 1 first, by a power of two. `cholesky` is the exception.
