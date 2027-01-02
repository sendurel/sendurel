# Memory model

Memory is managed by reference counting with compile-time elision, not a tracing collector. `data` is immutable, so copying and sharing are indistinguishable and the compiler chooses the representation.

```
data Vec3 = (x: F32, y: F32, z: F32)

let zero = Vec3(0.0, 0.0, 0.0)
let pts =                   // inline
  Array<Vec3>(1000, fill: zero)
var buf = Array<U8>(4096)   // unique
```

- **No cycles.** Immutable data and unique ownership cannot form reference cycles, so counting is sufficient. `use` needs deterministic destruction in any case. A function stored back into a `var` it captured makes no cycle either: the function took the variable, and the assignment fills a new one.
- **A count never wraps.** A count that reaches its top value stays there, and that value is never freed.
- **In-place reuse.** When a value has one owner, an update changes it in place instead of allocating. This is a rule of the language, described below.
- **Inline layout.** Small data is stored unboxed. `Array<T>` holds its elements contiguously.
- **Cost.** A count is plain until its value first crosses to another task. The value and all it holds are then marked, and their counts are atomic from then on. A value that never crosses keeps plain counts.

## In-place reuse

Updating a value in place when nothing else can see it is a rule, not an optimization. Programs may depend on it for their speed.

```
var seen = Set([start])
seen .= add(m)          // in place

let u2 = u with (age: 32)
// in place if u is not used again
```

- An update consumes the value it is applied to. If the reference being consumed is the only one, the update happens in place. If the value is shared, the changed part is copied and the other holders keep the old value.
- A binding gives up its reference at its last use. `seen .= add(m)` is short for `seen = seen.add(m)`, which therefore hands `add` the only reference.
- An array whose `ptr` is taken is the exception. Its binding keeps it to the end of the scope, as [FFI and unsafe code](31-ffi-and-unsafe.md) says.
- The test is an exact reference count at run time. It does not depend on an analysis that may or may not succeed.
- The rule covers `with`, the collection operations and in-out arguments.

**Where a change copies.** A second name for the value that is still used after the change makes it a copy. Some lines hold the value twice without looking like it:

```
// xs is the answer when f leaves
xs = xs.f(i) orelse xs

// the map holds the list it gives
m = m with [k: m[k] + [x]]
```

- In the first, `xs` must live until `f` has given its result. Let `f` take the list in-out, or let it give the list back on each way out.
- In the second, the old map is whole until the new one is made. `m[k] = m[k] + [x]` and `m[k] .= push(x)` change the list in place. For a key that may be missing, `m .= update(k, [], xs => xs + [x])` does.
- An in-out variable keeps its value while a function of the program works out the new one, so `h.xs .= f(i)` with `h: !H` copies when `f` is more than a small function. [State and borrowing](22-state-and-borrowing.md) has the rule and the form without a copy.

[Fast code with much state](../fast-state.md) shows these forms in a program with large tables.

**One family of collections.** `List`, `Map` and `Set` have value semantics, and there is no second, mutable family beside them. A collection that is not shared grows and changes in place.

**Two forms of operation.** An operation that only produces the changed collection returns it: `add`, `remove`, `reverse`, `sortBy`, `filter`. An operation that also hands something back takes the collection in-out: `pop`, or taking the smallest item of a priority queue. For a list no operation exists in both forms, so no name is needed twice. A slice has no value to give back, so `sort`, `fill` and `swapAt` of a slice change it in place, and so does `swap` of two places. `reserve` changes only the room of a list, and takes it in-out.

```
seen .= add(m)          // returns a new set
let job = todo.pop()    // in-out
```

**Representation**

- `List` is one flat buffer with spare room at both ends. Indexing takes constant time. Adding or removing at either end is cheap when the list is not shared, so `x :: xs` stays fast.
- Matching `x :: rest` on a slice makes `rest` a part of it. On a list `rest` is a list of its own, and the items are not copied where the matched list is given up. No two values share a buffer.
- `Map` and `Set` are tree-shaped and reuse node by node. A key needs `Ord`. Walking a map or a set gives the keys in ascending order, the same on every run. A shared one costs a few nodes for each update, not a full copy. They are the collections that search branches, nested `with` updates and snapshots change a little at a time.
- A shared `List` is copied once at its first update. The copy is unshared, so later updates are in place again.

