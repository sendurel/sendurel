# Operators

Operators are fixed symbols bound to given interfaces, described under Givens. `a + b` means `add(a, b)` from `Add`. New operator symbols cannot be defined.

```
codata Add<A, B => Out> =
  .add(a: A, b: B): Out

given Add<Vec3, Vec3 => Vec3> =
  .add(a, b) =>
    Vec3(a.x + b.x, a.y + b.y, a.z + b.z)

given Mul<Matrix, Vec3 => Vec3> =
  .mul(m, v) => ...
```

- The result type stands after `=>`, as Givens describes under "A type that the given fixes". The operand types find the given, so `Matrix * Vec3` gives a `Vec3`.
- `Neg` and `BitNot` take one operand: `Neg<A => Out>`.
- An operator lends an operand that is not plain, as a dot call lends its receiver: after `a == b`, both are still owned. State and borrowing has the rule.
- `and`, `or` and `not` stay reserved for `Bool`, because they short-circuit.
- A truth type of a library, such as one for fuzzy logic, uses `&`, `|` and `~`, through the givens `BitAnd`, `BitOr` and `BitNot`.
- The coherence rule applies, so an operator has one meaning for each pair of types.
- A number literal beside an operator takes the other operand's type when a given has it on both sides, and otherwise the number type of the one given that fits: `v * 2` with `Mul<Vec3, Int => Vec3>` multiplies by an `Int`. Literals has the rule.
- The right side of a comparison, the head of `::` and the right side of an assignment operator are read against the type of the other side. So `xs == []`, `c == .Red` and `xs += [..ys]` need no written type.

```
if xs == [] then return 0
if light == .Red then stop()
```

- Integer overflow is a `bug`. Wrapping arithmetic has its own operators, `+%`, `-%` and `*%`, described under Primitive and built-in types.

The operators a type can define, with the given each one uses:

```
+  -  *  /  %     Add Sub Mul Div Rem
**                Pow
-x                Neg
==  !=            Eq
<  <=  >  >=      Ord
x[i]              Index
<<  >>            Shl Shr
+%  -%  *%        WrapAdd WrapSub WrapMul
&  |  ^  ~        BitAnd BitOr BitXor BitNot
+=  -=  *=  /=  %=  **=
&=  |=  ^=  <<=  >>=
+%=  -%=  *%=     derived, on a var or field
.=                update through a dot call
```

- The operation of an interface has the name of the interface, written small: `Add` has `add`, `Div` has `div`, `Rem` has `rem`, `Neg` has `neg`, `Pow` has `pow`, and `BitAnd`, `BitOr`, `BitXor` and `BitNot` have `bitAnd`, `bitOr`, `bitXor` and `bitNot`.
- `!=` is derived from `==`, and the four ordering operators from `less`.
- `+` also joins lists and strings. There is no separate joining operator.
- Comparisons chain: `1 <= x <= 9` means both hold, and `x` is evaluated once.
- `**` is right-associative. A unary minus directly on its base is a compile error, so the intent must be written out: `(-2) ** 2` or `-(2 ** 2)`.
- `+=` and `.=` are described under Values and updates.

**`Index` carries its exits.** The operation of `Index` carries its exits in a rest variable, so each given says which exits `x[i]` takes. The given for a map has none, so a missing key is a `bug`. The given for JSON has `none`.

```
let d = dist[node]    // a bug if missing
let u = doc["user"]   // may exit none
  on none => return badRequest()
```

The rest variable sits behind the value type, as it does in `Lazy<T ..R>`. A given writes its exits there.

```
codata Index<unique C, K => V ..R> =
  .index(c: &C, k: K): V ..R

given<K, unique V>
    Index<Map<K, V>, K => &V> =
  ...

given Index<Json, Str => Json | none> =
  ...
```

- The collection and the key find the given. The value type and the exits come out of it, so they stand after `=>`.
- The operation is lent the collection, so `x[i]` leaves `x` owned, and a unique type may have a given. The given reads the collection and does not keep it.
- The value type may be a borrow, `Index<Grid, Int => &Counter>`. The given then lends an item of the collection, and `grid[i].next()` works on it where it is. `let c = grid[i]` names it. The givens of core for a list, an array, a slice and a map lend their items. The rule for [a function that gives back a borrow](22-state-and-borrowing.md) holds for the clause and for the use.
- One type may have a given for each key type. A JSON document is read by a `Str` and by an `Int`, and the key of `doc[k]` says which.
- Generic code that indexes carries the variable, as `needs Index<C, K => V ..R>`.
- An index of several parts is a tuple: `m[i, j]` is `m[(i, j)]`. So a type that is read by a row and a column has a given with the key `(Int, Int)`.
- A rest in the head of an interface is a variable like any other. An operation takes the exits a given fills in only where its own signature writes `..R`.

