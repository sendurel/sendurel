# core.number

Conversions between the number types, rounding, bits, and reading a number from text.

The number types and their operators are part of the language. Primitive types has them.

## Between integer types

Each integer type has three conversions from `Int`. They differ in what happens when the value does not fit.

```
pub fn toI32(x: Int): I32
pub fn tryI32(x: Int): I32 | overflow
pub fn wrapI32(x: Int): I32
```

- `toI32` is a `bug` when the value does not fit.
- `tryI32` takes the exit `overflow`.
- `wrapI32` keeps the low bits.
- The same three exist for `I8`, `I16`, `I64`, `U8`, `U16`, `U32`, `U64`, `ISize` and `USize`.
- Each exists from every integer type to every other: `x.toU32` on an `I8`, `x.tryI16` on a `U64`, `x.wrapU8` on a `U32`. A value is read as the number it stands for: `wrapU32` of an `I32` of -1 is 4294967295, and `toU32` of it is a `bug`.
- The way up never fails, but each of the three still exists, so a function written once for the three forms works for every pair.

```
let n = 300
n.wrapU8             // 44
n.tryU8 orelse 255     // 255
```

The way back to `Int` always fits, except from `U64` and `USize`.

```
pub fn toInt(x: I32): Int
pub fn toInt(x: U64): Int
pub fn tryInt(x: U64): Int | overflow
```

- `toInt` exists for every integer type.
- `toInt` of a `U64` above the largest `Int` is a `bug`. `tryInt` takes `overflow`. It exists for `U64`, `USize` and `ISize`.

The integer types of C convert to and from `Int` only. [foreign](foreign.md) has them.

## The ends of a type

`Int.max` and `Int.min` are the largest and the smallest value. Each integer type has the two, and so has each number type of C. For `ISize` and `USize` they are not built yet.

```
Int.max    // 9223372036854775807
U8.max     // 255
I8.min     // -128
```

## Counts

```
pub alias NonNegInt = Int where it >= 0
pub alias PositiveInt = Int where it > 0
```

They are for a parameter that is a count or a size, as `take(n)` and `read(max)` have. Each is an `Int` for the caller and in the body, and each call checks it.

- A number that does not fit is a `bug`: "`n` of `take` is -1, which does not fit `NonNegInt`: `it >= 0`".
- A number written at the call that does not fit is a compile error.
- An index keeps `Int`, since it is checked against the size too. So does a number whose sign has a meaning, such as the places of `round`.

## Division

`/` and `%` round toward negative infinity. The other rounding has names.

```
pub fn divTrunc(a: Int, b: Int): Int
pub fn remTrunc(a: Int, b: Int): Int
pub fn checkedDiv(a: Int, b: Int)
    : Int | zero
```

- `divTrunc` and `remTrunc` round toward zero, as C does.
- `checkedDiv` takes the exit `zero` where `/` is a `bug`.
- All three are written for `I8`, `I16`, `I32`, `Int`, `U8`, `U16`, `U32` and `U64`. On an unsigned type `/` and `%` already round toward zero, so there the three agree with the operators.
- The smallest signed value divided by -1 does not fit, and is a `bug`.

```
-7 / 2             // -4
divTrunc(-7, 2)    // -3
```

## Size and sign

```
pub fn abs(x: Int): Int
pub fn abs(x: Float): Float
pub fn clamp<T>(x: T, low: T, high: T): T
    needs Ord<T>
```

- `abs` exists for every number type, and in generic code with `Real<T>`. On an unsigned type it gives the value. `abs` of the smallest value of a signed type is a `bug`, as any overflow is.
- `abs(-0.0)` is `0.0`.
- `clamp` with `low` above `high` is a `bug`.

```
pub fn min(a: Int, b: Int): Int
pub fn max(a: Int, b: Int): Int
```

- `min` and `max` of two numbers exist for the integer types that have `divTrunc`, and for `Float`, `F32` and `Decimal`. Of two equal numbers they give `a`.
- For floats they follow the order of `<`, where `nan` comes first: `min(nan, 1.0)` is `nan`, and `max(nan, 1.0)` is `1.0`.
- `min` and `max` of a collection are in [seq](seq.md). For two values of any type with an order there are `larger(a, b)` and `smaller(a, b)`, in [compare](compare.md).

```
let width = max(columns, 80)
```

## Arithmetic that can overflow

