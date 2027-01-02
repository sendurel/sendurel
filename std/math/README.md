# math

Functions on numbers beyond core.

```
import std/math
import std/math { * }
```

Core has the arithmetic, `abs`, `clamp`, `floor`, `ceil`, `round`, the bits of a number and the conversions. This package has the functions of a calculator, a few on integers, and vectors and matrices. Number types, as `BigInt`, are in `std/numerics`.

```
let d = math.sqrt(dx * dx + dy * dy)
let angle = math.atan2(dy, dx)
```

## Constants

```
pub let pi: Float = 3.141592653589793
pub let e: Float = 2.718281828459045
pub let tau: Float = 6.283185307179586
pub let ln2: Float = 0.6931471805599453
pub let ln10: Float = 2.302585092994046
pub let sqrt2: Float = 1.4142135623730951
pub let eulerGamma: Float =
  0.5772156649015329
pub let golden: Float = 1.618033988749895
```

- Each is the `Float` nearest to the true value.
- `tau` is `2 * pi`, `golden` the golden ratio, and `eulerGamma` the Euler-Mascheroni constant.

## Roots, powers and logarithms

```
pub fn sqrt(x: Float): Float
pub fn cbrt(x: Float): Float
pub fn hypot(x: Float, y: Float): Float
pub fn exp(x: Float): Float
pub fn ln(x: Float): Float
pub fn log2(x: Float): Float
pub fn log10(x: Float): Float
pub fn log(x: Float, base: Float): Float
pub fn exp2(x: Float): Float
pub fn expm1(x: Float): Float
pub fn log1p(x: Float): Float
```

- `hypot(x, y)` is the root of `x*x + y*y`, without the overflow of the squares.
- `ln` is the natural logarithm. `log(x, base)` is the logarithm to any base.
- A power is the operator `**` of the language.
- `exp2(x)` is 2 to the power of `x`, exact for a whole `x`.
- `expm1(x)` is `exp(x) - 1` and `log1p(x)` is `ln(1 + x)`. Both keep their digits for an `x` near zero, where the plain formula loses them. `log1p(-1.0)` is the negative infinity.
- A function has no exit and no `bug`. Outside its domain it gives a NaN, as `sqrt(-1.0)` and `ln(-1.0)` do. `ln(0.0)` is the negative infinity.

```
math.sqrt(2.0)        // 1.4142135623730951
math.log(8.0, 2.0)    // 3.0
math.sqrt(-1.0).isNaN // true
math.log1p(1e-20)     // 1e-20
```

## One rounding

```
pub fn fma(x: Float, y: Float, z: Float)
    : Float
```

- `fma(x, y, z)` is `x * y + z`, rounded once. The operators round the product and then the sum, and the compiler never joins the two.
- It is exact for every argument: the result is the `Float` nearest to the true one, a tie to the even one, for a subnormal and an overflow too. Zeros, infinities and a NaN follow IEEE 754.
- It gives what the operators lose. `fma(x, y, -(x * y))` is the error of the product `x * y`, unless that error is too small for a `Float`.

```
let near = 1.0 + math.ldexp(1.0, -27)
near * near - 1.0
// 1.4901161193847656e-8
math.fma(near, near, -1.0)
// 1.4901161249358807e-8
```

## Parts of a float

```
pub fn frexp(x: Float): (Float, Int)
pub fn ldexp(x: Float, n: Int): Float
pub fn copySign(x: Float, sign: Float)
    : Float
pub fn nextUp(x: Float): Float
pub fn nextDown(x: Float): Float
pub fn isFinite(x: Float): Bool
```

