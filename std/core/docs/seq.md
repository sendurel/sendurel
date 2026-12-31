# core.seq

Walking a collection: the interfaces `Seq` and `Each`, the effect `Yield`, and the functions written once for every collection.

## Seq

`Seq<C => T>` is the interface for anything a `for` loop can walk. `C` is the collection and `T` its element.

```
pub codata Seq<pinned C => pinned T> =
  .each(c: &C) needs Yield<&T>
  .size(c: &C): Int
  .isEmpty(c: &C): Bool
  .has(c: &C, x: &T): Bool needs Eq<T>
```

- `Seq` lends: the collection to the walk, and each item to the body. The given has no mark for it.

- A given must supply `each`. The other three have defaults that walk the elements.
- A type whose representation knows the answer replaces the default. `List` gives `size` in constant time, and `Set` gives `has` without walking.
- `List`, `Map`, `Set`, `Bytes`, `Array`, slices and ranges each have a given. So have the views `Chars` and `Offsets` of a text. An array is walked by `for`, and the functions below take a slice of it: `(&a[0..]).sum`.

```
given Seq<Deck => Card> =
  .each(d) =>
    for c in d.cards
      yield(c)
```

A function that walks takes a collection that has `Seq`, written `C` with `needs Seq<C => T>`. It does not take a `Seq` value.

## Each

`Each<C => T ..R>` is for what can be walked once, as a channel. It has `each` and no `size`. A given writes the exits and needs of its `each` in `R`, as `Index` does.

```
pub codata Each<unique C => unique T ..R> =
  .each(c: C): () ..R
    needs Yield<T>
```

- `for` walks a value that has a given of `Each`, else one of `Seq`. It takes the exits and needs of the given's `R`.
- `Each` gives its items away. The `for` takes a unique value over, and its body owns each item.
- The collections have givens of `Seq`.

## The functions that walk

They are eager and give a `List`. A lazy sequence is written as a generator.

```
pub fn map<
    pinned C, pinned A, B, ..R>(
    c: &C, f: &A -> B ..R)
    : List<B> ..R
    needs Seq<C => A>
pub fn filter<C, T, ..R>(
    c: C, keep: T -> Bool ..R)
    : List<T> ..R
    needs Seq<C => T>
pub fn flatMap<
    pinned C, pinned A, B, ..R>(
    c: &C, f: &A -> List<B> ..R)
    : List<B> ..R
    needs Seq<C => A>
pub fn all<
    pinned C, pinned T, ..R>(
    c: &C, p: &T -> Bool ..R): Bool ..R
    needs Seq<C => T>
pub fn any<
    pinned C, pinned T, ..R>(
    c: &C, p: &T -> Bool ..R): Bool ..R
    needs Seq<C => T>
pub fn count<
    pinned C, pinned T, ..R>(
    c: &C, p: &T -> Bool ..R): Int ..R
    needs Seq<C => T>
pub fn find<C, T, ..R>(
    c: C, p: T -> Bool ..R): T ..R
    | none
    needs Seq<C => T>
pub fn fold<
    pinned C, pinned T, A, ..R>(
    c: &C, start: A,
    f: (A, &T) -> A ..R): A ..R
    needs Seq<C => T>
pub fn scan<C, T, A, ..R>(
    c: C, start: A,
    f: (A, T) -> A ..R): List<A> ..R
    needs Seq<C => T>
pub fn partition<C, T, ..R>(
    c: C, p: T -> Bool ..R)
    : (List<T>, List<T>) ..R
    needs Seq<C => T>
pub fn takeWhile<C, T, ..R>(
    c: C, p: T -> Bool ..R)
    : List<T> ..R
    needs Seq<C => T>
pub fn dropWhile<C, T, ..R>(
    c: C, p: T -> Bool ..R)
    : List<T> ..R
    needs Seq<C => T>
pub fn maxBy<C, T, K, ..R>(
    c: C, key: T -> K ..R): T ..R
    | empty
    needs Seq<C => T>, Ord<K>
pub fn minBy<C, T, K, ..R>(
    c: C, key: T -> K ..R): T ..R
    | empty
    needs Seq<C => T>, Ord<K>
```

The function passed in may take exits and need effects. The rest variable `..R` carries them to the caller.

