# Primitive and built-in types

A small set of types is known to the compiler and implemented by intrinsics. Everything else, including strings and collections, is library code built on them. How each type is written in source is described under [Literals](03-literals.md).

**Primitive types**

| Type | Meaning |
| --- | --- |
| `Bool` | `true` or `false` |
| `I8` `I16` `I32` `I64` | Signed integers |
| `U8` `U16` `U32` `U64` | Unsigned integers |
| `ISize` `USize` | Pointer-sized integers, for sizes and indexes |
| `F32` `F64` | IEEE 754 binary floating point |
| `Decimal` | A base-10 number of 34 digits, exact for decimal fractions |
| `Char` | One Unicode scalar value |
| `()` | The unit type, which has one value |
| `Never` | The type of an expression that does not return, such as `exit`, `return`, `break` or `continue` |
| `(A, B)` | Tuples. An element is read by position, as `p.0` and `p.1`, or with a pattern |
| `A -> B` | Functions, with exits and effects as part of the type |
| `{T}` | A suspended block |
| `&T`, `&[T]` and `![T]` | A borrow, a borrowed slice that reads, and one that stores |
| `Array<T>` and `Array<T, N>` | Contiguous storage, sized at run time or in the type |
| `Simd<T, N>` and `Mask<T, N>` | A vector of `N` numbers, and a yes or a no for each of its lanes |
| `Ptr<T>` | A raw pointer, usable only in `unsafe` code |

`Int` is another name for `I64`, `Float` for `F64` and `Byte` for `U8`. `Int` is 64 bits on every target, so a program computes the same on each. A larger number is a `BigInt` of `std/math`.

**Library types with built-in syntax**

| Type | Meaning | Written |
| --- | --- | --- |
| `Str` | Immutable UTF-8 text | `"text"` |
| `Bytes` | An immutable sequence of `U8`, with the operations of a list | `b"GET "`, `Bytes([1, 2])` |
| `List<T>` | An immutable sequence, stored as one flat buffer | `[1, 2, 3]` |
| `Map<K, V>` | An immutable map, tree-shaped | `["a": 1]`, `[:]` |
| `Set<T>` | An immutable set, tree-shaped | `Set([1, 2])` |
| `Option<T>` | Nothing or a value | `None`, `Some(x)` |
| `Result<T, E>` | An outcome as data | `Ok(x)`, `Err(e)` |
| `Range<T>` | A span of values | `a..b`, `a..=b` |

**Rules**

- An integer literal is an `Int` unless the context asks for another integer type. A literal that does not fit its type is a compile error.
- A literal with a decimal point is a `Float` unless the context asks for `F32` or a `Decimal`. The literal is decimal text, so it becomes a `Decimal` exactly.
- There are no implicit conversions between numeric types. `x.toI32` is a `bug` if the value does not fit, `x.tryI32` takes an exit, and `x.wrapI32` keeps the low bits.
- Arithmetic that should wrap is written with `+%`, `-%` and `*%`. They keep the low bits of the result and never raise a `bug`. `+`, `-` and `*` stay checked.
- `2.sec` and `1.mb` are ordinary functions called with a dot. `2.sec` returns a `Duration`, a library type, and `1.mb` an `Int` of bytes.
- `Str` is opaque data over `Array<U8>`, with valid UTF-8 as its invariant. No single character is read by index. A `Str` has no plain `size`: `s.charSize` is the number of characters, counted as Unicode code points, and `s.byteSize` the number of bytes. Text is read through `.chars`, `.bytes` or, with `std/text`, `.graphemes`. A position in text is a byte offset, and `s[a..b]` slices by byte offset. Text and bytes has the details.
- A built-in type is called only where it builds a value: `Str(chars)`, `Bytes(xs)`, `Set(xs)`, `Shared(x)`, `List<T>(capacity: n)`, `Bytes(capacity: n)` and `Array`. Any other call of one, such as `U8(5)` or `Str()`, is a compile error.
- A list literal builds an `Array` instead when the expected type is an array.
- A type argument can be a value, as the size in `Array<T, N>`. A range is never a type argument.
- `Array<T>` and `Array<T, N>` are two types, and one does not fit the other. A slice passes a sized array where the size is not known, with no copy. It goes one way only: a slice is not a `List`, an `Array` or `Bytes`, and `.toList` copies its items into a list.
- So the functions of core for arrays take a slice, which every array passes, `&[T]` where they read and `![T]` where they store: `buf.size` and `buf.split(at: 1)` work on an `Array<U8, 4>`, an `Array<U8>` and a slice alike. An array of either form and a slice each have the givens of `Seq`, `Index` and `IndexStore`.

```
let buf: Array<U8, 4> = [1, 2, 3, 4]
assert buf.size == 4
let mid = &buf[1..3]
assert mid.size == 2
```

**A new array.** `Array<T>(n)` makes an array of `n` items, and `Array<T, N>()` one whose size is in its type. The items start as zero: `0`, `false`, the character `0`, and a vector with `0` in every lane. `fill:` names another start.

```
let buf = Array<U8>(4096)      // zeros
let names = Array<Str>(3, fill: "")

fn zeros<const N: Int>()
    : Array<Int, N> = Array<Int, N>()
```

- A type with no zero, such as `Str` or a record, needs `fill:`. Leaving it out is a compile error, and so is an item type that is a type parameter.
- `fill:` puts one value in every place, so the item type must be one that is copied. An array of arrays is written with its items, as in `[a, b]`.
- A size below zero is a `bug`.
- An array holds small numbers, `Bool` and `Char` packed, as C does, so a pointer to it can be given to foreign code.

