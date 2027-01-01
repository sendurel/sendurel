# core.array

`Array<T>`: a block of memory of a fixed size, changed in place. A slice is a borrowed part of one: `&[T]` reads, and `![T]` also stores.

```
var a = Array<U8>(64)
a[0] = 1
let head = &a[0..16]
let rest = !a[16..]
rest[0] = head[0]
```

- `Array<T>(n)`, `Array<T>(n, fill: x)`, `a[i]`, `&a[a..b]`, `&a[n..]`, `!a[a..b]` and `!a[n..]` are part of the language.
- An index out of range is a `bug`.

## Functions

Each takes a slice, which every array passes, sized or not: `&[T]` where it reads and `![T]` where it stores. A call that stores repeats the mark, as `fill(!a[2..4], 0)`. Before a dot none is written, as in `a.fill(0)`.

```
pub fn size<unique T>(a: &[T]): Int
pub fn fill<T>(a: ![T], x: T)
pub fn copyFrom<T>(a: ![T], src: &[T])
pub fn split<T>(a: ![T], at: Int)
    : (![T], ![T])
pub fn toList<T>(a: &[T]): List<T>
pub fn ptr<T>(a: &[T]): Ptr<T>
pub fn load<T>(p: Ptr<T>): T
pub fn store<T>(p: Ptr<T>, v: T)
pub fn Bytes.fromPtr(p: Ptr<U8>, n: Int)
    : Bytes
pub fn read<pinned T, U, ..R>(a: &[T],
    i: Int, f: &T -> U ..R)
    : U ..R | none
pub fn sort<T, ..R>(a: ![T],
    order: SortOrder = Ascending,
    less: (T, T) -> Bool ..R = less)
    : () ..R
pub fn swapAt<unique T>(a: ![T],
                        i: Int, j: Int)
```

- `swapAt` swaps two elements. Equal indexes do nothing, and an index out of range is a `bug`. An element that is not plain moves.
- `read` lends the element at `i` to `f`, as a borrow. A missing index is the exit `none`.

- `sort` puts the elements in order, in place. It takes what the `sort` of a [list](list.md) takes, and is stable too. It works in a copy, so an exit of `less` leaves the slice as it was.
- `copyFrom` copies `src` to the start of `a`. A `src` longer than `a` is a `bug`.
- `split` gives two slices that do not overlap, and both store. `at` outside the array is a `bug`.
- `ptr` is for foreign code, and is used inside `unsafe`. The items are numbers, `Bool`, `Char` or `Ptr`: an array holds no other item as C does. The array lives to the end of the scope of its binding, so the address is good until then.
- `load` and `store` read and write the value at an address, inside `unsafe`. The type is a number, a `Bool`, a `Char` or a pointer. The package needs the grant `unsafe`.
- `b.toArray` gives an array with a copy of a `Bytes`. It is in [bytes](bytes.md).
- `Bytes.fromPtr` copies `n` bytes from an address into a new `Bytes`. An `n` below zero is a `bug`.

```
let buf: Array<U8, 4> = [1, 2, 3, 4]
let (left, right) = buf.split(at: 1)
right.toList   // [2, 3, 4]
```

## Givens

`Array<T>`, `Array<T, N>` and `&[T]` each have a given of `Seq` and of `Index`, with an `Int` key and `T` the element. The two arrays and `![T]` have one of `IndexStore`. The compiler supplies them.

A `for` walks an array as it stands. The functions of [seq](seq.md), as `map`, `sum`, `max` and `take`, do not take an array, because an array is unique. They take a slice of it. `has` and `isEmpty` take the array itself, which moves it, so they too are better called on a slice.

```
let a: Array<Int, 3> = [3, 1, 2]
let all = &a[0..]
all.sum                // 6
all.map(x => x * 2)    // [6, 2, 4]
```
