# Literals

How each primitive and built-in type is written in source. The types themselves are described under Primitive and built-in types, and the rest of a source file under Source text.

## Summary

| Type | Written |
| --- | --- |
| `Bool` | `true`, `false` |
| Integers | `42`, `0x2A`, `0b1010`, `0o755`, `1_000_000` |
| `F32`, `F64` | `1.5`, `1e9`, `2.5e-3` |
| `Decimal` | `19.99` where a `Decimal` is expected |
| `Char` | `'a'` |
| `Str` | `"text"`, `r"raw"`, `r#"raw"#`, `"""lines"""`, `r"""raw lines"""` |
| `Bytes` | `b"GET "` |
| `U8` | `b'-'` |
| `()` | `()` |
| Tuples | `(1, "a")` |
| Records | `User(name: "Ann", age: 31)` |
| `List`, `Array` | `[1, 2, 3]`, `[]` |
| `Map` | `["a": 1]`, `[:]` |
| `Set` | `Set([1, 2])` |
| `Range` | `a..b`, `a..=b` |
| `Option`, `Result` | `None`, `Some(x)`, `Ok(x)`, `Err(e)` |
| Functions | `x => x * 2` |
| Suspended blocks | `{ fetch(url) }` |
| Key paths | `.address.city` |

`Never` and `Ptr<T>` have no literal. There is no null.

## Booleans and unit

```
let done = true
let nothing = ()
```

## Integers

```
let a = 42          // Int
let b: U8 = 255     // the context decides
let c: U8 = 256     // error: does not fit
let m: I8 = -128    // ok

let hex  = 0x2A
let bits = 0b1010
let mode = 0o755
let big  = 1_000_000
let mask = 0xFF_FF
```

- An integer literal is an `Int` unless the context asks for another integer type.
- The context is a written type, the other operand of an operator, the other arguments of a call, or the other elements of a list. `big + 1` with `big: U32` is a `U32` sum, and `[1, x]` with `x: U8` is a `List<U8>`.
- Beside an operator whose other operand is no number, the literal takes the number type of the one given that fits the other operand: `v * 2` with `Mul<Vec3, Int => Vec3>` reads `2` as an `Int`, and `m * 2.0` with `Mul<Matrix, Float => Matrix>` reads `2.0` as a `Float`, also when `Mul<Matrix, Matrix>` is there. With no such given, the literal takes the other operand's type when a given has that type on both sides. With neither, or with two number types, it is an error.
- A literal in a branch takes the type that is asked for where the `if` or the `match` stands: `let y: U8 = if b then 1 else 2`. As an operand, `x + (if b then 1 else 0)`, it takes the number type of the other operand.
- A computation of literals takes the type as one literal does: in `x + 4 * 2` and `x < 4 * 2` the product has the type of `x`. In `v * (1 + 2)` with `Mul<Vec3, Float => Vec3>` the sum is a `Float`. Where that type is a type variable or a type of a library, the computation needs its operator, here `Mul<T, T => T>`. So `x + 1 / 2` adds a half to a `Float` and nothing to an `Int`.
- A literal that is shifted takes the type asked for where the shift stands, since the count is an `Int` and says nothing of it: `let bit: U64 = 1 << n`.
- A literal that does not fit its type is a compile error. A minus sign directly before a literal belongs to it for this check.
- A number literal takes the type `T` of a type variable where the function needs `IntLiteral<T>`, whose `fromInt` every number type has a given of. A literal with a point needs `FloatLiteral<T>`, whose `fromFloat` only the float types have, so `1.5` in integer code is a compile error. So `v / 10` with `v: T` is accepted in such a function. Without that need, a literal never has the type `T`. A literal that does not fit the type the function is called with is a `bug` at run time.

```
fn isZero<T>(x: T): Bool
    needs Eq<T> =
  x == 0     // error: 0 is not a T
```