- `frexp(x)` is `(m, e)` with `x == m * 2 ** e` and `m` from 0.5 up to 1, or from -1 down to -0.5. Zero, an infinity and a NaN give `(x, 0)`. A subnormal gives a `m` in that range too.
- `ldexp(x, n)` is `x * 2 ** n`, rounded once, so a subnormal result is the nearest float and a tie goes to the even one. A result too large is an infinity and one too small is a zero, with the sign of `x`. Zero, an infinity and a NaN come back as they are.
- Both work on the bits, so `ldexp(m, e)` gives back the `x` of `frexp`, bit for bit.
- `copySign(x, sign)` is `x` with the sign of `sign`. It reads the sign of a zero and of a NaN too.
- `nextUp(x)` is the next `Float` above `x`, and `nextDown(x)` the next one below. Above the largest is the infinity, and above both zeros the smallest subnormal. A NaN stays a NaN, `nextUp` keeps the infinity and `nextDown` the negative one.
- `isFinite(x)` is false for the two infinities and for a NaN.

```
math.frexp(8.0)       // (0.5, 4)
math.ldexp(0.5, 4)    // 8.0
math.ldexp(1.0, -1074) // 5e-324
math.nextUp(1.0)      // 1.0000000000000002
math.copySign(3.0, -0.0) // -3.0
```

## Remainder and whole part

```
pub fn ieeeRem(x: Float, y: Float): Float
pub fn modf(x: Float): (Float, Float)
```

- `ieeeRem(x, y)` is the remainder of IEEE 754: `x - n * y`, where `n` is the whole number nearest to the true `x / y`, and the even one of two as near. The result is exact, at most half of `y` in size, and a zero has the sign of `x`.
- It is not `%`, which rounds the quotient down.
- An infinite `x`, a zero `y` or a NaN gives a NaN. A finite `x` with an infinite `y` gives `x`.
- `modf(x)` is `(fraction, whole)`: `x` split at the point, both parts with the sign of `x`. It is exact. An infinity gives `(0.0, x)` with its sign, and a NaN two NaNs.

```
math.ieeeRem(5.0, 3.0)  // -1.0
math.ieeeRem(-5.0, 3.0) // 1.0
math.modf(-2.5)         // (-0.5, -2.0)
```

## Angles

```
pub fn sin(x: Float): Float
pub fn cos(x: Float): Float
pub fn tan(x: Float): Float
pub fn asin(x: Float): Float
pub fn acos(x: Float): Float
pub fn atan(x: Float): Float
pub fn atan2(y: Float, x: Float): Float
pub fn sinCos(x: Float): (Float, Float)
pub fn degrees(x: Float): Float
pub fn radians(x: Float): Float

pub fn sinh(x: Float): Float
pub fn cosh(x: Float): Float
pub fn tanh(x: Float): Float
pub fn asinh(x: Float): Float
pub fn acosh(x: Float): Float
pub fn atanh(x: Float): Float
```

- An angle is in radians. `degrees(x)` turns radians into degrees, and `radians(x)` turns degrees into radians. Both round once, with the true `pi`.
- `sinCos(x)` is `(sin(x), cos(x))`, bit for bit, in less time than the two calls.
- `asinh`, `acosh` and `atanh` undo `sinh`, `cosh` and `tanh`. `acosh` of a number below 1 is a NaN, and so is `atanh` of one outside -1 to 1. `atanh(1.0)` is the infinity.
- `atan2(y, x)` is the angle of the point `(x, y)`, between `-pi` and `pi`.

## The same result everywhere

- `sqrt`, `fma`, `degrees` and `radians` are exact: each gives the `Float` nearest to the true result. `ldexp` rounds once too.
- Every other function is written in Sendurel, with the same steps on every machine. So a program gives the same digits on linux-x64 and on windows-x64, and in a test.
- Their result may be off by one in the last place from the true one, by two for `sinh`, `tanh` and `log` to a base other than 2 and 10, and by a few for `asinh`, `acosh` and `atanh`.

## Comparing as the machine does

The operators of the language order every `Float`, a NaN too. These six compare as IEEE 754 says: every comparison with a NaN is false, but `ieeeNe`, and the two zeros are equal.

