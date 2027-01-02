# numerics

Number types beyond the primitive ones.

```
import std/numerics
import std/numerics { * }
```

Core has the integers, the floats and `Decimal`. This package has number types written in Sendurel: `BigInt`, an integer of any size; `U128` and `I128`, the integers of 128 bits; `Rational`, `Complex`, `F16`, `BigFloat` and `BigDecimal`. The functions on numbers, as `sqrt` and `gcd` of an `Int`, are in `std/math`.

```
let huge = big(2) ** 200
let n = numerics.parseBig("98765432109")
```

## BigInt

An integer of any size.

```
pub opaque data BigInt

pub fn big(n: Int): BigInt
pub fn parseBig(s: Str, base: Int = 10)
    : BigInt
    | bad: ParseError
pub fn hex(b: BigInt): Str
pub fn bin(b: BigInt): Str
pub fn oct(b: BigInt): Str
pub fn toInt(b: BigInt): Int | overflow

pub fn abs(b: BigInt): BigInt
pub fn gcd(a: BigInt, b: BigInt): BigInt
pub fn gcdExtended(a: BigInt, b: BigInt)
    : (BigInt, BigInt, BigInt)
pub fn invMod(a: BigInt, m: BigInt): BigInt
    | none
pub fn powMod(base: BigInt, exp: BigInt,
              m: BigInt): BigInt
pub fn isProbablePrime(n: BigInt): Bool
pub fn isqrt(n: BigInt): BigInt
pub fn bitSize(b: BigInt): Int
pub fn sign(b: BigInt): Int
pub fn bit(b: BigInt, at: NonNegInt): Bool
pub fn lowZeroBits(b: BigInt): Int
pub fn divRem(a: BigInt, b: BigInt)
    : (BigInt, BigInt)

pub fn toU64(b: BigInt): U64
pub fn tryU64(b: BigInt): U64 | overflow
pub fn wrapU64(b: BigInt): U64
pub fn big(n: U64): BigInt

pub fn toBytes(b: BigInt,
               signed: Bool = false): Bytes
pub fn BigInt.fromBytes(bytes: Bytes,
                        signed: Bool = false)
    : BigInt
```

