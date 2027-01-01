# collections

Collections for narrower uses than the three of core: a table that hashes, a heap, a queue with two ends, a set of bits, a pool that hands out handles, sets that are joined, and a cache with room for a number of entries.

```
import std/collections { * }
```

Core has `List`, `Map` and `Set`. A `Map` and a `Set` keep their keys in order, and need `Ord`. Start with those.

Every collection here is a value, as the core ones are. A change gives a new value, and happens in place when nothing else holds the old one.

The current compiler has one exception. It is about an in-out parameter, such as `t: !Table<K, V>`. A change that gives back the new value copies the whole collection there: `t[k] = v`, `.= remove(k)`, `.= push(x)` or `.= put(k, v)`. In a loop this is slow for a large one. The same change of a function's own `var` is in place, and so is a function that takes the collection in-out, as `popFront`, `add` and `exchange` do.

```
var seen: Table<Str, Int> = Table.empty
for word in words
  seen[word] = (seen.get(word) orelse 0) + 1
```

## Table

A map that finds a key by its hash.

```
pub opaque data Table<K, V>

pub fn Table.empty<K, V>(
    capacity: NonNegInt = 0)
    : Table<K, V>

pub fn get<K, V>(t: Table<K, V>, k: K): V
    | none
    needs Hash<K>, Eq<K>
pub fn contains<K, V>(t: Table<K, V>, k: K)
    : Bool
    needs Hash<K>, Eq<K>
pub fn remove<K, V>(t: Table<K, V>, k: K)
    : Table<K, V>
    needs Hash<K>, Eq<K>
pub fn update<K, V, ..R>(
    t: Table<K, V>, k: K,
    default: V, f: V -> V ..R)
    : Table<K, V> ..R
    needs Hash<K>, Eq<K>
pub fn keys<K, V>(t: Table<K, V>): List<K>
pub fn values<K, V>(t: Table<K, V>)
    : List<V>
pub fn retain<K, V, ..R>(t: Table<K, V>,
    keep: (K, V) -> Bool ..R)
    : Table<K, V> ..R
pub fn toTable<K, V>(pairs: List<(K, V)>)
    : Table<K, V>
    needs Hash<K>, Eq<K>
pub fn read<K, V, U, ..R>(
    t: &Table<K, V>, k: K,
    f: &V -> U ..R): U ..R | none
    needs Hash<K>, Eq<K>
```

- `read` lends the value of a key to a block, as a borrow, and leaves it in the table. A missing key is the exit `none`.

- A key needs `Eq` and `Hash`. It does not need `Ord`.
- `t[k]` is the value of a key that must be there. A missing key is a `bug`. `t.get(k)` takes `none`.
- On a `var`, `t[k] = v` stores a value, and `t with [k: v]` gives a changed table.
- `get`, `contains`, a store and `remove` take constant time on average, and `size` constant time.
- The hash of a key changes with every run, since core hashes under a key drawn at the start. A sender cannot pick keys that all fall in one place, so a table may hold keys from outside.
- A table walks in the order its keys were first stored. A key stored again keeps its place. When the new key is equal and not the same, as with an `Eq` that ignores case, the first one stays and only the value changes. A `Map`, an `LruCache` and `DisjointSetsOf` do the same. So two runs of a program walk a table the same way.
- `remove` of a key that is not there gives the same table.
- `retain` gives the table with only the pairs that `keep` takes, in their order.
- `update` stores `f(v)` when the key holds `v`, and `f(default)` when it is missing, as on a `Map`. `f` has the only hold on the old value, so `t .= update(k, [], xs => xs.push(x))` grows a list in place.
- A table is a `Seq` of its pairs, so `size`, `isEmpty`, `map`, `filter` and a `for` loop work on it.
- Two tables are equal when they hold the same pairs, in any order.

```
var ages = [("ann", 30)].toTable
ages["bob"] = 41
ages = ages.remove("ann")
for (name, age) in ages
  print("{name}: {age}")
```

**Table or Map.** A `Map` walks in key order and can answer "the smallest key". A `Table` is quicker for a large set of keys with no order, such as the names of a program.

## Heap

A collection that gives its first item in order: the smallest, or the largest.

