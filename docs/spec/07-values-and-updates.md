# Values and updates

Records are immutable. Updating one produces a copy, which the runtime performs in place when the value has a single owner.

```
data User =
  (name: Str, age: Int, tags: List<Str>)
  derives Eq, Codec

let u  = User("Ann", 31, ["admin"])
let u2 = u with (age: 32)
let m  = ["a": 1, "b": 2]

let names = users
  .filter(.age >= 18)
  .map(.name)
```

`with` creates a new value with the listed parts changed and everything else shared. The update is written in the shape of the data, so nested changes nest.

```
let u2 = u with (age: 32)

let u3 = u with (
  age: 32,
  address: (
    city: "Szeged",
    geo: (lat: 46.25, lon: 20.14)
  ),
  settings: ["theme": "dark"]
)
```

**One rule for the parts.** Inside `with`, a field list or a list with keys updates that part, at any depth. Anything else replaces it.

- A nested field list merges. `address.street` and every other field not listed is kept.
- A list with keys merges by key. The other settings stay. It does so under a key too: `m with ["a": ["x": 1]]` merges into the map at `"a"`, and a missing `"a"` is a `bug`. An empty `[:]` replaces.
- A list without keys is a value, so it replaces the field as a whole: `tags: ["admin"]`.
- A constructed value replaces instead of merging: `address: Address(...)`.

What follows from the rule.

- `slots: [i: x]` updates one element of a list field.
- `m with ["a": (x: 1)]` merges into the record at the key `"a"`. A missing key there is a `bug`.
- One list may hold several keys. The same literal key twice is a compile error.
- An update binds like a call, so `p with (y: 5).x` is `(p with (y: 5)).x`.
- The right side is always written out. `settings with defaults` is a compile error, and `settings.merge(defaults)` does that.

```
let b2 = board with (slots: [3: x])
let m2 = m with ["a": (x: 1)]
let t  = p with (y: 5).x
```

A document of `std/json`, `std/yaml` or `std/toml` is updated the same way: an inner `[...]` goes into the part under the key, and the rest of that part stays.

```
let doc2 = doc with [
  "user": ["city": Text("Szeged")]
]
```

An inner update of a key that is not there is a `bug`, as for a map.

**One element of a list, an array or a map** is updated the same way. The key is the index.

```
let ys = xs with [2: 99]
let m2 = ages with ["bob": 41]
```

On a `var`, an assignment to an element is the short form. An assignment changes one place: a variable, a field of one or an item of one. `(a, b) = (b, a)` is a compile error.

```
var heap = [5, 3, 8]
heap[0] = 9
// heap = heap with [0: 9]

var ages = ["ann": 30]
ages["bob"] = 41
```

- On a list or an array the index must exist. An index out of range is a `bug`.
- On a map the key is added when it is missing.
- The value is unshared in most loops, so the update happens in place. The memory model has the rule.

**The same assignment works on `Bytes`, on an in-out parameter and through a slice.** `xs[i] = v` works on a `var` of `Bytes`, on an in-out list parameter, and through a borrowed slice of an array.

**An array needs no `var`.** An array is unique, and an assignment to an item changes the array itself. So `a[i] = v` works on an array in a `let`, on one that is lent, and on one in a field of either. The array as a whole is replaced only in a `var`.

```
let a = Array<Int>(4)
a[1] = 7

fn mark(m: &Mem, i: Int) =
  m.head[i] = 1
```

An in-out parameter is a place, so every assignment that works on a `var` works on it: a list, an array, a map and `Bytes`.

```
fn link(parent: !Map<Int, Int>,
         x: Int, r: Int) =
  parent[x] = r
```

```
var req = b"get "
req[0] = 0x47        // "Get "

fn first(xs: !List<Int>) =
  xs[0] = 1          // the caller's list

fn clear(s: ![U8]) =
  s[0] = 0           // the array's byte
```

**The left side is a place.** A place is a `var` or an in-out parameter, followed by any number of fields and indexes. An item of an array is a place wherever the array is.

```
grid[r][c] = v
board.cells[i] = v
st.mems[m].bytes[a] = b
```