- `+`, `-`, `*`, `/`, `%` and the minus sign work on two `BigInt`, and `**` with an `Int` on the right. No result overflows.
- `/` and `%` round toward negative infinity, as on `Int`. A division by zero is a `bug`.
- `modulo(a, b)` is `a % b`. The result has the sign of the divisor.
- An `Int` does not mix with a `BigInt`: write `b + big(1)`.
- It has `Eq`, `Ord`, `Hash`, `Show` and `Codec`. It shows as its decimal digits. `Codec` writes it as a number of any size, and reads one of at most 10,000 digits: a longer one takes the exit `bad`, since the time to read grows faster than the digits. `parseBig` has no limit.
- `parseBig` reads what `parseInt` reads, of any length. With `base` it reads the digits of another base, from 2 to 36, the letters small or capital and with no prefix as `0x`. A base outside of that is a `bug`.
- `hex`, `bin` and `oct` write the bases 16, 2 and 8, and so do `{b:x}`, `{b:b}` and `{b:o}` in a text. A negative number has a minus before the digits of its absolute value.
- `toInt` takes `overflow` when the value does not fit. `toFloat` gives the nearest `Float`, or an infinity.
- `<<` and `>>` take an `Int` count. `b << n` is `b * 2 ** n`, and `b >> n` is `b / 2 ** n`, rounded toward negative infinity, as on `Int`. A count below zero is a `bug`.
- `&`, the bar, `^` and `~` read a negative number in two's complement, with as many ones before it as it needs, as `Int` does: `big(-1) & big(255)` is `big(255)`, and `~b` is `-b - 1`. No result overflows.
- `toU64`, `tryU64` and `wrapU64` follow core's three forms. `toU64` is a `bug` when the value is below zero or above the largest `U64`, `tryU64` takes `overflow`, and `wrapU64` keeps the low 64 bits of the two's complement. `big(n)` makes a `BigInt` from a `U64`.
- `toBytes` gives the bytes of a number, the most significant first: as few as it needs, and at least one. A negative number is a `bug`. With `signed: true` the bytes are the two's complement, whose first bit is the sign, so any number has them.
- `BigInt.fromBytes` reads both forms, also with more bytes at the start than are needed. No bytes are zero.
- A whole number written out beside a `BigInt` is read as one: `n + 1`, `2 * n`, `n > 0`.
- `gcdExtended(a, b)` is `(g, x, y)` with `a * x + b * y == g`, and `g` never negative. It gives the same `x` and `y` as `math.gcdExtended`: `x` is at most `b / g` in size, and `y` at most `a / g`.
- `invMod(a, m)` is the inverse of `a` modulo `m`, from 0 below `m`. It leaves through `none` when `a` and `m` share a divisor. A `m` of zero or less is a `bug`.
- `powMod(base, exp, m)` is `base ** exp % m`, without the large power. A `m` of zero or less and an `exp` below zero are each a `bug`. An odd `m` is faster than an even one. The time depends on the numbers, so it is not for a secret that others must not learn from the time.
- `isProbablePrime(n)` is exact below 2 ** 64. Above that, false is sure, and true is the answer of the Baillie-PSW test: no composite number is known that passes it, and it is not proven that there is none. For an `Int`, `math.isPrime` is exact.
- `isqrt(n)` is the largest integer whose square is at most `n`. A negative `n` is a `bug`.
- `bitSize` is the number of bits of the absolute value. `bitSize(big(0))` is 0.
- `sign` is -1, 0 or 1.
- `bit(b, at)` is one bit of the absolute value, the lowest at 0. `lowZeroBits` counts the zero bits below the lowest set bit, and is 0 for zero.
- `divRem(a, b)` is `(a / b, a % b)` from one division.
- `a * b` takes time by the size of `a` times the size of `b`, up to about 900 digits. From there on it works by halves (Karatsuba's multiplication), and twice the digits take three times as long. A division, reading and showing follow the product, and take a few times as long. `gcd` takes time by the square of the digits. Reading or showing a million digits takes a second or two. Check the length of a text that others send before you read it.
- `b << n` makes a number of `n` more bits. A count from outside the program needs a limit, or the memory runs out, which is a `bug`.

```
let f = factorial(big(30))
// 265252859812191058636308480000000
f.toInt orelse -1          // -1
(big(2) ** 64).bitSize   // 65
numerics.isqrt(big(17))  // 4
numerics.invMod(big(3), big(7)) orelse 0
// 5
numerics.isProbablePrime(big(2) ** 127 - 1)
// true
"{big(2) ** 70 - 1:x}"
// 3fffffffffffffffff
let k = numerics.parseBig("ff", base: 16)
big(258).toBytes         // the bytes 1, 2
big(-2).toBytes(signed: true)
// the byte 254
(big(1) << 70) >> 68    // 4
big(-1) & big(255)      // 255
```

## U128 and I128

The integers of 128 bits, without a sign and with one.

```
pub opaque data U128
pub opaque data I128

pub fn U128.fromWords(low: U64,
                      high: U64): U128
pub fn U128.largest(): U128
pub fn I128.smallest(): I128
pub fn low(x: U128): U64
pub fn high(x: U128): U64
pub fn fullMul(a: U64, b: U64): U128

pub fn toU128(x: Int): U128
pub fn tryU128(x: Int): U128 | overflow
pub fn wrapU128(x: Int): U128
pub fn toInt(x: U128): Int
pub fn toU64(x: U128): U64
pub fn big(x: U128): BigInt

pub fn parseU128(s: Str): U128
    | bad: ParseError
pub fn hex(x: U128): Str
```

- Each is two words of 64 bits. A value is not on the heap: it is passed in two registers.
- A whole-number literal that fits an `Int` is read as either type where the context asks for it: `let x: U128 = 7`, `x + 1`. As the argument of a call it is not: write `f(toU128(7))`. A larger value is written with `parseU128`, or from its two words with `U128.fromWords`.
- `+`, `-`, `*`, `/`, `%` and `**` work as on the integers of core. A result that does not fit is a `bug`, "overflow", and a division by zero is a `bug`. `**` takes an `Int` on the right.
- `+%`, `-%` and `*%` wrap. `saturatingAdd`, `saturatingSub` and `saturatingMul` stop at the ends. `checkedDiv` takes the exit `zero`.
- `/` and `%` of an `I128` round toward negative infinity, as on `Int`. `divTrunc` and `remTrunc` round toward zero.
- `<<` and `>>` take an `Int` count from 0 to 127. Another count is a `bug`. `>>` of an `I128` keeps the sign.
- `&`, the bar, `^` and `~` work on all 128 bits. `countOnes`, `leadingZeros`, `trailingZeros`, `rotateLeft` and `rotateRight` are as in core.
- Both have `Eq`, `Ord`, `Hash`, `Show` and `Codec`. One shows as its decimal digits. `Codec` writes it as a number: a `PWhole` when it fits an `Int`, a `PWide` otherwise.
- The conversions follow core's three forms. `toU128`, `tryU128` and `wrapU128` take an `Int`, a `U64`, an `I128` or a `BigInt`, and `toI128` and its two siblings take an `Int`, a `U64`, a `U128` or a `BigInt`. `toInt`, `tryInt`, `wrapInt`, `toU64`, `tryU64` and `wrapU64` go back. `big(x)` gives the `BigInt`, and `toFloat` the nearest `Float`.
- `parseU128` and `parseI128` read decimal digits and nothing else, and `parseI128` a minus sign before them. `hex`, `bin` and `oct` write the other bases, and so do `{x:x}`, `{x:b}` and `{x:o}` in a text. A negative `I128` has a minus before the digits of its absolute value.
- `fullMul` is the whole product of two `U64`. It never overflows.
- `I128` has every function above but `fullMul` under the same name, with `toI128` for `toU128` and `parseI128` for `parseU128`.
- Neither type is passed to a foreign function. Pass `x.low` and `x.high`.
- The types do not mix with each other or with an `Int` variable: write `x + n.toU128`.

```
let a: U128 = 1
let top = a << 127
top.hex
// 80000000000000000000000000000000
U128.largest() +% 1          // 0
let m: U64 = 0xFFFF_FFFF_FFFF_FFFF
numerics.fullMul(m, 2).high  // 1
let d =
  numerics.parseI128("-170141183460469")
d / 1000        // -170141183461
(d * d).toFloat    // 2.894802230932897e28
```

## Rational

An exact fraction of two `BigInt`.

```
pub opaque data Rational

pub fn rational(n: Int, d: Int): Rational
pub fn rational(n: BigInt, d: BigInt)
    : Rational
pub fn toRational(n: Int): Rational
pub fn toRational(n: BigInt): Rational
pub fn toRational(x: Float): Rational
pub fn rationalize(x: Float,
                   tolerance: Float)
    : Rational
pub fn parseRational(s: Str): Rational
    | bad: ParseError

pub fn numerator(r: Rational): BigInt
pub fn denominator(r: Rational): BigInt
pub fn isWhole(r: Rational): Bool
pub fn abs(r: Rational): Rational
pub fn inverse(r: Rational): Rational
pub fn floor(r: Rational): BigInt
pub fn ceil(r: Rational): BigInt
pub fn round(r: Rational): BigInt
pub fn truncate(r: Rational): BigInt
```

- A fraction is kept in lowest terms, with the denominator above zero. So `rational(6, -8)` is `-3/4`, and two equal fractions are the same value.
- `+`, `-`, `*`, `/` and the minus sign work on two `Rational`, and `**` with an `Int` on the right, which may be below zero. No result overflows or rounds.
- A denominator of zero is a `bug`, and so is a division by zero, and `inverse` or a power below zero of zero.
- A whole number written out beside a `Rational` is read as one: `r + 1`, `2 * r`, `r < 1`.
- It has `Eq`, `Ord`, `Hash` and `Show`. It shows as `-3/4`, and a whole number as `2`. `parseRational` reads both.
- `toRational(x)` of a `Float` is its exact value: `toRational(0.5)` is `1/2`, and `toRational(0.1)` has a denominator of 2 ** 55. A NaN or an infinity is a `bug`.
- `rationalize(x, tolerance)` is the fraction with the smallest denominator within `tolerance` of `x`.
- `toFloat` is the nearest `Float`, rounded once.
- `round` sends a half away from zero, as `round` of a `Float` does.

```
let third = rational(1, 3)
third + rational(1, 6)       // 1/2
third ** -2                  // 9
third.toFloat      // 0.3333333333333333
numerics.rationalize(3.14159, 0.001)
// 201/64
```

## Complex

A complex number of two `Float`.

```
pub data Complex = (re: Float, im: Float)

pub fn complex(re: Float, im: Float)
    : Complex
pub fn toComplex(x: Float): Complex
pub fn polar(r: Float, angle: Float)
    : Complex

pub fn abs(z: Complex): Float
pub fn abs2(z: Complex): Float
pub fn arg(z: Complex): Float
pub fn conj(z: Complex): Complex
pub fn isNaN(z: Complex): Bool
pub fn isInfinite(z: Complex): Bool

pub fn exp(z: Complex): Complex
pub fn ln(z: Complex): Complex
pub fn sqrt(z: Complex): Complex
pub fn power(z: Complex, w: Complex)
    : Complex
pub fn sin(z: Complex): Complex
pub fn cos(z: Complex): Complex
pub fn tan(z: Complex): Complex
pub fn sinh(z: Complex): Complex
pub fn cosh(z: Complex): Complex
pub fn tanh(z: Complex): Complex
```

- `+`, `-`, `*`, `/` and the minus sign work on two `Complex`, and with a `Float` on either side. `**` takes an `Int` on the right.
- `abs` is the distance from zero and `arg` the angle, between `-pi` and `pi`. `abs2` is the square of `abs`, with no root.
- `ln` and `sqrt` give the principal value: the imaginary part of `ln` is `arg`, and the real part of `sqrt` is zero or more.
- `power(z, w)` is `exp(w * ln(z))`. Zero to the power of zero is one. Zero to a power whose real part is below zero has two parts that are NaN, with `**` too.
- It has `Eq`, `Hash` and `Show`, and no `Ord`. It shows as `1.0+2.0i`.
- A division by zero gives infinities or NaNs in the parts, as with `Float`. Nothing here is a `bug`.
- The functions are computed from those of `std/math` on the parts. A result may be off by a few units in the last place of its larger part, also for a very large or very small number. A part past the largest `Float` is an infinity.

```
let z = complex(1.0, 2.0)
z * z                 // -3.0+4.0i
z.abs                 // 2.23606797749979
numerics.sqrt(complex(-4.0, 0.0))
// 0.0+2.0i
```

## F16

The 16-bit float of IEEE 754, for storing and sending.

```
pub opaque data F16

pub fn toF16(x: Float): F16
pub fn toF16(x: F32): F16
pub fn toF32(h: F16): F32
pub fn bits(h: F16): U16
pub fn f16FromBits(b: U16): F16
pub fn isInfinite(h: F16): Bool
pub fn abs(h: F16): F16
```

- It holds 16 bits: a sign, 5 bits of exponent and 10 of fraction. That is about three decimal digits, up to 65504.
- `toF16` rounds once to the nearest, a tie to the even one. A number too large is an infinity. `toFloat` and `toF32` are exact.
- `+`, `-`, `*`, `/` and the minus sign work on two `F16`. Each converts to `F32`, computes, and rounds back. The result is the one IEEE 754 names for 16 bits.
- It has `Eq`, `Ord`, `Hash` and `Show`, which follow `Float`. It shows as the shortest digits that read back to the same 16 bits.

```
let h = toF16(0.1)
h.toFloat          // 0.0999755859375
"{h}"              // 0.1
h + toF16(0.2)     // 0.2998
toF16(70000.0).isInfinite  // true
```

## BigFloat

A binary float with a chosen precision. Each number carries its own.

```
pub opaque data BigFloat

pub fn bigFloat(x: Float, bits: Int = 256)
    : BigFloat
pub fn bigFloat(n: Int, bits: Int = 256)
    : BigFloat
pub fn bigFloat(n: BigInt, bits: Int = 256)
    : BigFloat
pub fn bigFloat(r: Rational, bits: Int = 256)
    : BigFloat
pub fn parseBigFloat(s: Str, bits: Int = 256)
    : BigFloat
    | bad: ParseError

pub fn precision(x: BigFloat): Int
pub fn withPrecision(x: BigFloat, bits: Int)
    : BigFloat
pub fn abs(x: BigFloat): BigFloat
pub fn sqrt(x: BigFloat): BigFloat
pub fn floor(x: BigFloat): BigInt
pub fn ceil(x: BigFloat): BigInt
pub fn round(x: BigFloat): BigInt
pub fn truncate(x: BigFloat): BigInt
pub fn toRational(x: BigFloat): Rational
```

- The precision is a number of bits, 2 or more. A smaller one is a `bug`. 256 bits are about 77 decimal digits.
- `+`, `-`, `*`, `/` and the minus sign work on two `BigFloat`, and `**` with an `Int` on the right, which may be below zero.
- The result has the larger precision of the two sides. So `x / bigFloat(3)` has at least 256 bits, whatever `x` has: write `bigFloat(3, bits: 53)` to stay at 53.
- A whole number written out beside a `BigFloat` is read as one of 256 bits: `x * 3`. So the result has 256 bits or more.
- Every result is the exact one rounded once, a tie to the even one. That holds for `**`, `sqrt` and `parseBigFloat` too.
- There is no NaN, no infinity and one zero. A division by zero, zero to a power below zero, and the root of a number below zero are each a `bug`. So is `bigFloat` of a NaN or an infinity.
- `bigFloat(x)` of a `Float` is exact at 53 bits or more. `bigFloat(0.1)` is the float, not a tenth: that is `parseBigFloat("0.1")`.
- `parseBigFloat` reads an optional sign, digits with at most one point, and an optional exponent up to 100000 either way: `-1.25e-3`.
- It has `Eq`, `Ord`, `Hash` and `Show`. They go by the value: one number with two precisions is equal and has one hash.
- It shows the fewest digits that read back to the same number at the same precision, in the form a `Float` has: `0.1`, `2.0`, `1.0e23`.
- `round` sends a half away from zero, as `round` of a `Float` does.
- `toFloat` is the nearest `Float`, rounded once. A number too large is an infinity.
- The exponent is an `Int`, so a number may be as large as `2 ** 10 ** 18`. Its text, its `floor` and its fraction then take as much memory as the number has digits.

```
let two = bigFloat(2, bits: 100)
two.sqrt
// 1.414213562373095048801688724209
(two / bigFloat(3, bits: 24)).precision
// 100
numerics.parseBigFloat("0.1", bits: 24)
// 0.1
```

## BigDecimal

A decimal with any number of digits.

```
pub opaque data BigDecimal

pub fn bigDecimal(n: Int): BigDecimal
pub fn bigDecimal(n: BigInt): BigDecimal
pub fn bigDecimal(d: Decimal): BigDecimal
pub fn bigDecimal(x: Float): BigDecimal
pub fn parseBigDecimal(s: Str): BigDecimal
    | bad: ParseError

pub fn divide(a: BigDecimal, b: BigDecimal,
              digits: Int,
              rounding: Rounding)
    : BigDecimal
pub fn round(a: BigDecimal, digits: Int,
             rounding: Rounding)
    : BigDecimal

pub fn scale(a: BigDecimal): Int
pub fn unscaled(a: BigDecimal): BigInt
pub fn normalized(a: BigDecimal): BigDecimal
pub fn abs(a: BigDecimal): BigDecimal
pub fn floor(a: BigDecimal): BigInt
pub fn ceil(a: BigDecimal): BigInt
pub fn truncate(a: BigDecimal): BigInt

pub fn fixed(a: BigDecimal,
             digits: NonNegInt): Str
pub fn toDecimal(a: BigDecimal): Decimal
pub fn tryDecimal(a: BigDecimal): Decimal
    | overflow
pub fn toRational(a: BigDecimal): Rational
```

- The scale is the count of digits after the point. The value is `unscaled / 10 ** scale`.
- `+`, `-`, `*` and the minus sign are exact, and so is `**` with an `Int` of zero or more. A power below zero is a `bug`. A sum has the larger scale of the two, and a product the sum of the scales.
- There is no `/`, since a quotient may have no end. `divide(a, b, digits, rounding)` gives it with that many digits after the point, rounded once. A division by zero is a `bug`.
- The rounding is the `Rounding` of core: `HalfEven`, `HalfUp`, `Down` or `Up`.
- A whole number written out beside a `BigDecimal` is read as one: `d * 2`, `d > 4`.
- `round` gives back a number with no more than `digits` after the point as it is. With `digits` below zero, `round` and `divide` round before the point: -2 is to hundreds.
- `bigDecimal(x)` of a `Float` is its exact value, so `bigDecimal(0.1)` has 55 digits after the point. A tenth is `parseBigDecimal("0.1")`. A NaN or an infinity is a `bug`.
- `parseBigDecimal` reads what `parseBigFloat` reads, and keeps the scale of the text: 3 for `-12.340` and -9 for `1.5e10`.
- It has `Eq`, `Ord`, `Hash` and `Show`. `1.0` and `1.00` are equal and have one hash.
- It shows with its scale: `1.50` stays `1.50`. A scale below zero shows with an exponent, as `1.5e10`. The text reads back to the same digits and scale.
- `fixed` writes exactly `digits` digits after the point, and never an exponent. A tie goes away from zero, as for a `Decimal`. It is the call behind `{d:.2}`.
- `normalized` drops the zeros at the end. The scale may go below zero: 1200 becomes `1.2e3`.
- `toDecimal` keeps 34 digits, rounded once, half to even. A number too large is a `bug`, and `tryDecimal` takes `overflow`.
- `toFloat` is the nearest `Float`, rounded once.

```
let net = bigDecimal(1999) * tenth
// 199.9, for a tenth read from "0.1"
let one = bigDecimal(1)
let share =
  numerics.divide(one, bigDecimal(3),
    digits: 5, rounding: HalfEven)
// 0.33333
share.round(2, Up)       // 0.34
"{share:.2}"             // 0.33
"{one:.2}"               // 1.00
```

## Generic code

The types have the interfaces of core for numbers, so a generic function takes them as it takes an `Int` or a `Float`.

| Type | Interfaces |
| --- | --- |
| `BigInt`, `I128`, `U128` | `Integer` |
| `Rational`, `BigFloat`, `F16` | `Field` and `Real` |
| `Complex` | `Field` |
| `BigDecimal` | `Real` |

- `toFloat` is the one of `Real`, and so is the `isNaN` of an `F16`.
- `convert` from a `Float` keeps its value as far as the type can. A whole type drops the fraction.
- `convert` keeps every digit between `BigInt`, `I128`, `U128`, `Rational`, `BigDecimal` and the exact types of core. A fraction that never ends, as 1/3, is rounded to 34 digits in a `BigDecimal`. `F16` and `BigFloat` are floats, so a value with a fraction goes through a `Float`.
- A `BigDecimal` has no `/`, so it is no `Field`. A `Complex` has no order, so it is not `Real`.
- None has `Floating` of `std/math`.
- A whole literal beside a number of each type is read as one: `z * 2`. An `F16` takes one with a point too.

## Prelude

`import std/numerics { * }` brings these names:

```
BigInt  big
U128  toU128  tryU128  wrapU128
I128  toI128  tryI128  wrapI128
Rational  rational  Complex  complex
F16  toF16  BigFloat  bigFloat
BigDecimal  bigDecimal
```

The rest is called as `numerics.parseBig(s)`, or with a dot: `b.toInt`.
