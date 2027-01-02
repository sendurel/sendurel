# random

Random numbers behind an effect, so a test can fix the seed.

```
import std/random
```

The names are called with the prefix, as `random.int(1..=6)`.

```
fn roll(): Int needs Random =
  random.int(1..=6) + random.int(1..=6)

test "two dice are 2 to 12" {
  with Random = random.seeded(1)
  for i in 0..100
    let n = roll()
    assert n >= 2 and n <= 12
}
```

## The effect

```
pub effect Random =
  .next(): U64
  .state(): RngState | none

pub fn seeded(seed: U64): unique Random
pub fn systemSeeded(): unique Random
pub fn systemRandom(): Random
```

- `next()` gives 64 random bits. Every function below draws from it.
- `state()` gives the state of a provider that has one, as `seeded` and `systemSeeded` do. `systemRandom()` keeps none and takes `none`.
- `Random` has a default provider, `systemSeeded()`. `main` gets it without asking, and each run gives other numbers.
- `seeded(seed)` gives the same numbers for the same seed, on every machine and in every version. A test installs it with `with`.
- `systemRandom()` takes every draw from the operating system: `getrandom` on Linux, `getentropy` on macOS and `ProcessPrng` on Windows. It is slower, and no seed gives its numbers again.
- The numbers of `seeded` and of `systemSeeded` can be guessed from a few of them, so `Random` is not for secrets. A key or a token is made under the effect `Entropy` of `std/crypto`, whose default provider is the operating system.
- `systemRandom()` is for the draw functions on bytes of the operating system, as a shuffle nobody may predict.

```
fn deal(cards: List<Card>): List<Card> =
  with Random = random.systemRandom()
  random.shuffle(cards)
```

## Drawing

```
pub fn int(r: Range<Int>): Int
    needs Random
pub fn float(lo: Float = 0.0,
             hi: Float = 1.0): Float
    needs Random
pub fn bool(): Bool needs Random
pub fn bytes(n: NonNegInt)
    : Bytes needs Random
pub fn normal(mean: Float = 0.0,
              sd: Float = 1.0): Float
    needs Random
```

- `int(r)` is a number of the range, each as likely as another. A range with a step, as `(0..100).by(10)`, gives only the numbers it walks over. An empty range is a `bug`, and so is one of more numbers than the largest `Int`.
- `float()` is at least 0 and less than 1: the bounds default to 0 and 1.
- `float(lo, hi)` is at least `lo` and less than `hi`: it never gives `hi`. `lo` not below `hi`, or a bound that is infinite or a NaN, is a `bug`.
- `bytes(n)` is `n` random bytes. A negative `n` is a `bug`.
- `normal(mean, sd)` is a number of the normal distribution with that mean and standard deviation. A negative `sd` is a `bug`.

```
random.int(1..=6)     // a die
random.int(0..xs.size)  // an index
random.float() < 0.25   // one time in four
random.float(-1.0, 1.0)  // from -1 up to 1
random.normal(170.0, 8.0)   // a height
```

## From a list

```
pub fn pick<T>(xs: List<T>): T | empty
    needs Random
pub fn shuffle<T>(xs: List<T>): List<T>
    needs Random
pub fn sample<T>(xs: List<T>, k: Int)
    : List<T> needs Random
pub fn pickWeighted<T>(xs: List<T>,
    weights: List<Float>): T | empty
    needs Random
```

- `pick` is one element. It takes `empty` for an empty list.
- `pickWeighted` is one element, as likely as its weight says. One of weight 2 comes twice as often as one of weight 1, and one of weight 0 never. It takes `empty` for an empty list. Lists of two sizes are a `bug`, and so are a weight below zero, infinite or a NaN, and weights that are all zero.
- `shuffle` gives the elements in a random order.
- `sample(xs, k)` gives `k` elements from `k` different places, in a random order. A `k` below zero or above the size is a `bug`.

```
let first = random.pick(players) orelse
  return
let order = random.shuffle(players)
let jury = random.sample(players, 3)
let prize = random.pickWeighted(
  ["none", "cup", "car"],
  [90.0, 9.0, 1.0]) orelse return
```

## What a seed fixes

One seed gives the same result from every function here, on every implementation. So the steps are part of the package.

`seeded(seed)` is `xoshiro256**`, and its state is filled from the seed by SplitMix64.

The four words of the state, `s0` to `s3`, are the first four outputs of SplitMix64 started at the seed, in that order. All arithmetic is on `U64` and wraps.

