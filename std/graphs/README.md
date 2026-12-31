# graphs

Graphs with values on their nodes and edges, with walks, a topological order and cheapest paths.

```
import std/graphs { Graph, dijkstra }
```

A program builds a graph, keeps the ids it is given, and asks a function about it.

```
var g = Graph.empty<Str, Int>()
let a = g.addNode("Szeged")
let b = g.addNode("Pécs")
g .= addLink(a, b, 190)

let p = dijkstra(g, a)
print(p.distance(b) orelse 0)   // 190
```

A function whose first argument is the graph needs no import: `g.dijkstra(a)` finds it through `Graph`.

[ext/graphs](../../ext/graphs/README.md) has more algorithms over the same graph: strong components, costs below zero, A*, spanning trees, flow and cuts.

## The graph

```
pub opaque data NodeId
pub opaque data Graph<N, E>
pub data Edge<E> =
  (from: NodeId, to: NodeId, value: E)
```

- `N` is the type of the value on a node, and `E` the type of the value on an edge.
- An edge has a direction. `addLink` adds one in each direction.
- Two nodes may have more than one edge between them, and a node may have an edge to itself.
- The id of a removed node is never given again.
- An id belongs to the graph that gave it. Another graph takes it for its own node of the same number.
- A graph is a plain value. Two graphs are equal when they have the same ids, values and edges, with the edges of each node in the same order.

### Change a graph

```
pub fn addNode<N, E>(
    g: !Graph<N, E>, v: N): NodeId
pub fn addEdge<N, E>(g: Graph<N, E>,
    from: NodeId, to: NodeId, v: E)
    : Graph<N, E>
pub fn addLink<N, E>(g: Graph<N, E>,
    a: NodeId, b: NodeId, v: E)
    : Graph<N, E>
pub fn removeEdge<N, E>(g: Graph<N, E>,
    from: NodeId, to: NodeId)
    : Graph<N, E>
pub fn removeNode<N, E>(g: Graph<N, E>,
    n: NodeId): Graph<N, E>
```

- An edge to a node that is not in the graph is a `bug`.
- `removeEdge` takes away every edge from the one to the other.
- `removeNode` takes the edges of the node away too, and looks at every edge of the graph to do so.
- `g[n] = v` changes the value of a node.
- The current compiler copies the whole graph when `addEdge`, `addLink`, `g[n] = v` or a removal is called on an in-out parameter `g: !Graph<N, E>`. Build a graph in a `var` of one function.

### Read a graph

```
let v = g[a]             // a bug if missing
let w = g.get(a) orelse "?"
for m in g.neighbors(a)
  print("{g[m]}")
for (n, v) in g
  print("{n} {v}")
```

- `neighbors(n)` and `edgeValues(n)` are lists of one length: item `k` of each belongs to edge `k`. Neither copies anything.
- `nodes`, `edges`, `degree`, `edge`, `hasNode`, `hasEdge`, `size` and `edgeCount` do what they say.
- `number(n)` is the place of a node in a list of `idCount` items. An algorithm of your own keeps its tables that way.

### Make a graph from another

```
let g = toGraph(["a", "b"], [(0, 1, 5)])
let back = g.reverse
let both = g.undirected
let costs = g.mapEdges(e => e.value * 2)
```

The ids stay the same, so an id of `g` names the same node in each of them.

## Edges into a node, and a new value

```
pub fn incoming<N, E>(g: Graph<N, E>,
    n: NodeId): List<Edge<E>>
pub fn setEdge<N, E>(g: Graph<N, E>,
    from: NodeId, to: NodeId, v: E)
    : Graph<N, E> | none
```

- `incoming` looks at every edge. `reverse` once is faster when many nodes are asked about.
- `setEdge` changes the first edge from `from` to `to`, and takes `none` when there is none.

## DOT text

```
pub fn toDot<N, E>(g: Graph<N, E>): Str
    needs Show<N>, Show<E>
```

