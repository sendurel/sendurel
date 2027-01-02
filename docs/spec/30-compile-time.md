# Compile-time programming

There is one mechanism: ordinary functions run by the compiler, with types visible as ordinary data. There is no macro language and no way to extend the syntax.

```
derive Eq<T> =
  match shape<T>
    Record(fs) =>
      .eq(a, b) =>
        for f in fs
          if f.of(a) != f.of(b) then
            return false
        true
    Union(cs) => ...

data User = (name: Str, age: Int)
  derives Eq, Codec

let crc = comptime { buildTable() }
```

- `shape<T>` exists only at compile time. There is no runtime reflection, and all code can be compiled ahead of time.
- Compile-time code leaves no effect over: it cannot need `Fs`, `Clock`, `Random` or any other provider. A handler or a `var` inside it is fine. So a dependency cannot reach the network or read files outside its own package during a build.
- Compile-time code cannot call the system. The interpreter that runs it has no system calls and no foreign calls, and a block that reaches one is a compile error that names the call. So a provider of the host installed inside a block, as `with Fs = hostFs` or `with Random = systemSeeded()`, is refused when the block uses it, and `memoryFs` and `seeded(42)` are fine.
- An exit or a `bug` that leaves a `comptime` block or a `derive` is a compile error, and the message shows the exit and its value, or the bug and its trace.
- So an exit inside a `comptime` block is not an exit of the function around it: `comptime { regex(r"\d+") }` stands in a function that declares no exit.
- The check of a template, which `@checked` names, is compile-time code too. It runs once for each literal, with these rules and the limit of steps. [Templates](03-literals.md#templates) has it.
- Trailing blocks and handlers cover what embedded DSLs usually need, which is why syntax macros are left out.

## How a `derive` runs

A `derive` is ordinary code. It runs once for each type that derives it, and fills in the operations of the interface. It adds no name.

Inside it a value is known or late.

- Known: `shape<T>`, and what is computed from it alone.
- Late: the parameters of the operations being defined, and what is computed from them.

Three constructs are worked out on known values. The rest is left as code.

- A `match` or an `if` on a known value picks its branch, also where it is the value of a `let`.
- A `for` over a known list is copied, once for each element.
  `continue` ends the copy and `break` ends the copies, as in any loop, also under a late condition.
- A text insertion of known values is a constant.

A `let` of a known value binds at compile time and leaves no line in the code.

Each copy is checked on its own. In the copy for the field `age`, `f.of(a)` is an `Int`.

```
// what the compiler makes for User, and
// the tooling prints
given Eq<User> =
  .eq(a, b) =>
    if a.name != b.name then
      return false
    if a.age != b.age then
      return false
    true
```

- A `derive` stands in the module of its interface, as a given does. Whoever sees the interface has the `derive`, with no import of its own, and an interface has at most one.
- The names in the body of a `derive` are resolved where the `derive` is written. A name of the module that says `derives` never gets in.
- The type variable of the `derive` stands for the type in each copy, so a lambda may say `(x: T) => f.of(x)`.
- A `derive` is checked for each type, not once. A mistake in it shows at the `derives` line, with the copy that failed, or at a field that the message starts with. A second line has the place in the `derive`.
- A derived given does not write its `needs`. They are the goals of its copied body: a goal on a type variable becomes a need, and a goal with no given is an error at the field that asks for it.
- A library function over a known list with a late lambda is not copied. So a `derive` walks fields with `for`, not with `all` or `map`.
- A field, a case or a shape that is left in the code is a compile error, since none exists at run time. The message lists what is worked out. A known text or number is left as a constant.

## The result of `shape<T>`

`shape<T>` gives a `TypeShape<T>`. It is declared in core, is `@builtin`, and exists only in a `derive` or a `comptime` block.

```
pub open data TypeShape<T> =
  | Record(fields: List<Field<T>>)
  | Union(cases: List<Case<T>>)
  | Wrapper(inner: Field<T>)
  | Hidden

pub fn typeName<T>(): Str
```

| On a field `f` | Gives |
| --- | --- |
| `f.name` | The name as text, known |
| `f.index` | Its position, known |
| `f.of(x)` | The field of `x`, late, with the field's type |
| `f.note(name)` | The annotation, known; exit `none` |
| `f.hasDefault` | Whether the field has a default, known |
| `f.default` | The default, late; exit `none` |
| `f.noneByDefault` | Whether the default is written `None`, known |

| On a case `c` | Gives |
| --- | --- |
| `c.name`, `c.index` | Known |
| `c.fields` | A list of fields, known |
| `c.number` | For a type with a backing type, also where the number is counted; exit `none` |
| `c.holds(x)` | Whether `x` is this case, late |
| `c.note(a)` | As for a field |

- Inside `if c.holds(x)`, a field of `c` may be read from `x`.
- Building a value is `make(fs, f => e)` for a record and `c.make(f => e)` for a case. The lambda is copied for each field, and `e` must have that field's type.
- `f.default` gives the value the constructor uses when the field is left out. Its names are looked up where the type is declared. A default that names an earlier field is read inside the lambda of `make` only, where the earlier fields have their values. A `comptime` block does not read `f.default`.
- `Record` is a type with one case of its own name, in either spelling: `data Point = (x: Int)` and `data Point = | Point(x: Int)` are the same type. Only `open` tells the two spellings apart, and [API evolution](32-api-evolution.md) says how. `Union` is every other data type, also one with a single case of another name.
- `Hidden` is a primitive, a function, codata, or an opaque type seen from outside its module. A `derives` line stands on the type's declaration, inside its module, so it sees the fields.
- `Wrapper` is a refinement or a wrapper type. `make` on it goes through the constructor, so the condition is checked.
- `reject(text)` ends the `derive` with a compile error at the `derives` line.
- `shape<T>.note(name)` is the annotation of the type itself, known; exit `none`. The derived `Codec` reads `@strict` with it.
- `shape<T>.hasNumbers` says whether the type has a backing type, known.
- The type is `open data`, so a `match` on it has a fallback, and a later kind of type breaks no `derive`.
- An effect has no shape.

**In a `comptime` block** a shape is worked out as in a `derive`, for the one type the block names. What is left is code, and the block runs it. So a block makes a table from the fields of a type.

```
data Parcel = (grams: Int, city: Str)

let columns: List<Str> = comptime {
  match shape<Parcel>
    Record(fs) => fs.map(f => f.name)
    _ => []
}
// ["grams", "city"]
```

- `fs.map(f => e)` on a known list of fields or cases is the list of `e` for each one. A `for` over the list is copied for each one, as in a `derive`.
- The block may stand in any function or module value. It sees the type as its module does, so an opaque type of another module is `Hidden`.
- `shape<T>` anywhere else is a compile error.

## Annotations

An annotation attaches typed data to a declaration. It does nothing by itself. Compile-time code reads it.

```
// declared in core
annotation name(text: Str)
  on field, case

annotation route(method: Method,
                 path: Str) as Route
  on fn

data User =
  (@name("user_id") id: Int,
   name: Str)
  derives Codec

@route(Get, "/invoices/:id")
fn getInvoice(req: Request): Response = ...
```

- Annotations are declared, so a misspelled name or a wrong argument is a compile error.
- Annotations have names of their own, since one is only ever written after `@`. So an annotation may have the name of a function of its module, as `flag` in `std/cli`. An import by name brings both.
- An argument is a constant: a literal, a case or a record of constants, a list of them, a module-level value, or a module-level function by name. It calls no function. A text there has no insertion, so `{` in it is refused and `\{` writes the brace. A parameter of type `Code<F>` takes quoted code.
- The last parameter may be a rest parameter, as `alias(..names: Str)`. It takes the arguments that are left, and the note holds them as a list.
- `as Route` after the parameters names the record type of the note. `Route` is a record type of the annotation's module, public when the annotation is, with the parameters as its fields and their defaults. An annotation with no parameters gives a type of one case with no fields. The name is declared as any type's is, so a second declaration of it is a compile error. With no `as`, the note has a type that a program cannot write. A `derive` reads a note's fields with `f.note(a)`, and with `as` it may also give the whole note as a value, as `Route(method: Get, path: "/x")`.
- A declaration says where the annotation may stand, after `on`. The places are `type`, `case`, `field`, `fn`, `operation`, `given`, `test`, `let`, `var` and `file`. An annotation in another place is a compile error. An eleventh place, `doccomment`, is for a tag inside a documentation comment: such an annotation has a last parameter `text: Str`, which takes the text after the tag. Comments has it, with the tags of core. A twelfth, `extern`, is a function of an `extern` or the `extern` itself, for `@symbol`, `@lastError`, `@systemError` and `@when` of core.
- An annotation written with no arguments stands once on a declaration. Written twice, it is a compile error.
- Every annotation is declared, also those the compiler or the test runner reads. Core declares `inplace`, `discardable` and `builtin`, and `std/test` declares its own.
- An annotation for the whole file is written with a file prefix at the top of the file, as in the platform example under Builds.
- `shape<T>` exposes them. The derived `Codec` reads `@name` to choose the field name. Core declares it, with `@omit`, `@strict`, `@rest`, `@alias`, `@flatten` and `@tag`: Data formats has them.

**`@builtin` marks what the compiler supplies.** A function, a type, a value or a given marked `@builtin` has no body. The standard packages use it too, as `fs` does for `hostFs`.

```
@builtin
pub fn byteSize(s: Str): Int

@builtin pub opaque data Regex

@builtin pub let hostFs: Fs

@builtin
given Seq<Chars => Char>
```

- A function ends after its signature, a type after its name, a value after its type, and a given after its interface.
- What the compiler supplies is read in `std/`: the givens of the bit operators and `**` on the integer types, `Seq` of `Chars` and `Offsets`, and the givens of `KeyPath` are declared so in core.

**`@inline` is a guarantee.** At a call in its own package where the function is known at compile time, its body is put in place of the call. A call from another package stays a call.

```
@inline
fn rotl(x: U32, n: U32): U32 =
  x << n | x >> (32 - n)
```

- A function whose body cannot be put in place is a compile error at the function. It calls itself, has an in-out parameter or a rest of exits in its signature, or has in its body one of: a lambda, a local function, an object, a key path, `use`, `defer`, `with E = p`, `capture`, `supervise`, `handle`, `become`, `select`, `par`, `race`, a task scope.
- A local function cannot carry it.
- The compiler still leaves some calls as they are: one that gives a generic function its type or its given, one that passes a literal with a count, as a text, and one of a function that calls a function it is passed. That changes speed and never the meaning.
- Passed as a value, it is an ordinary function.
- A copy has copies of the generic givens it uses, which need no mark. So `+` on two `V<Float>`, by a `given<T> Add<V<T>, V<T> => V<T>>`, costs in a copy what a marked function costs. Outside a copy such a given is called as it is written, for every type.
- It never changes what a program means. A program gives the same result with every `@inline` removed.
- `@noinline` is the opposite: the function is never put in place of a call.
- A function cannot carry both. That is a compile error.
- There is no hint. With neither written, the compiler decides.

**`@specialize` promises a copy.** A generic function has one body that serves every type: it takes its givens as hidden arguments and reaches each item through its type. With `@specialize`, a call whose types are known at compile time goes to a copy of the function written for those types.

```
@specialize
fn dot<T>(a: List<T>, b: List<T>): T
    needs Add<T, T => T>, Mul<T, T => T>,
      IntLiteral<T> =
  var s: T = 0
  for i in 0..a.size
    s = s + a[i] * b[i]
  s

dot([1.5, 2.0], [2.0, 4.0])  // dot<Float>
dot([1, 2], [3, 4])          // dot<Int>
```

- There is one copy for each set of types, however many calls name it and whichever package they are in. A call from another package has a copy too.
- In a copy a given is the given of the type, so `+` on two floats is the addition of the machine, as in a function written for `Float`.
- A named given is part of the set. `dot<Int>` and `dot<Int by wrap>` have a copy each, with the givens of its call.
- It never changes what a program means. A program gives the same result with every `@specialize` removed.
- The function itself stays. A call takes it where a type is not known: inside another generic function without the mark, and where a type variable of the caller is in the type.
- A marked function that calls a marked function calls its copy.
- A `const` parameter is part of the set. `total<Float, 3>` and `total<Float, 4>` have a copy each, with the number in it.
- A given that the caller was passed itself is not known at the call. The copy is made for the types, and takes that given as a hidden argument.
- A call also takes the function itself when a type is nested more than 8 types deep.
- The mark is for a function with a body, at the top of a file or on a type name, and for a generic given. On one with no type parameter it does nothing.
- A marked given has a copy of its operations for each set of types. So `a * b` of two `Matrix<Float>` runs code written for `Float`, also outside of a copy. Inside a copy every generic given has one, with or without the mark.
- Each copy is code in the program. The mark belongs on a small function that runs often, over numbers or the items of a list.
- The interpreter runs the function itself.

## The limit of steps

Compile-time code runs under a limit of steps. Passing it is a compile error, so a loop that never ends does not hang the build.

```
// 1 million steps, the default
let crc = comptime { buildTable() }

@limit(steps: 50_000_000)
let big = comptime { buildBigTable() }
```

- One step is one call of a function or one turn of a loop. The language defines it, so the count is the same on every machine and with every compiler.
- Each `comptime` block and each use of a `derive` has its own count.
- The limit is 1 million steps. `@limit(steps: n)` on the declaration sets another for that block.
- The error names the block and the limit.
- `embed` counts as one step.
- The limit does not bound memory. A block that builds a huge list in few steps is not stopped by it.
- A dependency that raises its limit shows it in its source.

The number is a first guess. It is set again when compile-time code runs.

The value a block gives has a limit of its own: 16,777,216 parts. A part is a number, a text, a record, a case, a list or any other value inside it, counted once for each place that holds it. Passing it is a compile error that names the block.

```
// 21 parts in memory, and
// 2,097,151 where it is counted
let tree = comptime { grow(Leaf, 20) }
```

- A value that several places of the constant hold is in the program once.
- The count does not follow that: a value built by holding one part twice at each of 40 levels is small in memory and is refused.
- `@limit(parts: n)` on the declaration sets another for that block. Both limits may stand in one annotation.

```
@limit(steps: 5_000_000, parts: 50_000_000)
let table = comptime { buildTable() }
```

## What runs compile-time code

The compiler runs a `comptime` block and a `derive` in an interpreter of the sequent form.

- The result is the same on every host and for every target, so a build for another machine works.
- Steps are counted in one place, so the limit means the same everywhere.
- Compile-time code runs slowly.

## Reading the declarations of a package

A `comptime` block can read the declarations of its package and give a value built from them.

```
let routes: List<Route> = comptime {
  package.functions(annotated: route)
    .map(f => f.note)
}

fn paths(rs: List<Route>): List<Str> =
  rs.map(r => r.path)
```

- Compile-time code sees types through `shape<T>`, and annotated declarations through `package`.
- `package.functions(annotated: a)` gives a `List<Annotated<N, F>>`. `Annotated` is a record of core with five fields.

| On a function `f` | Gives |
| --- | --- |
| `f.name` | Its name as text |
| `f.module` | The path of its module in its package, as `billing.tax` |
| `f.position` | Where it is declared |
| `f.note` | The annotation, an `N` |
| `f.call` | The function as a value, an `F` |

```
pub data Annotated<N, F> =
  (name: Str, module: Str,
   position: Position, note: N, call: F)

pub data TestInfo =
  (name: Str, module: Str,
   position: Position)
```

- `N` is the record type of the note, the one the annotation names with `as`: `@route(Get, "/x")` gives `Route(method: Get, path: "/x")`. So a program writes `List<Annotated<Route, F>>`. With no `as`, `N` is a record with the annotation's parameters as fields, which a program reads through `f.note` but cannot name in a type.
- `F` is the type of the functions when they all have one, with no type variable, exit or need, and stand in the module of the block. Otherwise `call` is `()`.
- `package.tests()` gives a `List<TestInfo>`, a record of core with the `name`, `module` and `position` of each test.

- `f.module` is the name an import writes for the module, and the same wherever the compiler was started.
- `f.position` is a `Position`, a record of core with `file`, `line` and `column`: the place of the `fn`. `Site`, the record of a call site, stays apart.
- `package.tests()` and `package.functions(annotated: a)` give their lists sorted by module path, then by position in the file.
- `package.quoted(passedTo: f)` gives the quoted code given to a function. "Quoted code" below has it.
- It adds values and givens. A `comptime` block gives a value, and a `derive` gives a given. Nothing adds a function, a type, an effect or a provider with a new name, and nothing changes or removes a declaration.
- So every name of a program is in its source, and names are resolved before any compile-time code runs.
- Test discovery is a `comptime` value over the `test` declarations.
- The word generator belongs to a function that yields. Compile time speaks of `derive` and of `comptime` values.
- Generated code is type-checked like any other code, and the tooling can print it.

**A `comptime` block may give a function.** The value it gives may hold any kept function whose captures are constants. A function whose captures are constants is a constant.

```
pub let add3 = comptime { traced(add) }
```

- The type is written as for any stored function, such as `keep (Int, Int) -> Int`.
- A capture of a `Shared` cell, a resource, or anything else that is not a constant is a compile error.
- So `routes` above may hold `f.call`, and a decorated function can be a module-level value.

Types from a schema and bindings from a C header come from a tool that writes a `.sndl` file.

A `comptime` block and a `derive` add no functions and no types. Only an `include` does, at the top of a file.

## Values that depend on the build

A `comptime` block may read the build. Its value then differs from one build to another.

```
// the same on every build
let crc = comptime { buildTable() }

// differs by target
let page = comptime {
  pageTable(build.target.arch)
}
```

- The interpreter notes each read of the build while a block runs. A block that read none gives a constant. A block that read some is kept as a block, and each build runs it.
- Compile-time code has no effects, so a run that read nothing of the build gives the same value for every build.
- A read is the value `build`, a name with one declaration per target, a list from `package` when the package has a declaration of that kind under `@when`, and a module value whose own run read the build.
- `build` in code that stays code is not a read: a late branch of a `derive`, or the body of a function a block gives.
- A `derive` whose known branch tests the build follows the same rule.
- The run notes which parts it read: the operating system, the architecture, the kind of app, debug, test, and each variable by name. A kept answer is reused by any build that agrees on those parts.
- Planned, with the registry: `sndl publish` runs each kept block for every target the toolchain knows, in debug and in release, with the default variables. An error there stops the publish and names the build.

## Embedded files

`embed` brings a file from the package into the program as a value.

```
let schema: Str   = embed("data/schema.sql")
let logo:   Bytes = embed("data/logo.png")
let pages         = embedDir("data/pages")

let ops = comptime {
  parseOps(embed<Str>("data/ops.h"))
}
```

- The path starts at the package root, whichever file has the call, and the file must be inside the package. The path has no `..`, no backslash and no colon, and a link that leads out of the package is refused. `embedDir` follows no link to a folder. Its content is part of the package hash, so builds stay reproducible.
- A file outside a package is its own root, so `embed` reads beside it.
- A file that is not valid UTF-8 where a `Str` is expected is a compile error.
- This is the only way compile-time code reads a file.
- By convention, an embedded file goes in the package's `data/` folder. Packages and project layout has the layout.
- `embed` may stand in a module-level value with no `comptime` block, because it runs in the compiler. Modules and imports has the rule.
- In the body of a function, a call of `embed`, `embedDir` or `embedHash` with a literal path runs in the compiler too.
- A `comptime` block can parse an embedded file into a value, such as a table.
- Only the value a `comptime` block gives is in the program. A file the block read with `embed` on the way is not, and neither is anything it built and dropped. An `embed` at module level is in the program whole.
- `embedHash("data/big.bin")` gives the hash of a file as `Bytes`, and the file itself is not in the program. The hash is SHA-256, and a second argument asks for SHA-512; more can be added. The path follows the rules of `embed`, and the call counts as one step. The second argument is a `HashKind`, with the cases `Sha256` and `Sha512`.

## Generated source

`include comptime { .. }` adds the source that a block gives to the module. The block gives a `Str`, and the compiler reads it as one more file of the module.

Say that a shop has its types in a file, in a form of its own:

```
# data/shop.schema
record Customer
  id: Int
  email: Str?
  orders: [Order]

record Order
  state: State

choice State
  Open
  Sent
```

```
// src/shop/schema.sndl
import acme/schema

include comptime {
  schema.types(
    embed<Str>("data/shop.schema"))
}

fn guest(): Customer =
  Customer(0, None, [Order(Open)])
```

Here `schema.types` is an ordinary function of another package. It takes the text of a schema, and gives the text of a module:

```
pub data Customer = (
  id: Int,
  email: Option<Str>,
  orders: List<Order>,
)
  derives Eq, Codec
```

`Order` and `State` follow in the same way. [The example in the tests](../../tests/programs/data/schema/lib/src/schema/schema.sndl) has the whole package: it reads the schema, and names the line of a mistake in it. A format that others define, such as JSON Schema, can be read in the same way.

- It stands at the top of a file, and `comptime` is on the line of `include`. A file has one `include`. `@limit(steps: n)` may stand above it.
- The text is ordinary source. It has its own imports, its names are names of the module, and its `pub` names can be exported. It is checked as the other files are. It has no `include` of its own.
- `derive` and `include` do two different things. A `derive` fills in the operations of a type that is there. An `include` adds functions and types.

**What the block sees**

- The block runs before the names of its package are known. So it names other packages and `embed`, and nothing of its own package.
- It sees the imports of its file that name another package. A package that only such blocks use stands under `[include-dependencies]` of the manifest, and the other code of the file does not see it.
- It reads files with `embed`, `embedDir` and `embedHash`, which take files of the package the block is in. An argument `embed("..")` needs its type written, as `embed<Str>("..")`.
- It does not read the build: the text is one for every build. A block that reads `build`, or reaches a name with one declaration per target, is a compile error. The text may hold declarations under `@when`.
- The limit of steps and the rules on exits, bugs and the system are those of every `comptime` block.

**Messages.** The text is the file `src/shop/schema.sndl#included`. A message about it has the line in that text, and below it the line of the `include`:

```
src/shop/schema.sndl#included:1:38: no type
`Strr` is known here [...]
  included here  src/shop/schema.sndl:3:1
```

`sndl expand` prints the text, also when it has a mistake.

**When it runs.** The compiler keeps the text in its cache. The block runs again when it, an import of its file, a package it uses or a file it read has changed.

**In a published package.** `sndl pack` runs the block and puts the text into the archive beside the file, as `schema.included.sndl` for `schema.sndl`. A program that depends on the archive reads that text. The block does not run there, and neither its packages nor the files it reads are needed. A name that ends in `.included.sndl` is for this alone.

## Values in types

A type or function can take a compile-time value as a parameter. The size of a matrix is then part of its type.

```
data Mat<const A: Int, const B: Int> =
  (cells: List<Int>)

fn mul<const A: Int, const B: Int,
       const C: Int>(
    x: Mat<A, B>,
    y: Mat<B, C>): Mat<A, C>

let p: Mat<2, 3> = zeros()
let q: Mat<3, 4> = zeros()
let r = mul(p, q)   // a Mat<2, 4>
mul(q, p)
// error: expected `Mat<4, ?>`,
// found `Mat<2, 3>`
```

- A `const` parameter stands in the brackets of a type, a function, a given or an alias. An operation and a local function have none of their own.
- Its type is an integer type, `Bool`, small data, or a refinement of one of these. Small data is a data type whose fields are integers, booleans or such data again, and that has an `Eq` given.
- A call finds the value from its arguments or from the type it is to give, as it finds a type. Otherwise the call writes it: `zeros<2, 3>()`. A value that nothing fixes is a compile error.
- Mismatched dimensions or units are compile errors.

**The value in code.** Inside the function the name of the parameter is a value of its type.

```
fn zeros<const A: Int, const B: Int>()
    : Mat<A, B> =
  Mat(List.repeat(0, A * B))

fn rows<const A: Int, const B: Int>(
    m: Mat<A, B>): Int = A
```

- Lambdas, blocks and local functions inside see it too. So do the operations of a given with a `const` parameter.
- The default of a field and the default of an operation do not see it.
- The value is passed to the function when the program runs, so there is one copy of the function for every size.

**What a type argument may be.** For a `const` parameter it is a literal, a name, a constructor, or an expression over these with `+`, `-`, `*`, `/` and `%`.

```
let four = 4

data Vec<T, const N: Int> = (items: List<T>)

fn join<T, const A: Int, const B: Int>(
    x: Vec<T, A>, y: Vec<T, B>)
    : Vec<T, A + B> =
  Vec(x.items + y.items)

fn last(v: Vec<Int, four * 2 - 1>)
    : Int = v.items[6]
```

- A name is a `const` parameter, a module-level value, or a case with no fields. A module-level value may start with a small letter.
- A value is told from a type by its form: a literal, a minus, an operator after its first part, or a constructor with its arguments. A lone name is resolved by the checker.
- An expression with no value, such as `4 / 0` or one that overflows, is a compile error.
- Two values in types are the same when both are constants with equal values, or both are the same parameter. An expression over parameters is compared as it is written, after constants are folded: `Vec<T, A + B>` is not `Vec<T, B + A>`.
- A parameter is not worked out backwards. From `Vec<T, A + B>` and the size 5 alone, neither `A` nor `B` is known.

**Units.** A value may be data, and an operator on it is the given of its type.

```
data Unit = (m: Int = 0, s: Int = 0)
  derives Eq

given Div<Unit, Unit => Unit> =
  .div(a, b) => Unit(a.m - b.m, a.s - b.s)

let m = Unit(m: 1)
let s = Unit(s: 1)

data Qty<const U: Unit> = (n: Float)

given<const U: Unit, const V: Unit>
    Div<Qty<U>, Qty<V> => Qty<U / V>> =
  .div(a, b) => Qty(a.n / b.n)

let speed: Qty<m / s> = distance / time
```

- The compiler works out the operator from the body of the given. The body may use literals, constructors, fields, arithmetic, comparisons, `if` and `let`. It calls no function.
- A case works the same way: `Money<Eur>` for a `const C: Currency`.

**Arrays.** `Array<T, N>` is built in, with `const N: Int`. A list literal with that type has `N` items: `let a: Array<Int, 3> = [1, 2]` is a compile error. `Array<Int, N>()` makes a new one of any size, as [Primitive types](04-primitive-types.md) describes.

- A type has one list of parameters. `Array<T>` beside `Array<T, N>` is built in, and a library that wants both forms declares two types.

**Refined parameters.** The type of a `const` parameter may be a refinement type. The argument is checked by evaluation, as any constant of that type is.

```
data Positive = Int where it > 0

fn first<T, const N: Positive>(
    a: Array<T, N>): T = a[0]

let empty: Array<Int, 0> = []
first(empty)
// error: `0` is not a `Positive`
```

- A parameter of the plain type is not known to fit the refinement, so passing it on is an error.
- A condition over two parameters has no form. It is checked when the code runs, with an exit or a `bug`.
- A size known only at run time uses a type without the parameter. Its dimensions are checked when the operation runs, with an exit on mismatch.

## Quoted code

A parameter of type `Code<F>` receives its argument as written: the compiled function, and beside it the source, the place and the tree of the code.

```
fn find(p: Code<User -> Bool>): Str =
  "where {p.text}"

let min = 18
find(u => u.age >= min)
// "where u => u.age >= min"
```

The caller writes the argument as for a parameter of type `F`. The call looks like any other.

**What the argument is.** One of five forms:

- a lambda, `u => u.age >= min`;
- a block, for a block type: `measure { work() }`;
- a dot function, `.age >= 18`;
- a function by its name, `isAdult`;
- quoted code that the function around took, passed on as it is.

Any other value is a compile error. Quoted code is written where it is given.

```
let f = (u: User) => u.age >= 18
find(f)               // compile error
find(u => f(u))       // fine
```

**How it is checked.** The argument is checked as a value of type `F`, with the exits and the effects that `F` allows. A lambda that is wrong for `F` is wrong here, with the same message.

**The type.** `Code<F>` is the one type whose variable takes a function type with no `keep`. Such a value holds a borrowed function, so it is a borrow itself:

- It is the type of a parameter only. A field and a result of the type are compile errors.
- In the body it is read and passed on. It is not stored in a list or a record, and not returned.

`Code<keep F>` has no such limit, and holds a function that is kept.

**What core gives.**

```
pub fn call<F>(c: Code<F>): F
pub fn text<F>(c: Code<F>): Str
pub fn site<F>(c: Code<F>): Site
```

- `c.call` is the function. `let f = c.call` and then `f(user)` runs it. It runs as the lambda would, with the names of the function around it.
- `c.text` is the source as written, from the first character of the argument to its last.
- `c.site` is where the argument is written. Its `id` differs for each place in a program, so it is a key of a cache.

**The tree.** The package [`std/code`](../../std/code/README.md) reads the tree of the code: each node with its case, its type, its place and its source. The compiler writes the tree into the program as constant data where the call stands. No function of a library runs in the compiler.

**A name of the function around.** The tree says what each name in the code is:

| Case | The name is | The tree has |
| --- | --- | --- |
| `Local` | bound in the quoted code | its variable |
| `Outside` | a `let`, a parameter or a pattern name of the function around, of a type with a `Codec` | its value at the call, as `Plain` |
| `Held` | any other name of the function around: a `var`, an in-out parameter, a function, a borrow, a unique value | its variable only |
| `Global` | a name of a module | its full name |

A call of a local function that is a `Held` has the arguments it gives and then a `Default` for each parameter it leaves out. The tree does not know the parameters of such a function, so the places do not say which parameter an argument is for.

**A cost only where it is asked.** A lambda given to a parameter of type `F` is compiled as before. Only an argument for a `Code<F>` carries its source and its tree.

**The body of a helper.** A function marked `@quoted` of `std/code` gives its body to the quoted code that calls it.

```
@quoted
fn isAdult(u: User): Bool =
  u.age >= 18

users.filter(u =>
  isAdult(u) and u.active)
```

- In the tree the call is a `Call` with the full name of the function, as any call is.
- `bodyOf(call)` of `std/code` gives the function as a `Lambda`: its parameters and its body. So a library translates the body in place of the call.
- For a function with no mark `bodyOf` leaves with `none`, and the library refuses the call or runs it. Of two functions of one name, it gives the one that the call means.
- The body comes with the bodies of the marked functions it calls itself.
- The cost: the tree and the source of a marked function stand in the program once for each quoted piece that calls it.

**A check in a test.** `package.quoted(passedTo: f)` gives the quoted code that the package gives to the functions named `f`. It is read in a `comptime` block, as `package.functions` is.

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

```
pub data Quoted =
  (text: Str, site: Site, tree: Str)
```

- The list is a `List<Quoted>`, a record of core. `q.text` is the source, `q.site` the place, and `q.expr` of `std/code` the tree.
- It has every quoted argument of every call of a function of that name in the files of the package, sorted by module path, then by position in the file.
- No call was made. So a name of the function around is a `Held`, also one that a call would take as `Outside`.
- So one test translates every query of a package, and a refusal fails it with the place of the query.

`assert` and `nameOf` of core take quoted code too, and the compiler supplies both:

- `assert` shows the value of each part of its condition when it fails.
- `nameOf(x)` gives the name of what is written there, as text.

Not in this version: quoted code made by compile-time code, and quoted code as a `let`. [The roadmap](../roadmap.md) says when.

## Call-site information

A parameter whose default is `callSite()` receives the location of the call, filled in by the compiler.

```
fn info(msg: Str, at: Site = callSite()) =
  write("{at.file}:{at.line} {msg}")

info("started")
// billing/totals.sndl:12 started
```

- A `Site` holds the file, line, column and enclosing function, plus an `id` that is unique for each call site.
- Inside a `test`, the enclosing function is the test. A library can read the name of the running test this way.
- Logging and `note` use it, with no stack walk at run time.
- A UI library uses the `id` to keep state for each position in a view.

## Names as text

`nameOf(x)` gives the name of a variable, a field or a function as a `Str`.

```
info("{nameOf(retryCount)} too high")
// retryCount too high
```

- It is a library function with a `Code` parameter, not an operator.
- It is evaluated at compile time. An argument that is not a name is a compile error.
- A rename of the variable updates the text with it.

For a path it gives the last name: `nameOf(user.email)` is `"email"`.

`nameOf` accepts a type: `nameOf(Invoice)` is `"Invoice"`. It does not accept a module.
