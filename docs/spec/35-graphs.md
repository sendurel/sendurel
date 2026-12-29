# Graphs: a worked example

A graph is stored as ids and tables. Nodes do not point at each other. This form is plain immutable data, so it can be shared, compared and sent between tasks like any other value.

The example uses only constructs from the other reference files. Where it leans on a library operation that is not specified yet, the last two sections say so.

## Representation

```
// src/graph/graph.sndl

pub opaque data NodeId = NodeId(Int)
  derives Eq, Ord

pub data Graph =
  (edges: Map<NodeId, List<NodeId>>)

fn neighbors(g: Graph, n: NodeId)
    : List<NodeId> =
  g.edges.get(n) orelse []
```

- `NodeId` is opaque, so a node id cannot be mixed up with another number.
- A node with no entry in the table has no outgoing edges.

## Breadth-first, as a generator

The walk yields each node once. It keeps the nodes of the current level in `frontier` and collects the next level as it goes.

```
fn breadthFirst(g: Graph, start: NodeId) =
  @inplace var seen = Set([start])
  var frontier = [start]
  while not frontier.isEmpty
    var following = []
    for n in frontier
      yield(n)
      for m in g.neighbors(n)
        if not seen.has(m) then
          seen .= add(m)
          following = m :: following
    frontier = following
```

The caller decides what to do with the nodes.

```
for n in breadthFirst(g, start)
  print(n)

let order = toList {
  breadthFirst(g, start)
}
```

Stopping early needs nothing special. Leaving the loop aborts the walk.

```
fn findFirst(g: Graph, start: NodeId,
             wanted: NodeId -> Bool)
    : NodeId
    | none =
  for n in breadthFirst(g, start)
    if wanted(n) then return n
  exit none
```

## Depth-first, recursive

The set of visited nodes is one value that every level of the recursion updates. It is passed as an in-out argument.

```
fn depthFirst(g: Graph, start: NodeId) =
  var seen: Set<NodeId> = Set.empty
  walk(g, start, !seen)

fn walk(g: Graph, n: NodeId,
        seen: !Set<NodeId>) =
  if seen.has(n) then return
  seen .= add(n)
  yield(n)
  for m in g.neighbors(n)
    walk(g, m, !seen)
```

Tasks run on growable stacks, so the recursion depth is limited by memory and not by a fixed stack size.

## Topological order, with a cycle as an exit

A dependency order exists only when the graph has no cycle. The cycle is not an error to throw. It is a second way for the function to finish, and it carries the node where the cycle was found.

```
data Marks =
  (open:  Set<NodeId>,
   done:  Set<NodeId>,
   order: List<NodeId>)

fn topo(g: Graph): List<NodeId>
    | cycle: NodeId =
  var st = Marks(Set.empty, Set.empty, [])
  for n in g.edges.keys
    visit(g, n, !st)
  st.order

fn visit(g: Graph, n: NodeId, st: !Marks)
    | cycle: NodeId =
  if st.done.has(n) then return
  if st.open.has(n) then exit cycle(n)
  st = st with (open: st.open.add(n))
  for m in g.neighbors(n)
    visit(g, m, !st)
  st = st with (
    open:  st.open.remove(n),
    done:  st.done.add(n),
    order: n :: st.order)
```

The exit propagates through every level of `visit` without a line of code. The caller handles it once.

```
let order = topo(deps)
  on cycle(n) => return report(n)
```

## A path, with the search effect

Backtracking is the search effect. Each branch gets its own `seen`, because the set is immutable. A branch that fails leaves nothing to undo.

```
fn path(g: Graph, from: NodeId,
        to: NodeId, seen: Set<NodeId>)
    : List<NodeId> =
  if from == to then return [to]
  let m = choose(g.neighbors(from))
  require not seen.has(m)
  from :: path(g, m, to, seen.add(m))

let p = search.first {
  path(g, a, b, Set([a]))
}
```

## What the example relies on

- **In-place reuse.** `seen .= add(m)` and `st = st with (...)` are cheap because each value has one owner. The breadth-first walk marks `seen` with `@inplace`, so a second reference kept by mistake would be a compile error there. See Memory model.
- **Library operations.** `has`, `add` and `remove` on a set, and `keys` on a map, are in core. The map lookup is settled: `m[k]` is a `bug` when the key is missing, and `m.get(k)` takes the exit `none`.

## Not shown

- **Shortest paths.** `std/graphs` has them, over the priority queue of `std/collections`.
- **Graphs whose nodes hold references to each other**, such as trees with parent pointers or doubly linked lists. The only tools today are `Shared` and `Weak`, described under Memory model. A pool that owns the nodes and hands out typed handles would fit better and is proposed in the open questions.
- **Parallel algorithms** over one shared graph.