```
let big: U32 = 0xFFFF_FFFF
let a = big + 1     // a bug: overflow
let b = big +% 1    // 0

var h: U32 = seed
h +%= k[i]          // h = h +% k[i]
let t1 = h +% s1 +% ch +% k[i] +% w[i]
```

- The wrapping operators work on the built-in integer types. Both sides have the same type, and that type is the result.
- They bind like `+`, `-` and `*`, and each has an assignment form.

**Decimal**

```
let price: Decimal = 19.99
let total = price * 3      // 59.97, exactly

let f = 0.1 + 0.2
// Float: 0.30000000000000004
let d: Decimal = 0.1 + 0.2 // Decimal: 0.3

let share = total / 7
let shown = share.round(2, HalfEven)
```

- `Decimal` holds 34 significant digits in base 10, with the range of the IEEE 754 decimal128 format. Addition, subtraction and multiplication of decimal fractions are exact within that precision.
- It has no NaN and no infinity. Division by zero and overflow are a `bug`, as for integers.
- Because every value is an ordinary number, `Decimal` has lawful `Eq`, `Ord` and `Hash`. `1.10 == 1.1` is true, and the scale is kept for printing.
- Division rounds to the available precision, half to even. Rounding to a number of places is explicit and names its mode.
- It never mixes with `Float` implicitly. A conversion in either direction is written out: `d.toFloat` is the nearest `Float`, and `x.toDecimal(2, HalfEven)` names the places and the rounding, because a `Float` is seldom the fraction it is written as.
- `d.truncate` drops the fraction and gives an `Int`, or takes the exit `overflow`.
- `{price:.2}` writes it with two digits after the point, and a tie goes away from zero, as for a `Float`.
- No common processor has decimal instructions, so the operations are functions of core, written in Sendurel. The compiler knows the type for its literals: a literal is exact and is worked out when the program is compiled. In a pattern, a literal fits every equal value: `1.10` fits `1.1`.

**Floats have a total order.** `==` and `<` on a float are lawful.

- A NaN equals a NaN, and it sorts before every number.
- `-0.0` equals `0.0`.
- The float types have `Eq`, `Ord` and `Hash`. So a derived `Ord`, a sort and a map key work with floats.
- `x.isNaN` is the test for a NaN.

```
let n = Float.nan
n == n          // true
n < -1.0e300    // true
-0.0 == 0.0     // true
[2.0, n, 1.0].sort
// [nan, 1.0, 2.0]
```

This is not the comparison a processor does. IEEE 754 makes a NaN unequal to itself, and the processor's compare follows it. So `==` on a float is more than one instruction: it must also check for a NaN.

Integers of 128 bits and floats of 16 bits are not primitive. `I128` and `U128` are library types in `std/numerics`, with givens for the operators and for whole-number literals. Each is two words, and the compiler writes their sums, products and compares as instructions. `F16` will be a library type there too.

Saturating arithmetic stops at the largest or the smallest value of the type. It has no operators, only the functions `saturatingAdd`, `saturatingSub` and `saturatingMul` of core: `a.saturatingAdd(b)`.

Checked arithmetic takes the exit `overflow` where an operator is a `bug`: `checkedAdd`, `checkedSub` and `checkedMul` of core.

The wrapping operators `+%`, `-%` and `*%` go through the interfaces `WrapAdd`, `WrapSub` and `WrapMul` of core, so a type of a library can define them. Operators has the list.

**Vectors.** A `Simd<T, N>` holds `N` numbers of one type, its lanes, and an operation works on all of them.

```
let a: F64x4 = [1.0, 2.0, 3.0, 4.0]
let b = a * a + F64x4.splat(0.5)
assert b[3] == 16.5
assert b.gt(a).count == 4
```

- A lane is an `I8` to `I64`, a `U8` to `U64`, an `F32` or an `F64`. A vector has 16, 32 or 64 bytes. Any other lane or size is a compile error.
- Each vector has a short name of its lane and their number: `U8x16` is `Simd<U8, 16>`, and `F64x8` the widest one of `F64`.
- A list literal builds a vector where one is expected, and it must have one item for each lane.
- Lanes of floats have `+`, `-`, `*`, `/` and the sign. Lanes of whole numbers have `+%`, `-%` and `*%`, which wrap, `saturatingAdd` and `saturatingSub`, which stop at the ends of the type, and the bit operators. `+` on them is a compile error, as no operation reports an overflow in one lane. A shift moves every lane by the same count.
- `==` on two vectors is one `Bool`. `a.eq(b)`, `a.lt(b)` and their like give a `Mask<T, N>`, which has a yes or a no for each lane and is asked with `any`, `all`, `count` and `first`. They follow the plain `==` and `<` of the lane. `a.ieeeLt(b)` and its like compare as IEEE 754 does.
- A vector has no order: `<` on two vectors is a compile error.
- `v[i]` reads a lane. An index that is not a lane is a `bug`, and a compile error when it is written as a number.
- `F64x4.load(xs, at: i)` takes lanes that lie side by side in an `Array`. Of a `List` it takes lanes of 64 bits only, because an item of a list has 8 bytes.
- `v.cast<U>()` reads the same bits as other lanes, so it keeps the size in bytes. The first lane is at the lowest place on every target.
- The result of an operation is the same on every target, down to the order in which `v.sum` adds.

[core.simd](../../std/core/docs/simd.md) has every operation.
