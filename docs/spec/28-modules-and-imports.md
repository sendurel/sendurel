# Modules and imports

A module is a directory of source files, and all its files share one private scope. A module can then be split over files, share helpers and keep its tests apart without making anything `pub`. This page says what a module exports, how one module reaches another, and what a module can hold besides types and functions. Visibility and exports are also described in the packages document.

A file directly in `src/` belongs to a module with no name. Its files share one scope like any module, and it runs and has tests, but no `import` can name it.

```
// src/main.sndl

import billing

fn main() =
  print(billing.rate)
```

## Visibility

Everything is private to a module unless marked `pub`. `opaque` exports a type but hides its constructor, as described under Opaque types and views. The forms of `import` and module-level values follow below.

```
// src/billing/invoice.sndl

pub data Invoice =
  (id: InvoiceId, lines: List<Line>)
pub opaque data InvoiceId = InvoiceId(Int)

pub fn total(i: Invoice): Money = ...
fn round(m: Money): Money = ...

import billing { Invoice, total }
```

A module's public signature includes its effects. A dependency that starts needing `Net` shows up as a signature change.

## Imports

```
import std/random
// random.int(1..=6)

import billing.tax
// billing.tax.rate(c)

import acme/random as rng
// rng.int(1..=6)

import std/random { int as roll, shuffle }
// roll(1..=6), shuffle(xs)

import billing.tax { * }
// everything it exports
```

- The module always comes first. An editor can then complete the names that follow.
- An import brings in the module. Its prefix is the path as written, without the group: `random`, `billing.tax`. An import with braces gives the prefix too. A function, a value or a type of the module with that name wins over the prefix of any import, and gets a warning.
- An import brings in one module. `import billing` gives the directory `billing` and not its child `billing.tax`, which needs a line of its own.
- `as` after the path gives the module another prefix.
- A type and its cases are reached through the prefix too, in a value and in a pattern. The type may be left out before a case.

```
import std/log

let l: log.Level = log.Level.Info
match l
  log.Level.Info => "info"
  log.Error      => "error"
  _              => "other"
```

- Braces import items by name, and they can then be used without a prefix. `as` inside the braces gives one item another name.
- A long list is written over several lines.

```
import std/time.calendar {
  Date,
  DateTime,
  isLeapYear as leap,
}
```

- An import is required before a module can be used, even with its full prefix. Module names such as `text`, `time` and `log` are also natural names for variables, and the import line says which of them are modules in this file. It also means that adding a dependency cannot change the meaning of a file nobody touched.
- A parameter or a local binding may hide the prefix of an imported module, in its own scope. After `import std/time`, `let time = now()` is allowed, and `time.` then means the local value until the end of its block. The name gets a warning. Rename it, or give the import another prefix with `as`.
- A top-level declaration may have the name of a prefix too, such as `fn math()` beside `import std/math`. The declaration wins in every file of the module, `math.` is then no prefix there, and the declaration gets a warning. Rename one, or import with `as`.
- The core library is imported into every file without being written.
- The formatter sorts imports and removes one when it is certain that the file does not use it. The Tooling page has the order.
- **The nearest name wins.** The order is: a local, a name defined in the module, a name in the braces of an import, a name that `*` brings, a name of core. The module is every file of the directory, so a name defined in one file wins in all of them. Imports stay per file.
- **A name that hides another gets a warning.** The warning names both. It stands at the name in the braces when a name of the module hides it, and at the nearer name otherwise. Rename one, or import with `as`.
- Two names hide each other only where a use could not tell them apart. Two types of one name do, and so do two values. Functions of one name whose first parameters have different types stand together, and a call picks by its first argument.
- A name that is written in the file hides one of core with no warning: a declaration, or a name in braces. A module may define a case or a type called `Add` or `Set`, and inside that module the name means the local one. Only what `*` brings gets the warning, below.
- A local hides a function or a value of its name with no warning. Only a local that hides a prefix gets one.
- Two names at one level are a compile error: two imports that bring one name, or two that give one prefix.

```
import std/text { escape }

// warning at `escape` above: this one wins
fn escape(s: Str): Str = "<{s}>"
```
- Importing a data type by name brings its cases with it. After `import std/log { Level }`, `Info` and `Warn` need no import.
- Braces name a module's own declarations: types, aliases, effects, functions and values. A case comes with its data type and an operation with its effect, and neither is imported alone. `import std/search { choose }` is a compile error, and `{ Search }` brings `choose`.
- A name in braces that the module does not declare is a compile error, and so is one that is private to the module.
- A package does not export a function with the package's own name. The rule is about functions: an annotation is written with `@`, so an annotation with the name of its package cannot be mistaken for the prefix. The prefix `log` and a bare function `log` could otherwise meet in one file. The logging functions are `info`, `warn`, `debug` and `error`.

