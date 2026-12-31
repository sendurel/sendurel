# math.statistics

Means other than the plain one, and the most frequent value. `std/stats` has the plain mean, the spread and the quantiles.

```
import ext/math.statistics as statistics
```

```
pub fn weightedMean<C, D>(xs: C,
    weights: D): Float | empty
    needs Seq<C => Float>, Seq<D => Float>
pub fn geometricMean<C>(xs: C)
    : Float | empty
    needs Seq<C => Float>
pub fn harmonicMean<C>(xs: C)
    : Float | empty
    needs Seq<C => Float>
pub fn mode<T>(xs: List<T>): T | empty
    needs Ord<T>
```

Each takes `empty` when there are no values.

## Weighted mean

- Each value counts as much as its weight says. One of weight 0 does not count.
- Lists of two sizes are a `bug`, and so are a weight below zero, infinite or a NaN, and weights that are all zero.

```
statistics.weightedMean(
  [1.0, 2.0, 4.0], [1.0, 2.0, 1.0])
// 2.25
```

## Geometric and harmonic mean

- `geometricMean` is the root of the product, worked out from logarithms. So no product overflows, and the last digits can differ from the exact root.
- `harmonicMean` is the count divided by the sum of one over each value. It is the mean of rates over equal distances.
- In both, a value of 0 gives 0.0 and a NaN gives a NaN. A value below zero is a `bug`.

```
statistics.geometricMean([1.0, 3.0, 9.0])
// 3.0, or very near
statistics.harmonicMean([40.0, 60.0])
// 48.0, or very near
```

## Mode

- `mode` is the value that comes most often. Of values that come equally often, the one that stands first.
- The values can be of any type that can be a key of a `Map`.

```
statistics.mode([1, 2, 2, 3])   // 2
```
