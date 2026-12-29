# core.list

`List<T>`: an ordered collection.

```
let xs = [3, 1, 2]
xs[0]            // 3
0 :: xs          // [0, 3, 1, 2]
xs + [4]         // [3, 1, 2, 4]
```

- `xs[i]`, `xs[a..b]`, `x :: xs`, `xs + ys` and the pattern `[first, ..]` are part of the language.
- An index out of range is a `bug`.
- `List<T>(capacity: n)` makes an empty list with room for `n` items.
- `size`, `isEmpty`, `has`, `map`, `filter` and the other functions that walk come from [seq](seq.md). A list answers `size` in constant time.

## Items

```
pub fn at<T>(xs: List<T>, i: Int): T | none
pub fn last<T>(xs: List<T>): T | empty
pub fn indexOf<T>(xs: List<T>, x: T): Int
    | none
    needs Eq<T>
```

- `at` is the index that takes an exit: `none` when `i` is out of range.
- `first` is in [seq](seq.md).

```
let top = stack.last orelse return
```

```
pub fn read<pinned T, U, ..R>(
    xs: &List<T>, i: Int,
    f: &T -> U ..R): U ..R | none
```

- `read` lends the element at `i` to `f`, as a borrow. The element stays where it is, so a list of unique values is read this way. `Shared` has a `read` of the same shape.
- A missing index is the exit `none`.

```
fn bump(cs: &List<Counter>): Int =
  cs.read(2) { c => c.next() }
    orelse 0
```

## A changed list

Each gives a new list.

```
pub fn push<pinned T>(xs: List<T>, x: T)
    : List<T>
pub fn take<T>(xs: List<T>, n: NonNegInt)
    : List<T>
pub fn drop<T>(xs: List<T>, n: NonNegInt)
    : List<T>
pub fn reverse<T>(xs: List<T>): List<T>
pub fn flatten<T>(xs: List<List<T>>)
    : List<T>
pub fn distinct<T>(xs: List<T>): List<T>
    needs Ord<T>
pub fn zip<A, B>(xs: List<A>, ys: List<B>)
    : List<(A, B)>
pub fn groupBy<T, K, ..R>(xs: List<T>,
    key: T -> K ..R)
    : Map<K, List<T>> ..R
    needs Ord<K>
```

- `push` adds at the end.
- `take` and `drop` with a count past the end take or drop everything. A count below zero is a `bug`.
- `distinct` keeps the first of each, in the order of the input.
- `zip` stops at the end of the shorter list.
- `groupBy` keeps the input order inside each group.

```
var out: List<Str> = []
out .= push("a")
```

## Changing in place

```
pub fn pop<pinned T>(xs: !List<T>): T | empty
pub fn popLast<T>(xs: !List<T>): T | empty
pub fn reserve<T>(xs: !List<T>, n: NonNegInt)
```

- `pop` removes and gives the first item, `popLast` the last.
- `reserve` makes room for `n` more items, so that adding them moves nothing. It is a hint: it changes no result. An `n` below zero is a `bug`.

```
var queue = [1, 2, 3]
let next = queue.pop() orelse return
```

## Sorting

```
pub data SortOrder =
  | Ascending | Descending

pub fn sort<T, ..R>(xs: List<T>,
    order: SortOrder = Ascending,
    less: (T, T) -> Bool ..R = less)
    : List<T> ..R
pub fn sortBy<T, K, ..R>(
    xs: List<T>, key: T -> K ..R,
    order: SortOrder = Ascending,
    less: (K, K) -> Bool ..R = less)
    : List<T> ..R
```

A comparer says what smaller means, and a direction says which end comes first.

- `order` is passed by position, and `less` by name.
- A call that leaves `less` out uses the given `Ord`, of the element for `sort` and of the key for `sortBy`.
- Both sorts are stable. Equal keys keep their input order in both directions.
- `sortBy` may call `key` many times for one element. Where the key is slow to work out, sort pairs of the key and the element.
- Floats sort in the total order of their `Ord`: `nan` first, then the smallest.

```
xs.sort(Descending)
hand.sortBy(.rank, Descending)
vs.sort(Descending, less: newer)
names.sort(less: collator(hu))
```

## Building

```
pub fn toMap<K, V>(xs: List<(K, V)>)
    : Map<K, V> needs Ord<K>
pub fn toSet<T>(xs: List<T>): Set<T>
    needs Ord<T>
```

- In `toMap`, a later pair with the same key replaces an earlier one.

A list of `n` copies of a value is `List.repeat(x, n)`, called on the type name.

```
pub fn List.repeat<T>(x: T, n: NonNegInt)
    : List<T>
```

```
let row = List.repeat(0, 8)
// [0, 0, 0, 0, 0, 0, 0, 0]
```

- `n` below zero is a `bug`.

## What it costs

A list is one block of memory.

- `size`, `xs[i]`, `last`, `popLast` and `push` on a `var` take the same time whatever the size.
- `pop` and the pattern `x :: rest` do not copy the rest, so a loop that takes a list apart from the front is linear.
- `x :: xs` copies `xs`. A loop that builds a list from the front takes the square of its size: add at the end with `push`, and `reverse` once.
- `has` and `indexOf` walk. For many questions make a set.
- A sort takes `n log n` comparisons.