```
pub fn checkedAdd(a: Int, b: Int): Int
    | overflow
pub fn checkedSub(a: Int, b: Int): Int
    | overflow
pub fn checkedMul(a: Int, b: Int): Int
    | overflow
```

- A result that does not fit takes the exit `overflow`, where an operator is a `bug`.
- All three are written for `I8`, `I16`, `I32`, `Int`, `U8`, `U16`, `U32` and `U64`.

```
let size = rows.checkedMul(columns)
  on overflow => return tooLarge()
```

## Arithmetic that saturates

```
pub fn saturatingAdd(a: Int, b: Int): Int
pub fn saturatingSub(a: Int, b: Int): Int
pub fn saturatingMul(a: Int, b: Int): Int
```

- A result that does not fit gives the largest or the smallest value of the type, whichever is nearer.
- All three are written for `I8`, `I16`, `I32`, `Int`, `U8`, `U16`, `U32` and `U64`.

```
let a: U8 = 200
a.saturatingAdd(100)   // 255
a.saturatingSub(201)   // 0
```

## Arithmetic that wraps

```
pub codata WrapAdd<A, B => Out> =
  .wrapAdd(a: A, b: B): Out
pub codata WrapSub<A, B => Out> =
  .wrapSub(a: A, b: B): Out
pub codata WrapMul<A, B => Out> =
  .wrapMul(a: A, b: B): Out
```

- An operator is a `bug` when the result does not fit. These three keep the low bits of the result instead, in the width of the type.
- They are the interfaces behind `+%`, `-%` and `*%`. The compiler declares them with the other interfaces of the operators.
- Every integer type has a given of each. A type of a library can have its own.
- `a +% b` and `a.wrapAdd(b)` are the same call. A number written out takes the type of the other side with the operator only: the call needs a value of the type.
- They are for a hash, a checksum or a random generator, where the lost bits are meant to be lost.

```
let big: U8 = 250
let ten: U8 = 10
big +% 10          // 4
big.wrapAdd(ten)   // 4
big + 10           // a bug
```

## Bits

```
pub fn rotateLeft<T>(x: T, n: Int): T
pub fn rotateRight<T>(x: T, n: Int): T
pub fn countOnes<T>(x: T): Int
pub fn leadingZeros<T>(x: T): Int
pub fn trailingZeros<T>(x: T): Int
```

- Each exists for every integer type, and counts in the width of that type.
- `leadingZeros` and `trailingZeros` of zero give the width.
- A rotation takes its count in the width of the type: by 9 at 8 bits is by 1, and by -1 is by 7.
- Each is an instruction of the processor in place, with no call. The program runs on every processor of its target.
- With numbers written out, the compiler works out the result.

```
let x: U8 = 0b0001_0100
x.countOnes        // 2
x.trailingZeros    // 2
x.leadingZeros     // 3
x.rotateLeft(4)    // 0b0100_0001
```

## Two words

```
pub fn wideMul(a: U64, b: U64): (U64, U64)
pub fn carryAdd(a: U64, b: U64,
                carry: Bool): (U64, Bool)
pub fn borrowSub(a: U64, b: U64,
                 borrow: Bool): (U64, Bool)
```

- `wideMul` gives the whole product of two words, which has 128 bits: the low word, then the high one. It never overflows.
- `carryAdd` adds two words and a carry. It gives the low 64 bits of the sum, and whether a carry goes out.
- `borrowSub` takes a word and a borrow from another. It gives the low 64 bits of the difference, and whether a borrow goes out.
- They are for numbers of more than one word, as a big number or a hash has. The carry of one word goes into the next.
- Each is one instruction of the processor: the product, an addition with the carry, a subtraction with the borrow.

```
let (low, high) = wideMul(1 << 63, 4)
// low is 0, high is 2

// a number of two words, the low one first
let (s0, c) = carryAdd(a0, b0, false)
let (s1, over) = carryAdd(a1, b1, c)
```

## Floats

```
pub fn toFloat(x: Int): Float
pub fn toFloat(x: I32): Float
pub fn toFloat(x: U64): Float
pub fn toFloat(x: F32): Float
pub fn toF32(x: Float): F32
pub fn toF32(x: Int): F32
pub fn floor(x: Float): Float
pub fn ceil(x: Float): Float
pub fn round(x: Float): Float
pub fn roundEven(x: Float): Float
pub fn truncate(x: Float): Int | overflow

pub fn isNaN(x: Float): Bool
pub fn isInfinite(x: Float): Bool
```

