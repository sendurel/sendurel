# core.build

What a program knows when it is compiled: the target, files to embed, and where a call is.

## The build

`build` is a value of core. The compiler supplies it.

```
@builtin
pub let build: BuildInfo

pub data BuildInfo =
  (target: Target, app: AppKind,
   debug: Bool, test: Bool,
   vars: BuildVars)
```

```
build.target   // Target
build.app      // AppKind
build.debug    // Bool
build.test     // Bool
```

```
pub data Target = (os: Os, arch: Arch)
pub data Os = | Linux | Windows | MacOs
  derives Eq
pub data Arch = | X64 | Arm64
  derives Eq
pub data AppKind = | ConsoleApp
  derives Eq
```

- A program's own name `build` hides the core value.
- `build.debug` is `true` in a debug build and `false` in a release build. Builds and targets, "Debug and release", has the modes.
- `build.vars` has the build variables. Builds and targets has them, and version 0.1 does not build them. `BuildVars` is supplied by the compiler: each variable of the manifest is a field of the type it gives.

```
let sep =
  if build.target.os is Windows
  then '\\' else '/'
```

## Embedding files

```
pub fn embed<T>(path: Str): T
pub fn embedDir(path: Str)
    : Map<Str, Bytes>
pub fn embedHash(path: Str,
    alg: HashKind = Sha256): Bytes

pub data HashKind = | Sha256 | Sha512
```

- `embed` gives the file as a `Str` or as `Bytes`, by the type expected.
- `embedDir` gives every file under a directory, by its path from there.
- `embedHash` gives the hash of a file, SHA-256 or SHA-512, and the file is not in the program. It counts as one step of compile-time code.
- The path starts at the package root, whichever file has the call. A file that is missing is a compile error.
- A file outside a package is its own root, so the path starts beside it.
- By convention, an embedded file goes in the package's `data/` folder.

```
// src/billing/store.sndl
let schema: Str =
  embed("data/schema.sql")
```

## The place of a call

```
pub fn callSite(): Site

pub data Site =
  (file: Str, line: Int, column: Int,
   function: Str, id: Int)
```

- `callSite()` as the default of a parameter gives the place of each call of that function.
- `id` is a number that differs for each call site of a program. Nothing more is promised: its value may change with the compiler, the build and the path of the file, so a program compares ids and does not print or store one.

```
fn check(ok: Bool,
         at: Site = callSite()) =
  if not ok then
    bug("failed at {at.file}:{at.line}")
```

## Reading the declarations of a package

A `comptime` block reads them through `package`. Compile time has the rules.

```
pub data Position =
  (file: Str, line: Int, column: Int)

pub data Annotated<N, F> =
  (name: Str, module: Str,
   position: Position, note: N, call: F)

pub data TestInfo =
  (name: Str, module: Str,
   position: Position)
```

- `package.functions(annotated: a)` gives a `List<Annotated<N, F>>`, and `package.tests()` a `List<TestInfo>`.
- `N` is the note of the annotation: the record type its declaration names with `as`, as `Route` in `annotation route(path: Str) as Route on fn`. With no `as`, the note is a record of its arguments that a program cannot name.
- `F` is the type of the functions when they all have one and stand in the module of the block. Otherwise `call` is `()`.
- `position` is the place of the word `fn` or `test`.

```
let routes: List<Route> = comptime {
  package.functions(annotated: route)
    .map(f => f.note)
}
```

## Names and marks

```
pub fn nameOf<T>(x: Code<T>): Str

pub annotation obsolete(message: Str,
                        error: Bool = false)
```

- `nameOf(order.total)` gives `"total"`.
- `@obsolete("use parse")` on a declaration makes each use a warning with that message.
- `@obsolete("use parse", error: true)` makes each use a compile error.
- A use inside the module that declares it is not reported.

The compiler reads these marks. Each is an annotation of core.

| Mark | On | Says |
| --- | --- | --- |
| `@builtin` | A type, a function, a value, a given | The compiler supplies it |
| `@when(c)` | A function, one in assembly too, a given, a test, a file | It is compiled only when `c` holds. A function of the same name with no `@when` is the default |
| `@discardable` | A function, an operation | The result may be dropped |
| `@inline`, `@noinline` | A function | It is always, or never, put in place of a call |
| `@specialize` | A generic function, a generic given | A call with known types takes a copy made for those types |
| `@total` | A function, an operation, a given | It must end, or it is an error |
| `@multishot` | An operation | It may be resumed more than once |
| `@pinned` | A type | Its values stay in the task that made them |
| `@limit(steps: n)` | A `let` | The limits of a `comptime` block |
| `@checked(f)` | A template function | `f` checks the fixed parts of each literal: [text](text.md#template) |

The marks for foreign code, such as `@lastError`, are in [foreign](foreign.md). The tags of a doc comment, from `@param` to `@example`, are annotations of core too: [Comments](../../../docs/spec/02-comments.md) has them.

## Quoted code

```
pub opaque data Code<F>

pub fn call<F>(c: Code<F>): F
pub fn text<F>(c: Code<F>): Str
pub fn site<F>(c: Code<F>): Site
```

- A parameter of type `Code<F>` takes a lambda, a block, a dot function or a function by its name, and gets it with its source.
- `c.call` is the function, `c.text` the source as written, and `c.site` the place, with an `id` of its own.
- `std/code` reads the tree of the code.
- `Quoted` is what `package.quoted(passedTo: f)` lists in a `comptime` block: the source, the place and the tree of each piece of quoted code that a package gives to `f`. It is `pub data Quoted = (text: Str, site: Site, tree: Str)`. `quotedPassedTo` is what the compiler writes for that call.

```
fn timed(work: Code<{Int}>): Int =
  let f = work.call
  print("running {work.text}")
  f()
```

Compile-time programming has `shape<T>`, `Code<F>`, `comptime { }` and `derive`.