```
pub fn ieeeEq(a: Float, b: Float): Bool
pub fn ieeeNe(a: Float, b: Float): Bool
pub fn ieeeLess(a: Float, b: Float): Bool
pub fn ieeeLessEq(a: Float, b: Float)
    : Bool
pub fn ieeeGreater(a: Float, b: Float)
    : Bool
pub fn ieeeGreaterEq(a: Float, b: Float)
    : Bool
```

```
let nan = Float.nan
nan == nan              // true
math.ieeeEq(nan, nan)   // false
math.ieeeNe(nan, nan)   // true
math.ieeeLess(1.0, nan) // false
```

The same six take two `F32`, and two of any type that is a `Real`.

They are for code that must answer as a machine does: an interpreter, a compiler that folds constants.

Each of the six is there in generic code too, with `Real<T>`: `ieeeLess(a, b)` on two `T` is false when either is a NaN.

## Nearly equal

```
pub fn isClose(a: Float, b: Float,
               relative: Float = 1.0e-9,
               absolute: Float = 0.0)
    : Bool
```

- `isClose(a, b)` is true when the two are no further apart than `relative` times the larger of their sizes, or than `absolute`. The default asks for about nine equal digits.
- Near zero only `absolute` helps: with 0.0 no other number is close to zero.
- An infinity is close to itself alone, and a NaN to nothing. A tolerance below zero is a `bug`.

```
0.1 + 0.2 == 0.3              // false
math.isClose(0.1 + 0.2, 0.3)  // true
math.isClose(1e-12, 0.0)      // false
math.isClose(1e-12, 0.0,
  absolute: 1e-9)             // true
```

## Integers

```
pub fn gcd(a: Int, b: Int): Int
pub fn lcm(a: Int, b: Int): Int
pub fn isqrt(n: NonNegInt): Int
pub fn powMod(base: Int, exp: NonNegInt,
              m: PositiveInt)
    : Int
pub fn gcdExtended(a: Int, b: Int)
    : (Int, Int, Int)
pub fn invMod(a: Int, m: PositiveInt)
    : Int | none
pub fn factorial(n: NonNegInt): Int
pub fn binomial(n: NonNegInt, k: Int): Int
pub fn isPrime(n: Int): Bool
pub fn nextPrime(n: Int): Int
pub fn isPowerOfTwo(n: Int): Bool
pub fn nextPowerOfTwo(n: Int): Int
```

- `gcd` is the greatest common divisor, never negative. `gcd(0, 0)` is 0. The smallest `Int` with itself or with zero is a `bug`, since that divisor does not fit.
- `lcm` is the least common multiple, never negative. `lcm` with a zero is 0. A result that does not fit is a `bug`, as in any arithmetic.
- `gcd` and `lcm` take two whole numbers of any other type too, with `Integer<T>`.
- `isqrt(n)` is the largest integer whose square is at most `n`. A negative `n` is a `bug`.
- `powMod(base, exp, m)` is `base ** exp % m` without the large power. `m` must be above zero and `exp` zero or more, or it is a `bug`. No step of it overflows.
- `gcdExtended(a, b)` is `(g, x, y)` with `a * x + b * y == g`, and `g` never negative. Of the many `x` and `y` it gives those of the extended Euclidean algorithm: `x` is at most `b / g` in size and `y` at most `a / g`. `gcdExtended(0, 0)` is `(0, 0, 0)`. A `g` that does not fit is a `bug`.
- `invMod(a, m)` is the inverse of `a` modulo `m`, from 0 below `m`. It leaves through `none` when `a` and `m` share a divisor. A `m` of zero or less is a `bug`.
- `factorial(n)` is a `bug` for a negative `n`, and for an `n` above 20, whose result does not fit.
- `binomial(n, k)` is the number of ways to choose `k` things of `n`. It is 0 for a `k` below zero or above `n`. A negative `n` is a `bug`, and so is a result that does not fit. No step overflows when the result fits.
- `isPrime(n)` is exact for every `Int`, never a guess. A number below 2 is not prime.
- `nextPrime(n)` is the smallest prime that is at least `n`, so a prime gives itself. Past the largest prime of an `Int`, 9223372036854775783, it is a `bug`.
- `isPowerOfTwo(n)` is false for zero and a negative number. `nextPowerOfTwo(n)` is the smallest power of two that is at least `n`, and 1 for every `n` up to 1. It is a `bug` when the power does not fit.

