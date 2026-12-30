# graphs

More algorithms over the graph of [std/graphs](../../std/graphs/README.md): strong components, paths with costs below zero, spanning trees, flow and cuts.

```
import std/graphs { Graph }
import ext/graphs.spanning { kruskal }
```

The graph, its ids, the walks, the topological order and `dijkstra` are in std/graphs. A program builds its graph there, and gives it to a function of one of these modules.

```
var g = Graph.empty<Str, Int>()
let a = g.addNode("Szeged")
let b = g.addNode("Pécs")
g .= addLink(a, b, 190)

print(kruskal(g).total)   // 190
```

## Modules

| Module | What it holds |
| --- | --- |
| `graphs.strong` | Strong components |
| `graphs.paths` | Cheapest paths that `dijkstra` does not find |
| `graphs.spanning` | Cheapest spanning trees |
| `graphs.flow` | The largest flow and the smallest cut |
| `graphs.cuts` | Bridges and cut nodes |

Each function is imported by name. The package has no prelude.

## Strong components

```
let groups = strongComponents(g)
```

In a strong component each node leads to each other one. An edge between two components goes from a later one to an earlier one.

## Cheapest paths

The value of an edge is its cost, of any type with `Ord` and `Monoid`, as in `dijkstra`.

| Function | Use it for |
| --- | --- |
| `bellmanFord(g, a)` | One start, costs below zero too |
| `aStar(g, a, b, guess)` | One start and one end |
| `floydWarshall(g)` | Every pair of a small graph |

```
let p = bellmanFord(g, a)
  on negative(n) => return report(n)
let cost = p.distance(b) orelse 0
```

```
let (cost, way) = aStar(g, a, b, guess)
  orelse return
```

```
let all = floydWarshall(g)
  on negative(n) => return report(n)
let same = all.distance(a, b) orelse 0
let way  = all.path(a, b) orelse []
```

- `bellmanFord` gives the `Paths` of std/graphs.
- `distance`, `path` and `aStar` take the exit `none` when no path leads there.
- `bellmanFord` and `floydWarshall` take the exit `negative` when a cycle costs less than nothing. It carries a node of the cycle.
- An edge below zero is a `bug` in `aStar`.
- `guess(n)` in `aStar` is never above the true cost from `n`. Otherwise the path may not be a cheapest one.

## Spanning trees

```
let tree = kruskal(g)
print("{tree.total}")
for e in tree.edges
  print("{e.from} {e.to} {e.value}")
```

- `kruskal` and `prim` give trees of the same total. The edges may differ when costs are equal.
- The direction of an edge does not count.
- A graph in several parts gets a tree for each part.

## Flow

```
let flow = maxFlow(g, a, b)
print("{flow.total}")
```

- The value of an edge is the most it carries. One below zero is a `bug`.
- `flow.edges` has what each edge carries, without the idle ones.
- The edges that leave `flow.side` are a smallest cut.

## Cuts

```
let c = cuts(g)
for (a, b) in c.bridges
  print("{a} to {b}")
```

- A bridge is a link that a part of the graph falls apart without, and a joint is such a node.
- The graph has an edge back for each edge, as `addLink` makes them. For a graph of one-way edges, ask `cuts(g.undirected)`. `undirected` on a graph of links doubles each link, and then there is no bridge.
- Two links between the same nodes are no bridge.

## Exits

| Exit | Meaning |
| --- | --- |
| `none` | No path |
| `negative` | A node of a cycle that costs less than nothing |
