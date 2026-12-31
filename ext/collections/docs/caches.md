# caches

Maps with room for a fixed number of entries, which drop an entry when they are full. The plain one, `LruCache`, is in `std/collections`.

```
import ext/collections.caches.lfu { LfuCache }

var c = LfuCache.empty<Str, Int>(2)
c .= put("a", 1)
c .= put("b", 2)
let a = c.get("a")   // "a" has two uses
c .= put("c", 3)     // drops "b"
assert c.keys == ["a", "c"]
```

- A capacity below 1 is a `bug`.
- The keys need `Hash` and `Eq`. Every step takes the same time, whatever the size of the cache.
- An `LfuCache` is a value. A copy that is kept does not change with the cache. `SharedLru` is a handle that tasks share.

| Module | Type | What it drops |
| --- | --- | --- |
| `caches.lfu` | `LfuCache` | The entry used the fewest times |
| `caches.shared` | `SharedLru` | The entry not used for the longest time, for several tasks |

## Types

`LfuCache<K, V>` counts the uses of each entry. Of the entries used as often as each other, the one not used for the longest time goes first. A walk starts with the most used.

```
pub opaque data LfuCache<K, V>
```

`SharedLru<K, V>` is one cache behind a handle. A copy of the handle is the same cache.

```
pub opaque data SharedLru<K, V>
```

`LfuCache` has the givens `Seq` and `Eq`. Two caches are equal when they answer every call the same way from now on.

## Reading and storing

```
pub fn get<K, V>(c: !LfuCache<K, V>,
    k: K): V | none
pub fn peek<K, V>(c: LfuCache<K, V>,
    k: K): V | none
pub fn contains<K, V>(c: LfuCache<K, V>,
    k: K): Bool
pub fn put<K, V>(c: LfuCache<K, V>,
    k: K, v: V): LfuCache<K, V>
pub fn exchange<K, V>(c: !LfuCache<K, V>,
    k: K, v: V): Option<(K, V)>
pub fn remove<K, V>(c: LfuCache<K, V>,
    k: K): LfuCache<K, V>
pub fn popWorst<K, V>(
    c: !LfuCache<K, V>): (K, V) | empty
```

- `get` counts as a use, so it changes the cache and takes it in-out. `peek` and `contains` do not count.
- `put` counts as a use, also for a key that is there.
- `exchange` stores as `put` does, and hands back the entry it dropped, or `None`.
- `popWorst` takes out the entry used the fewest times.
- `keys` gives the keys in the order of a walk, `capacity` the most entries, and `size` the number of entries now.
- `uses` is the number of uses of a key.

```
var c = LfuCache.empty<Int, Str>(1)
c .= put(1, "one")
let out = c.exchange(2, "two")
assert out == Some((1, "one"))
```

## A cache that tasks share

```
pub fn get<K, V>(c: SharedLru<K, V>,
    k: K): V | none
pub fn put<K, V>(c: SharedLru<K, V>,
    k: K, v: V)
pub fn remove<K, V>(c: SharedLru<K, V>,
    k: K)
pub fn snapshot<K, V>(
    c: SharedLru<K, V>): LruCache<K, V>

pub fn getOrCompute<K, V, ..R>(
    c: SharedLru<K, V>, k: K,
    body: {V ..R}): V ..R
pub fn getOrComputeOnce<K, V, ..R>(
    c: SharedLru<K, V>, k: K,
    body: {V ..R}): V ..R
    needs Async
```

- Each function is one step for the other tasks, but for the block of the last two. The block may wait, and the other tasks use the cache meanwhile.
- With `getOrCompute`, tasks that miss one key at the same time each run their block. The first value stored is the one that all get.
- With `getOrComputeOnce`, one of them runs its block and the others wait for its value.
- When that block ends with an exit, a `bug` or a cancel, one of those that wait runs its own.
- A block of `getOrComputeOnce` that asks for its own key waits for itself for ever.
- `snapshot` is the cache as a value, as it is at that moment.

```
let pages =
  SharedLru.empty<Str, Str>(100)

fn page(url: Str): Str needs Async, Net =
  pages.getOrComputeOnce(url) {
    fetch(url)
  }
```

## Exits

| Exit | Meaning |
| --- | --- |
| `none` | The key is not in the cache |
| `empty` | The cache has no entries |
