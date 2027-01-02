---
name: sndl
description: Write, read and fix Sendurel programs (.sndl files, package.toml, the sndl tool). Use when the task names Sendurel, or when a project has package.toml with .sndl sources.
---

# Writing Sendurel

Sendurel is not Rust, Go, Haskell or Python. Do not write from habit. Read this page, then check every construct you are unsure of in `docs/syntax-sheet.md`. The reference is `docs/spec/`, and the library is `std/<package>/README.md` and `ext/<package>/README.md`, with more pages in the `docs/` folder of some.

The language is an experiment. Syntax changes. When this page and the syntax sheet disagree, the sheet wins.

## The loop

```
sndl check     # types, exits, effects
sndl test      # blocks under tests/
sndl run -- a b
```

Run `sndl check` after each change. Fix the first message first. A message has file, line, column, text and a code such as `[B01]`.

Do not guess a library function. Find it with a search in `std/*/README.md`, `std/*/docs/` and `std/*/src/`, and the same under `ext/`.

## Layout

```
package.toml
src/<name>/main.sndl   // module <name>
tests/<name>.sndl
```

- A file starts with a path comment: `// src/app/main.sndl`.
- A package name is `group/name`: a to z, 0 to 9 and `-`. Its modules use `_`, and so does an import of it: the package `acme/time-zones` has `src/time_zones/` and is `import acme/time_zones`.
- `import billing`, `import std/json`, `import acme/greet`, `import billing { total }`. An import is needed before a module is used. Core needs none.
- Everything is private unless marked `pub`.
- Indentation is two spaces. A block is the lines indented under its head. There are no braces for blocks, except after a call (`retry(3) { ... }`) and for `test`.

## Functions and exits

There are no exceptions. A function lists its exits in its signature.

```
fn parse(s: Str): Int | bad: Str =
  parseInt(s)
    on bad(_) => exit bad("no: {s}")

fn find(id: Id): Item
    | missing
    | fail: DbError
    needs Db
```

- The last expression is the result. `return x` leaves early.
- `exit name(v)` leaves by a named exit. An exit may carry nothing: `| missing`.
- `needs` names the effects. It comes last.
- A call passes its exits on by itself. Handle them where you want:

```
let a = parse(t)                 // pass on
let b = parse(t) orelse 0        // default
let c = parse(t)
  on bad(e) => return fallback(e)
```

- `assert cond` is a bug if false. A bug is not an exit: it cannot be handled with `on`, only with `supervise`.
- `capture { f() }` turns the exits of a call into a value. Test it with `r is Bad(_)`, where the case is the exit's name with a capital.

## Data

```
data Shape =
  | Circle(r: Float)
  | Rect(w: Float, h: Float)

data User = (name: Str, age: Int)
  derives Eq, Codec
```

- A type and a case start with a capital letter. Everything else starts with a lower-case letter or `_`.
- `==` needs `derives Eq`.
- A value is built with the case: `Rect(w: 2.0, h: 4.0)`. Arguments may be named.
- Collections have value semantics. `xs.push(1)` returns a new list, and `xs .= push(1)` changes the `var` `xs`. There is no mutable list type.
- A `pub opaque data` hides its cases from other modules.

## Control

```
match shape
  Circle(r) if r > 10 => "big"
  Rect(w, h)          => "rect {w} by {h}"

if n < 0 then "neg" else "pos"

for x in xs
  print(x)
for i in 0..n        // half open
  step(i)
while queue.size > 0
  step()
loop
  let job = next() orelse break
  run(job)
```

- `if` and `match` are expressions.
- A lower-case name in a pattern binds, a capitalized one is a case.
- `let` binds. `var` binds a name that may change: `total += x`.
- `x.f(a)` is another spelling of `f(x, a)`. A method with no side effect takes no parentheses: `xs.reverse`.
- Text insertions use braces: `"area {w * h}"`.

## Effects

The snippets of this section and the next were run, as the ones above.

An effect is an interface that a caller provides. A provider is a function that gives the operations.

```
effect Greeter =
  .greet(name: Str): Str

fn polite(): Greeter =
  .greet(name) => "Hello, {name}!"

fn hello(): Str needs Greeter =
  greet("Ada")

with Greeter = polite()
print(hello())
```

The clock is one:

```
with Clock = systemClock()
let t = now()
```

