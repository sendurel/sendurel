# succinct

Fixed structures in little more memory than their contents need, and search trees laid out for the caches of a processor.

```
import ext/collections.succinct.bitvector
import ext/collections.succinct.eliasfano
import ext/collections.succinct.veb
import ext/collections.succinct.eytzinger
```

A program most often packs a long sorted list of numbers and still reads any of them.

```
import ext/collections.succinct.eliasfano { toEliasFano }

fn main() =
  let e = toEliasFano([3, 90, 91, 400])
  print("{e[2]}")               // 91
  print("{e.successor(100) orelse 0}")
  // 400
```

All types here are built once from a list and do not change.

## A row of bits: RankSelect

```
pub opaque data RankSelect

pub fn toRankSelect(xs: List<Bool>)
    : RankSelect
pub fn RankSelect.withOnes(size: Int,
    places: List<Int>): RankSelect
pub fn rank1(b: RankSelect, i: Int): Int
pub fn rank0(b: RankSelect, i: Int): Int
pub fn select1(b: RankSelect, k: Int): Int
    | none
pub fn select0(b: RankSelect, k: Int): Int
    | none
pub fn oneCount(b: RankSelect): Int
pub fn bitSize(b: RankSelect): Int
```

- `rank1(i)` is how many ones are among the first `i` bits, in the same few steps for each `i`.
- `select1(k)` is the place of the k-th one, counted from 0. It searches by halves.
- The two undo each other: `rank1(select1(k))` is `k`.
- The counts take a quarter of the memory of the bits.
- `b[i]`, `==` and a `for` work.

```
let b =
  toRankSelect([true, false, true, true])
assert b.rank1(3) == 2
assert (b.select1(2) orelse -1) == 3
```

## Sorted numbers: EliasFano

```
pub opaque data EliasFano

pub fn toEliasFano(xs: List<Int>): EliasFano
pub fn get(e: EliasFano, i: Int): Int
    | none
pub fn successor(e: EliasFano, x: Int): Int
    | none
pub fn bitSize(e: EliasFano): Int
```

- The numbers ascend, may repeat, and are zero or more. Any other list is a `bug`.
- Each takes about 3 bits more than the logarithm of the average step. 10,000 numbers with steps of 1,000 take 12 bits each, where a list takes 64.
- `successor(x)` is the first number that is not below `x`.

## Search trees in a flat list

```
pub opaque data VebTree
pub opaque data Eytzinger

pub fn toVebTree(xs: List<Int>): VebTree
pub fn toEytzinger(xs: List<Int>): Eytzinger
pub fn floor(t: VebTree, x: Int): Int
    | none
pub fn floor(t: Eytzinger, x: Int): Int
    | none
```

- The numbers ascend, each once. Any other list is a `bug`.
- `floor(x)` is the greatest number that is not above `x`. `t.has(x)` asks for one number.
- `VebTree` has the layout of van Emde Boas: it is cut at half its height, again and again, so a lookup reads few lines of a cache of any size. It takes the memory of up to twice the numbers.
- `Eytzinger` is laid out level by level, as a heap is.
- Both hold an `Int` only.

**When to use them.** A search by halves in a sorted list is faster than either tree while the list fits the caches of the processor. `VebTree` reads about half as many lines of memory, so it is for sets far larger than the last cache. Measure with your own sizes.

```
let t = toVebTree([10, 20, 30])
assert (t.floor(25) orelse 0) == 20
assert t.has(30)
```

## Exits

| Exit | Meaning |
| --- | --- |
| `none` | There is no such one or zero, no number at that place, or none on that side |

## Prelude

The types only. The functions that build them from a list are imported by name.

```
RankSelect  EliasFano  VebTree  Eytzinger
```
