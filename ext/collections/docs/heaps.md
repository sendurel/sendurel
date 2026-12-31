# heaps

Heaps beyond the binary `Heap` of `std/collections`: wider ones, ones that merge, and ones whose items can come forward after they are in.

```
import ext/collections.heaps.dary
import ext/collections.heaps.pairing
import ext/collections.heaps.fibonacci
import ext/collections.heaps.indexed
import ext/collections.heaps.minmax
```

A program most often takes the smallest item again and again.

```
// src/app/main.sndl
import ext/collections.heaps.dary { DaryHeap }

fn main() =
  var todo = DaryHeap.empty<Int>()
  for x in [3, 1, 2]
    todo .= push(x)
  loop
    print(todo.pop() orelse break)
```

## Which heap to take

| Heap | Take it when |
| --- | --- |
| `DaryHeap` | Items only go in and come out. It is the fastest here |
| `IndexedHeap` | Each item has a small number of its own, as a node of a graph, and may change |
| `MinMaxHeap` | Both the first and the last item are taken |
| `PairingHeap` | Two heaps are merged often |
| `FibonacciHeap` | Items come forward very often and have no number of their own |

## Shared rules

- The first item is the smallest by the `Ord` of the items. A name in the type gives another order: `DaryHeap<Int by reversed>`.
- `daryHeapBy`, `pairingHeapBy`, `fibonacciHeapBy` and `indexedHeapBy` order by a key, `Ascending` or `Descending`. `minMaxHeapBy` takes the key alone.
- A heap keeps its order, so `push` and `pop` need none.
- `pop` takes the first item off and changes the variable. `peek` only reads it. A `MinMaxHeap` has `popFirst` and `first` for them. Both take the exit `empty`.
- A `for` over a heap, and `toList`, give the items in order, first to last. The heap stays as it is. The walk pops from a copy, so it costs what the pops cost.
- Items that are equal by the order come out in any order among themselves.
- A heap has no `Eq`, since it holds the function that orders it. Compare `toList` of the two.

```
let h = [4, 2, 9].toDaryHeap
assert h.toList == [2, 4, 9]
assert h.size == 3
```

## DaryHeap

A heap in a flat list whose nodes have a chosen number of children.

```
pub opaque data DaryHeap<T>

pub fn DaryHeap.empty<T>(arity: Int = 4)
    : DaryHeap<T> needs Ord<T>
pub fn toDaryHeap<T>(xs: List<T>,
    arity: Int = 4): DaryHeap<T>
    needs Ord<T>
pub fn push<T>(h: DaryHeap<T>, x: T)
    : DaryHeap<T>
pub fn pop<T>(h: !DaryHeap<T>): T | empty
pub fn peek<T>(h: DaryHeap<T>): T | empty
pub fn replaceTop<T>(h: !DaryHeap<T>, x: T)
    : T | empty
pub fn pushPop<T>(h: !DaryHeap<T>, x: T): T
pub fn arity<T>(h: DaryHeap<T>): Int
```

- A wider heap is less deep. `push` compares less, and `pop` compares more at each level.
- An arity below two is a `bug`.
- `toDaryHeap` takes a time that grows with the size alone.
- `replaceTop` is a `pop` and then a `push`, in one walk. An empty heap does not get the item.
- `pushPop` is a `push` and then a `pop`. It keeps the best items of a long row:

```
// the three largest
fn best(xs: List<Int>): List<Int> =
  var h = xs.take(3).toDaryHeap
  for x in xs.drop(3)
    let _ = h.pushPop(x)
  h.toList
```

## PairingHeap

A tree of plain values, in which no item comes before the one above it.

```
pub opaque data PairingHeap<T>

pub fn PairingHeap.empty<T>()
    : PairingHeap<T> needs Ord<T>
pub fn toPairingHeap<T>(xs: List<T>)
    : PairingHeap<T> needs Ord<T>
pub fn push<T>(h: PairingHeap<T>, x: T)
    : PairingHeap<T>
pub fn merge<T>(a: PairingHeap<T>,
                b: PairingHeap<T>)
    : PairingHeap<T>
pub fn pop<T>(h: !PairingHeap<T>): T | empty
pub fn peek<T>(h: PairingHeap<T>): T | empty
```

- `push` and `merge` are one comparison each.
- One `pop` may take long. A row of them takes a time for each that grows with the logarithm of the size.
- `merge` keeps the order of its first heap. The two must have the same order, which is not checked.

```
let a = [5, 1].toPairingHeap
let b = [4, 2].toPairingHeap
assert a.merge(b).toList == [1, 2, 4, 5]
```

## FibonacciHeap

A heap that gives a handle for each item.

