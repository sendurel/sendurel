# spatial

Points and intervals that can be asked what is near a place, inside a box, or overlapping a stretch, without looking at all of them.

```
import ext/collections.spatial.kdtree
import ext/collections.spatial.interval
import ext/collections.spatial.quadtree
```

A program most often builds a tree from a list and asks for the nearest point.

```
import ext/collections.spatial.kdtree { toKdTree }

fn main() =
  let t = toKdTree<2, Str>([
    ([0.0, 0.0], "home"),
    ([3.0, 4.0], "shop")])
  let near = t.nearest([3.0, 3.0])
    on empty => return
  print("{near.value} {near.distance}")
  // shop 1.0
```

## Which one

| Type | Use it for |
| --- | --- |
| `KdTree` | Points of any number of coordinates, and the nearest of them |
| `Quadtree` | Points in a rectangle of the plane that come and go |
| `IntervalTree` | Stretches such as times or addresses, and what overlaps |

All three are plain values. `t .= add(p, v)` changes a tree in place when nothing else holds it.

## Points of any dimension: KdTree

```
pub opaque data KdTree<const D: Int, T>

pub data Near<T> = (
  at: List<Float>,
  value: T,
  distance: Float)
```

- `D` is the number of coordinates, and part of the type. A point is a `List<Float>`.
- A point of another size is a `bug`, and so is a coordinate that is a NaN.
- Two points may lie at one place.
- Distances are compared as squares. Where the squares are past the largest `Float`, a search is done again with all lengths shorter.
- Points are not removed. A `Quadtree` can do that.
- A `Seq` given walks the points in the order they were added.

**Building**

```
pub fn KdTree.empty<const D: Int, T>()
    : KdTree<D, T>
pub fn toKdTree<const D: Int, T>(
    xs: List<(List<Float>, T)>): KdTree<D, T>
pub fn add<const D: Int, T>(
    t: KdTree<D, T>, p: List<Float>, v: T)
    : KdTree<D, T>
pub fn depth<const D: Int, T>(
    t: KdTree<D, T>): Int
```

- `toKdTree` gives a tree of the least depth.
- `add` balances a part again now and then, so points may come in any order.

**Asking**

```
pub fn nearest<const D: Int, T>(
    t: KdTree<D, T>, p: List<Float>)
    : Near<T>
    | empty
pub fn nearestK<const D: Int, T>(
    t: KdTree<D, T>, p: List<Float>,
    k: Int): List<Near<T>>
pub fn within<const D: Int, T>(
    t: KdTree<D, T>, p: List<Float>,
    radius: Float)
    needs Yield<(List<Float>, T)>
pub fn inBox<const D: Int, T>(
    t: KdTree<D, T>, lo: List<Float>,
    hi: List<Float>)
    needs Yield<(List<Float>, T)>
```

- `nearestK` gives the nearest first, and fewer than `k` when the tree has fewer.
- `within` and `inBox` are generators. A point at the distance itself, or on a side of the box, counts.

```
for (p, name) in t.within([0.0, 0.0], 2.0)
  print("{name} at {p}")
```

## Points that come and go: Quadtree

```
pub opaque data Quadtree<T>

pub data Box = (x0: Float, y0: Float,
                x1: Float, y1: Float)
pub data Spot<T> =
  (x: Float, y: Float, value: T)

pub fn Quadtree.over<T>(area: Box)
    : Quadtree<T>
pub fn add<T>(t: Quadtree<T>, x: Float,
    y: Float, v: T): Quadtree<T>
    | outside
pub fn removeAt<T>(t: Quadtree<T>, x: Float,
    y: Float): Quadtree<T>
pub fn inBox<T>(t: Quadtree<T>, box: Box)
    needs Yield<Spot<T>>
pub fn depth<T>(t: Quadtree<T>): Int
```

- The area is fixed when the tree is made.
- `removeAt` takes out every point at that place.
- A box may reach out of the area.

```
let area = Box(0.0, 0.0, 100.0, 100.0)
var t = Quadtree.over<Str>(area)
t = t.add(3.0, 4.0, "shop")
  on outside => return
```

## Stretches: IntervalTree

```
pub opaque data IntervalTree<K, V>

pub data Interval<K, V> =
  (lo: K, hi: K, value: V)
```

- An interval holds its start and not its end, as the range `lo..hi` does. A start that is not before its end is a `bug`.
- `K` is any type with an `Ord` given: a number, an `Instant`, a text.
- An interval with the same two ends is there once. Many may overlap.
- A walk goes by start and then by end.

**Changing**

```
pub fn IntervalTree.empty<K, V>()
    : IntervalTree<K, V>
pub fn toIntervalTree<K, V>(
    xs: List<Interval<K, V>>)
    : IntervalTree<K, V> needs Ord<K>
pub fn put<K, V>(t: IntervalTree<K, V>,
    lo: K, hi: K, v: V)
    : IntervalTree<K, V> needs Ord<K>
pub fn remove<K, V>(t: IntervalTree<K, V>,
    lo: K, hi: K)
    : IntervalTree<K, V> needs Ord<K>
```

**Asking**

```
pub fn get<K, V>(t: IntervalTree<K, V>,
    lo: K, hi: K): V
    | none
    needs Ord<K>
pub fn overlapping<K, V>(
    t: IntervalTree<K, V>, lo: K, hi: K)
    needs Ord<K>, Yield<Interval<K, V>>
pub fn stabbing<K, V>(
    t: IntervalTree<K, V>, x: K)
    needs Ord<K>, Yield<Interval<K, V>>
pub fn anyOverlap<K, V>(
    t: IntervalTree<K, V>, lo: K, hi: K)
    : Interval<K, V>
    | none
    needs Ord<K>
pub fn depth<K, V>(
    t: IntervalTree<K, V>): Int
```

- `get` finds exactly this interval.
- `overlapping` yields all that share something with `lo..hi`. Intervals that only touch do not.
- `anyOverlap` gives one of them, and is the quick way to ask whether a stretch is free.

```
var day = IntervalTree.empty<Int, Str>()
day .= put(9, 10, "call")
day .= put(12, 14, "lunch")
for i in day.stabbing(13)
  print(i.value)          // lunch
```

## Exits

| Exit | Meaning |
| --- | --- |
| `empty` | `nearest` on a tree with no points |
| `none` | The interval is not there, or none overlaps |
| `outside` | The point is not in the area of the `Quadtree` |

## Prelude

The types only. `toKdTree` and `toIntervalTree` are imported by name.

```
KdTree  Near
IntervalTree  Interval
Quadtree  Spot  Box
```