- A whole-number literal also takes a library type that has a given of `IntLiteral`, where the context asks for that type: `let x: U128 = 7`. The literal must fit an `Int`, since `fromInt` takes one. Beside an operator of such a type, the operator's given decides: `x + 1` reads `1` as a `U128`, and `x << 3` reads `3` as an `Int`. A literal that is the argument of a call is read so only where the parameter's type is a type variable that another argument fixes: `max2(3, x)` for `fn max2<T>(a: T, b: T): T`. For a parameter of the type itself, write `f(toU128(7))`.
- Underscores may stand between digits. They change nothing.
- There are no type suffixes. The type comes from the context, from an annotation or from a conversion.
- There are no implicit conversions afterwards. `x.toI32`, `x.tryI32` and `x.wrapI32` convert.

## Floating point

```
let x = 1.5             // Float
let y: F32 = 0.25
let c = 1e9
let tiny = 2.5e-3
let far = Float.infinity
```

- A literal with a decimal point or an exponent is a `Float` unless the context asks for `F32` or `Decimal`.
- A digit is required on both sides of the point. `.5` would read as a key path, and `1.` as the start of a dot call.
- A dot followed by a letter is a dot call on the number: `2.sec`, `1.mb`.
- Infinity and not-a-number have no literal. They are the named values `Float.infinity` and `Float.nan`.
- Dividing a `Float` by zero is not a `bug`. It gives infinity or not-a-number, as IEEE 754 says. Only integer and `Decimal` division by zero is a `bug`.
- A `Float` is shown as the shortest decimal text that reads back to the same value, always with a decimal point: `1.0`, `0.1`, `2.5e20`.
- Float operations are evaluated as written. The compiler does not reorder them or fuse a multiplication with an addition, so a result is the same on every machine. A fused multiply-add is a function to call.

## Decimal

```
let price: Decimal = 19.99
let rate:  Decimal = 0.1
```

- The literal is decimal text, so it becomes a `Decimal` exactly, with no binary rounding in between.
- The scale is kept for printing. `1.10` prints as `1.10` and equals `1.1`.
- There is no suffix. The context decides.

## Characters

A `Char` is one Unicode scalar value, written in single quotes.

```
let a = 'a'
let nl = '\n'
let smile = '\u{1F600}'
```

- The quotes hold exactly one scalar value.
- The escapes are the same as in strings.
- A letter with a combining mark is two scalar values and does not fit in a `Char`. It is a `Str`.

## Strings

```
let s = "area {a}"
let dir = r"C:\temp\new"

let q = """
  select *
  from users
  """

let quoted = r#"say "hi""#
let json   = r#"{"a": "b"}"#
```

- `"..."` is a `Str`. `{expr}` inserts a value and uses `Show`. `Show` is the plain, invariant text form: it uses no locale, so an insertion gives the same text on every machine. An insertion uses the plain form, so inserted text has no quotes. A list or a record inside it writes its parts in the literal form, as Givens describes.
- Only `{` starts an insertion, so only `{` needs an escape. A lone `}` is plain text.
- An empty insertion is a compile error: `"{ }"` must be written `"\{ }"`.
- An insertion that holds only a string literal is a compile error, since the text can be written as it is. It catches a `{` meant as text: `["{", "}"]` would read `{", "}` as one insertion. A string with a format specifier may stand there, as in `"{"id":>8}"`, and so may a string in a template, where it is a value.
- An insertion holds any expression, including a string literal: `"Hello, {name orelse "world"}!"`.
- `r"..."` is raw. It has no escapes and no insertions.
- `r#"..."#` is raw with its own delimiter, so the text can start or end with a quote and can hold quotes freely. More marks on both sides, as in `r##"..."##`, allow a `"#` inside.
- `"""..."""` spans lines. The line break after the opening quotes and the one before the closing quotes are not part of the text. The column of the closing quotes is removed from every line. A line that starts left of the closing quotes is a compile error. An empty line is the exception: it gives an empty line in the text.
- A raw literal that must contain a quote uses the form with its own delimiter, `r#"..."#`.
- A line break inside a multi-line literal is always a line feed, whatever the line endings of the file. A program then behaves the same on every system.
- A literal prefixed with a function name is a template: `sql"..."`, `html"..."`. The function receives the fixed parts and the inserted values separately. See Templates below.

