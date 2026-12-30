# collections

Data structures beyond those of `std/collections`: search trees, heaps, range structures, caches, versions, spatial indexes, sketches and succinct structures. Each is plain data with value semantics, changed in place when it has one owner.

```
import ext/collections.trees.avl { AvlMap }
```

A program most often keeps a sorted map and asks for a key or its neighbors.

```
// src/app/main.sndl
import ext/collections.trees.avl { AvlMap }

fn main() =
  var ages = AvlMap.empty<Str, Int>()
  ages .= put("ann", 31)
  ages .= put("bob", 27)
  let (name, _) = ages.first() orelse return
  print(name)
```

## Contents

| Page | What it holds |
| --- | --- |
| [trees](docs/trees.md) | AVL, red-black, treap, splay, B-tree and B+ tree maps, a skip list, a tree of any value |
| [heaps](docs/heaps.md) | d-ary, pairing, Fibonacci, indexed and min-max heaps |
| [ranges](docs/ranges.md) | Fenwick tree, segment trees, sparse table |
| [caches](docs/caches.md) | An LFU cache, an LRU cache shared between tasks |
| [versions](docs/versions.md) | A history of versions, a trie vector, a retroactive queue, a fat-node array |
| [spatial](docs/spatial.md) | k-d tree, interval tree, quadtree |
| [sketches](docs/sketches.md) | Bloom filter, HyperLogLog, count-min sketch |
| [succinct](docs/succinct.md) | Rank and select, Elias-Fano, van Emde Boas and Eytzinger layouts |

## Shared rules

- A function that only changes a structure gives the changed one back: `m .= put(k, v)`. One that also hands something back takes it in-out: `h.pop()`.
- A lookup that can miss takes the exit `none`, and taking from an empty structure the exit `empty`.
- A structure with a `Seq` given is walked with `for`, and has `size` and `isEmpty`.
- `bench/` holds one small program for each structure. `ext/scripts/count.sh ext/collections` counts their instructions.
