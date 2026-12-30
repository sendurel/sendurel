# core.compare

The interfaces for equality, order, hashing, showing and adding up, and the givens core has for its own types.

## Eq and Ord

```
pub codata Eq<T> =
  .eq(a: T, b: T): Bool

pub codata Ord<T> needs Eq<T> =
  .less(a: T, b: T): Bool
  .greater(a: T, b: T): Bool =
    less(b, a)
  .atMost(a: T, b: T): Bool =
    not less(b, a)
  .atLeast(a: T, b: T): Bool =
    not less(a, b)
  .larger(a: T, b: T): T =
    if less(a, b) then b else a
  .smaller(a: T, b: T): T =
    if less(b, a) then b else a
```

- `==` calls `eq`, and `!=` is derived from it. The four ordering operators are derived from `less`.
- A given of `Ord` supplies `less`. The others have defaults. A default writes its types, as every operation does.
- `larger(a, b)` and `smaller(a, b)` give the first argument when the two are equal.

```
let width = larger(80, title.charSize)
```

For two numbers, `max(a, b)` and `min(a, b)` of [number](number.md) do the same.

Core has two named givens for the order of a type the other way round:

```
given<T> Eq<T> as reversed needs Eq<T>
given<T> Ord<T> as reversed needs Ord<T>
```

- A type argument names them: a `Set<Int by reversed>` is walked from the largest to the smallest, and a `Heap<Int by reversed>` of `std/collections` gives the largest first.
- A sort takes a direction instead: `xs.sort(Descending)`.

`Reversed(x)` is a value with that order, for one part of a key:

```
pub data Reversed<T> = (value: T)
given<T> Ord<Reversed<T>> needs Ord<T>
```

```
// large scores first, then by name
xs.sortBy(p => (Reversed(p.score), p.name))
```

## Hash

```
pub codata Hash<T> needs Eq<T> =
  .hash(x: T): U64

pub fn hashMix(h: U64, next: U64): U64
```

- Two values that are equal have the same hash.
- The hash of a value differs between two runs of a program. The givens of core hash under a key that the program draws from the operating system when it starts: SipHash 1-3 for a text, for bytes and for a number. A derived `hash` mixes the hashes of the fields under the same key.
- So somebody who sends keys cannot pick ones that all hash alike, and a table of keys from outside stays quick.
- `hashMix` is one step of a derived `hash`: the hash so far and the hash of the next part, as one. The order of the two counts.
- Do not store a hash or send it: the next run gives another. A checksum or a content hash is a function of `std/crypto`.
- Code that runs at compile time hashes under a fixed key, so a build gives the same program each time.
- The environment variable `SNDL_HASH_SEED`, a number, fixes the key for a run, to find a fault again.
- A given a program writes itself is not keyed unless it builds on these: `.hash(p) => hash((p.x, p.y))` is, and `.hash(p) => p.x.wrapU64` is not.

## Show

```
pub codata Show<T> =
  .show(x: T): Str
  .literal(x: T): Str = show(x)
```

`Show` has two forms.

- `show` is the plain form. `print` and an insertion in a text use it.
- `literal` is the form that reads back as code. The givens of `Str` and `Char` quote and escape in it.
- A container writes its parts in the literal form.

```
print("hi")       // hi
print(["hi"])     // ["hi"]
```

## Monoid

```
pub codata Monoid<T>
    needs Add<T, T => T> =
  .neutral(): T
  .nearSum(x: T, y: T, parts: List<T>)
    : Bool = false
```

- Two values combine with `+`, and `neutral()` is the value that changes nothing.
- How a sum is grouped does not change it: `(a + b) + c` is `a + (b + c)`.
- `nearSum(x, y, parts)` is for a type whose addition rounds. It is whether `x` and `y`, two sums of `parts`, differ by no more than rounding explains. `Float`, `F32` and `Decimal` have it, and a type that adds exactly leaves it out.
- `sum` needs it, in [seq](seq.md).

```
let x = (0.1 + 0.2) + 0.3
let y = 0.1 + (0.2 + 0.3)
x == y                      // false
nearSum(x, y, [0.1, 0.2, 0.3]) // true
```

## The givens core has

| Types | Givens |
| --- | --- |
| Every integer type, `Bool`, `Char`, `Str`, `Bytes`, `Decimal` | `Eq`, `Ord`, `Hash`, `Show` |
| `Float`, `F32` | `Eq`, `Ord`, `Hash`, `Show` |
| `List`, `Range`, tuples, `Option`, `Result` | `Eq`, `Ord`, `Hash`, `Show`, when their parts have them |
| `Map`, `Set` | `Eq`, `Ord`, `Hash`, `Show`, when their parts have them |
| `Instant`, `Duration` | `Eq`, `Ord`, `Show` |
| Every number type, `Duration`, `Str`, `List` | `Monoid` |

- The order of floats is total. Primitive types has it.
- A set is ordered as the list of its items, and a map as the list of its pairs, each in the order it keeps them.
- Lists and tuples are ordered as in a dictionary. The first items that differ decide, and a list that runs out first is the smaller.
- Tuples are compared only with the same shape.
- Two ranges are equal when they are written alike: `0..4` is not `0..=3`, though both give the same values.
- A data type of a program gets its givens with `derives`.

```
[1, 2] < [1, 2, 0]              // true
(2, "ann") < (2, "bob")         // true
```

The operator interfaces, `Add`, `Sub`, `Index` and the rest, are part of the language. Operators has them.

## The derives

Core writes a `derive` for `Eq`, `Ord`, `Hash` and `Show`, in Sendurel, beside the interfaces. `derives Eq, Ord` on a data type uses them.

- `Eq`: the same case, and every field equal.
- `Ord`: the order of the cases as declared, then the fields from left to right.
- `Hash`: the case's position, then the hash of each field mixed in by `hashMix`, in order. A record is case 0.
- `Show`: the call that builds the value, each field by name in its literal form. A case with no fields is its name, and a field with no name is written alone.

```
data Point = (x: Int, y: Int)
  derives Eq, Ord, Show

print(Point(1, -2))
// Point(x: 1, y: -2)
```

- Each works for a record and for a type with cases. Another kind of type is rejected at the `derives` line.
- A refinement has the `Eq`, `Ord`, `Hash` and `Show` of its base type, and derives none.