| Escape | Meaning |
| --- | --- |
| `\n` `\r` `\t` | Line feed, carriage return, tab |
| `\\` `\"` `\'` | Backslash and quotes |
| `\{` | A literal opening brace |
| `\0` | The zero character |
| `\u{1F600}` | A scalar value by its number, one to six hexadecimal digits |

**Raw and multi-line literals.** A raw literal takes its text as written. A triple-quoted literal spans lines, and the column of its closing quotes is removed from every line.

```
let dir = r"C:\temp\new"

let q = sql"""
  select *
  from users
  where id = {id}
  """

let menu = """
    1. open
      2. close
    """
// "1. open\n  2. close"
```

**Raw text over several lines.** The two forms combine. `r"""..."""` and `r#"""..."""#` are raw text over several lines.

- They follow the indentation rule of a multi-line literal.
- They have no escapes and no insertions.
- Three quotes open a text over several lines only when they end their line, which that form requires anyway. A raw text on one line that holds quotes uses `r#"..."#`.
- So `r#"""#` is a raw text of one quote and `r#""""#` is two, both on one line.

```
let pattern = r"""
  \d+\.\d+
  """

let doc = r#"""
  {"a": """}
  """#

let hi = r#"say "hi""#   // one line
```

**A format specifier.** An insertion may end with a colon and a specifier, which says how the value is written.

```
insertion := '{' expr [':' spec] '}'
spec  := [[fill] align] [sign] ['0']
         [width] ['.' digits] [kind]
align := '<' | '^' | '>'
sign  := '+'
kind  := 'x' | 'X' | 'b' | 'o'
       | 'e' | '?'
```

```
"{price:.2}"        // 19.90
"{id:08x}"          // 0000beef
"{name:<12}|"       // Ada         |
"{n:>6}"            //     42
"{delta:+}"         // +3
"{title:*^12}"      // **Sendurel**
"{big:.3e}"         // 1.500e6
```

- The first `:` of an insertion that is not inside brackets, parentheses or a text starts the specifier.
- `fill` is one character and needs an `align` after it. Without one the fill is a space, text stands to the left and a number to the right.
- `0` pads a number with zeros after its sign. `width` counts characters, and a longer text is left as it is.
- `.digits` is the number of digits after the point, rounded as `fixed` rounds: a tie goes away from zero.
- `x`, `X`, `b` and `o` write an integer in base 16, 16 with capitals, 2 and 8. `e` writes a float with an exponent. `?` asks for the literal form of `Show`.
- No part of it uses a locale.
- **A specifier is a short way to write calls,** and means nothing else. `{price:.2}` is `price.fixed(2)`, `{id:x}` is the base-16 function of an integer, and `{n:>6}` is `padStart`. The compiler checks a specifier by looking up the function, so `{name:x}` on a `Str` is a compile error.

| In the specifier | Is the call |
| --- | --- |
| `.2` | `x.fixed(2)` |
| `x`, `X` | `x.hex`, `x.hex.upper` |
| `b`, `o` | `x.bin`, `x.oct` |
| `.3e`, `e` | `x.sci(3)`, `x.sci(-1)` |
| `?` | `x.literal` |
| `>6`, `<6` | `padStart`, `padEnd` |
| `^6` | `center` |
| `+` | `x.signed` |
| `0` with a width | `zeroPad` |

