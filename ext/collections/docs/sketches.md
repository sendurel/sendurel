# sketches

Structures that use chance: small answers about large streams.

```
import ext/collections.sketches.bloom
import ext/collections.sketches.countmin
import ext/collections.sketches.hyperloglog
```

A program most often asks a filter first and does the slow lookup only when the filter says yes.

```
import ext/collections.sketches.bloom { BloomFilter }

fn main() =
  var seen =
    BloomFilter.sized<Str>(10_000, 0.01)
  seen .= add("ann")
  print("{seen.mightHave("ann")}")  // true
```

## Which one

| Type | The question | The answer |
| --- | --- | --- |
| `BloomFilter` | Was this item added? | No is certain, yes is now and then wrong |
| `CountingFilter` | The same, and items can be removed | The same |
| `HyperLogLog` | How many different items? | Within a few percent |
| `CountMin` | How often did this item come? | Never too low |

**The hash of a run.** The sketches pick their places by the item's `Hash`, whose key differs between two runs of a program. So do not store a sketch or send it to another program, and join only sketches of one run. A type with a `Hash` given of its own that does not build on core's gives the same sketch in each run.

## Bloom filters

```
pub opaque data BloomFilter<T>
pub opaque data CountingFilter<T>

pub fn BloomFilter.sized<T>(items: Int,
    rate: Float): BloomFilter<T>
pub fn add<T>(f: BloomFilter<T>, x: T)
    : BloomFilter<T> needs Hash<T>
pub fn mightHave<T>(f: BloomFilter<T>, x: T)
    : Bool needs Hash<T>
pub fn union<T>(a: BloomFilter<T>,
    b: BloomFilter<T>): BloomFilter<T>
pub fn estimatedCount<T>(
    f: BloomFilter<T>): Float
pub fn bitSize<T>(f: BloomFilter<T>): Int
pub fn hashCount<T>(f: BloomFilter<T>): Int
```

- `sized` takes how many items will come and how often a wrong yes is allowed. A rate of 0.01 costs about 10 bits an item, and 0.001 about 15.
- More items than that may be added. The filter is then wrong more often.
- `estimatedCount` is about how many items were added. It is the infinity when every bit is on.
- `union` needs two filters made with the same two numbers. Others are a `bug`.
- `CountingFilter` has `sized`, `add`, `mightHave` and `remove`. It takes four times the memory. Remove only what was added: another item may share its counts.

```
var f = CountingFilter.sized<Int>(100, 0.01)
f .= add(7)
f .= remove(7)
assert not f.mightHave(7)
```

## Counting different items

```
pub opaque data HyperLogLog<T>

pub fn HyperLogLog.sized<T>(bits: Int)
    : HyperLogLog<T>
pub fn add<T>(c: HyperLogLog<T>, x: T)
    : HyperLogLog<T> needs Hash<T>
pub fn estimatedCount<T>(
    c: HyperLogLog<T>): Float
pub fn union<T>(a: HyperLogLog<T>,
    b: HyperLogLog<T>): HyperLogLog<T>
```

- It has two to the power of `bits` registers, from 4 to 18. The usual error is 1.04 over the root of their number: 3.3 percent for 10 bits, 1.6 for 12.
- An item that comes again changes nothing, so the union of two days is the count of both.

## Counting how often

```
pub opaque data CountMin<T>

pub fn CountMin.sized<T>(share: Float,
    chance: Float): CountMin<T>
pub fn add<T>(s: CountMin<T>, x: T,
    times: Int = 1): CountMin<T>
    needs Hash<T>
pub fn estimate<T>(s: CountMin<T>, x: T)
    : Int needs Hash<T>
pub fn total<T>(s: CountMin<T>): Int
pub fn union<T>(a: CountMin<T>,
    b: CountMin<T>): CountMin<T>
```

- An estimate is at least the true number. It is above it by more than `share` of the total with a chance of at most `chance`.

```
var s = CountMin.sized<Str>(0.001, 0.01)
s .= add("ann")
s .= add("ann", 4)
assert s.estimate("ann") >= 5
```

## Prelude

The types only.

```
BloomFilter  CountingFilter
HyperLogLog  CountMin
```
