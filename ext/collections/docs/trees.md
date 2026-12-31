# trees

Sorted maps as six kinds of search tree and as a skip list, and a tree of any value with a cursor.

```
import ext/collections.trees.avl
import ext/collections.trees.rose
import ext/collections.trees.skiplist
```

## Which map

| Type | Module | Take it when |
| --- | --- | --- |
| `AvlMap` | `collections.trees.avl` | in doubt: the fastest lookups, and even changes |
| `RedBlackMap` | `collections.trees.redblack` | the classic one; puts as fast, removals slower |
| `TreapMap` | `collections.trees.treap` | maps are split at a key or joined |
| `SplayMap` | `collections.trees.splay` | a few keys take most of the lookups |
| `BTreeMap` | `collections.trees.btree` | the shape of a database page is wanted |
| `BPlusMap` | `collections.trees.bplus` | slices of the keys are read in order |
| `SkipList` | `collections.trees.skiplist` | the map is a queue: the smallest pair goes out in a few steps |

All seven have the same functions, but `SkipList` has no `popLast` and no `depth`:

- `Xxx.empty()`, `xs.toXxx`: a new map. `BTreeMap.empty(degree)` and `BPlusMap.empty(degree)` take a minimum degree, 16 when left out, a `bug` below 2. `TreapMap.empty(seed)` takes the seed of its priorities, and `SkipList.empty(seed)` that of its heights.
- `put`, `remove`, `m[k] = v`: the changed map, in place when it has one owner. `m .= put(k, v)`.
- `get` (exit `none`), `contains`, `m[k]` (a `bug` when missing).
- `first`, `last` (exit `empty`), `floor`, `ceiling` (exit `none`): pairs at the ends and next to a key.
- `between(lo, hi)`: the pairs from `lo` to before `hi`, as a list.
- `popFirst`, `popLast`: in-out, take a pair out (exit `empty`).
- `depth`: nodes on the longest way down; for a B-tree, levels.
- `for (k, v) in m`: ascending keys. `==` compares the pairs, not the shape.

What is special:

- `TreapMap`: `m.split(k)` gives the pairs before `k` and the others; `a.union(b)` has the pairs of both: a key of both stays as it is in `a` and gets the value of `b`. The same calls give the same tree in every run. Keys that a stranger chooses need a seed that the stranger cannot know.
- `SplayMap`: a lookup changes the tree, so `get`, `contains`, `first`, `last`, `floor` and `ceiling` take the map in-out, and it has to be a `var`. `m[k]`, `between` and a walk leave the tree as it is. A removed key is held until its place is used again. A lookup in a map with two holders copies it.

```
var m = SplayMap.empty<Int, Str>()
m .= put(1, "one")
let v = m.get(1) orelse "none"
```

- `SkipList`: nodes in chains, and no tree to balance. The heights of the nodes come from a generator inside the map, so the same calls give the same map in every run. The map keeps a removed pair in memory until another takes its place, and never more of them than pairs in use and 32.

```
var m = SkipList.empty<Int, Str>()
m[3] = "c"
m[1] = "a"
let (k, v) = m.popFirst()
  on empty => return
print("{k} {v}")   // 1 a
```

## The generic tree, `collections.trees.rose`

- `Tree(value, children)`: a public record; build it and match on it directly. `derives Eq`, `Show` as `1(2, 3)`.
- Walks, all generators: `preOrder` (also what `for x in t` and `t.toList` give, so there is no `flatten`), `postOrder`, `breadthFirst`, `levels` (a list for each level), `paths` (a list for each way down to an end).
- `map` keeps the shape. `filter` drops a node with all below it (exit `none` when the top fails). `fold` works from the bottom up: `f` gets a value and the results of the children. `find` gives the value and its path, `at(path)` goes there.
- `t.size`, `t.depth`. For the list versions of `map`, `filter`, `fold` and `find`, write `t.toList` first.

`Cursor`: a place in a tree (a zipper).

- `t.toCursor`, `c.toTree`, `c.here`.
- `down` (the first child), `up`, `left`, `right`: exit `none` when there is nothing there.
- `replace(t)`: another tree at this place. `insert(t)`: a tree to the right of this one, the cursor stays. `remove`: moves to the right, else left, else up. The last two exit `none` at the top.
- A cursor holds a step for each level above it. A loop `c = c.down() orelse break` that uses `c` afterwards keeps the old cursor for the exit, and copies these steps at each move. That matters only in a tree of thousands of levels.

```
let t = Tree(1, [Tree(2), Tree(3)])
var c = t.toCursor
c = c.down().right()
c .= replace(Tree(4))
assert "{c.toTree}" == "1(2, 4)"
```