```
pub opaque data Heap<T>

pub fn Heap.empty<T>(): Heap<T>
    needs Ord<T>

pub fn heapBy<T, K>(
    key: keep T -> K,
    order: SortOrder = Ascending)
    : Heap<T>
    needs Ord<K>
pub fn toHeap<T>(xs: List<T>): Heap<T>
    needs Ord<T>

pub fn push<T>(h: Heap<T>, x: T): Heap<T>
pub fn pop<T>(h: !Heap<T>): T | empty
pub fn merge<T>(a: Heap<T>, b: Heap<T>)
    : Heap<T>
pub fn drain<T>(h: !Heap<T>): List<T>
pub fn peek<T>(h: Heap<T>): T | empty
pub fn size<T>(h: Heap<T>): Int
pub fn isEmpty<T>(h: Heap<T>): Bool
```

- A heap takes its order from its type: `Heap.empty` and `toHeap` use the `Ord` of `T`, smallest first. A named given in the type gives another order: `Heap<Int by reversed>` takes the largest first. Core declares `reversed` (Givens, Named givens).
- `heapBy(key)` orders by what `key` gives, which needs `Ord`. Its `order` is the `SortOrder` of core, as `sort` takes it: `Ascending` gives the smallest key first, and `Descending` the largest.
- A heap keeps the function that compares two items, so `push` and `pop` need nothing and an item of `heapBy` needs no order of its own.
- `pop` takes the first item out, and `peek` only reads it. Both take `empty` on an empty heap.
- Of two items that are equal in order, either may come first.
- `push` and `pop` take time in proportion to the logarithm of the size.
- A heap is not a `Seq`: it has one order, and reading it takes it apart.

```
var todo = heapBy<Job, Int>(.priority)
todo .= push(Job("write", 2))
todo .= push(Job("test", 1))
let next = todo.pop() orelse return
// next.name == "test"

var best: Heap<Int by reversed> =
  Heap.empty()
best .= push(3)
best .= push(7)
best.peek() orelse 0   // 7
```

`merge(a, b)` puts the items of `b` into `a`, in the order of `a`. `drain` empties a heap into a list, the first item first.

## Deque

A queue with two ends.

```
pub opaque data Deque<T>

pub fn Deque.empty<T>(): Deque<T>

pub fn toDeque<T>(xs: List<T>): Deque<T>

pub fn pushFront<T>(d: Deque<T>, x: T)
    : Deque<T>
pub fn pushBack<T>(d: Deque<T>, x: T)
    : Deque<T>
pub fn popFront<T>(d: !Deque<T>): T
    | empty
pub fn popBack<T>(d: !Deque<T>): T
    | empty
pub fn front<T>(d: Deque<T>): T | empty
pub fn back<T>(d: Deque<T>): T | empty
pub fn read<T, U, ..R>(
    d: &Deque<T>, i: Int,
    f: &T -> U ..R): U ..R | none
```

- `read` lends the item at an index from the front to a block, as a borrow. A missing index is the exit `none`.

- All four changes take constant time on average. On a `List`, only the back is cheap.
- `d[i]` is the item at an index from the front. An index out of range is a `bug`.
- A deque is a `Seq` from front to back, so it has `size` and `isEmpty`.
- Two deques are equal when they hold the same items in the same order.
- A queue is `pushBack` and `popFront`. A stack needs no deque: `push` and `popLast` of a `List` do it.

```
var line: Deque<Str> = Deque.empty
line .= pushBack("ann")
line .= pushBack("bob")
let first = line.popFront() orelse return
// "ann"
```

## BitSet

A fixed number of bits.

```
pub opaque data BitSet

// n bits, all off
pub fn BitSet.sized(n: NonNegInt): BitSet

pub fn capacity(b: BitSet): Int
pub fn count(b: BitSet): Int
pub fn any(b: BitSet): Bool
pub fn all(b: BitSet): Bool
pub fn nextOne(b: BitSet,
    from: NonNegInt): Int | none
pub fn shiftUp(b: BitSet, n: NonNegInt)
    : BitSet
pub fn shiftDown(b: BitSet, n: NonNegInt)
    : BitSet
pub fn ones(b: BitSet): List<Int>
```