**`IndexStore` stores by index.** `Index` reads, and a second interface stores. A type with a given of it takes `x[k] = v` and `with [k: v]`.

```
codata IndexStore<unique C, K => V ..R> =
  .store(c: C, k: K, v: V): C ..R

given<K, V>
    IndexStore<Table<K, V>, K => V> =
  .store(t, k, v) => stored(t, k, v)
```

- The collection and the key find the given, as for `Index`.
- `store` gives the changed collection. It changes in place when nothing else holds the old one.
- `List`, `Array`, `Map` and `Bytes` have a given each.
- A type with `Index` and no `IndexStore` can be read and not stored into. `Str` has neither.
- Each given says what a key that is not there does. A `Map` adds it. A `List` takes a `bug`.
- Values and updates has the forms that use it.

**Shifts are bit operations.** `<<` loses the bits shifted out, with no `bug`. A count that is negative, or at least the width of the type, is a `bug`. The same holds for `>>`. The count may have any integer type, so `x << n` with `n: U32` needs no conversion.

```
let x: U8 = 0b1100_0001
x << 1       // 0b1000_0010
x << 8       // a bug: count too big
```

**Integer division is floored.** `/` on two integers gives an integer, rounded toward negative infinity, and `%` gives the matching remainder, which has the sign of the divisor.

```
 7 / 2    //  3       7 % 2    // 1
-7 / 2    // -4      -7 % 2    // 1

i % n     // always in 0..n for positive n
```

- Wrap-around indexing and clock arithmetic need no correction for negative values.
- Division by a power of two is exactly an arithmetic shift.
- The truncating results that C gives are methods: `a.divTrunc(b)` and `a.remTrunc(b)`.
- Integer division by zero is a `bug`. `a.checkedDiv(b)` takes an exit instead.
- There is no implicit conversion to a floating-point result. Write `a.toFloat / b.toFloat`.
- `%` of two floats is the rest of a division whose quotient is cut toward zero, so it has the sign of the first: `-5.5 % 2.0` is `-1.5`. The result is exact.

The rest is fixed syntax that no type can redefine:

```
and  or  not      Bool only, short-circuit
is                single-pattern test
::                list cons, also in patterns
..   ..=          ranges, see below
.                 member access, key paths
&x                borrow
..x               delegation
!x                in-out argument
with              update
orelse  on        exit handling
```

**Ranges** come in two forms. `a..b` stops before `b`, and `a..=b` includes it.

```
buf[0..16]     // 16 elements: 0 to 15
1..=n          // 1 to n, both included
buf[16..]      // from 16 to the end
xs[..mid]      // from the start to mid
```

**Open slices.** Inside index brackets, a range may leave out one side: `xs[a..]` runs to the end, and `xs[..b]` starts at the start. This works on lists, arrays, text and `Bytes`.

- Outside an index, a range always has a value on both sides.
- So `..x` in a call stays a spread.

```
let tail = text[at..]   // byte offset
run("git", ..flags)     // a spread
```

Precedence, from tightest to loosest:

```
 1  x.f  x[i]  f(x)        postfix
    x with (..)
 2  **                     right
 3  -x  ~x  &x  !x         prefix
    unsafe f(x)
 4  *  /  %  *%            left
 5  +  -  +%  -%           left
 6  <<  >>                 left
 7  &                      left
 8  ^                      left
 9  |                      left
10  ..  ..=                none
11  ::                     right
12  ==  !=  <  <=  >  >=   chains
    is                     none
13  not                    prefix
14  and                    left
15  or                     left
16  orelse  on  note       whole expression
```

The bit operators bind tighter than comparisons, so `x & mask == 0` means `(x & mask) == 0`. A `with` update binds like a call, so `p with (y: 5) == q` compares the updated value. `orelse` and `on` apply to the whole expression on their left: `parse(a) + parse(b) orelse 0` yields 0 if either call takes an exit.