- `print` needs `Console`, and files need `Fs`.
- A `main` gets the effects that have a default provider, with no line: `Console`, `Clock`, and `Async` for tasks.
- The rest of the machine is installed by a line in `main`, or the build fails with X08. Files are `with Fs = fs.hostFs`, connections `with Connect = net.outgoing()` and `with Listen = net.incoming()`, and random numbers `with Random = random.systemRandom()`. The README of the package names its provider.
- A test replaces a provider with `with Clock = fixed`. That is how to test code that reads the time or files. A test that uses an effect with no provider, as `Fs`, does not compile.
- A public function writes its `needs`. A private one has them worked out.

## Resources

```
import std/fs { Fs, Path }
import std/io { IoError }

fn copy(src: Path, dst: Path)
    | io: IoError needs Fs =
  use a = open(src)
  use b = create(dst)
  b.writer().write(a.reader().readAll())
```

A `File` gives `reader()` and `writer()`; it has no `read` or `write` of its own.

`use` closes the resource at the end of the block, on every way out. `defer { ... }` runs a block at the end.

## Tasks and threads

```
import std/sync { parMap }

fn load(id: Int): Int = id * 2

fn main() =
  with Async = threadPool()
  let n = Shared(0)
  par
    a = load(1)
    b = load(2)
  n.update(x => x + a + b)
  print(n.value)
  print([1, 2].parMap(load))
```

- A branch of `par` or `race` is an expression or lines indented under the head. Braces make a block value, which does not run.
- Without `threadPool()` the tasks take turns on one thread. That is the default, and needs no line.
- Two tasks never share a `var`. Use `Shared`, a channel or `Atomic` of `std/sync`.
- `sleep` is in `std/time`. Channels, `parMap` and locks are in `std/sync`.

## C libraries

```
extern "C"
  fn abs(n: CInt): CInt

let n = unsafe abs(-5)
```

A library other than the C library needs `lib "NAME"` and a package of kind `native`. `docs/spec/31-ffi-and-unsafe.md` has the rules.

## Tests

```
// tests/greet.sndl
import greet { hello }

test "hello" {
  assert hello("Ada") == "Hello, Ada!"
}
```

A test file imports what it tests. A test of a library imports it by the package's whole name, `import acme/greet { hello }`, and a test of an app by the module's name, as above. It sees only `pub` names. `expectBug { xs[9] }` catches a bug, and comes from `import std/test { expectBug }`. `return` is not allowed in a test: let the exit fail the test, or write `orelse bug("why")`.

## Habits that fail

- Do not use `null`, `throw`, `try`, `class`, or `;` to end lines.
- Do not write `Result` and `?` for a failure. Write an exit.
- Do not add a lifetime, a `mut` or a `&` to a signature unless the page of borrowing says so (`docs/spec/22-state-and-borrowing.md`).
- List a library's modules under `exports` in its `package.toml`. Another package can import no other.
- Do not invent a package. The packages are the folders of `std/`: core, archive, cli, collections, compress, configuration, crypto, csv, encoding, fs, graphs, http, io, json, log, math, net, numerics, os, random, search, semver, service, stats, sync, terminal, test, text, time, toml, uuid, xml and yaml. `net` has connections over TCP, datagrams over UDP, addresses and URIs. `http` has a client and a server with routes: `std/http/docs/client.md` and `server.md`.
- The extended packages are the folders of `ext/`: cbor, collections, color, diff, emoji, glob, graphs, image, jsonschema, layout, libsqlite3, locale, markdown, math, msgpack, qr, sqlite3, svg, template, text, translate, tui, xlsx and zones. A program names one in `[dependencies]`, as `"ext/sqlite3" = "0.1"`. The database is `ext/sqlite3`, whose README has the `grant` and the `allow` of its line.
- A dependency uses no effect of the machine unless its line allows it: `allow = ["Fs"]`. `docs/toolchain/04-manifest.md` has the rule.
- Do not import a case alone. `NotFound` comes with `import std/io { IoError }`, and `open` with `import std/fs { Fs }`.
- Do not write your own words for an `IoError`. `io.describe(e)` of `std/io` gives them, as `no such file or directory`.
- Do not write `note "..."` after a call. It is a warning: its text is never shown.
- Do not trust a long example from memory. Check it with `sndl check`.

## When it does not build

- A message with a code: read the page of the rule in `docs/spec/`.
- "not built" on a test: the program reaches something native code does not build yet. Report it with the smallest program.
- A program the checker accepts but that breaks a promise of `docs/toolchain/07-promises-and-trust.md` is a compiler bug. Report it.
