# code

The tree of quoted code: what an argument of type `Code<F>` says, node by node.

```
import std/code { * }
```

A function takes quoted code as a parameter of type `Code<F>`, and the caller writes a lambda as usual. `expr` gives its tree, and a `match` reads a node by its case.

```
// src/shop/query.sndl
import std/code { * }

fn column(p: Code<User -> Bool>): Str =
  match p.expr
    Lambda(_, Call("ge", [Field(_, f), _]))
      => f
    _ => "?"

column(u => u.age >= 18)   // "age"
```

[Compile-time programming](../../docs/spec/30-compile-time.md) has the rule of `Code<F>`: what the argument may be, and `call`, `text` and `site` of core.

## A node

```
pub opaque data Expr

pub fn expr<F>(c: Code<F>): Expr
pub fn at(e: Expr): Site
pub fn type(e: Expr): Type
pub fn source(e: Expr): Str
```

- `expr` gives the node of the whole code. For a lambda it is a `Lambda`. A function given by its name is a `Lambda` that calls it.
- `e.at` is where the node is written, and `e.source` its text as written.
- `e.type` is the type the checker found, as data.
- An `Expr` shows as a text, for a test or a message: `"{e}"` gives `Call(add, Local(x#0), Lit(1))`. The number after `#` is that of the variable.

## The cases

A `match` on an `Expr` uses the cases of `Node`. The type is `open data`, so a `match` has a fallback, and a later case breaks no library.

The tree is what the code means, with the sugar taken off:

- An operator is a call of its operation: `a + b` is `Call("add", [a, b])`, and `xs[i]` is `Call("index", [xs, i])`.
- `x.f(a)` and `f(x, a)` are the same `Call`. Its arguments stand in the order of the declaration.
- `x += 1` is an `Assign` of `Call("add", ..)`.
- `a < b < c` is an `And` of two calls. A middle operand that is not a name or a literal is bound first, with a `Let`, so it stands once.
- A dot function `.age` is a `Lambda` whose parameter is named `it`.
- A block of one expression is that expression.

A name of a module is written in full: the path of its module, a dot, the name. A name of core has no path.

**Values.**

```
Lit(value: Plain)
Local(v: Var)
Outside(v: Var, value: Plain)
Held(v: Var)
Global(name: Str)
Make(type: Str, name: Str,
     args: List<Expr>)
TupleOf(items: List<Expr>)
ListOf(items: List<Expr>)
MapOf(pairs: List<(Expr, Expr)>)
Text(parts: List<Expr>)
Lambda(params: List<Pattern>,
       body: Expr)
```

- `Local` is a name bound in the quoted code.
- `Lit` is a literal. A whole number that an `Int` does not hold is a `PWide`, with its digits in base ten. A `Decimal` literal is a `PNumber`, so it keeps the digits that a `Float` holds. A bytes literal is a `PText` of its source, with the `b` and the quotes.
- `Outside` is a `let`, a parameter or a pattern name of the function around, whose type has a `Codec`. It carries the value at the call, as `Plain`. The value is whole: of a record the library gets every field, also one that the quoted code does not read.
- `Held` is any other name of the function around: a `var`, an in-out parameter, a function, a borrow, a unique value. The tree has its variable only.
- `Make` is a value of a data type: the type, the case, and a value for each field.
- `Text` is a text with insertions: its pieces and the values, in order.

**Reading.**

```
Field(of: Expr, name: Str)
Observe(of: Expr, name: Str,
        args: List<Expr>)
Call(name: Str, args: List<Expr>)
Apply(target: Expr, args: List<Expr>)
InOut(place: Place)
Spread(value: Expr)
Update(of: Expr, changes: List<Change>)
Lend(of: Expr)
```