- `map`, `flatMap`, `all`, `any`, `count` and `fold` lend the collection and each item, so they walk a list of unique objects: `counters.map(c => c.next())`. The others may give an item back, and take plain items.
- The calls go front to back.
- An exit of `f` stops the walk and leaves the whole call under its name. What was built so far is dropped.
- `all` and `any` stop at the first answer that decides. `all` of nothing is true, and `any` of nothing is false.
- `find` gives the first element that `p` accepts.
- `scan` is a `fold` that keeps every step. The result has one value for each element, and `start` is not in it.
- `partition` gives the elements that pass, then those that do not.
- `takeWhile` gives the elements before the first one that fails, and stops the walk there. `dropWhile` gives that one and all after it.
- `maxBy` and `minBy` give the element with the largest or the smallest key, the first one of equals. They call `key` once for each element.

```
fn parseAll(xs: List<Str>)
    : List<Int> | bad: ParseError =
  xs.map(x => parseInt(x))
```

```
[3, 1, 4].scan(0, (a, x) => a + x)
// [3, 4, 8]
let (even, odd) =
  xs.partition(n => n % 2 == 0)
words.maxBy(.byteSize) orelse ""
```

The ones that take no function:

```
pub fn first<C, T>(c: C): T | empty
    needs Seq<C => T>
pub fn indexed<C, T>(c: C)
    : List<(Int, T)>
    needs Seq<C => T>
pub fn toList<C, T>(c: C): List<T>
    needs Seq<C => T>
pub fn sum<C, T>(c: C): T
    needs Seq<C => T>, Monoid<T>
pub fn max<C, T>(c: C): T | empty
    needs Seq<C => T>, Ord<T>
pub fn min<C, T>(c: C): T | empty
    needs Seq<C => T>, Ord<T>
pub fn take<C, T>(c: C, n: NonNegInt)
    : List<T>
    needs Seq<C => T>
```

- `indexed` pairs each element with its place, from 0.
- `sum` of nothing is the neutral value: `[].sum` is `0` for `Int`.
- `take(n)` gives the first `n` elements as a list, and stops the walk there, so it ends on an endless `Seq`. A count below zero is a `bug`.
- `max` and `min` here are for a collection. Of two numbers there are `max(a, b)` and `min(a, b)`, in [number](number.md), and of two values of any type `larger(a, b)` and `smaller(a, b)`, in [compare](compare.md).

```
for (i, line) in lines.indexed
  print("{i + 1}: {line}")
```

## Generators

A function that needs `Yield<T>` is a generator. A `for` loop walks it, and three functions collect it.

```
pub effect Yield<unique T> =
  .yield(x: T)

pub fn toList<T, ..R>(
    body: {() ..R needs Yield<T>})
    : List<T> ..R
pub fn toMap<K, V, ..R>(
    body: {() ..R needs Yield<(K, V)>})
    : Map<K, V> ..R needs Ord<K>
pub fn toSet<T, ..R>(
    body: {() ..R needs Yield<T>})
    : Set<T> ..R needs Ord<T>
pub fn take<T, ..R>(n: NonNegInt,
    body: {() ..R needs Yield<T>})
    : List<T> ..R
```

- `yield` gives its value away, and the value may be unique. The body of a `for` over the generator owns it. `toList`, `toMap`, `toSet` and `take` collect plain values.
- `toMap { }` collects pairs. A later pair with the same key replaces an earlier one.
- `take(n) { }` collects the first `n` values and leaves the block after the last of them, so an endless generator ends.

```
fn naturals() needs Yield<Int> =
  var n = 0
  loop
    yield(n)
    n += 1

let three = take(3) { naturals() }
// [0, 1, 2]
```

```
fn evens(limit: Int) needs Yield<Int> =
  for n in 0..limit
    if n % 2 == 0 then yield(n)

let xs = toList { evens(10) }
```

### One value at a time

A generator pushes: its block decides when the next value comes. `pull` turns that around, and the one who takes the values decides.

```
pub fn pull<T, ..R>(
    body: unique keep
        {() ..R needs Yield<T>})
    : Pull<T ..R>
pub fn next<T, ..R>(p: !Pull<T ..R>)
    : Option<T> ..R
pub unique opaque data Pull<T, ..R>
```

```
var a = pull { evens(10) }
var b = pull { naturals() }
loop
  let Some(x) = next(!a) orelse break
  let Some(y) = next(!b) orelse break
  show(x, y)
```

- Nothing of the block runs before the first `next`. Each `next` runs it up to its next `yield`, and gives `None` when the block is over.
- The block is kept, so a `var` that it captures moves into it.
- What else the block needs, and its other exits, belong to the call of `next`.
- A `Pull` is a unique value. Dropping it ends the block, and the cleanups of its `use` and `defer` run.
