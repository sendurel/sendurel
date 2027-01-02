# Data and codata

A closed set of cases is data. An open set of implementations is codata. That rule decides every type definition.

```
data Shape =
  | Circle(r: Float)
  | Rect(w: Float, h: Float)

data User = (name: Str, age: Int)

codata Stream<T> =
  .head: T
  .tail: Stream<T>
```

`derives` asks the compiler to write a given, described under Givens, and it goes on the line after the type. For a type with cases, that is the line after the last case. `==` works on a data type only when it has an `Eq` given, which `derives Eq` supplies. `derives X` works for any interface whose module declares a `derive` for it, as Compile-time programming describes. Core has them for `Eq`, `Ord`, `Hash`, `Show` and `Codec`, and a library can add its own.

```
data Token =
  | Num(value: Int)
  | Word(text: Str)
  | End
  derives Eq
```

**What a derived given does.**

```
data Shape =
  | Circle(r: Float)
  | Square(side: Float)
  | Empty
  derives Eq, Ord, Show, Codec

Circle(9.0) < Square(1.0)  // true
Circle(1.0) < Circle(2.0)  // true
"{Circle(1.5)}"   // Circle(r: 1.5)
"{Empty}"         // Empty
```

- `Eq` compares the case, then every field.
- `Ord` compares cases in the order they are declared, then fields from left to right. A record compares its fields the same way.
- `Show` writes the value as the call that builds it, with field names. Its parts are in their literal form, so text is quoted: `User(name: "Ann")`. A case with no fields is its name alone. Givens has the two forms of `Show`.
- `Codec` is described under Data formats.

**A data type must have a value.** A type that no value can be built for is a compile error. A field of `List<Loop>`, `Option<Loop>` or a kept function is fine, since each has a value that holds no `Loop`.

```
data Loop = Loop(next: Loop)   // error
```

**A name once.** A module declares a type of one name once. Two modules may each declare a type `Info`: a type belongs to its module. In one declaration, a case, a field, an observation, a parameter and a type variable each have their own name. A type variable may not have the name of a type in scope.

```
data Light =
  | Red
  | Red               // error

fn pick<Int>(x: Int): Int = x
// error: Int is a type
```

**A type is written with its arguments.** A named type takes as many type arguments as its declaration has. A type variable takes none: no variable stands for `List` itself.

```
let a: List<Int, Str> = []  // error
fn f<F>(x: F<Int>): Int = 0 // error
```

Exits and needs stand in a type argument only where the declaration has a rest variable there, as `Lazy<T ..R>` has. A type written without them has none: a `Lazy<Int>` leaves through no exit, and a `Lazy<Int | odd: Int>` is an error where it is expected.

**Field names across cases.** `x.f` on a type with cases is allowed when every case has `f`, and a field unknown on its type is a compile error. A field that every case has must have the same type in each. A field that only some cases have may differ, since it is reached only through a pattern.

```
data Node =
  | Lambda(at: Int, body: List<Node>)
  | Quote(at: Int, body: Str)   // ok
  | Leaf(at: Int)

data Mark =
  | Early(at: Int)
  | Late(at: Str)               // error
```

**There is no record type without a name.** A field list in parentheses is part of a `with` update or of a pattern, and is read against the type of the value it updates or matches.

**Two types may have a case of one name.** A case belongs to its type. A pattern takes the case of the type it matches. An expression takes the case of the type expected where it stands. With no type expected it is a compile error, and the type is written before the case.

```
let a: Option<Int> = None
let b: ErrorCode = None
let c = None              // error
let d = ErrorCode.None    // ok
```

Data is consumed by pattern matching. Codata is produced by copattern matching: one clause per observation.

```
fn area(s: Shape): Float =
  match s
    Circle(r)  => 3.14 * r * r
    Rect(w, h) => w * h

fn nats(n: Int): Stream<Int> =
  .head => n
  .tail => nats(n + 1)
```

```
codata Range =
  .step<R>(make: Range -> R): R

fn from(n: Int): Range =
  .step(make) => make(from(n + 1))
```