**`pub import` passes names on.** A module that is split into inner modules can offer their names as its own.

```
// src/billing/billing.sndl

pub import billing.tax {
  Rate,
  rate as taxRate,
}
```

```
// src/app/app.sndl

import billing { Rate, taxRate }
// also: billing.Rate, billing.taxRate(c)
```

- The name is the same declaration by another path. A `billing.Rate` is a `billing.tax.Rate`, and a call finds the functions of the module that declares the type.
- The file of the `pub import` can use the names too, as after any import.
- A type passes its cases on with it, and an effect its operations.
- A name can be passed on again, by a third module.
- `*` covers the names that a module passes on. From another package, the prelude may list them.
- A library can pass on names of a module that its manifest does not list under `exports`. The names are then public, and the module is not.
- The names stand in braces. A `pub import` with no braces, or with `*`, is a compile error: a name added to the inner module would be public without a line that says so.
- A name that the module declares itself, or that two files pass on from two modules, is a compile error. Rename one with `as`.

The name on a `derives` line and the name of an annotation are names like any other. A `derive` or an annotation of another module is imported before it is used, by name or through the prefix. Core's are in scope everywhere, as the rest of the prelude is.

```
import std/cli { Args, flag }

data Options =
  (@flag("-v") verbose: Bool)
  derives Args
```

Through the prefix, an annotation is written after the prefix and a dot. `@cli.flag` is the annotation `flag` of the module imported as `cli`.

```
import std/cli

data Options =
  (@cli.flag("-v") verbose: Bool)
```

## Groups

A package outside your own is named by its group and its name, with a slash between them. A module inside it follows after a dot.

```
std/random        group std, package random
std/time.calendar module calendar of std/time
acme/billing.tax  module tax of acme/billing
billing.tax       a module of this package
```

- The standard library is the group `std`. The core library is `std/core`.
- A path with no group always means a module of the package the file belongs to.
- **A `-` in the name of a package is written `_` in an import.** The package `acme/time-zones` is `import acme/time_zones`. Its root module is the folder `src/time_zones/`, and its prefix is `time_zones`. No name of a package has a `_` of its own, so each import means one package.
- Every published package has a group. A company, an organization or a project registers its own.
- More first-party groups can follow, for example for a web framework or a user-interface toolkit.
- The slash appears only in an `import` line. In code the group is never written, so it cannot be read as a division.

## Calls find functions through the type

A call finds a function in three places: in the module that defines the type of its first argument, in the module of an interface that type has a given for, and among the names in scope.

```
import billing { Invoice }

invoice.total      // found through Invoice
total(invoice)     // the same function
```

- `total` needs no import when it is defined in the module that defines `Invoice`. Most files therefore import types and little else.
- Importing every function by name would be a lot. This rule is what keeps import lists short.
- The rule is the same for `x.f(a)` and `f(x, a)`. They are two spellings of one call.
- A function written over an interface is found through the interface. `map` is defined once, over `Seq`, in the module that defines `Seq`. `List` has a given for `Seq`, so `xs.map(f)` finds it with no import and no prelude entry.
- A function found through the type must be `pub` when the call is outside the module that defines it. A call inside that module finds a private one.
- A function from any other module must be imported before it can be called in either form.

```
import shapes { Polygon }
// shapes also has:
//   given Seq<Polygon => Point>

poly.map(.x)     // found through Seq
poly.count       // the same way
```

## One name for several types

A name can be defined more than once when the type of the first parameter differs. This is being tried, and it is the only form of overloading.

```
pub fn has<T>(s: Set<T>, x: T): Bool
pub fn has<K, V>(m: Map<K, V>, k: K): Bool

seen.has(n)        // the one for Set
prices.has("tea")  // the one for Map
```

- Only the outer type of the first parameter counts, and not its arguments: two functions over `List<U8>` and `List<U16>` are declared twice. So are two over slices, over tuples, or over functions.
- Only the first parameter counts. Two functions of one name cannot differ in a later parameter or in the number of parameters.
- The first parameter is used only to find the function. The function does not belong to the type: it has no special access, it can be written in any module, and nothing is chosen at run time.
- Nothing is ranked, so adding `has` for another type never changes what an existing call means.
- A function whose first parameter is a type variable is not tied to a type. A module can define one of those for a name, beside the ones for particular types.
- Generic code calls the generic one. Nothing is chosen at run time, and generic code is not compiled again for each type.

```
fn label<T>(x: T): Str = "shape"
fn label(c: Circle): Str = "circle"

fn tag<T>(x: T): Str = x.label

Circle(1).label     // "circle"
tag(Circle(1))      // "shape"
```