- `bits[i]` gives a `Bool`. A bad index is a `bug`.
- On a `var`, `bits[i] = true` changes one bit, and `bits with [i: true]` gives a changed set.
- `&`, the bar, `^` and `~` work between two sets of the same size. A different size is a `bug`.
- `capacity` is the number of bits. `count` is how many are on, `any` is true when one is on, and `all` when every one is.
- It has a `Seq` given. `for i in bits` walks the positions that are on, in order, and `bits.size` is `count`. `bits.has(i)` is the bit at `i`, and false outside the set.
- `ones` gives the positions that are on, as a list.
- It shows as its bits from index 0: `BitSet.sized(4)` with bit 1 on is `0100`.

```
var seen = BitSet.sized(n)
seen[i] = true
if seen[j] then skip(j)
for i in seen
  visit(i)

let both = a & b
let left = seen.count
```

`nextOne(b, from)` is the first bit that is on at `from` or after it. `shiftUp(b, n)` moves bit `i` to `i + n`, and `shiftDown` to `i - n`. The set keeps its size, and the bits that leave it are gone.

## Pool

A pool owns its values and hands out a handle for each. A handle names one value, and goes stale when the value is removed.

```
pub opaque data Pool<T>
pub opaque data Handle<T>

pub fn Pool.empty<T>(): Pool<T>

pub fn add<T>(p: !Pool<T>, v: T): Handle<T>
pub fn remove<T>(p: !Pool<T>,
                 h: Handle<T>): T | none
pub fn contains<T>(p: Pool<T>, h: Handle<T>): Bool
pub fn get<T>(p: Pool<T>, h: Handle<T>): T
    | none
pub fn update<T, ..R>(p: !Pool<T>,
    h: Handle<T>, f: T -> T ..R)
    : () ..R | none
pub fn handles<T>(p: Pool<T>)
    : List<Handle<T>>
pub fn values<T>(p: Pool<T>): List<T>
pub fn read<T, U, ..R>(p: &Pool<T>,
    h: Handle<T>, f: &T -> U ..R)
    : U ..R | none
```

- `p.add(v)` puts the value in the pool and gives its handle. The pool is changed in place, as `d.popFront()` changes a `Deque`.
- `p[h]` gives the value. A stale handle is a `bug`.
- `p.get(h)` takes the exit `none` for a stale handle, as `get` of a `Map` does for a missing key.
- `p[h] = v` and `p with [h: v]` change the value of a handle. A stale handle is a `bug`.
- `p.read(h, f)` lends the value to a block, as a borrow. A stale handle is the exit `none`.
- `p.update(h, f)` gives the value to `f` and puts what `f` gives in its place. `f` may change the value in place, so no copy of it is kept: when `f` leaves by an exit or a bug, the value is removed and `h` is stale.
- `p.remove(h)` takes the value out and gives it. Every copy of `h` is stale from then on, and `remove` of it takes the exit `none`.
- A slot that is freed is used again by the next `add`, the last freed first, with a new generation. A stale handle never finds the new value.
- `p.contains(h)` is true for a handle that names a value now.
- It has a `Seq` given of the pairs `(handle, value)` in slot order: `for (h, v) in p`. `p.size` is the number of values.
- `Handle<T>` has `Eq`, `Hash` and `Show`, so it is a key of a `Table`. It shows as the slot and the generation, `3:1`.
- A handle holds the number of its pool, so one of another pool is stale.

```
var nodes: Pool<Node> = Pool.empty
let root = nodes.add(Node("root"))
let leaf = nodes.add(Node("leaf"))
let _ = nodes.remove(leaf) orelse return
nodes.get(leaf) orelse Node("gone")
```

`update(p, h, f)` changes a value in its place: `f` has the only hold on the old value. It takes `none` for a stale handle.

## DisjointSets

The items `0..n` split into sets that do not overlap. Two sets are joined and never split.

```
pub opaque data DisjointSets

pub fn DisjointSets.sized(n: NonNegInt)
    : DisjointSets

pub fn union(s: !DisjointSets, a: Int,
             b: Int): Bool
pub fn same(s: !DisjointSets, a: Int,
            b: Int): Bool
pub fn find(s: !DisjointSets, x: Int): Int
pub fn sizeOf(s: !DisjointSets, x: Int): Int
pub fn add(s: !DisjointSets): Int
pub fn count(s: DisjointSets): Int
pub fn items(s: DisjointSets): Int
pub fn groups(s: DisjointSets)
    : List<List<Int>>
```

