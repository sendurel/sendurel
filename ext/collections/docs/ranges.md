# ranges

Structures that answer questions about stretches of a list. Sets of items that are joined, `DisjointSets`, are in `std/collections`.

```
import ext/collections.ranges.fenwick { Fenwick, toFenwick }

var f = toFenwick([3, 1, 4])
f .= add(0, 2)
f.rangeSum(0, 2)      // 6
```

A range is given as two numbers, `lo` and `hi`: `lo` counts and `hi` does not. One that reaches outside the values is a `bug`.

## Which to use

```
point adds, range sums     Fenwick
any Monoid, point puts     SegmentTree
range updates              LazySegmentTree
fixed list, min/max/gcd    SparseTable
```

For a short list, a plain `List` and a loop cost less: below some twenty values for `SparseTable`, about a hundred for `FenwickInt`, and about a thousand for the segment trees.

## Changing in place

`t .= put(i, v)` and `t[i] = v` change a tree in place when nothing else holds it.

## fenwick

`Fenwick<T>` holds running sums over a `Monoid` whose addition commutes.

```
var f = toFenwick([3, 1, 4, 1, 5])
f .= add(0, 2)
f .= put(1, 9)
f.prefix(2)          // 14
f.rangeSum(1, 4)     // 14
f[1]                 // 9
f.lowerBound(10)     // 1
```

- `rangeSum` needs `Sub<T, T => T>`.
- `put` needs no `-`. It adds up the blocks again.
- `lowerBound` takes the exit `none` when the sum of all is too small. No value may be negative.

`FenwickInt` is the same over `Int`, with `toFenwickInt`. It costs about a sixth of the generic one.

`FenwickGrid<T>` does it for a grid.

```
var g = FenwickGrid.zeros<Int>(3, 3)
g .= addAt(1, 1, 5)
g.rectSum(0, 2, 0, 2)    // 5
```

`rectSum` takes the rows and then the columns, and `prefixAt(r, c)` is the sum of the first `r` rows and `c` columns.

## segment

`SegmentTree<T>` answers the sum of any stretch under the `Monoid` of `T`. The addition need not commute.

```
let t = toSegmentTree([5, 2, 8, 1])
t.query(0, 3)                  // 15
t.findFirst(0, s => s > 6)     // 1
```

`findFirst(lo, pred)` gives the first index at which `pred` holds of the sum from `lo`, and takes `none` when there is none.

`Least` and `Most` are integers whose `+` is the smaller and the larger.

```
let low = toSegmentTree(
  [5, 2, 8].map(x => Least(x)))
low.query(0, 3).value          // 2
```

`LazySegmentTree<T, U>` also updates a whole stretch. `T` is the sum and `U` the update.

```
var z = toLazySegmentTree<Int, Shift>(
  [1, 1, 1, 1])
z .= apply(1, 3, Shift(10))
z.query(0, 4)                  // 24
```

These pairs come ready:

```
Int,   Shift    range add, range sum
Least, Shift    range add, range min
Most,  Shift    range add, range max
Int,   Assign   range assign, range sum
```

A pair of your own is a `given Action<T, U>` with two operations.

```
act(x, u, width)   // the sum x after u
after(newer, older)  // two updates as one
```

It must keep two rules. `older` and then `newer` is `after(newer, older)`. `act` of the sum of two stretches is the sum of `act` of each.

## sparse

`SparseTable<T>` answers a fixed list in one step per query. It takes `n log n` room.

```
let s = SparseTable.gcd([12, 18, 24])
s.query(0, 3) orelse 0         // 6
```

`SparseTable.min`, `SparseTable.max` and `SparseTable.by(xs, f)` build others. `f` must be associative, and `f(x, x)` must be `x`. An empty stretch takes the exit `empty`.
