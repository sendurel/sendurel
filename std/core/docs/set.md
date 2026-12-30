# core.set

`Set<T>`: values with no repeats.

```
let seen = Set([1, 2])
let blank: Set<Int> = Set.empty
```

- An element needs `Ord`, and a set is walked in ascending order, by that `Ord`. A set keeps it, taken where the set is built.
- `has`, `size` and `isEmpty` come from [seq](seq.md). A set answers all three without walking.

## Functions

Each gives a new set.

```
pub fn add<T>(s: Set<T>, x: T): Set<T>
pub fn remove<T>(s: Set<T>, x: T): Set<T>
pub fn union<T>(a: Set<T>, b: Set<T>)
    : Set<T>
pub fn intersect<T>(a: Set<T>, b: Set<T>)
    : Set<T> needs Eq<T>
pub fn minus<T>(a: Set<T>, b: Set<T>)
    : Set<T> needs Eq<T>
pub fn toList<T>(s: Set<T>): List<T>
```

- `add` of an element that is there, and `remove` of one that is not, give the same set. So of two elements that the `Ord` calls equal, the first one stays.
- `minus` gives what is in `a` and not in `b`.
- `union` and `intersect` take time by the size of the smaller set. An element in both sets is the one of `a`.
- `toList` is in ascending order.

```
pub fn last<T>(s: Set<T>): T | empty
pub fn floor<T>(s: Set<T>, x: T): T | none
pub fn ceiling<T>(s: Set<T>, x: T): T
    | none
```

- `first` of [seq](seq.md) gives the smallest element, `last` the largest.
- `floor` gives the largest element that is not after `x`, `ceiling` the smallest one that is not before it.

```
let s = Set([10, 20, 30])
s.floor(25) orelse 0      // 20
s.ceiling(25) orelse 0    // 30
```

```
var seen: Set<Int> = Set.empty
for n in ids
  if seen.has(n) then return n
  seen .= add(n)
```