- `toFloat` exists from `Int`, from every sized integer type and from `F32`: the nearest `Float`, with one rounding, and a tie goes to the even neighbor. `toFloat` of an `F32` is exact. `toF32` exists from `Int` and `Float`. Both give the nearest `F32`, with one rounding, and a tie goes to the even neighbor.
- `Float.infinity`, `Float.nan` and `Float.pi` are named values. `F32` has the same three.
- `isInfinite` is true for both infinities.
- `round` gives the nearest whole number, and a tie goes away from zero: `round(2.5)` is `3.0` and `round(-2.5)` is `-3.0`. `fixed` rounds the same way.
- `roundEven` sends a tie to the even neighbor, as the machine does: `roundEven(2.5)` is `2.0`.
- `truncate` drops the fraction. It takes `overflow` when the whole part does not fit an `Int`, and for a NaN.
- `isNaN`, `isInfinite`, `floor`, `ceil`, `round` and `roundEven` exist for `F32` too, and the last four give an `F32`. For `truncate` write `x.toFloat.truncate`.

The bits of a float, by IEEE 754:

```
pub fn bits(x: Float): U64
pub fn bits(x: F32): U32
pub fn floatFromBits(b: U64): Float
pub fn f32FromBits(b: U32): F32
```

- `floatFromBits(x.bits)` gives `x` back, bit for bit. The payload of a NaN is kept.
- `f32FromBits` makes a signaling NaN quiet: `0x7f800001` comes back as `0x7fc00001`. Every other pattern is kept.

## Numbers as text

`"{x}"` writes a `Float` as the shortest text that reads back to it, always with a point. A number of 10^15 or more, or below 0.00001, has an exponent.

```
"{0.1 + 0.2}"    // 0.30000000000000004
"{1000000.0}"    // 1000000.0
"{1.0e15}"       // 1.0e15
"{0.0000025}"    // 2.5e-6
```

```
pub fn digits(n: Int): Str
pub fn fixed(x: Float, digits: Int): Str
pub fn sci(x: Float, digits: Int): Str
```

- `digits` writes an `Int` in base ten.
- `fixed` writes a float with that many digits after the point. Fewer than zero is a `bug`.
- `sci` writes a float with one digit before the point and that many after it, and an exponent: `1.500e6`. With `digits` below zero it writes as many as the value needs, up to 15.
- Both round from the exact value of the float, and a tie goes away from zero.
- A NaN is written `nan`, and an infinity `infinity` or `-infinity`.

```
(0.125).fixed(2)    // "0.13"
(2.5).fixed(0)      // "3"
(-2.5).fixed(0)     // "-3"
(1.005).fixed(2)    // "1.00"
```

The last is `1.00` because the float nearest to 1.005 is below it.

```
pub fn hex(x: Int): Str
pub fn bin(x: Int): Str
pub fn oct(x: Int): Str
```

- `hex`, `bin` and `oct` write an integer in base 16, 2 and 8: lower case, no prefix, a minus before a negative one.
- The format specifiers `{n:x}`, `{n:X}`, `{n:b}` and `{n:o}` are calls of them, `{n:X}` as `n.hex.upper`. A type with no such function has no such specifier.
- Each is written for every sized integer type. A `U64` above the largest `Int` is written whole, and a negative value has a minus before the digits of its absolute value: the `I8` of -128 is `-80` in hex. For an `ISize`, a `USize` or a number type of C, only the specifiers exist.

```
hex(48879)   // "beef"
hex(-255)    // "-ff"
bin(10)      // "1010"
```

## Text as numbers

```
pub fn parseInt(s: Str): Int
    | bad: ParseError
pub fn parseHex(s: Str): Int
    | bad: ParseError
pub fn parseBin(s: Str): Int
    | bad: ParseError
pub fn parseOct(s: Str): Int
    | bad: ParseError
pub fn parseU64(s: Str, base: Int = 10): U64
    | bad: ParseError
pub fn parseFloat(s: Str): Float
    | bad: ParseError
pub fn parseDecimal(s: Str): Decimal
    | bad: ParseError
```

