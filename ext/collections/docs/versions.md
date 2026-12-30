# versions

Structures that keep their past: a history with branches, a vector whose versions share their parts, a queue whose past can be changed, and an array with all its versions.

```
import ext/collections.versions.history { History }

var h = History.of("a")
h .= commit("ab")
h .= undo()
h .= commit("ac")
assert h.current == "ac"
assert h.at(1) == "ab"
```

Every value of the language stays as it was when a changed one is made from it, so `let old = m` keeps a version. This package is for many versions at once.

| Module | Type | What it is for |
| --- | --- | --- |
| `versions.history` | `History` | Numbered versions of any value, undo and branches |
| `versions.vector` | `TrieVector` | A list whose versions share most of their items |
| `versions.retro` | `RetroQueue` | A queue with operations put into its past |
| `versions.fat` | `FatArray` | An array of a fixed size that keeps every version |

## A history

```
pub fn History.of<T>(first: T): History<T>
pub fn commit<T>(h: History<T>, v: T)
    : History<T>
pub fn current<T>(h: History<T>): T
pub fn version<T>(h: History<T>): Int
pub fn at<T>(h: History<T>, n: Int): T
    | none
pub fn undo<T>(h: History<T>): History<T>
    | none
pub fn redo<T>(h: History<T>): History<T>
    | none
pub fn checkout<T>(h: History<T>, n: Int)
    : History<T> | none
```

- Versions are numbered from 0, in the order they were made. No version is ever dropped.
- `commit` makes a version after the present one. After an `undo` or a `checkout` this starts a branch.
- `redo` goes to the version that the last `undo` left, or that was made last from here.
- `parent`, `children`, `path` and `commonParent` read the tree of versions.
- A version costs what the value does not share with the one before. A tree map shares all but a few nodes.
- A walk gives each version with its number.

## A vector with shared parts

```
pub fn TrieVector.empty<T>()
    : TrieVector<T>
pub fn push<T>(v: TrieVector<T>, x: T)
    : TrieVector<T>
pub fn popLast<T>(v: !TrieVector<T>): T
    | empty
pub fn at<T>(v: TrieVector<T>, i: Int): T
    | none
pub fn stored<T>(v: TrieVector<T>,
    i: Int, x: T): TrieVector<T>
pub fn toTrieVector<T>(xs: List<T>)
    : TrieVector<T>
```

- The items stand in a tree with 32 children a node, and the last ones beside it.
- `v[i]` reads an item and `v[i] = x` changes one. An index out of range is a `bug`.
- A `List` is faster in every step while no old version is kept. Changing a `List` that is shared copies all its items. Here it copies a few pieces of 32.

```
let old = (0..1000).toList.toTrieVector
var v = old
v .= stored(500, 0)
assert old[500] == 500
```

## A queue with a past

```
pub data Op<T> =
  | Push(x: T)
  | Pop

pub fn putAt<T>(q: RetroQueue<T>,
    time: Int, op: Op<T>): RetroQueue<T>
pub fn removeAt<T>(q: RetroQueue<T>,
    time: Int): RetroQueue<T>
pub fn first<T>(q: RetroQueue<T>): T
    | empty
pub fn firstAt<T>(q: RetroQueue<T>,
    time: Int): T | empty
pub fn sizeAt<T>(q: RetroQueue<T>,
    time: Int): Int
```

- Each time has at most one operation. A second `putAt` for a time replaces the first.
- A `Pop` that finds the queue empty does nothing. It counts again when a push is put before it.
- `first`, `size` and a walk speak of the queue after all operations. `firstAt` and `sizeAt` speak of any moment.
- `operations` gives all that happened, in the order of time.

```
var q = RetroQueue.empty<Str>()
  .putAt(10, Push("b"))
  .putAt(20, Pop)
assert q.isEmpty
q .= putAt(5, Push("a"))
assert q.toList == ["b"]
```

## An array with all its versions

```
pub fn toFatArray<T>(xs: List<T>)
    : FatArray<T>
pub fn stored<T>(a: FatArray<T>, i: Int,
    x: T): FatArray<T>
pub fn at<T>(a: FatArray<T>,
    version: Int, i: Int): T | none
pub fn snapshot<T>(a: FatArray<T>,
    version: Int): List<T> | none
pub fn version<T>(a: FatArray<T>): Int
```

- Each change makes the next version. Only the newest version is changed, and all are read.
- A change adds one value to one cell. A read of an old version searches in that cell by halves.

## Exits

| Exit | Meaning |
| --- | --- |
| `none` | There is no such version, index, parent or redo |
| `empty` | The queue or the vector has no items |