```
math.gcd(12, -18)        // 6
math.isqrt(17)           // 4
math.powMod(2, 100, 97)  // 16
math.gcdExtended(12, 42) // (6, -3, 1)
math.invMod(3, 7)        // 5
math.binomial(5, 3)      // 10
math.nextPrime(8)        // 11
math.nextPowerOfTwo(5)   // 8
```

## Small vectors

```
pub data Vec2 = (x: Float, y: Float)
pub data Vec3 = (x: Float, y: Float,
                 z: Float)
pub data Vec4 = (x: Float, y: Float,
                 z: Float, w: Float)
```

A point, a direction or a color. Each has `==`, and the operators part by part.

```
a + b    a - b    -a
a * 2.0  2.0 * a  a / 2.0
```

```
pub fn dot(a: Vec3, b: Vec3): Float
pub fn norm(a: Vec3): Float
pub fn normalized(a: Vec3): Vec3
pub fn distance(a: Vec3, b: Vec3): Float
pub fn lerp(a: Vec3, b: Vec3, t: Float)
    : Vec3
pub fn cross(a: Vec3, b: Vec3): Vec3
```

- The first five are there for `Vec2` and `Vec4` too. `cross` is of `Vec3` alone.
- `norm` is the length, the root of `dot(a, a)`. The squares are not scaled: a length above about 1.3e154 is an infinity, and one below about 1.5e-162 is 0. `distance` and `normalized` follow it. `hypot` has no such limit.
- `normalized` of a vector whose `norm` is 0 has parts that are NaN or infinite, and of one whose `norm` is an infinity parts of 0.
- `lerp(a, b, t)` is `a * (1 - t) + b * t`: for finite parts exactly `a` at `t` 0 and exactly `b` at 1. A `t` outside of 0 to 1 is on the same line, beyond the two.

```
let v = Vec3(1.0, 2.0, 2.0)
math.norm(v)                // 3.0
v * 2.0                     // Vec3(2, 4, 4)
math.cross(Vec3(1.0, 0.0, 0.0),
           Vec3(0.0, 1.0, 0.0))
                            // Vec3(0, 0, 1)
```

## Vector

A vector of any number of `Float` items. Its size is known when the program runs.

```
pub data Vector = (items: List<Float>)

pub fn Vector.zeros(n: Int): Vector
pub fn Vector.filled(n: Int, x: Float)
    : Vector
pub fn size(v: Vector): Int
```

- `v[i]` reads an item and `v[i] = x` stores one. An index outside is a `bug`.
- A vector is a value: a copy does not change when the first does.

```
a + b    a - b    -a
a * 2.0  2.0 * a  a / 2.0
```

```
pub fn dot(a: Vector, b: Vector): Float
pub fn sum(v: Vector): Float
pub fn norm(v: Vector): Float
pub fn normalized(v: Vector): Vector
pub fn distance(a: Vector, b: Vector)
    : Float
pub fn map(v: Vector, f: Float -> Float)
    : Vector
pub fn zip(a: Vector, b: Vector,
           f: (Float, Float) -> Float)
    : Vector
pub fn times(a: Vector, b: Vector): Vector
```

- Two vectors of an operator or a function must have the same size. Otherwise it is a `bug`.
- `times` multiplies item by item.
- `norm` has the limits of the one of a small vector.