- Behavior that must differ by type inside generic code goes through an interface with a given for each type, as `size` does through `Seq`.
- A bare name used as a value is chosen by the type that is expected there. In `xs.map(size)` the elements of `xs` fix it. Where nothing fixes the type, as in `let f = size`, write the type or a lambda.

**Which function a call means.** The first that exists, in this order:

1. A function for exactly this type that the file defines or imports by name.
2. When another package defines the type: a function of your own package, in scope, whose first parameter is a type variable.
3. A function for exactly this type in the module that defines the type.
4. A name in scope that is not tied to a type.
5. A function in the module of an interface that the type has a given for, such as `map` in the module of `Seq`.

"A function for a type" means a function whose first parameter is that type.

- An operation of an effect is found the same way, by its name and the type of its first argument. Effects and providers has the rule.
- When two interfaces of one type each offer the name at step 5, the call is a compile error until one function is imported by name.
- **A function may not have the name of a field of its first parameter's type.** `fn name(i: Item)` beside a field `name` on `Item` is a compile error at the function. So `item.name` is always the field, and no rule has to rank the two.
- The rule is for fields that the callers can see. An opaque type hides its fields, so a public function of its module may have the name of one. Outside the module `g.shape` is then the function, and inside it the field.
- It covers only a function whose first parameter is that type. For `fn name<T>(x: T)`, `x.name` is the field and `name(x)` is the function.
- A field that only some cases have is read through a pattern, so it does not count.
- An operation of an interface counts when the type has a given of it. Calling functions has that rule.
- An observation of a codata type counts as a field.

```
data Item = (name: Str, price: Money)

fn name(i: Item): Str = ...  // error
fn name<T>(x: T): Str = ...  // allowed

item.name    // the field
name(item)   // the generic function
```

- Your import wins over the type's own module, and so does a function of your own package. When a library later adds a function of the same name, your code keeps its meaning.

```
import std/json { Json }

fn describe<T>(x: T): Str = "a value"

describe(Json.Null)
// this one, also when std/json
// has a describe(Json)
```

- At step 2 the function is declared in the file's module, or in another module of the package that the file imports it from. An operation of an effect or an interface does not count there.
- To call the library's function instead, write its module: `json.describe(x)`.
- Two imports that bring in the same name for the same first parameter type are a compile error, like any two imports of one name. Two types that differ only between their brackets, as `List<Int>` and `List<Str>`, are the same here, since a call finds a function by the name of the type. The same holds when a prelude brings one in.
- Two imports that bring in a value and a function of one name are a compile error too. Rename one with `as`.

**Three cases of the lookup.**

- **A literal as the first argument** has no type of its own there. It takes the type of the only candidate. With several candidates, a number literal takes its default type, `Int`, or `Float` with a fraction: `(2.5).round` is the `round` of `Float`, and `7.bits` the `bits` of `Int`. When no candidate takes the default type, the call is a compile error that asks for the type.
- **A block as the first argument** has its block type and nothing else. A function whose first parameter is a type variable is a candidate only if what it needs holds for a block.
- **A dot call looks only at functions and fields,** never at a local value. After `let size = xs.size`, `ys.size` still calls the function.

```
fn repeated(b: U8, n: Int): Bytes
repeated(0x0B, 20)   // b is a U8

toList { walk(t) }   // the block's own
```

## Wildcards and preludes

`*` in the braces imports names without listing them. What it covers depends on where the module is.

- From a module of the same package, `*` is everything the module exports.
- From a module of another package, `*` is that module's prelude: the names its package lists for use without a prefix.
- A file may import a module of its own package by the package's whole name, as `import acme/shop.rules { * }` in a file of `acme/shop`. It is the same module as `import shop.rules`, so `*` is everything it exports.
- A name that `*` brings may be one of core's, as a value called `capture`. The imported one wins, and the import line gets a warning that names it. Import the names one by one then, and rename with `as`.

The list is in the manifest of the package, one entry for each module that has a prelude.

```
# manifest of std/log
[preludes]
log = ["info", "warn", "debug", "error"]
```

```
import std/log
// log.warn("x")

import std/log { * }
// warn("x"), error("x")

import std/log { *, minLevel }
// the prelude, and minLevel as well
```

- A plain import never adds a bare name to the scope. Every bare name in a file's scope traces back to braces.
- A call found through the type is a second step, apart from the scope. `total(invoice)` works after a plain import, because a call also looks in the module of its first argument's type.
- Naming items brings the prefix of the module too, with `*` as with names. One line gives both.

```
import std/log { *, minLevel }

error("disk full")
log.field("disk", d) { ... }
```

- A module inside a package is a folder under `src/<pkg>/`, and is imported by its own path: `import std/encoding.binary`. An import of the package's main module does not bring it. Its prelude has an entry of its own, with the path in quotes.