- Nothing in `nats` runs until an observation is made, so infinite structures need no special laziness feature.
- A function is codata with one observation, the call.
- A data type declares no `needs`. `Map<K, V>` asks nothing of `K`: the functions that build and read a map need `Ord<K>`. A declaration that names a `Map` or a `Set` whose key is a type with no `Ord` is a compile error, since no such value can be built.
- An observation writes the types of its parameters and its result, as a function does, and so does an operation of an interface or an effect. A default body does not change that: `.greet: Str = "hi"`, never `.greet = "hi"`. An observation or operation with no result type and no default gives unit. A default that gives nothing writes the unit type: `.flush(): () = ()`.
- An observation may declare type variables of its own, after its name. So may an operation of an interface or an effect. The caller chooses the type at each use, and the clause is written for every type.
- `{T}` is the type of a suspended block returning `T`. A block in braces is evaluated only when forced; everything else is strict.
- An interface is a codata type and an object is a codata value. There are no classes and no inheritance. Objects, `self` and reuse by wrapping are shown under Objects. Patterns, and the single-pattern test `is`, are described under Patterns.

**Nothing converts.** A `T` does not fit an `Option<T>`: the caller writes `Some(x)`. A value does not fit an interface because it has the right observations: a given says that it does.

**Two types are the same** only when they come from one declaration, with the same arguments. A `data` with the same fields as another is another type.

```
data Point = (x: Int, y: Int)
data Size = (x: Int, y: Int)

let p: Point = Size(1, 2)  // error
```

An expression that never gives a value, as `return`, `exit` or `bug(...)`, has the type `Never`. It fits wherever a value is expected.

**There is no variance** and no subclassing. Two types with type arguments are the same only when their arguments are the same. The only subtyping is on exits and effects: a function with fewer exits or fewer needs can be used where more are allowed. That holds where the function type is itself the expected type: a parameter, a field or a result. Inside a type argument the two function types must be the same. Besides that, a value fits where less is asked of its holder: a plain provider where a `resource` one is expected, a `![T]` or a list where a `&[T]` is, and a kept function where a borrowed one is. The page of each has the rule.

```
fn run(f: keep Int -> Int | bad) = ...

let inc: keep Int -> Int = n => n + 1
run(inc)              // ok: fewer exits

let fs: List<keep Int -> Int> = [inc]
let gs: List<keep Int -> Int | bad> = fs
// error: the element types differ
```

```
fn double(x: Int): Int
let f: Int -> Int | bad = double  // ok
```

**Refinement types** are a predicate on construction, with no solver.

```
data Port = Int where 1 <= it <= 65535

let a = Port(8080)  // compile-time
let b = Port(n)
  on invalid => return usage()
```

A call whose argument is a constant is checked at compile time and has no exit. A value that does not fit is then a compile error. Any other call gets an `invalid` exit.

A constant is written with literals, module-level values and `comptime` blocks, with operators and insertions on them, and with `value` of another constant. A call and a local variable are no constants, whatever they give.

```
let base = 8000
let http = Port(base + 80)  // no exit
let far = Port(base * 10)   // error
```

```
fn local(): Port | invalid =
  let n = 80
  Port(n)  // a local: the exit stays
```

A number literal where the type is asked for is such a constant, as an argument of a call with a receiver, a field or a written type. Beside a comparison and in a pattern it is only a number to compare with, and is not checked.

```
let p: Port = 443    // as Port(443)
let q: Port = 70000  // error
if p > 0 then ...    // ok
```

Inside the predicate `it` has the base type. The predicate is pure: it needs nothing and has no exits.

A refinement is a new type, as every `data` is. A `Port` is not passed where an `Int` is expected, and `p.value` reads the number.

```
let n: Int = a         // error
let m: Int = a.value   // ok
```

**An alias with a condition** is for a parameter. It stays the type it names, and each call checks the value.

```
alias NonNegInt = Int where it >= 0

fn take<T>(xs: List<T>,
           n: NonNegInt): List<T>

xs.take(xs.size - 1)  // an Int, checked
xs.take(-1)           // error
```