- The calls are made in this order: the kind or the digits, then the sign, then `0`, then the width. So `{x:+.2}` is `signed(fixed(x, 2))`.
- `hex`, `bin` and `oct` write a negative integer with a minus: `hex(-255)` is `-ff`. Core has them for each integer type. Of `std/numerics`, `U128` and `I128` have the three, and a `BigInt` has `hex`.
- `sci(x, n)` writes `n` digits after the point. `e` alone writes as many as the value needs, up to 15: `1500000.0` is `1.5e6`. The exponent is `e6` or `e-3`, with no plus and no padding.
- `signed` takes any value and works on its text: it puts a plus before a text that starts with no sign.
- `zeroPad(text, width)` puts the zeros after a sign: `{n:06}` of `-42` is `-00042`.
- `center` puts the extra fill on the right when the count is odd.
- Digits with a kind other than `e` are refused: `{n:.2x}` is a compile error.
- A `Decimal` takes the digits, `e`, a sign and a width, as a `Float` does. Without an align it stands to the right.
- A type of a library takes a kind by having the function of that name: a `Money` with `fixed` takes `{m:.2}`. No interface stands behind a specifier.

- A width is written as digits. A width worked out by the program is the call, as `"{name.padEnd(w)}"`. A template takes no specifier. Both are so for now.

## Templates

A literal prefixed with a function name passes its fixed parts and its inserted values to that function separately, instead of building a string.

```
let q = sql"""
  select * from users
  where id = {id} and name = {name}
  """
// q.text   = "... id = ? and name = ?"
// q.values = [Integer(id), Text(name)]

let page = html"<h1>{title}</h1>"
let ask  = prompt"Summarize: {doc}"
```

- The function decides how values are inserted: as query parameters, as escaped HTML, or as delimited sections of a prompt. Injection is ruled out by construction.
- An unprefixed literal such as `"total: {n}"` is the plain case and uses `Show`.
- A template takes no specifier: `sql"{n:04}"` is a compile error.
- The function is written by its bare name: `db.sql"..."`, with a module's name in front, is not a template. Two template functions of one name, as the `sql` of two database packages, are told apart by the import.

```
import ext/sqlite3 { sql as lite }

let q = lite"select {id}"
```

**The values have a type.** A template function takes a `TemplateOf<V>` of core as its first parameter, and `V` is the type of its values.

```
// src/db/query.sndl
pub data Value =
  | Integer(Int)
  | Text(Str)

pub data Query =
  (text: Str, values: List<Value>)

pub fn sql(t: TemplateOf<Value>): Query =
  Query(t.parts.join("?"), t.values)
```

- `t.parts` holds the fixed parts, one more than the values. `t.values` holds one `V` for each insertion, in order.
- `Template` is `TemplateOf<Shown>`: each value is the text that its `Show` writes. A function that only escapes or quotes takes it, and every type with `Show` is a value of it.
- `Template` is an alias, so it names the type only. A template made by hand, and a pattern over one, is written with the type's own name: `TemplateOf(["a"], [])`.

**A conversion makes a value.** A given of the interface `TemplateValue<T, V>` of core says how a `T` becomes a `V`. The compiler looks for it at each insertion, as for any given.

```
// src/db/query.sndl
given TemplateValue<Int, Value> =
  .templateValue(x) => Integer(x)

given TemplateValue<Str, Value> =
  .templateValue(x) => Text(x)
```

```
let id = 7
sql"select {id}, {"ann"}"  // Integer, Text
sql"select {Text("x")}"    // a Value, as is
sql"select {2.5}"          // compile error
```

- A value whose type is `V` already is passed as it is.
- A value of a type with no given is a compile error at its brace. The message names the type and the type that the function takes.
- A number written out takes the type `V` when `V` can be written as that number. Otherwise it is an `Int` or a `Float`, as in a `let`.
- The given stands with the interface or with one of its two types. So a library gives the conversions of its own value type, and a program adds one for a type of its own.
- A given may need another: `given<T> TemplateValue<Option<T>, Value> needs TemplateValue<T, Value>` takes an `Option` of each type that is a value.

**A generic template function** takes its values as they are. Its `V` is the type of the first value, and each other value has that type.

