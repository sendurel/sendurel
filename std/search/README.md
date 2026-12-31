# search

Search as an effect: a block makes choices, and a function of this package runs it for each of them.

```
import std/search
import std/search { Search, require }
```

`choose` and `fail` are the operations of `Search`, and `require` is a function over `fail`. The searches are called with the prefix, as `search.all { }`.

```
fn triple(n: Int): (Int, Int, Int)
    needs Search =
  let a = choose(1..=n)
  let b = choose(a..=n)
  let c = choose(b..=n)
  require a*a + b*b == c*c
  (a, b, c)

let one = search.first { triple(20) }
let all = search.all   { triple(20) }
```

## The effect

```
pub effect Search =
  @multishot
  .choose<C, T>(options: C): T
      needs Seq<C => T>
  .fail(): Never

pub fn require ok: Bool needs Search
```

- `choose` gives one of its options. It takes any `Seq`: a list, a range, a set. The rest of the block runs once for each option that is tried, in the order they are given.
- `fail` gives up the branch.
- A branch has its own values of each `var` declared in the block. A `var` declared outside is shared by every branch.
- A block that chooses may hold no `use`, `defer`, `par` or `scope` where the choice is made. It is a compile error.
- `either`, which is part of the language, chooses one of its blocks. It calls `branchOf` of this package, and a program has no need to.

[Search and logic](../../docs/spec/27-search-and-logic.md) has the rules of the language behind it.

## Depth first

Each branch runs to its end before the next one starts. These hold one branch at a time in memory.

```
pub fn first<T, ..R>(
    body: {T ..R needs Search})
    : T ..R | none
pub fn all<T, ..R>(
    body: {T ..R needs Search})
    : List<T> ..R
pub fn take<T, ..R>(
    n: NonNegInt,
    body: {T ..R needs Search})
    : List<T> ..R
pub fn count<T, ..R>(
    body: {T ..R needs Search})
    : Int ..R
```

- `first` gives the first solution, and tries nothing after it. It leaves by `none` when there is none.
- `all` gives every solution, in the order the options are given.
- `take(n)` gives the first `n`, and tries nothing after the last of them. An `n` below 0 is a bug.
- `count` gives how many there are, and keeps none.

## Breadth first and cheapest first

These yield the solutions, so a `for` walks them and may stop at any of them.

```
pub fn breadthFirst<T, ..R>(
    body: {T ..R needs Search})
    : () ..R needs Yield<T>
pub fn cheapestFirst<T, ..R>(
    body: {T ..R needs Search, Cost})
    : () ..R needs Yield<(Int, T)>

pub effect Cost =
  .cost(n: Int): ()
```

- `breadthFirst` gives the solutions with the fewest choices first. It finds a solution where a branch never ends, which a depth-first search does not.
- `cheapestFirst` gives the cheapest first, with its cost. The block calls `cost(n)` for each step, and the cost of a branch is the sum. Of two that cost the same, the one reached first comes first. A cost below 0 is a bug.
- Both hold every open branch in memory.

```
fn walk(at: Str, to: Str): List<Str>
    needs Search, Cost =
  if at == to then return [at]
  let (next, km) = choose(roads(at))
  cost(km)
  [at] + walk(next, to)

fn ways() needs Yield<(Int, List<Str>)> =
  search.cheapestFirst { walk("a", "e") }

for (km, way) in ways()
  print("{km} km: {way}")
  break
```

The first way found is a shortest one. This is Dijkstra's algorithm without the set of places already seen.

With circles in the graph, each way to a place is tried again. A set of the places seen tries each place once:

```
fn walk(at: Str, to: Str,
        seen: !Set<Str>): Str
    needs Search, Cost =
  if at == to then return at
  let (next, km) = choose(roads(at))
  cost(km)
  // wait until nothing is cheaper
  let _ = choose([()])
  require not seen.has(next)
  seen .= add(next)
  walk(next, to, !seen)

var seen: Set<Str> = Set(["a"])
for (km, end) in search.cheapestFirst {
  walk("a", "e", !seen)
}
  print("{km} km to {end}")
  break
```

## Limits

- There is no limit on the depth of a branch or on the number of branches. `take` and a `break` limit the solutions only.
- No search remembers the places it has seen. A program keeps a set of them in a `var` outside the block, as above. In `cheapestFirst`, a branch first waits its turn with `choose([()])`, after its `cost`, so that the first to reach a place is the cheapest.
- A step of `breadthFirst` or `cheapestFirst` takes longer the more choices its branch has made. A search with hundreds of choices on one way is faster depth first.
- A search runs on one thread.

## Prelude

`import std/search { * }` brings `Search`, `Cost` and `require`.