- `union` joins the sets of two items, and gives false when they were one set. `same` says whether two items are in one set.
- `find` gives the item that stands for a set. `sizeOf` is the number of items in the set of `x`.
- `add` puts in an item, in a set of its own, and gives its number.
- `count` is the number of sets, and `items` the number of items.
- `groups` gives the sets as lists, each in ascending order, ordered by their smallest items.
- An item that is not there is a `bug`.
- A lookup shortens the way to the item that stands for the set, so it takes the value in-out. A step takes almost constant time.

```
var s = DisjointSets.sized(4)
s.union(0, 1)     // true
same(!s, 1, 0)    // true
s.count           // 3 sets
sizeOf(!s, 0)     // 2
add(!s)           // a new item, 4
s.groups          // [[0, 1], [2], ...]
```

**Over keys.** `DisjointSetsOf<K>` does the same over keys with `Hash` and `Eq`. `items` counts its keys, and `find` gives the key that stands for a set, or takes `none` for a key that was never added.

```
pub opaque data DisjointSetsOf<K>

pub fn DisjointSetsOf.empty<K>()
    : DisjointSetsOf<K>

pub fn addKey<K>(s: !DisjointSetsOf<K>,
                 k: K)
    needs Hash<K>, Eq<K>
```

- `union`, `same`, `count`, `sizeOf` and `groups` are as above, with keys for items.
- `union` adds a key that is new, and `addKey` adds one alone.
- `same` of a key that was never added is true only with itself. `sizeOf` takes the exit `none` for it.
- `groups` gives the sets in the order in which the keys were added.

```
var k = DisjointSetsOf.empty<Str>()
k.union("a", "b")
same(!k, "a", "c")   // false
```

## LruCache

A map with room for a number of entries. When it is full, a new key takes the place of the entry that was not used for the longest time.

```
pub opaque data LruCache<K, V>

pub fn LruCache.empty<K, V>(
    capacity: PositiveInt): LruCache<K, V>

pub fn get<K, V>(c: !LruCache<K, V>, k: K)
    : V | none
    needs Hash<K>, Eq<K>
pub fn peek<K, V>(c: LruCache<K, V>, k: K)
    : V | none
    needs Hash<K>, Eq<K>
pub fn contains<K, V>(c: LruCache<K, V>,
    k: K): Bool
    needs Hash<K>, Eq<K>
pub fn put<K, V>(c: LruCache<K, V>, k: K,
    v: V): LruCache<K, V>
    needs Hash<K>, Eq<K>
pub fn exchange<K, V>(c: !LruCache<K, V>,
    k: K, v: V): Option<(K, V)>
    needs Hash<K>, Eq<K>
pub fn remove<K, V>(c: LruCache<K, V>,
    k: K): LruCache<K, V>
    needs Hash<K>, Eq<K>
pub fn popOldest<K, V>(c: !LruCache<K, V>)
    : (K, V) | empty
pub fn keys<K, V>(c: LruCache<K, V>)
    : List<K>
pub fn capacity<K, V>(c: LruCache<K, V>)
    : Int
```

- A capacity below 1 is a `bug`.
- `get` counts as a use, so it changes the cache and takes it in-out. `peek` and `contains` do not count.
- `put` counts as a use, also for a key that is there.
- `exchange` stores as `put` does, and hands back the entry it dropped, or `None`.
- `popOldest` takes the oldest entry out, and takes `empty` when there is none.
- A cache is a `Seq` of its pairs, from the newest to the oldest, and `keys` has the same order. `size` is the number of entries now, and `capacity` the most it holds.
- Two caches are equal when they answer every call the same way from now on.
- Every step takes the same time on average, whatever the size.
- A cache is a value. For one that several tasks share, `ext/collections` has `SharedLru`, and `LfuCache` drops the entry used the fewest times.

```
var c = LruCache.empty<Str, Int>(2)
c .= put("a", 1)
c .= put("b", 2)
let a = c.get("a") orelse 0  // newest
c .= put("c", 3)     // drops "b"
assert c.keys == ["c", "a"]
```

## Prelude

`import std/collections { * }` brings these names:

```
Table  Heap  Deque  BitSet  Pool  Handle
DisjointSets  DisjointSetsOf  LruCache
```

The functions are called with a dot and need no import, except `heapBy`.