```
let a = Vector([1.0, 2.0, 3.0])
let b = Vector.filled(3, 2.0)
math.dot(a, b)    // 12.0
(a + b)[0]        // 3.0
```

## Matrix

A matrix of `Float` items, of any number of rows and columns. The sizes are known when the program runs.

```
pub fn Matrix.zeros(rows: Int, cols: Int)
    : Matrix
pub fn Matrix.filled(rows: Int, cols: Int,
                     x: Float): Matrix
pub fn Matrix.identity(n: Int): Matrix
pub fn Matrix.of(rows: List<List<Float>>)
    : Matrix
pub fn Matrix.from(rows: Int, cols: Int,
                   items: List<Float>)
    : Matrix
pub fn Matrix.build(rows: Int, cols: Int,
                    f: (Int, Int) -> Float)
    : Matrix
```

- `Matrix.of` takes the rows. Rows of different sizes are a `bug`.
- `Matrix.from` takes the items row after row. A list of another size than `rows * cols` is a `bug`.
- `Matrix.build` calls `f` with the row and the column of each item.

```
pub fn rows(m: Matrix): Int
pub fn cols(m: Matrix): Int
pub fn items(m: Matrix): List<Float>
pub fn row(m: Matrix, i: Int): Vector
pub fn col(m: Matrix, j: Int): Vector
pub fn transpose(m: Matrix): Matrix
```

- `m[i, j]` reads the item of row `i` and column `j`, and `m[i, j] = x` stores one. Both count from 0. A row or a column outside is a `bug`.
- `items` gives the items row after row.

```
a + b    a - b    -a
a * 2.0  2.0 * a  a / 2.0
a * b    a * v
```

- `a * b` is the product of mathematics: `a` must have as many columns as `b` has rows. `a * v` with a `Vector` is a `Vector`.
- `times(a, b)` multiplies item by item.
- Shapes that do not fit are a `bug`.

```
pub fn map(m: Matrix, f: Float -> Float)
    : Matrix
pub fn times(a: Matrix, b: Matrix): Matrix
pub fn sum(m: Matrix): Float
pub fn trace(m: Matrix): Float
pub fn norm(m: Matrix): Float
pub fn solve(a: Matrix, b: Vector)
    : Vector | singular
pub fn inverse(m: Matrix)
    : Matrix | singular
pub fn det(m: Matrix): Float
```

- `norm` is the root of the sum of the squares of the items, with the limits of the one of a vector.
- `solve(a, b)` is the `x` with `a * x == b`, by an LU factor with the rows swapped for the largest item of a column. A matrix with no inverse leaves by `singular`, and so does one with a NaN.
- `det` of a matrix with no inverse is 0.0, and of one with a NaN is a NaN.
- `trace`, `solve`, `inverse` and `det` take a square matrix. Another is a `bug`.

```
let a = Matrix.of([[2.0, 1.0],
                   [1.0, 3.0]])
let b = Vector([3.0, 5.0])
let x = math.solve(a, b)
  on singular => return
x[0]              // 0.8
math.det(a)       // 5.0
(a * a)[0, 1]     // 5.0
```

### Solving again with the same matrix

```
pub opaque data Lu

pub fn lu(m: Matrix): Lu | singular
pub fn solve(f: Lu, b: Vector): Vector
```

- `lu(a)` factors the square matrix `a` once. `solve(f, b)` then gives the same bits as `solve(a, b)`, without the work of factoring again.
- A matrix with no inverse leaves `lu` by `singular`, so `solve` of its factors has no exit.
- The factors are a value: a later change of `a` is not in them.

```
let f = math.lu(a)
  on singular => return
let y = math.solve(f, b)
let z = math.solve(f, y)
```

### Parts and joins

```
pub fn slice(m: Matrix, rows: Range<Int>,
             cols: Range<Int>): Matrix
pub fn stackRows(a: Matrix, b: Matrix)
    : Matrix
pub fn stackCols(a: Matrix, b: Matrix)
    : Matrix
```