```
pub opaque data FibonacciHeap<T>
pub opaque data HeapHandle<T>
  derives Eq, Hash

pub fn FibonacciHeap.empty<T>()
    : FibonacciHeap<T> needs Ord<T>
pub fn toFibonacciHeap<T>(xs: List<T>)
    : FibonacciHeap<T> needs Ord<T>
pub fn push<T>(h: !FibonacciHeap<T>, x: T)
    : HeapHandle<T>
pub fn pop<T>(h: !FibonacciHeap<T>)
    : T | empty
pub fn peek<T>(h: FibonacciHeap<T>)
    : T | empty
pub fn get<T>(h: FibonacciHeap<T>,
    k: HeapHandle<T>): T | none
pub fn decreaseKey<T>(h: FibonacciHeap<T>,
    k: HeapHandle<T>, x: T)
    : FibonacciHeap<T> | none
pub fn remove<T>(h: !FibonacciHeap<T>,
    k: HeapHandle<T>): T | none
pub fn merge<T>(h: !FibonacciHeap<T>,
    other: FibonacciHeap<T>)
    : (keep HeapHandle<T> -> HeapHandle<T>)
```

- `push` changes the variable, since it gives the handle back.
- A handle is stale once its item has left the heap. `get`, `decreaseKey` and `remove` take the exit `none` for it. It never finds the next item, as a `Handle` of `Pool`.
- A handle belongs to the heap that gave it. Another heap may take it for one of its own items.
- `decreaseKey` with an item that comes later than the old one is a `bug`.
- `push` and `decreaseKey` take a constant time, over a row of calls. `pop` and `remove` take one that grows with the logarithm of the size.
- `merge` copies the slots of `other`, so its time grows with them. It gives a function that turns a handle of `other` into one of `h`. The two must have the same order, which is not checked.

```
var h = FibonacciHeap.empty<Int>()
let a = h.push(10)
let b = h.push(20)
h = h.decreaseKey(b, 5)
  orelse bug("b is in the heap")
assert (h.pop() orelse 0) == 5
```

`orelse h` there gives the same answer, but the old heap is then kept for the fallback, and each call copies it.

## IndexedHeap

A binary heap that holds one item for each id, a number from 0 up.

```
pub opaque data IndexedHeap<T>

pub fn IndexedHeap.empty<T>()
    : IndexedHeap<T> needs Ord<T>
pub fn toIndexedHeap<T>(
    xs: List<(Int, T)>)
    : IndexedHeap<T> needs Ord<T>
pub fn put<T>(h: IndexedHeap<T>, id: Int,
    x: T): IndexedHeap<T>
pub fn decreaseKey<T>(h: IndexedHeap<T>,
    id: Int, x: T): IndexedHeap<T> | none
pub fn pop<T>(h: !IndexedHeap<T>)
    : (Int, T) | empty
pub fn peek<T>(h: IndexedHeap<T>)
    : (Int, T) | empty
pub fn remove<T>(h: !IndexedHeap<T>,
    id: Int): T | none
pub fn get<T>(h: IndexedHeap<T>, id: Int)
    : T | none
pub fn contains<T>(h: IndexedHeap<T>, id: Int)
    : Bool
```

- `put` adds an item, or changes the one that is there, to an earlier or a later one.
- `decreaseKey` is `put` for an id that must be there and an item that comes no later. A later one is a `bug`.
- The heap keeps a number for each id up to the largest one. An id below zero is a `bug`.

```
var h = IndexedHeap.empty<Int>()
h .= put(0, 50)
h .= put(7, 20)
h .= put(0, 10)
assert h.toList == [(0, 10), (7, 20)]
```

## MinMaxHeap

A heap with two ends, in a flat list.

```
pub opaque data MinMaxHeap<T>

pub fn MinMaxHeap.empty<T>()
    : MinMaxHeap<T> needs Ord<T>
pub fn toMinMaxHeap<T>(xs: List<T>)
    : MinMaxHeap<T> needs Ord<T>
pub fn push<T>(h: MinMaxHeap<T>, x: T)
    : MinMaxHeap<T>
pub fn popFirst<T>(h: !MinMaxHeap<T>)
    : T | empty
pub fn popLast<T>(h: !MinMaxHeap<T>)
    : T | empty
pub fn first<T>(h: MinMaxHeap<T>): T | empty
pub fn last<T>(h: MinMaxHeap<T>): T | empty
```

- `first` and `last` take a constant time.
- `toMinMaxHeap` takes a time that grows with the size alone.

```
var h = [5, 1, 9, 3].toMinMaxHeap
assert (h.popLast() orelse -1) == 9
assert (h.popFirst() orelse -1) == 1
assert h.toList == [3, 5]
```

## Exits

| Exit | Meaning |
| --- | --- |
| `empty` | The heap has no items |
| `none` | The handle is stale, or the id has no item |

## Prelude

The names that `import ext/collections.heaps.<module> { * }` brings.

```
heaps.dary        DaryHeap
heaps.pairing     PairingHeap
heaps.fibonacci   FibonacciHeap, HeapHandle
heaps.indexed     IndexedHeap
heaps.minmax      MinMaxHeap
```