- No caller converts, and `n` is an `Int` in the body.
- The condition is checked when the function starts, also in a call through a function value. For an operation of a codata type, an effect or an interface it is checked at the call, so it holds for every provider and every given.
- A value that does not fit is a `bug`, since the caller made a mistake. It names the parameter, the value and the condition.
- A number written at the call that does not fit is a compile error, wherever the call stands.
- Any other constant is checked at compile time where the call runs whenever its function does, and one that does not fit is a compile error there: `xs.take(base * -1)`. A constant is what it is for a refinement, above. The default of a parameter is checked in the same way.
- A call that may be left out is left to the run: one in an `if`, a `match`, a loop, a lambda, a handler or the right side of `and`, `or` and `orelse`, and one in the block of `supervise`. So is a call after something that may leave its function: a `return` or another jump, a call that can take an exit or needs an effect, an `assert` and a `bug`. So `if width > 0 then xs.take(width - 1)` compiles with a `width` of zero.
- A condition that compile time does not work out, by its limit of steps or by what it does not reach, is left to the run too.
- Two conditions are left to the run of the program also for a constant: one over a type variable of the function around, and one whose `needs` the call does not fill, as `NonZero<Float>`.
- The predicate has the rules of a refinement's. An alias may have type parameters: `alias Filled<T> = List<T> where not it.isEmpty`.
- An alias that names itself is a compile error, since it stands for no type. A type that holds itself is a `data` type.
- It stands only as the whole type of a parameter that a function or an operation of a module declares. Elsewhere nothing would check it, so a field, a result, a `let`, a list's item, a rest parameter, a lambda, a local function, a function of C and another alias take none.
- The type it names is a plain one: no borrow, function type, unique type or resource.

A condition over a type parameter writes what it needs, after the condition:

```
alias Positive<T> = T where it > 0
    needs Real<T>

alias NonEmpty<C> = C
    where not it.isEmpty
    needs Seq<C => _>

fn half(n: Positive<Int>): Int = n / 2

pub fn first<C, T>(xs: NonEmpty<C>): T
    needs Seq<C => T> = ...
```

- `needs` stands only after a condition. An alias with none needs nothing.
- `_` after `=>` is a type that the condition does not name. The type of the call fixes it.
- A type that the alias is used with must have the givens: `Positive<Str>` is a compile error.
- A public function with a type variable there writes the need itself, as for any other need. In a private function it is worked out.
- The two above are in core, with `Negative<T>`, `NonNegative<T>` and `NonZero<T>`.

| | `data Port = Int where` | `alias NonNegInt = Int where` |
| --- | --- | --- |
| A type of its own | Yes | No |
| The caller writes | `Port(n)` | `n` |
| A value that does not fit | The exit `invalid` | A `bug` |
| Use it for | A value from outside, checked once and carried | A number that the caller must get right |

**Cases with a number.** A data type may name a backing type after a colon. Each case is then stored as a number of that type. It serves opcodes, tokens and the codes of other systems.

```
data ErrorCode: U16 =
  | None = 0
  | Unknown = 1
  | ConnectionLost = 100
  | OutlierReading = 200
```

- The backing type is an integer type.
- A case with no number gets the number of the case before it plus 1, and the first gets 0.
- A number is a constant. Two cases with one number are a compile error.
- A number fits the backing type, also one counted from the case before.

```
data Small: U8 =
  | A = 255
  | B        // error: 256
```

- `e.value` gives the number. `ErrorCode.from(n)` gives the case, and takes the exit `none` when no case has the number.
- `match` checks for missing cases as on any data type. Arithmetic goes through `value`.
- A derived `Codec` writes the number.

**The rest case.** One case may have a single field of the backing type. It holds every number that no other case has, and `from` then takes no exit.

```
data HttpStatus: U16 =
  | Ok = 200
  | NotFound = 404
  | Other(code: U16)

let s = HttpStatus.from(299)
// Other(299)
```

- `from(404)` gives `NotFound`, never `Other(404)`, so a number has one form.
- `Other(404)` written by hand is a bug when it is made, for the same reason. A compiler may refuse it earlier when the number is a literal.

There is no type for a set of flags, as `Read` with `Write` in one number; `BitSet` in `std/collections` covers part of it. A range of cases cannot stand in a pattern.