- `Call` is a call of a function by its name, and `Apply` a call of a value that is a function. `Observe` is an observation of a codata value.
- An argument that the call leaves to its default is `Default(param)`, with the name of the parameter. The tree does not hold the expression of the default. A call of a local function has it too, with its arguments in the order of the parameters: `Apply(Local(f#1), .., Default(b))`.
- For a local function of the function around, a `Held`, the tree does not know the parameters. The arguments that the call gives come first, and a `Default` for each one left out after them, so their places do not say which parameter each is for.
- An operation of an effect is named with its effect: `Call("Log.say", ..)`.
- `Update` is `u with (age: 3)`. A `Change` is `SetField(name, value)` or `SetKey(key, value)`.

The operations of the operators:

```
+  add     -  sub     *  mul     /  div
%  rem     ** pow     -x neg
== eq      != ne      <  lt      <= le
>  gt      >= ge      not not
&  bitAnd  |  bitOr   ^  bitXor
<< shl     >> shr     ~  bitNot
+% wrapAdd -% wrapSub *% wrapMul
:: cons    [] index
a..b   range          a..=b  rangeClosed
a..    rangeFrom      ..b    rangeTo
..=b   rangeToClosed  ..     rangeAll
```

**Logic.**

```
And(left: Expr, right: Expr)
Or(left: Expr, right: Expr)
Is(value: Expr, pattern: Pattern)
```

**Binding.**

```
Block(steps: List<Expr>)
Let(pattern: Pattern, value: Expr)
Declare(v: Var, value: Expr)
Assign(to: Place, value: Expr)
Use(v: Var, value: Expr)
Defer(body: Expr)
LocalFn(v: Var, value: Expr)
```

- `Declare` is a `var`.
- A `Place` is `VarAt(v)`, `FieldAt(of, name)` or `IndexAt(of, key)`.

**Choice, loops and ways out.**

```
If(cond: Expr, yes: Expr,
   no: Option<Expr>)
Match(value: Expr, arms: List<Arm>)
For(pattern: Pattern, source: Expr,
    body: Expr)
While(cond: Expr, body: Expr)
Loop(body: Expr)
Break
Continue
Return(value: Option<Expr>)
Exit(name: Str, value: Option<Expr>)
Become(call: Expr)
Assert(cond: Expr)
```

- An `Arm` has its `pattern`, its `guard` and its `body`.

**At a call.**

```
OnExit(of: Expr,
       clauses: List<ExitArm>)
OrElse(of: Expr, otherwise: Expr)
Note(of: Expr, text: Expr)
Default(param: Str)
```

- An `ExitArm` has the `name` of the exit, the `pattern` of its value and its `body`.

**Effects.**

```
With(effect: Str, provider: Expr,
     body: Expr)
Handle(body: Expr,
       clauses: List<OpArm>,
       end: Option<Arm>,
       exits: List<ExitArm>)
Resume(value: Option<Expr>)
```

- A `with X = p` that has no block of its own covers the rest of its block. It arrives with that rest as `body`.
- An `OpArm` has the `effect` and the `name` of its operation, its `params` and its `body`. `end` is the `done` clause.

**Tasks.**

```
Par(branches: List<Branch>)
Race(branches: List<Expr>)
```

- A `Branch` has its `body`, and the variable `v` when the branch names its value.

**A form with no case yet** is `Other(form)`, with the word of the form. `parts` still gives what is under it. These are `Other` in this version: `select`, `scope`, `supervise`, `comptime`, a key path, an object written by its members, and `let` with `orelse`.

## A variable

```
pub data Var = (
  name: Str,
  id: Int,
  type: Type,
)
```

Two bindings of one name have two numbers. A read has the number of its binding, so `v.id == w.id` says that two names are one variable.

## A pattern

```
Any
Bind(v: Var)
LitIs(value: Plain)
RangeIs(low: Plain, high: Plain,
        closed: Bool)
CaseIs(type: Str, name: Str,
       parts: List<Pattern>)
TupleIs(parts: List<Pattern>)
ListIs(parts: List<Pattern>,
       rest: Option<Pattern>)
RecordIs(fields: List<(Str, Pattern)>)
Either(options: List<Pattern>)
As(v: Var, inner: Pattern)
ConsIs(head: Pattern, tail: Pattern)
OtherIs(form: Str)
```

