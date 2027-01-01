# core.simd

Vectors: 16, 32 or 64 bytes of numbers that one operation works on together. [Primitive and built-in types](../../../docs/spec/04-primitive-types.md) has the rules of the types.

```
// how many bytes are a line end
fn lines(b: Bytes): Int =
  var n = 0
  var at = 0
  let end = U8x16.splat(b'\n')
  while at + 16 <= b.size
    let v = U8x16.loadLe(b, at: at)
    n += v.eq(end).count
    at += 16
  for i in at..b.size
    if b[i] == b'\n' then n += 1
  n
```

| Type | What it is |
| --- | --- |
| `Simd<T, N>` | `N` lanes of the number type `T` |
| `Mask<T, N>` | A yes or a no for each lane of a `Simd<T, N>` |
| `U8x16`, `F64x4`, `I32x16` ... | The vectors by name, one for each lane type and size |
| `Lane<T>` | The interface of a lane. Its ten givens are in core |
| `Widen<T => W>`, `Narrow<T => H>` | The lane of twice the size, and of half of it |

`T` is `I8` to `I64`, `U8` to `U64`, `F32` or `F64`. The vector has 16, 32 or 64 bytes.

## Making and reading

| Function | What it does |
| --- | --- |
| `[1, 2, 3, 4]` | A vector, where one is expected |
| `F64x4.splat(x)` | `x` in each lane |
| `Simd.from(xs)` | The lanes of a list of the same size |
| `v[i]`, `v with [i: x]` | One lane, and the vector with one changed |
| `v.toList` | The lanes as a list |
| `F64x4.load(xs, at: i)` | The lanes from a container on |
| `F64x4.loadPadded(xs, at: i, fill: x)` | The same, with `x` past the end |
| `F64x4.loadStep(xs, at: i, step: k)` | Every `k`-th item |
| `U32x4.loadLe(b, at: i)`, `loadBe` | From `Bytes`, in the named byte order |
| `unsafe Simd.loadPtr(p)` | From an address |
| `v.store(into: !xs, at: i)` | Into a container |
| `v.storePart(into: !xs, at: i, count: k)` | The first `k` lanes |

- A container is an `Array`, or a `List` whose lanes have 64 bits: an item of a `List` takes 8 bytes, so narrower lanes do not lie side by side in one. The checker refuses it.
- A lane or a place that is not there is a `bug`. No load reads past the end.

## Lane by lane

```
a + b    a - b    a * b    a / b    -a
a +% b   a -% b   a *% b
a & b    a | b    a ^ b    ~a
a << n   a >> n
```

| Function | What it does |
| --- | --- |
| `a.saturatingAdd(b)`, `saturatingSub` | Stops at the ends of the type |
| `a.min(b)`, `a.max(b)` | The lesser and the greater lane |
| `abs(a)` | Without the sign. The least whole number stays itself |
| `floor` `ceil` `round` `truncate` | For lanes of floats |
| `a.countOnes` | The one bits of each whole number |
| `sqrt(a)`, `a.mulAdd(b, c)` | In `std/math`. `mulAdd` rounds once |
| `a.mulAddPairs(b)` | Products of `I16` lanes, each two neighbors added as an `I32` |

- `+`, `-`, `*` and `/` are for floats, and a vector of floats is a `Number` and a `Field`. So `v * 2 + 0.5` works.
- Whole numbers have `+%`, `-%` and `*%`, which wrap. There is no checked `+` on them.

## Comparing

| Function | What it does |
| --- | --- |
| `a.eq(b)` `ne` `lt` `le` `gt` `ge` | A mask, by the plain `==` and `<` of the lane |
| `a.ieeeEq(b)` `ieeeNe` `ieeeLt` `ieeeLe` `ieeeGt` `ieeeGe` | A mask, by IEEE 754: false with a NaN, and `ieeeNe` true |
| `isNaN(a)` | A mask of the lanes that are a NaN |
| `a == b` | One `Bool`: every lane is equal |

By the plain order a NaN is equal to itself and less than every number. `min` and `max` follow it too.

## Masks

| Function | What it does |
| --- | --- |
| `m.any` `m.all` `m.none` `m.count` | About all lanes |
| `m.first` | The first lane with a yes, `N` when there is none |
| `m.select(a, b)` | Lanes of `a` where it is a yes, of `b` elsewhere |
| `m.toBits`, `Mask.fromBits(u)` | Lane `i` as bit `i` of a `U64` |
| `Mask.upTo(k)` | A yes for the first `k` lanes |
| `m.cast<U>()` | For lanes of another type of the same size |
| `Mask.load`, `m.store` | From and into a container of `Bool` |

`&`, `|`, `^` and `~` work on masks, and `m[i]` is a `Bool`.

## One number from all lanes

| Function | What it does |
| --- | --- |
| `v.sum` | Floats, added half to half: lane `i` and lane `i + N/2` first |
| `v.sumNeighbors` | Floats, added neighbor to neighbor |
| `v.sumWide` | Whole numbers, as an `Int` |
| `v.minLane`, `v.maxLane` | The least and the greatest lane |

The order of a float sum is part of what it gives, and it is the same on every target.

## Moving and changing lanes

| Function | What it does |
| --- | --- |
| `v.toF32`, `v.toI32` ... | The nearest number of the type, which stops at its ends. A NaN gives 0 |
| `v.widenLow`, `v.widenHigh` | One half with lanes of twice the size |
| `a.narrow(b)` | The lanes of both at half the size. It stops at the ends |
| `v.cast<U>()` | The same bits as other lanes |
| `v.pick([3, 2, 1, 0])` | The lanes at these places |
| `a.zipLow(b)`, `a.zipHigh(b)` | The lanes of two halves in turn |
| `v.low`, `v.high`, `a.join(b)` | The halves, and two vectors as one |
| `v.after(prev, back: k)` | The last `k` lanes of `prev`, then the first of `v` |
| `table.lookup16(v)` | For each byte its entry of a table of 16, 0 for a byte above 15 |

## What it costs

The result is the same on every target. What an operation costs is not:

- On x86-64 most operations on a vector of 16 bytes are one to ten instructions, with the instructions that every such processor has. The lane type and the size must be known where the operation is called. A generic function over the lane type needs the mark `@specialize` for that, and one over the size `N` has no such copy.
- The other operations, the vectors of 32 and 64 bytes, and every vector on ARM64 and on the interpreter, go lane by lane. That is slower than a plain loop over numbers.
- These go lane by lane at 16 bytes too: `floor`, `ceil`, `round`, `truncate`, `countOnes`, `minLane`, `maxLane`, `pick`, `lookup16`, `mulAdd`, `loadBe`, `loadPadded`, `loadStep`, `storePart`, a `store` to a `List`, and most conversions.