```
// SplitMix64: one output, x is its state
x = x + 0x9e3779b97f4a7c15
z = x
z = (z ^ (z >> 30)) * 0xbf58476d1ce4e5b9
z = (z ^ (z >> 27)) * 0x94d049bb133111eb
out = z ^ (z >> 31)

// xoshiro256**: one output
out = rotl(s1 * 5, 7) * 9
t = s1 << 17
s2 = s2 ^ s0;  s3 = s3 ^ s1
s1 = s1 ^ s2;  s0 = s0 ^ s3
s2 = s2 ^ t;   s3 = rotl(s3, 45)
```

The state is a public value, and `step` is the generator as a pure function: the next output and the state after it.

```
pub data RngState =
  (s0: U64, s1: U64, s2: U64, s3: U64)

pub fn step(g: RngState): (U64, RngState)
pub fn RngState.seed(n: U64): RngState
pub fn fromState(g: RngState): unique Random
```

- `RngState.seed(n)` is the state `seeded(n)` starts from.
- `fromState(g)` is a provider that goes on from a state: the same numbers follow as from the provider the state was taken from. `seeded(n)` is `fromState(RngState.seed(n))`.

```
let g = Random.state() orelse return
let (out, next) = step(g)
// out is what Random.next() gives next
```

## A second stream

```
pub fn jump(g: RngState): RngState
```

`jump` gives the state 2^128 draws further on, without making them. So one seed gives streams that do not overlap, one for each part of a program, as each task or each player. It is the `jump` of the reference code of `xoshiro256**`. A call takes the time of 256 draws.

```
let first = RngState.seed(7)
let second = random.jump(first)
with Random = random.fromState(second)
```

## Check values

Check values, for `seeded(0)` and `seeded(42)`: the state after filling, then the first three outputs.

```
seed 0
s0  0xe220a8397b1dcdaf
s1  0x6e789e6aa1b965f4
s2  0x06c45d188009454f
s3  0xf88bb8a8724c81ec
1   0x99ec5f36cb75f2b4
2   0xbf6e1f784956452a
3   0x1a5f849d4933e6e0

seed 42
s0  0xbdd732262feb6e95
s1  0x28efe333b266f103
s2  0x47526757130f9f52
s3  0x581ce1ff0e4ae394
1   0x15780b2e0c2ec716
2   0x6104d9866d113a7e
3   0xae17533239e499a1
```

How a draw is made from `next()`:

| Function | Steps |
| --- | --- |
| `int(r)` | For `n` numbers, take the lowest bits of `next()` that can hold `n - 1`. If they are `n` or more, draw again. The result is the number at that place of the range, counted from 0. A range of one number draws nothing |
| `float()` | The highest 53 bits of `next()`, divided by 2 to the power 53 |
| `float(lo, hi)` | That number times `hi - lo`, plus `lo`; `float()` is this with 0 and 1. When `hi - lo` is too large for a `Float`, the steps are done with half of `lo` and `hi`, and the result is doubled. When the result is `hi` or more, because the sum rounded up, the answer is the largest float below `hi`. This is the rule of Java's `RandomSupport.boundedNextDouble` |
| `bool()` | The highest bit of `next()` |
| `normal(mean, sd)` | Box and Muller's way, one number from two draws: `u` is 1 minus `float()`, then `v` is `float()`. The result is `mean + sd * sqrt(-2.0 * ln(u)) * cos(2.0 * pi * v)`, with the functions of `math` |
| `bytes(n)` | Eight bytes from each `next()`, the lowest first. The rest of the last draw is dropped |
| `pick(xs)` | The element at `int(0..xs.size)` |
| `pickWeighted(xs, w)` | Each weight is divided by the largest. `t` is their sum, added from the first, and `at` is `float()` times `t`. The result is the first element of a weight above 0 whose running sum is above `at`; when rounding leaves none, the last of a weight above 0 |
| `shuffle(xs)` | From the last place `i` down to the second: swap it with the place `int(0..=i)` |
| `sample(xs, k)` | From the first place `i` up to place `k`: swap it with the place `int(i..xs.size)`. Then the first `k` |

## Prelude

The list is empty: `import std/random { * }` brings nothing. A program imports `Random` by name to write `needs Random`.

## At compile time

A `comptime` block draws under a provider it installs itself. The provider stays inside the block, so the block needs no effect. The same seed gives the same value in every build.

```
let order: List<Int> = comptime {
  with Random = seeded(42)
  shuffle([1, 2, 3, 4, 5])
}
```

- `systemSeeded()` and `systemRandom()` ask the system, and compile-time code cannot call the system. A block that uses one does not compile.