```
fn row<V>(t: TemplateOf<V>): List<V> =
  t.values

row"{1} and {2}"     // List<Int>
row"{1} and {"x"}"   // compile error
```

**A check of the fixed parts.** `@checked(f)` on a template function names a function of the same module. The compiler runs it once for each literal, when the program is built, with the fixed parts of that literal.

```
// src/db/query.sndl
@checked(sqlParts)
pub fn sql(t: TemplateOf<Value>): Query =
  Query(t.parts.join("?"), t.values)

fn sqlParts(parts: List<Str>)
    | wrong: Str =
  for p in parts
    if p.contains("?") then
      exit wrong("write the value "
        + "in braces, not `?`")
```

```
sql"select * from t where id = ?"
// compile error, at the literal:
// `sql` refuses this template:
// write the value in braces, not `?`
```

- The check takes a `List<Str>` and gives nothing. It may have exits, and it needs no effect. Anything else is a compile error at the mark.
- An exit or a `bug` of the check is a compile error at the literal. The message names the template function and holds the text of the check: the value of an exit that is a `Str`, else the exit and its value, or the text of the bug.
- The check sees the fixed parts only. It does not see the values or their types.
- The check is compile-time code: it cannot call the system, and it has the limit of steps of a `comptime` block for each literal. Compile time has both rules.
- The check may be private, and it may call any function of its package. It is not a part of the built program unless the program calls it too.
- The check of a dependency runs in the build of the program that writes the literal.
- `sndl check` does not run compile-time code, so it does not run the check. `sndl build`, `sndl run` and `sndl test` do.
- A template function called with a `TemplateOf` that the program made itself is not checked: the check is of literals.

## Bytes

```
let magic = b"\x89PNG"
let get   = b"GET "
```

- `b"..."` is a `Bytes` value. Only ASCII characters and escapes are allowed in it.
- `\xNN` gives one byte. This escape exists only in byte literals, because a byte is not a character.
- `Bytes` also comes from `embed` and from conversions.
- `b'-'` is one byte, a `U8`. It takes one ASCII character or one escape, and it stands in a pattern as a number does.

```
if data[i] == b'-' then
  i += 1
```

## Tuples and records

```
let pair = (1, "a")
let (x, y) = pair

let u  = User(name: "Ann", age: 31)
let u2 = u with (age: 32)
```

- A tuple has two or more elements. A parenthesized single expression is that expression, and `()` is the unit value. So `(1,)` is a compile error.
- A record is built through the constructor of its data type, with fields by position or by name.
- The field list alone, as in `(age: 32)`, appears in `with` updates and in patterns.

## Collections

```
let xs = [1, 2, 3]
let none: List<Int> = []
let m  = ["a": 1, "b": 2]
let empty: Map<Str, Int> = [:]
let s  = Set([1, 2])

let buf: Array<U8, 4> = [0, 0, 0, 0]
let big = Array<U8>(4096)
```

- A list literal builds an `Array` when an array is expected.
- `..xs` inside a list literal puts the items of the list `xs` there: `[1, ..xs, 9]`. A literal may hold several.
- `[]` is always an empty list, and `[:]` is an empty map. `Map.empty` names the same value.
- An empty literal takes its type from the type expected where it stands. With none, the type is written, as in `var names: List<Str> = []`. A later line does not fill it in.
- `Set` has no bracket form of its own. It is built from a list.

## Ranges

```
0..n       // stops before n
1..=n      // includes n
buf[16..]  // from 16 to the end
```

Steps and direction are described under Blocks and control flow.

A range is shown as it is written. Two ranges are equal when their ends, their kind and their step are, so `1..4 == 1..=3` is false.

## Functions, blocks and key paths

```
let double = (x: Int) => x * 2
let add = (a: Int, b: Int) => a + b
let later = lazy { loadConfig() }
let city: KeyPath<User, Str> =
  .address.city
```