```
# manifest of std/encoding
[preludes]
"encoding.text"   = ["base64", "hex"]
"encoding.binary" = ["uvarint", "varint"]
```

- A module with no entry has no prelude, and `*` on it from another package is a compile error.
- The text `"all"` in place of a list is every public name of the module, as for a package of bindings. Each public name the module adds later is then a breaking change.
- Each package of the standard library lists its prelude on its page in the library sketch, and `*` brings the names listed there. Until a page has a list, `*` brings nothing from that package.
- A prelude needs no module or directory of its own.
- A function that is mostly called with a dot does not need to be in a prelude, because a call finds it through the type. It can still be imported by name.

A wildcard turns every name the other module adds later into a possible clash in the importing file. Inside one package the author sees the clash at once. Across packages it would make adding a function a breaking change. A prelude is the exporting author's promise to keep that list stable: the version check treats any addition to a prelude as a breaking change. A name added in a minor release stays out of the prelude and is imported by name.

## Module-level values

A module can hold values as well as types and functions. A value is written with `let`, and `pub` makes it visible like any other declaration. There is no separate keyword for exporting.

```
// math/constants.sndl

pub let pi: Float = 3.141592653589793
pub let e: Float  = 2.718281828459045
```

- The expression is a literal, a constructor applied to such values, or an operator between them, also one that a given defines. It calls no function by name.
- The exception is the compile-time intrinsics of the core prelude, which run in the compiler: `embed`, `callSite` and `nameOf`.

```
pub let schema: Str =
  embed("data/schema.sql")
```

- A constructor may name another module-level value.

```
let ceo = User(1, "Eve", None)
let ann = User(2, "Ann", Some(ceo))
```

- A module holds no `var`. A `var` at the top of a module is a compile error, but in a program file, where it is a line of the body. State that outlives a call is behind an effect, or in a value that is passed along.
- Module-level values that name each other in a cycle are a compile error. A cycle through the body of a function counts: a value that calls a function which reads the value is refused.
- `embed`, `embedHash` and `embedDir` are allowed in a module-level value.
- A module-level value may use the built-in operators, as in `let limit = 60 * 1024`. An operator that a given defines for a type is allowed too, as in `let both = V(1) + V(2)`. It is the one call that such a value makes.
- A decorated function is not a module-level value, because a module-level value still calls no function. `let tracedDouble = traced(double)` is a compile error at the top of a module. It is written `let tracedDouble = comptime { traced(double) }`: a `comptime` block may give a function whose captures are constants. Compile time has the rule.
- A `pub` value writes its type, as a `pub fn` writes its result. Another module never reads a body to learn a type.
- Anything that has to be computed is written in a `comptime` block, as `pub let table = comptime { build() }`, or as a function.
- It is used like any other name: `math.pi` after `import std/math`, or `pi` after `import std/math { pi }`.

**Small rules.**

- The lookup through an interface is the last step, after a name in scope that is tied to no type.
- Two imports that give the same prefix are a compile error, until one of them is renamed with `as`.

## Program files

A program can be one file with lines outside its declarations. Those lines are its body, and the body is the body of `main(args: List<Str>)`.

```
// greet.sndl
let greeting = "Hello"

fn greet(who: Str): Str =
  "{greeting}, {who}!"

let who = args.first orelse return 2
print(greet(who))
```

`sndl run greet.sndl Ann` prints `Hello, Ann!`.

- The lines of the body start in column 1 and run in order. The declarations may stand between them, and where one stands changes nothing.
- **A constant `let` is of the module.** One that a module may hold, such as `greeting`, is a module-level value, and the functions of the file see it. Every other `let`, and every `var`, is a line of the body.
- **A function does not see a name of the body.** `greet` cannot read `who`: it takes it as a parameter.

```
let n = args.size

fn twice(): Int = n * 2
// error: `n` is a name of the program's body,
// and `twice` is a function beside it: pass it
// as an argument
```

- **The body gives the exit code,** as `main` does. Its last line and each `return` give nothing, a `U8` or a `U32`. Where one of them gives a code, a `return` with no value, or an end that gives nothing, gives 0. A last line with a value of another type is a compile error.
- It gets the providers `main` gets, and leaves through no exit. `Fs` and `Process` are installed with a `with` line, as in any app.
- A `test` in the file calls the program as `main(["a", "b"])`.
- A file has a body or a `fn main`, not both.
- `pub` in a program file is a warning, since no other file sees its declarations. The program is this one file, and it imports packages alone.
- **A module holds no statement.** A line outside a declaration in a file of a package is a compile error: put it in a function.

[Program files](../toolchain/08-program-files.md) has the manifest of such a file, and how it is run.