The text for the tool Graphviz: a `digraph`, with the `Show` of each value as the label. A node is named `n0`, `n1` and so on by its number.

## Undirected graphs

```
pub opaque data UndirectedGraph<N, E>

pub fn UndirectedGraph.empty<N, E>()
    : UndirectedGraph<N, E>
pub fn toDirected<N, E>(
    g: UndirectedGraph<N, E>): Graph<N, E>
```

An edge of this type between `a` and `b` is one between `b` and `a`. It has `addNode`, `addEdge`, `removeEdge`, `removeNode`, `setEdge`, `edge`, `hasEdge`, `neighbors`, `degree`, `edges`, `edgeCount`, `hasNode`, `get`, `nodes` and `toDot`, as a `Graph` has them.

- `edges` gives each edge once, with the node that was added first as `from`, and `edgeCount` counts it once.
- The walks and `dijkstra` take a `Graph`, so give them `g.toDirected`.

## Walks

```
pub fn breadthFirst<N, E>(
    g: Graph<N, E>, start: NodeId)
    needs Yield<NodeId>
pub fn depthFirst<N, E>(
    g: Graph<N, E>, start: NodeId)
    needs Yield<NodeId>
pub fn levels<N, E>(
    g: Graph<N, E>, start: NodeId)
    needs Yield<(NodeId, Int)>
```

- Each gives the nodes that `start` leads to, once. The first one is `start`. From a removed node there is nothing to give.
- `levels` gives each node with its distance, counted in edges.
- Leaving the loop ends the walk.

```
for (n, d) in levels(g, a)
  if d > 2 then break
  print("{g[n]} is {d} away")
```

- `hasPath(g, a, b)` is whether `a` leads to `b`. A removed node leads nowhere, also not to itself.
- `components(g)` gives the parts that hang together, whatever the direction of the edges.
- `twoSides(g)` splits the nodes so that each edge crosses. It takes the exit `odd` when a ring has an odd number of edges.

## Orders

```
pub fn topological<N, E>(g: Graph<N, E>)
    : List<NodeId> | cycle: NodeId
pub fn findCycle<N, E>(g: Graph<N, E>)
    : List<NodeId> | none
```

- In `topological` every edge goes forward. The exit `cycle` carries a node that leads back to itself.
- `findCycle` gives the nodes of one cycle in order.

```
let order = topological(g)
  on cycle(n) => return report(n)
let ring = findCycle(g) orelse []
```

## Cheapest paths

```
pub opaque data Paths<W>
pub fn dijkstra<N, W>(g: Graph<N, W>,
    start: NodeId): Paths<W>
    needs Ord<W>, Monoid<W>
pub fn distance<W>(p: Paths<W>, to: NodeId)
    : W | none
pub fn path<W>(p: Paths<W>, to: NodeId)
    : List<NodeId> | none
```

- The value of an edge is its cost. Any type with `Ord` and `Monoid` does: `Int`, `Float`, `Duration`. Use `mapEdges` when the edges hold something else.
- An edge below zero is a `bug`.
- `path` has the first and the last node. `p.start` is the first one.
- A node added after the search has no path in `p`.
- From a removed node no path leads anywhere: `distance` and `path` take `none`, for the node itself too.

```
let p = dijkstra(g, a)
let cost = p.distance(b) orelse 0
let way  = p.path(b) orelse []
```

A search of your own gives its result as the same type. `toPaths` takes two lists with one item for each id: the cost, and the node before.

```
pub fn toPaths<W>(start: NodeId,
    cost: List<Option<W>>,
    before: List<Option<NodeId>>): Paths<W>
```

## Exits

| Exit | Meaning |
| --- | --- |
| `none` | No such node, edge, path or cycle |
| `cycle` | A node that leads back to itself |
| `odd` | A node on a ring with an odd number of edges |

## Prelude

`import std/graphs { * }` brings these names. The functions are imported by name, or found through the type.

```
Graph  NodeId  Edge  UndirectedGraph
```