**Capacity.** A flat collection can be given its capacity when the size is known in advance. Capacity is a hint. It changes no result and takes no part in equality.

```
var xs = List<Int>(capacity: 1000)
xs.reserve(5000)
```

The exact form is provisional. Tree-shaped collections take no capacity.

**The `collections` package** holds structures for narrower uses, such as a priority queue and a flat hash table. They follow the same rules: value semantics, in place when unshared. It is a standard package, not part of the core library.

**Search needs no special care.** Resuming a search branch twice makes the values it holds shared. The next update in each branch copies, so every branch gets its own version.

**Checking it at compile time.** `@inplace` on a `var` asks the compiler to prove that every update of that variable happens in place. It stands on a `var` only. Anything that would keep a second reference alive is then a compile error. The rule is the one of a unique value, inside this function only: binding the value to another name, storing it, or capturing it in a kept function is the error, when the variable is used again before it gets a new value. The type does not change, and the value is plain to everyone else. An argument of a call counts as a read, also when the function keeps it, as `push` does with an item. So does a field, as in `let c = page.counts`.

```
@inplace var dist: Map<Node, Int> = Map.empty

dist = dist with [n: 0]    // ok

let before = dist
dist = dist with [m: 1]
// error: `before` holds the value too,
// so the update would copy
print(before)
```

Use it on the tables of a hot loop, where a silent copy would change the cost of the whole algorithm.

**Unique types stay for other things.** A type is unique when it has a fixed buffer, as `Array` does, or when it is a codata type declared `unique`, whose objects may capture a `var`. Unique types are not the way to get fast collections.

## Shared and weak references

Two library types cover the cases unique ownership cannot. Both are built on `unsafe` inside the standard library.

```
let cache: Shared<Map<Key, Page>> =
  Shared(Map.empty)

cache.update(m => m with [key: value])
let v = cache.read(m => m.get(key))

let parent: Weak<Shared<Node>> = weak(node)
let p = parent.get
  on none => ...   // already freed
```

- `Shared<T>` is a reference-counted cell guarded by a lock, usable from several tasks. Access goes through `read` and `update`, and the function passed in may not suspend, so the lock is never held across a wait. The compiler refuses a function that needs `Async`, or that runs a block whose effects are open.
- While an `update` runs, any other use of the contents of the same cell is a bug: a `value`, a `read` or a second `update`. The function gets the value as its parameter, so it has no need to ask the cell. An `update` inside a `read` is allowed, and the `read` keeps the value it was given.
- An exit that leaves the function of an `update` leaves the cell with the value before.
- A caught bug in an `update` breaks the cell: every later `value`, `read` and `update` of it is a bug. So does a clause that ends the block with no `resume`, and a cancel. The function may have changed the value in place by then, so there is none to give back.
- An `update` changes a list or a map in place when its function is written at the call and takes no exit. Otherwise the function gets a copy when it changes the value. It is the same on one thread and on several. So is a `var` of a provider that tasks on several threads call: a change costs no copy while the state alone holds the value.

```
let log = Shared([1, 2])
log.update(xs => xs + [3])
// a bug: the cell is in use
log.update(xs => xs + [log.value.size])
```

- A `Weak` does not keep its target alive. `weak(x)` takes a `Shared` value, because only a cell has identity, and gives a `Weak<Shared<T>>`. `get` gives the `Shared` value again, or takes the exit `none`. A task may call it while another drops the last strong reference: it gives a value that stays, or `none`. It is for parent pointers, observer lists and caches.
- `same(a, b)` tells whether two `Shared` values are the same cell. A cell already has identity, because an update through one handle is seen through the other.
- There is no hashing or ordering by address, since addresses differ between runs. For keyed lookup, the contents carry an id.
- `Shared` has no default `Eq`. The caller writes `same(a, b)` or compares the contents.
- Only a `Shared` cell has identity. Other values, unique ones included, have none: two equal values are interchangeable. A program that keys a table by thing gives each thing a number of its own.
- `Shared` values can form a cycle, and a cycle leaks unless one link is `Weak`. These types are an escape hatch, and ordinary code does not need them.