- The whole text must be the number. Spaces around it are `bad`.
- An empty text is `bad` with `Empty`.
- `parseInt` reads base ten, with an optional `-` or `+`. A number that does not fit an `Int` is `bad`.
- `parseHex`, `parseBin` and `parseOct` read base 16, 2 and 8, as `hex`, `bin` and `oct` write them, so with no `+`. The letters may be large or small. No prefix is read: `s.stripPrefix("0x")` takes one off.
- `parseU64` reads a `U64` in a base from 2 to 16, with no sign: `parseU64("ff", base: 16)`. Another base is a `bug`.
- `parseFloat` and `parseDecimal` read an optional `-` or `+`, digits with at most one point, and an optional exponent: `-1.5e-3`, `.5`, `5.`.
- `parseFloat` gives the nearest `Float`, a tie to the even one. A number past the range is an infinity, not `bad`.
- `parseFloat` also reads `nan`, `inf` and `infinity`, with an optional sign and in small letters. `parseDecimal` does not.
- `parseDecimal` keeps the digits after the point as the scale. More than 34 digits are `bad`, zeros at the end included.

```
let n = parseInt(line.trim) orelse 0
```

## Interfaces

Generic code over numbers asks for one of these.

```
pub codata Number<T>
    needs Add<T, T => T>, Sub<T, T => T>,
    Mul<T, T => T>, Eq<T>, Monoid<T>,
    IntLiteral<T>
pub codata Real<T>
    needs Number<T>, Ord<T> =
  .toFloat(x: T): Float
  .ofFloat(x: Float): T
  .toExact(x: T): Option<ExactNumber>
      = None
  .ofExact(x: ExactNumber): Option<T>
      = None
  .convert<U>(x: T): U needs Real<U>
  .isNaN(x: T): Bool = false
pub codata Integer<T>
    needs Real<T>, Div<T, T => T>,
    Rem<T, T => T>
pub codata Field<T>
    needs Number<T>, Div<T, T => T>,
    Neg<T => T>
```

- `Number` has `+`, `-`, `*`, `==`, `sum` and whole literals. It has no order, so a complex number is one.
- `Real` adds the order and the conversions. `Integer` adds `/` that rounds down, and `%`. `Field` adds the `/` of numbers with a fraction, and the minus sign.
- Every whole number type is `Integer`, those of C too. `Float`, `F32` and `Decimal` are `Field` and `Real`. `Bool` is no number.
- `Floating`, with the roots, the powers and the angles, is in `std/math`.

```
fn power<T>(x: T, n: Int): T
    needs Number<T> =
  var r: T = 1
  for _ in 0..n
    r = r * x
  r

fn mean<T>(xs: List<T>): T
    needs Field<T> =
  xs.sum / fromInt<T>(xs.size)
```

A new number type writes the givens of the operators, `Monoid` and `IntLiteral`, and then its interfaces. Those with no operation of their own have nothing to write:

```
given Number<Money>
```

`convert` goes from any `Real` type to any other, where both are type variables:

```
fn all<A, B>(xs: List<A>): List<B>
    needs Real<A>, Real<B> =
  xs.map(x => convert<A, B>(x))
```

- Between two exact types every digit is kept. The whole types and `Decimal` are exact, and so are `BigInt`, `I128`, `U128`, `Rational` and `BigDecimal` of `std/numerics`.
- When one side is a float, the value goes through the nearest `Float`. A `Decimal` made of one has the digits that the float is written with.
- A fraction is dropped on the way to a whole number. A whole number that does not fit is a `bug`, as for `toI32`.
- A `Decimal` takes the nearest value of 34 digits when it cannot hold them all, as for 1/3.

`tryConvert` is `convert` that leaves over `overflow` where `convert` is a bug:

```
fn narrow<A, B>(x: A): B | overflow
    needs Real<A>, Real<B> =
  tryConvert<A, B>(x)
```

- `overflow` is also for a NaN or an infinity on the way to an exact type.
- A fraction is still dropped, and a float is still rounded: neither is an overflow.

A type with bounds writes `tryOfFloat` and `tryOfExact`, which are `ofFloat` and `ofExact` that leave. By default they are those two.

A new exact type writes `toExact` and `ofExact`, which give and take the number in digits. Without them its values go through a `Float`:

```
given Real<Money> =
  .toFloat(m) => m.cents.toFloat / 100.0
  .ofFloat(x) =>
    Money(convert<Float, Int>(x * 100.0))
  .toExact(m) =>
    Some(ExactNumber("{m.cents}", scale: 2))
  .ofExact(x) =>
    let cents = ExactNumber(x.top, x.bottom,
      x.scale - 2)
    Some(Money(
      ofExact<Int>(cents).get orelse 0))
```