- `CaseIs` has a pattern for each field of the case, in the order of the declaration. A field that the pattern does not name is `Any`.

## A type

```
pub open data Type =
  | Named(name: Str, args: List<Type>)
  | Product(parts: List<Type>)
  | Unit
  | Function(sig: Signature)
  | BlockOf(sig: Signature)
  | Borrowed(of: Type)
  | Variable(name: Str)
  | NoReturn
  | Constant(value: Plain)
  | Unchecked
```

- An alias is what it stands for. `Int`, `Float` and `Byte` keep the name a program writes.
- A `Signature` has `params`, `result`, `exits`, `needs`, `rest`, `kept` and `unique`.
- A node that a library made has `Unchecked`.
- A `Type` has `Eq`, and shows as it is written: `List<Int>`.

```
pub fn typeOf<T>(): Type
```

`typeOf<T>()` is the data form of a written type, made where the call stands.

```
e.type == typeOf<Int>()
typeOf<List<Int>>()
// Named("List", [Named("Int", [])])
```

In a generic function a type variable is `Variable("T")`: the function is compiled once, for every type.

## Walking and rewriting

```
pub fn parts(e: Expr): List<Expr>
pub fn withParts(e: Expr,
    ps: List<Expr>): Expr
pub fn node(n: Node,
    at: Site = callSite()): Expr
```

- `parts` gives the nodes directly under a node, in the order of the source. It does so for every case, also `Other`.
- `withParts` gives the same node over other parts. A list of another length is a `bug`.
- `node` makes a node of a case.

A walk that names no case reaches every node:

```
fn count(e: Expr,
         hit: Expr -> Bool): Int =
  var n = if hit(e) then 1 else 0
  for p in e.parts
    n += count(p, hit)
  n
```

A rewrite changes the nodes it names and keeps the rest:

```
fn doubled(e: Expr): Expr =
  match e
    Lit(PWhole(n)) =>
      node(Lit(PWhole(n * 2)))
    _ => e.withParts(
      e.parts.map(doubled))
```

## The body of a marked function

```
pub annotation quoted on fn

pub fn bodyOf(call: Expr): Expr | none
```

A function marked `@quoted` gives its body to the quoted code that calls it. `bodyOf` takes the `Call`, or the `Global` that names the function, and gives the function as a `Lambda`.

```
@quoted
fn isAdult(u: User): Bool =
  u.age >= 18

// in the library, for
// u => isAdult(u) and u.active
Call(_, args) =>
  let f = bodyOf(e) orelse
    refuse(e, "not marked `@quoted`")
  ...
```

- The `Lambda` has the parameters of the function as its patterns, and the body as its part. Its source is the function from `fn` on.
- A marked function that the body calls has its body too: ask `bodyOf` of the `Call` in the body.
- Of two functions of one name, `bodyOf` gives the one that the call means.
- The exit is `none` for a function with no mark, for a node that is no `Call` or `Global`, and for a node that a library made with `node`.
- The names of a body are its parameters and what it binds. A name of a module is a `Global`.

## Every quoted piece of a package

```
pub fn expr(q: Quoted): Expr
```

`package.quoted(passedTo: f)` lists, at compile time, the quoted code that a package gives to the functions named `f`. `q.expr` is the tree of one.

```
test "every query translates" {
  let all = comptime {
    package.quoted(passedTo: filter)
  }
  for q in all
    assert capture { toSql(q.expr) }
      is Done(_)
}
```

- `Quoted` is a record of core: `text`, `site` and `tree`, the tree as the compiler wrote it.
- No call was made, so a name of the function around the code is a `Held`.

## Refusing

```
pub data CodeError = (
  at: Site,
  source: Str,
  why: Str,
)

pub fn refuse(e: Expr, why: Str): Never
    | refused: CodeError
```

A library that cannot translate a node refuses it. The error has the place and the source of the node, so the message points at what the caller wrote.

```
_ => refuse(e, "SQL has no such test")
```
