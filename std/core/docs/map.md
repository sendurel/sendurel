# core.map

`Map<K, V>`: values by key.

```
let ages = ["ann": 31, "bob": 27]
ages["ann"]                  // 31
ages with ["cy": 40]
let blank: Map<Str, Int> = [:]
```

- `m[k]`, `m with [k: v]`, the literals `["a": 1]` and `[:]`, and `Map.empty` are part of the language.
- `m[k]` is a `bug` when the key is missing, as `xs[i]` is on a list. `m.get(k)` takes the exit `none`.
- A key needs `Ord`.
- `keys`, `values`, `entries` and a `for` loop go in ascending key order, by the `Ord` of the key type. A map keeps that `Ord`, taken where the map is built, so it walks in the order `sort` gives.
- A new value for a key that is there keeps the key of the map. It shows only when the `Ord` of the key calls two different values equal.
- A map is a `Seq` of its pairs, so the functions of [seq](seq.md) work on it.
- Finding, storing and removing a key takes time that grows with the logarithm of the size.

## Looking up

```
pub fn get<K, V>(m: Map<K, V>, k: K): V
    | none
pub fn has<K, V>(m: Map<K, V>, k: K): Bool
pub fn keys<K, V>(m: Map<K, V>): List<K>
pub fn values<K, V>(m: Map<K, V>): List<V>
pub fn entries<K, V>(m: Map<K, V>)
    : List<(K, V)>
```

- `has` on a map takes a key. It is the map's own function, so a call on a map picks it over the `has` of `Seq`.
- `read` lends the value of a key to a block, as a borrow, and leaves it in the map. A missing key is the exit `none`.

```
pub fn read<K, V, U, ..R>(
    m: &Map<K, V>, k: K,
    f: &V -> U ..R): U ..R | none
```

```
let age = ages.get(name) orelse 0
```

## By the order of the keys

```
pub fn last<K, V>(m: Map<K, V>): (K, V)
    | empty
pub fn floor<K, V>(m: Map<K, V>, k: K)
    : (K, V) | none
pub fn ceiling<K, V>(m: Map<K, V>, k: K)
    : (K, V) | none
pub fn between<K, V>(m: Map<K, V>,
    lo: K, hi: K): List<(K, V)>
```

- `first` of [seq](seq.md) gives the pair with the smallest key, `last` the one with the largest. Both take the exit `empty`.
- `floor` gives the pair with the largest key that is not after `k`, `ceiling` the one with the smallest key that is not before it. Neither needs `k` to be in the map.
- `between` gives the pairs from `lo` up to, but not with, `hi`. It is empty when `hi` is not after `lo`.
- Each finds its place by a search, so it does not walk the map.

```
let rates = [0: 0, 1000: 20, 5000: 40]
let (_, rate) = rates.floor(1200)
  orelse (0, 0)
// 20
```

## A changed map

Each gives a new map.

```
pub fn update<K, V, ..R>(m: Map<K, V>,
    k: K, default: V, f: V -> V ..R)
    : Map<K, V> ..R
pub fn remove<K, V>(m: Map<K, V>, k: K)
    : Map<K, V>
pub fn merge<K, V>(a: Map<K, V>,
    b: Map<K, V>)
    : Map<K, V>
pub fn mapValues<K, V, W, ..R>(
    m: Map<K, V>, f: V -> W ..R)
    : Map<K, W> ..R needs Ord<K>
```

- `update` stores `f(v)` when the key holds `v`, and `f(default)` when the key is missing.
- `remove` of a key that is not there gives the same map.
- In `merge`, a key in both takes the value of `b`.
- `mapValues` calls `f` in the order of the keys. It walks the map once and searches for no key.

```
var counts: Map<Str, Int> = [:]
for w in words
  counts .= update(w, 0, n => n + 1)
// a new word counts 1
```