- An `ExactNumber` is `top / bottom` over `10^scale`. The `bottom` is `1` and the `scale` 0 when they are left out.

```
pub fn abs<T>(x: T): T needs Real<T>
pub fn sign<T>(x: T): Int needs Real<T>
pub fn product<C, T>(xs: C): T
    needs Seq<C => T>, Number<T>
```

- `sign` is -1, 0 or 1, and 0 for a NaN. `product` of nothing is 1.

**Arithmetic by a name.** `wrap` and `saturating` are named givens of `Number`, so a generic function computes as `+%` or as `saturatingAdd` does:

```
power(3, 60)                // a bug
power<Int by wrap>(3, 60)
  // -3535985420588157519
power<U8 by saturating>(3, 60)  // 255
```

- `wrap` is there for every whole number type, but those of C. `saturating` is there for those that have `saturatingAdd`.

**Aliases with a condition,** for a parameter. Each call checks the value.

```
pub alias Positive<T> = T where it > 0
    needs Real<T>
pub alias Negative<T> = T where it < 0
    needs Real<T>
pub alias NonNegative<T> = T
    where it >= 0
    needs Real<T>
pub alias NonZero<T> = T where it != 0
    needs Number<T>
pub alias NonEmpty<C> = C
    where not it.isEmpty
    needs Seq<C => _>
```

```
fn average(xs: NonEmpty<List<Float>>)
    : Float =
  xs.sum / xs.size.toFloat
```

## Literals in generic code

A number literal takes the type `T` of a type variable where the function needs `IntLiteral<T>`. A literal with a point needs `FloatLiteral<T>`.

```
pub codata IntLiteral<T> =
  .fromInt(n: Int): T
pub codata FloatLiteral<T> =
  .fromFloat(x: Float): T
```

- Every number type has a given of `IntLiteral`. In core only `Float` and `F32` have one of `FloatLiteral`.
- A literal that does not fit `T` is a bug.

```
fn tenth<T>(v: T): T
    needs Div<T, T => T>,
      IntLiteral<T> =
  v / 10
```

## Decimal

```
pub fn toDecimal(x: Int): Decimal
pub fn round(d: Decimal, places: Int,
             mode: Rounding): Decimal
pub fn fixed(d: Decimal, digits: NonNegInt)
    : Str
pub fn sci(d: Decimal, digits: Int): Str

pub fn toFloat(d: Decimal): Float
pub fn toDecimal(x: Float, places: Int,
                 mode: Rounding): Decimal
pub fn tryDecimal(x: Float, places: Int,
                  mode: Rounding): Decimal
    | overflow

pub data Rounding =
  | HalfEven | HalfUp | Down | Up
```

```
let price = total.round(2, HalfEven)
"{price:.2}"                  // 19.90
(0.1).toDecimal(2, HalfEven)  // 0.10
```

- A `Decimal` keeps 34 digits. A result with more is rounded to 34, half to even.
- The digits after the point are its scale. `1.10` and `1.1` are equal, have one hash, and are shown as written.
- A sum has the longer scale of the two, a product the sum of the scales, as far as 34 digits allow. A division that ends gives no more zeros than the scales ask for: `1.00 / 4` is `0.25`.
- `%` has the sign of the divisor, as for an `Int`. `**` takes a whole exponent, and another one is a bug.
- Division by zero is a bug, and so is a value of 10^6145 or more. A value too small to hold is rounded, at last to zero.
- `round` gives back a value with no more places than `places` as it is.
- `fixed` writes that many digits after the point, and `sci` one digit before it and an exponent. With `digits` below zero, `sci` writes every digit but the zeros at the end. A tie goes away from zero, as for a `Float`. They are the calls behind `{price:.2}` and `{x:.3e}`.
- `toFloat` gives the nearest `Float`, a tie to the even one, and an infinity for a value past its range.
- `toDecimal` of a `Float` takes the places and the rounding, because `0.1` as a `Float` is a little more than a tenth. It rounds the exact value of the float once. The result has that many places, or fewer when 34 digits do not hold them. A NaN or an infinity is a bug, and `tryDecimal` takes `overflow`.
- It is written in Sendurel, as `(high * 10^17 + low) / 10^scale` in three `Int`s, so the interpreter and native code run the same code.