- Each step rebuilds its value the way `with` does, in place when the value is unshared.
- An index of a list or an array that is out of range is a `bug`.
- An in-out argument takes the same places. See in-out arguments under State and borrowing.

**A type of a library** is stored into the same way, when it has a given of `IndexStore`. Operators has the interface.

```
var t = Table<Str, Int>.empty
t["a"] = 1
let u = t with ["b": 2, "c": 3]
```

| Written | Means |
| --- | --- |
| `x[k] = v` on a `var` | `x = store(x, k, v)` |
| `x with [k: v]` | `store(x, k, v)` |
| `x with [a: v, b: w]` | One `store` after the other, left to right |
| `x[k] += 1` | `x = store(x, k, index(x, k) + 1)` |
| `x.f[k] = v` | The same on the place `x.f` |
| `g(!x[k])` | `index` before the call, `store` after it |

- `x[k] += 1` reads, then stores, so the key is looked up twice. The read follows the rule of reading: on a map a missing key is a `bug`.
- A range, `x[a..b] = ys`, is not part of this.

**Reading one element** has two forms, the same on a list and on a map.

```
let d = dist[node]       // bug if missing
let w = dist.get(node) orelse 0

if seen.has(k) then
  visit(seen[k])
```

- `m[k]` and `xs[i]` are for an element that must be there. A missing key or an index out of range is a `bug`.
- `m.get(k)` and `xs.at(i)` take the exit `none`, for an element that may not be there.
- An untyped JSON document is different: `doc["user"]` takes the exit `none`, because a document's shape is not known. The operation of `Index` carries its exits in a rest variable, and the given for JSON has `none`.

The keyword has two positions. Between a value and a field list it updates the value. At the start of a statement, as in `with Clock = systemClock()`, it installs a provider.

**An update binds tightly,** like a call. It applies to the value just before it, and the rest of the expression sees the result.

```
assert p with (y: 5) == q
// (p with (y: 5)) == q

let a = base + p with (x: 1)
// base + (p with (x: 1))
```

**A long update can wrap** onto a line that is indented further, like any other continuation. A provider line is a statement of its own and always has the form `with Name =`.

```
let next = settings
  with ["theme": "dark"]
```

**Compound assignment.** `+=` and its relatives take a place on the left: a `var` or an in-out parameter, followed by any fields and indexes. `order.total += 5` means `order = order with (total: order.total + 5)`. The root is a `var` of the current function and values are never aliased, so nothing else can observe the change.

**Update through a dot call.** `x .= f(a)` means `x = x.f(a)`. It is the dot-call form of `+=`.

```
seen .= add(m)
// seen = seen.add(m)

names .= filter(.isValid).sortBy(.name)
// the whole chain is applied

order.lines .= push(line)
// rebuilds order, as `with` does
```

- The left side is a place, as for `+=`.
- A function that takes nothing more is written without parentheses: `name .= trim` means `name = name.trim`.
- The function is an ordinary one that returns a new value. Nothing about it is special.
- The change is marked where it happens, and the reuse rule makes it happen in place when the value is not shared.

**Key paths.** A key path is a first-class reference to a place inside a value. The shorthand `.name` is one. Used where a function is expected it reads the field, and it can also write.

```
let city: KeyPath<User, Str> =
  .address.city

city.get(u)            // "Budapest"
city.set(u, "Szeged")  // a new User

users.sortBy(.name)
input(model, .address.city)
```

- A path can pass through collections: `.lines[0].qty`, `.settings["theme"]`.
- An item of a tuple is named by its position: `.0` is the first item, and `.at.1` the second item of the field `at`.

```
let pairs = [(1, "a"), (2, "b")]
let first: KeyPath<(Int, Str), Int> = .0

pairs.map(.1)       // ["a", "b"]
first.set((1, "a"), 9)  // (9, "a")
```

- Two paths join with `+`, as two lists do: `address + .city`. The types must chain: a `KeyPath<A, B>` and a `KeyPath<B, C>` give a `KeyPath<A, C>`. A path that is known when the code is written needs no join: `.address.city`.
- A path is data. It can be compared and printed, so a validation error can name the field it concerns.
- Paths give a control both read and write access to one field, which is what two-way binding needs.
