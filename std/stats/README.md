# stats

Statistics of a sequence of floats: a sum, the mean, the spread, the smallest and the largest, the median and quantiles, and how sequences move together.

```
import std/stats
import std/stats { mean, median }
```

The first line gives the names with the prefix, as `stats.mean(xs)`. A dot call, as `xs.mean`, needs the name imported, as the second line does.

```
let xs = [2.0, 4.0, 9.0]
stats.mean(xs)     // 5.0
xs.median          // 4.0
```

Every function gives a `Float`.

## What it takes

Each function takes any `Seq` of `Float`, as a `List<Float>` or a `Set<Float>`. It also takes an array and a slice.

An array is unique and has a form of its own, which copies it into a list. Call that form with a dot, or with the bare name. It is not found with the prefix.

```
let a: Array<Float, 3> = [1.0, 2.0, 3.0]
a.mean             // 2.0
mean(&a[0..2])     // 1.5
// stats.mean(&a) does not compile
```

A function of two sequences takes two of the `Seq` kind, or two arrays or slices, not one of each.

No function changes what it is given.

## Sum and mean

```
pub fn sumCompensated<C>(xs: C): Float
    needs Seq<C => Float>
pub fn mean<C>(xs: C): Float | empty
    needs Seq<C => Float>
```

- `sumCompensated` adds with a compensation for what each step rounds off, by the method of Kahan, Babuska and Neumaier. No values give 0.0.
- A step of the sum that overflows leaves an infinity, though later values might have brought it back.
- `mean` is that sum divided by the count. When the sum of finite values overflows, it sums them again at a smaller scale, so the mean is found.
- A NaN among the values gives a NaN. An infinity gives that infinity, and both infinities give a NaN.

```
let xs = [1.0, 1.0e100, 1.0, -1.0e100]
stats.sumCompensated(xs)   // 2.0
// a plain sum of the four gives 0.0

let top = 1.7976931348623157e308
stats.mean([top, top])     // top
```

## Spread

```
pub fn variance<C>(xs: C,
    corrected: Bool = true): Float | empty
    needs Seq<C => Float>
pub fn stdDev<C>(xs: C,
    corrected: Bool = true): Float | empty
    needs Seq<C => Float>
```

- `variance` is the sum of the squared distances from the mean, divided by one less than the count. That is the estimate from a sample. With `corrected: false` it is divided by the count, for a whole population.
- `stdDev` is the square root of the variance.
- It works in two passes, the mean and then the distances from it. So values far from zero that are close together lose nothing.
- Values that are all equal give 0.0.
- One value gives a NaN, and 0.0 with `corrected: false`.
- A NaN or an infinity among the values gives a NaN.
- A variance too large for a `Float` is an infinity, and so is its `stdDev`.

```
let xs = [2.0, 4.0, 4.0, 4.0,
          5.0, 5.0, 7.0, 9.0]
stats.stdDev(xs, corrected: false) // 2.0
```

## Smallest and largest

```
pub fn minMax<C>(xs: C)
    : (Float, Float) | empty
    needs Seq<C => Float>
```

- `minMax` gives both ends in one pass.
- A NaN among the values gives a NaN for both.

```
let xs = [3.0, -2.0, 9.0]
stats.minMax(xs)     // (-2.0, 9.0)
```

## One value at a time

```
pub opaque data Running

pub fn running(): Running
pub fn add(r: Running, x: Float): Running
pub fn count(r: Running): Int
pub fn mean(r: Running): Float | empty
pub fn variance(r: Running,
    corrected: Bool = true): Float | empty
pub fn stdDev(r: Running,
    corrected: Bool = true): Float | empty
```

- A `Running` holds the count, the mean and the spread of the values seen. It does not keep the values, so it takes data that does not fit in memory.
- `running()` has seen none. `add` gives a new one with a value more.
- The method is Welford's. The last bits can differ from those of `mean` and `variance` of a list of the same values.
- A NaN or an infinity among the values gives a NaN variance. The mean is as that of a list.

```
import std/stats { add }

var seen = stats.running()
for line in lines
  let x = parseFloat(line) orelse continue
  seen .= add(x)
let m = stats.mean(seen) orelse return
```

## Median and quantiles

```
pub fn median<C>(xs: C): Float | empty
    needs Seq<C => Float>
pub fn quantile<C>(xs: C, p: Float)
    : Float | empty
    needs Seq<C => Float>
pub fn quantiles<C>(xs: C, ps: List<Float>)
    : List<Float> | empty
    needs Seq<C => Float>
```

- `median` is the middle value in order, or the mean of the two middle ones.
- `quantile(xs, p)` is the value the part `p` of the way from the smallest to the largest. `p` runs from 0 to 1.
- Between two values it takes the point on the line between them. Counted from 0 in order, the rank is `(n - 1) * p`. This is Julia's default, type 7 of Hyndman and Fan.
- A `p` outside 0 to 1, or a NaN, is a `bug`.
- A NaN among the values gives a NaN.
- `quantiles` gives one value for each of `ps`. It copies the values once, and sorts them when there are more than 16 fractions.

```
let xs = [10.0, 40.0, 20.0, 30.0]
stats.median(xs)           // 25.0
stats.quantile(xs, 0.25)   // 17.5
stats.quantiles(xs, [0.0, 1.0])
// [10.0, 40.0]
```

`median` and `quantile` do not sort: they look for one rank. For many quantiles of the same values, call `quantiles`.

## Two sequences

```
pub fn covariance<C, D>(xs: C, ys: D,
    corrected: Bool = true): Float | empty
    needs Seq<C => Float>, Seq<D => Float>
pub fn correlation<C, D>(xs: C, ys: D)
    : Float | empty
    needs Seq<C => Float>, Seq<D => Float>
```

- The two are read as pairs, in order. Different sizes are a `bug`.
- `covariance` divides by one less than the count, or by the count with `corrected: false`.
- `correlation` is Pearson's, from -1 to 1.
- A sequence whose values are all equal has a correlation of NaN.

```
let xs = [1.0, 2.0, 3.0]
let ys = [6.0, 4.0, 2.0]
stats.covariance(xs, ys)   // -2.0
stats.correlation(xs, ys)  // -1.0
```

## A covariance matrix

```
pub fn covariance(m: Matrix,
    corrected: Bool = true): Matrix | empty
```

- `m` is a `Matrix` of `std/math`. Each row is one observation, and each column one variable.
- The result has a row and a column for each column of `m`. The item at `(i, j)` is the covariance of the columns `i` and `j`.
- A matrix with no rows is `empty`.

```
let m = Matrix.of([[1.0, 6.0],
                   [2.0, 4.0],
                   [3.0, 2.0]])
stats.covariance(m)
// Matrix.of([[1.0, -2.0], [-2.0, 4.0]])
```

## Exits

| Exit | Meaning |
| --- | --- |
| `empty` | There are no values |

```
let m = stats.mean(xs) orelse return
```

## Prelude

None. `import std/stats { * }` brings no name.