- `slice` copies the rows and the columns that the two ranges walk over, in that order, so `by` and `reverse` count. A row or a column that is not there is a `bug`.
- `stackRows(a, b)` has the rows of `a` and then those of `b`. The two need the same number of columns.
- `stackCols(a, b)` has the columns of `a` and then those of `b`. The two need the same number of rows.
- Each result is a matrix of its own.

```
let m = Matrix.of([[1.0, 2.0],
                   [3.0, 4.0]])
math.slice(m, 1..2, 0..2).items
                     // [3.0, 4.0]
math.stackRows(m, m).rows   // 4
math.stackCols(m, m).cols   // 4
```

A matrix whose sizes are in its type is not here.

## The order of a sum

`dot`, `sum`, `norm`, the product of a matrix and a vector and `solve` add many numbers. The order is fixed, so a program gives the same digits on every machine.

- The items go in turn into eight partial sums: item `i` into sum `i % 8`.
- The eight are joined as below.
- The items after the last whole eight are added to that, one by one.
- A product and a sum are rounded each. None is fused.

```
((s0 + s4) + (s2 + s6))
  + ((s1 + s5) + (s3 + s7))
```

An item of `a * b` is the sum of `a[i, k] * b[k, j]` in the order of `k`.

The compiled program runs these loops by routines for the processor, two items a step. The code in Sendurel beside them gives the same bits. It runs on the interpreter, and where `SNDL_CPU=plain` is in the environment.

## F32

The functions on a `Float` take an `F32` too, and give one.

```
pub fn sin(x: F32): F32
pub fn sqrt(x: F32): F32
pub fn atan2(y: F32, x: F32): F32
pub fn sinCos(x: F32): (F32, F32)
```

- These are there: `sin`, `cos`, `tan`, `sinCos`, `asin`, `acos`, `atan`, `atan2`, the six hyperbolic ones, `exp`, `exp2`, `expm1`, `ln`, `log2`, `log10`, `log1p`, `log`, `sqrt`, `cbrt`, `hypot`, `degrees`, `radians` and `copySign`.
- Each computes as a `Float` and rounds the result once to 32 bits. So the result is the same on every machine, and nearly always the nearest `F32`.
- `sqrt` is always the nearest.
- `isClose` takes two `F32` as well. Its `relative` is 1.0e-5 there, about five equal digits, since an `F32` holds about seven.
- `fma`, `nextUp`, `nextDown`, `frexp`, `ldexp`, `ieeeRem` and `modf` are on `Float` only.

```
let x: F32 = 2.0
math.sqrt(x)    // 1.4142135
```

## Generic code

`Floating<T>` is the interface of a number with roots, powers and angles. `Float` and `F32` have it.

```
pub codata Floating<T>
    needs Field<T>, Real<T>,
    FloatLiteral<T>
```

```
import std/math { Floating, sqrt }

fn length<T>(xs: List<T>): T
    needs Floating<T> =
  sqrt(xs.map(x => x * x).sum)
```

- It has every function that this package has for both types: those of the list under F32, `floor` and `isClose`. In generic code `isClose` is given both tolerances.
- A new type writes `sqrt`, `exp`, `ln`, `sin`, `cos`, `atan` and `floor`. The others have default bodies made of these. For a type as exact as a `Float` they are right to a few units in the last place.
- `divFloor(a, b)` is `floor(a / b)`, and `remFloor(a, b)` the rest, with the sign of `b`.
- On a `Float` or an `F32` a call takes the function for that type, as it does with no interface.

## More

The error function, the gamma function, the Bessel functions and more fields of math are in the package `ext/math`.

## Prelude

`import std/math { * }` brings these names:

```
pi  sqrt
```

The rest is called as `math.sin(x)`, or with a dot: `x.sqrt`.
