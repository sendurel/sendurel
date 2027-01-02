# Packages and project layout

Code is organized on two levels. A package is the unit of distribution, versioning and grants, and it has the manifest. A module is the unit of naming and privacy inside a package.

**Layout.** A directory is a module and its path is the module's name. All files in it share one private scope. There is no `module` line, so a file cannot claim a name its location does not give it. The `.sndl` extension follows the working name. A single file is no module: `src/geo.sndl` cannot be imported as `geo`, which is the folder `src/geo/`.

```
billing/
  README.md             its main page
  LICENSE
  NOTICE
  package.toml
  docs/                 more pages
    rounding.md
  src/
    billing/            module billing
      invoice.sndl
      totals.sndl
      totals.test.sndl     unit tests
      fixtures.test.sndl   shared fixtures
      tax/              module billing.tax
        rates.sndl
    rounding/           module rounding
      round.sndl
  tests/                integration tests
    checkout.sndl
  data/                 files for embed
    schema.sql
  bench/
    totals.sndl
  baselines/            approved test results
  scripts/              authors' scripts
    regen.sh
  resources/            other files it uses
  tools/                authors' programs
    gen.sndl
```

The root of a package holds its manifest and its main page.

- `package.toml` is the manifest. [The manifest](04-manifest.md) lists its keys.
- `README.md` is the package's main page: what it is for, how it is used, and a list of the pages in `docs/`. A registry and the document site show it first.
- The license and notice files stand at the root too: `LICENSE`, `NOTICE`, `COPYING` and the like.
- `src/` has the code, and `tests/` the tests that go through the exports.
- `docs/` has more pages, when one page is not enough. A small package has no `docs/`.
- `data/` has the files the code reads with `embed`, or uses otherwise.
- `scripts/`, `resources/` and `tools/` have what the authors use beside the code: scripts, other files, and programs.
- A folder is there only when it holds a file.

By convention, a file that the code reads with `embed` goes in `data/`. It is a convention, not a rule: `embed` reads any file inside the package, and its path starts at the package root, as in `embed("data/schema.sql")`. Compile-time code has `embed`.

## Visibility and exports

There are three levels and one keyword.

| Marker | Visible to |
| --- | --- |
| None | The module: every file in the same directory |
| `pub` | Every module in the package |
| `pub`, in a module the manifest exports | Other packages |

With `exports = ["billing", "billing.tax"]` in the manifest:

```
// src/billing/totals.sndl
import rounding { round }

pub fn total(i: Invoice): Money =
  i.lines.map(lineTotal).sum.round
// exported: pub, in an exported module

fn lineTotal(l: Line): Money = ...
// module only: no marker

// src/rounding/round.sndl
pub fn round(m: Money): Money = ...
// package only: pub, module not exported
```

From another package:

```
import acme/billing { Invoice, total }
// ok
import acme/billing.rounding { round }
// error: not exported
```

The exported surface of a package is what its main module makes public, with the full signatures.

```
billing
  data Invoice =
    (id: InvoiceId, lines: List<Line>)
  opaque data InvoiceId
  fn total(i: Invoice): Money
  fn find(id: InvoiceId): Invoice
      | missing
      | fail: DbError
      needs Db
billing.tax
  fn rate(c: Country): Rate
```

## Imports

The forms of `import`, groups, the rule for dot calls, and wildcards with preludes are in the reference, under Modules and imports.

## Test files

```
// src/billing/totals.sndl
pub fn total(i: Invoice): Money = ...

test "total of no lines is zero" {
  assert total(invoice([])) == 0
}

// src/billing/totals.test.sndl
test "lineTotal multiplies" {
  assert lineTotal(line(2, 500)) == 1000
}

// src/billing/fixtures.test.sndl
@fixture
fn tempDb(): Db = ...

// tests/checkout.sndl
import billing { total, find }

@uses(staging)
test "checkout" { ... }
```

- A unit test sits beside the code it tests, or in a `name.test.sndl` file in the same directory. Both are part of the module and see its private code.
- By convention, a few short tests stay inline and a longer suite moves to the `.test.sndl` file.
- `.test.sndl` files are compiled only in test builds. Helpers and fixtures placed there never reach a release binary.
- A file under `tests/` is a module of its own. It may import any module of the package, and not only the exported ones. It imports a library by its full name, as `import acme/geo`.
- A command on a folder with a copy of a package of `std/` checks, builds and tests that copy. The other packages of `std/` still come from the toolchain.
- `bench/` works the same way for benchmarks.

## Manifest

[The manifest](04-manifest.md) lists every section and key. This section shows the main ones and what they mean.

```
[package]
name    = "acme/billing"
version = "1.4.0"
kind    = "library"
exports = ["billing", "billing.tax"]

[dependencies]
"acme/yaml" = "1.0"
"acme/http" = { version = "2.1",
                allow = ["Net"] }
"dbkit/sqlite" = {
  version = "0.9",
  allow = ["Fs"],
  grant = ["native", "unsafe"] }

[dev-dependencies]
"acme/testkit" = "1.2"
```

- A package is named by its group and its name. The groups in these examples are made up.
- `version` is a version of [Semantic Versioning](https://semver.org), declared by the author and checked by the compiler. If the exported surface changed incompatibly and only the patch number was raised, the build fails.
- A dependency in the same repository is named by its folder, as `"acme/money" = { path = "../money" }`. The tool builds it from its source.
- `allow` caps the effects a dependency may use. If `yaml` starts needing `Net` in an update, the build fails. With no `allow`, a dependency may use no effect: a package that does I/O needs the line. The toolchain lists the effects that need no line. Today that is `Log`: a dependency logs with no line. A `debugPrint` in a dependency counts as `Console`.
- `grant` permits a dependency to link native code or use `unsafe`.
- A dependency may come from a git repository, at a tag or a commit: `{ git = "https://example.org/csv", tag = "v1.2.0" }`.
- Or from the file of an archive: `{ url = "../dist/acme.csv-1.2.0.sndlib" }`.
- A lockfile pins exact versions and content hashes. A workspace file groups several packages in one repository under one lockfile, and may give them one version and one license.
- Build variables and native libraries are further manifest sections, described under Builds.
- A `[preludes]` section lists, for a module, the names another package gets from `import m { * }`. It is described in the reference under Modules and imports.

**The describing keys,** such as `description` and `license`, say what a package is, for the registry, the document site and `sndl audit`. The compiler reads none of them. [The manifest](04-manifest.md) lists them.

**Default imports** are listed in the manifest and apply to every file of the package, in the way global usings do in C#. [The manifest](04-manifest.md) has the rule.

```
[imports]
all   = ["std/log",
         "billing.money { Money, Currency }"]
tests = ["std/test { * }"]
```

- `all` applies to every source file. `tests` applies to `.test.sndl` files and to the `tests/` directory.
- The entries use the same forms as an `import` line, and wildcards follow the same rule.
- A file's own imports and definitions take precedence.
- Default imports affect only the package that declares them, never the packages that depend on it.
- The implicit import of the core library is not a special case. It is a default import that the distribution file supplies.
- An import that is not written in the file is harder to trace, so the tooling shows each file's effective imports and the list is best kept short.

**Grants** permit a dependency to step outside what the compiler can check. Each is separate, and none implies another.

| Grant | Permits |
| --- | --- |
| `native` | Linking a native library declared under `[native]` and calling it through `extern`, and giving a function to C with `export "C"` |
| `unsafe` | Raw pointers and unchecked operations |
| `builtin` | Declaring with `@builtin` outside `core` and the runtime: binding what the compiler supplies |
| `asm` | A function of an `extern` whose body is in assembly, and a block of assembly in a function |

```
[dependencies]
"dbkit/sqlite" = {
  version = "0.9",
  grant = ["native", "unsafe"] }
"acme/fastmath" = {
  version = "2.0",
  grant = ["unsafe", "asm"] }
```

- The compiler finds the uses in the code: `native` is a function of C in an `extern` or an `export "C"`, `asm` a function of an `extern` whose body is an `asm(...)` or a block `unsafe asm(...)`, `unsafe` the prefix `unsafe` and `builtin` the mark `@builtin`. A package's own code needs no grant: whoever depends on it gives one.
- A wrapper around a C library and a package that contains assembly are different risks, and the manifest shows which one a dependency is.
- `export "C"` needs `native` because its name counts for the whole program: it takes the place of a function of that name in each C library.
- No package is trusted because of its name. The core library and the runtime declare their grants in their own manifests, like any other package. The distribution file approves them in advance, as described under Distributions.
- Grants are visible through the whole dependency tree. The application's lockfile records every package and grant, and a new one anywhere in the tree fails the build until it is approved.
- A call of a function in assembly stands behind `unsafe`, so a package that calls its own needs that grant too.

**Package kinds**

| Kind | Produces | Used by |
| --- | --- | --- |
| `library` | The sequent form, with effects and generics intact | Other packages in this language |
| `app` | An executable whose `main` provides every effect | End users |
| `native` | A C library's built files for each target, with its license and data, and no Sendurel code | Packages that bind the library |
| `c-library` | A shared or static library exposing only `export "C"` functions | Any language, through the C ABI |
| `test` | Nothing: it holds tests, benchmarks and helpers for them | The tests of other packages |

The tool builds `library`, `app`, `native` and `test`. The kind `c-library` is planned, with the app kinds `window` and `service` below. [The roadmap](../roadmap.md) says when.

A `library` is compiled to machine code by the consumer for its own target. Generics, inference and static dispatch of providers all need the function bodies. Compile-time code has no effects, so compiling a dependency cannot touch the machine it is built on. The forms are described under Published form.

A `c-library` crosses the boundary described under FFI. It builds a shared or static library and a C header that the compiler writes. Each of its rules follows from what C cannot know:

- Only `export "C"` functions are visible.
- Only C's types cross: numbers, pointers, and `data` with C's layout.
- No exit crosses. An exported function declares none, and an exit left unhandled inside it is a compile error.
- No effect crosses. An exported function has no `needs`, and installs the providers its body uses.
- A `bug` ends the process, unless the function catches it and gives a code.
- A value of Sendurel goes out as a handle that holds one reference, and the library exports the function that releases it.
- The runtime starts at the first call and stays. The library cannot be unloaded.
- C may call from any thread. The call runs as a task on the caller's thread.
- It uses the host's C library, for threads and memory.

Each such library carries a whole runtime, and two of them in one process know nothing of each other.

A `test` package holds tests that belong to no single library, and helpers that several packages' tests share.

```
[package]
name    = "acme/checks"
version = "0.1.0"
kind    = "test"
exports = ["checks"]
```

- Helpers are in `src/`, tests in `tests/`, benchmarks in `bench/`. `src/` may use `std/test` and hold test blocks.
- `sndl build` checks it and makes nothing. `sndl test` runs it.
- Another package may use its exports in its tests only, through `[dev-dependencies]`.
- It cannot be published. Helpers meant for everyone are a `library`.

**App interface.** An `app` declares whether it runs in a terminal, as a windowed program or as a background service. The tool builds `console` alone, and refuses the others, under `[app]` and under `[app.TARGET]`.

```
[package]
kind = "app"

[app]
# console, window or service
interface = "window"

[app.linux]
interface = "console"
```

- `console` is the default. The program is attached to a terminal, and a `Console` provider for standard input, output and error is given.
- `window` links the Windows GUI subsystem, so no console window opens, and produces an app bundle on macOS. On targets with no such distinction the binary is the same.
- A `window` app has no `Console` provider. Code that prints does not compile unless the app supplies one, for example a provider that writes to a log file.
- The setting can differ per target, as the `[app.linux]` section shows.

**Files beside the program.** The key `files` names files that the build copies, for a program to read at run time. An app lists its own under `[app]`, and a library under `[library]`.

```
[app]
files = [
  "settings.toml",
  { from = "assets/levels", to = "levels" },
  { from = "assets/sounds", to = "data/snd" },
]
```

```
out/bin/
  paint
  settings.toml
  levels/
  data/snd/
```

- **An entry is a path, or a pair of `from` and `to`.** `from` is a file or a folder of the package. `to` is its path beside the program, with its name. A path alone is both: the file keeps its path from the root of the package.
- **A folder is copied whole,** with all that is under it.
- **`from` may be a pattern,** with `*`, `?` and `**`. `*` is any run of characters in one name, `?` is one character, and `**` as a whole name is any number of names. Each file it finds keeps its path from the fixed start of the pattern, and `to` is then a folder. A name that starts with a dot is found only where the pattern writes the dot.

```
files = [
  { from = "assets/**/*.png", to = "img" },
]
# assets/ui/ok.png lands at img/ui/ok.png
```

- **An app's files land beside the program,** in the folder of the program itself, with no folder between. So the program, and a C library it calls, find the structure they expect.
- **`filesDir()` of `std/os` gives that folder.** The folder a program is started in is another one. A program that opens `levels/1.txt` by a bare path must be started in its folder, or join the path with `filesDir()`.

```
let levels = filesDir().join("levels")
```

- **The files are read with `Fs`,** as any file. A missing one is the program's to handle.
- **The build copies what is absent or has changed.** It remembers the source of each file it copied, with its date and size, and copies again when one of them is another. So a build after a change of one file is quick.
- **A file that the build did not copy is not its own.** One that is already beside the program stays unless its source is newer, and the build never removes it.
- **A file that left the list is removed** from beside the program, with a folder that it leaves empty. A source is never removed: a program built into the root of its package leaves the files where they are.
- **Two programs in one folder share a file** that comes from one source. It goes when neither lists it.
- **A pattern does not look into `out/`** of the package, nor into the folder of the program, so a build does not find its own copies.
- **`embed` or `files`?** `embed` for what is small and the program cannot run without. `files` for what is large, what a user may change, or what a C library opens by its path.

What stops a build:

- a `from` that is not there, that is a link, or that goes through a link;
- a place that is a link, or that lies behind a link;
- a file with a tab or a line break in its name;
- an entry whose source is the place of another entry;
- two programs in one folder with two files for one place;
- two files with one place;
- a place that is the program's own file, its notices, or a shared library that the build puts there;
- a place that is a folder for another file.

A pattern that finds no file is a warning.

**A library's files.** A library lists the files it reads at run time under `[library]`. The app that uses the library says where they land.

```
# the library acme/fonts
[library]
files = ["data/names.txt"]
```

```
# the app
[app]
files = [
  { package = "acme/fonts", to = "fonts" },
]
```

```
out/bin/
  paint
  fonts/data/names.txt
```

- **Nothing of a library is copied until the app names a folder.** A build stops at a library with files and no entry, and prints the entry to add. This holds for every library in the program, also one that the app does not name under `[dependencies]`.
- **`to = "."` puts them beside the program itself.** Their places must not clash with those of another package.
- **`skip = true` leaves them out.** The library then finds no folder, and says so or goes on without.
- **The library asks for its folder by its own name.** The program knows where the app put the files, so the library reads them whoever uses it. The call takes `io`, with `NotFound`, in a program that left them out.

```
// src/fonts/names.sndl
let dir = filesDir("acme/fonts")
let names = fs.readText(
  dir.join("data/names.txt"))
```

- **`sndl test` needs no entry.** The tests of a library, and of any package that is no app, get the files of each library under `files/` and its name, beside the runner. The tests of an app get them where the app says.
- **`sndl pack` takes them along.** The files are in the archive of a published library.

**The entry point** of an app is the function named `main` in the root module of its package. It is found by its name, and no annotation marks it.

`main` has two optional parts: the arguments as a parameter, and an exit code as its result.

```
fn main()
fn main(): U8
fn main(): U32
fn main(args: List<Str>)
fn main(args: List<Str>): U8
fn main(args: List<Str>): U32
```

- These are shapes of one function, not overloads. A package has one `main`.
- `main` has only its primary exit. It handles every named exit of what it calls, so nothing but a value or a `bug` can leave it.
- A `main` that returns nothing ends the program with code 0. A returned value is the exit code.
- `U8` is the portable exit code, 0 to 255, and the recommended one. Every system passes it whole.
- `U32` is the wider code that Windows passes on, for a program that needs one. On a system that keeps only 8 bits, as Linux and macOS do, a code above 255 is a `bug`, so a failing code never reads as success.
- A `bug` that reaches the top ends the program with code 101, after its trace is written. Rust uses the same number for a panic. It lies in the range that programs are free to use, clear of the codes shells give a meaning to.
- An interrupt from the keyboard cancels the main task, so cleanups run before the program ends with code 130. A terminate signal does the same with code 143. [Cancellation](../spec/26-cancellation.md) has the rule.
- When some of what the program printed could not be written, as on a full disk, and no writer told the program so, it says so on standard error at its end: `the output was not written: No space left on device`. A program that would have ended with code 0, or with a code that `main` returned, then ends with code 1. A code from a `bug`, `quit` or an interrupt stays.
- With the parameter and the result, a test can call `main` like any function and assert on what it returns.
- A package that needs another entry point names it in the manifest, with `entry` under `[app]`. Not in version 0.1: a build refuses the key, as [The manifest](04-manifest.md) says.

```
[app]
entry = "tools.migrate.main"
```

```
fn main(args: List<Str>): U8 =
  let name = args.first orelse return 2
  print("Hello, {name}!")
  0
```

**What an app is given.** `main` must provide every effect, but some providers come with the program and need no `with` line. They are default providers, which Effects and providers describes: `main` gets every default, and a `with` replaces one for its block.

- Every app is given `Env`, for its arguments, its name and the environment variables.
- Every app is given `Host` of `std/os`, for facts about the machine and the limits it runs under.
- A `console` app is also given `Console`.
- No app is given `Fs` or `Process`. An app that reads files or runs programs installs them with `with` in `main`, so the first lines of `main` say what the program can touch. The host's providers are the values `fs.hostFs` and `os.hostProcess`. The pages of `std/fs` and `std/os` show the lines.
- A program of one file is a `console` app. It gets the providers a console app gets: `Console`, `Env` and the other defaults. [Program files](08-program-files.md) says what else is different for it.

```
import std/os { Env }

fn main() =
  let name = args().first orelse "world"
  print("{programName()}: hello, {name}!")
```

- `env`, `args`, `programName` and `programFile` are operations of `Env`, so importing `Env` brings them in.
- `args()` and the parameter of `main` hold the same list. Neither includes the name of the program.
- `programName()` gives the name the program was started under. Some programs act on it, as BusyBox does when one binary serves many commands.
- `programFile()` gives the path of the file the program was read from. The README of `std/os` has the rest of `Env`.
- `print` is basic for now: it writes a value and a line break to standard output, and a text is written as it is, with no quotes. It uses the plain form of `Show`, and a text inside a list or a record is quoted, as Givens describes. Formatting, standard error and reading input need designing. The core library page has a proposal for `Console` in three layers.

For later: the entry point of the binary itself can be a wrapper that the compiler generates, as many languages do. The wrapper would install the providers an app is given, call `main`, and turn its result or a `bug` into the exit code. Its name would contain `$`, like every generated name.

**Services.** Planned, not in version 0.1. A `service` app runs under the operating system's service manager: the Service Control Manager on Windows, systemd on Linux, launchd on macOS.

```
[app]
interface   = "service"
stopTimeout = "30s"

[app.service]
name        = "acme/billing"
description = "Billing API"
restart     = "on-failure"
```

```
fn main() =
  let url = env("DB") orelse "local"
  use pool = Postgres.pool(url)
  with Db  = pool
  ready()
  serve(8080, routes)
```

- **Stopping is cancellation.** A stop request cancels `main`. Scopes cancel their tasks and every `use` cleanup runs, so the pool above closes after the open connections finish. If that takes longer than `stopTimeout`, the process is ended.
- A console app handles Ctrl+C and termination signals the same way.
- `ready()` tells the service manager that startup is complete, so dependent services wait until then.
- There is no `Console` provider. The `Log` provider a service is given writes to the platform log: the Event Log, the journal or the unified log.
- Started from a terminal instead of the service manager, the same binary runs in the foreground and logs to standard error, which keeps local debugging simple.
- The build tool generates the registration from `[app.service]`: a systemd unit, a launchd property list or a Windows service entry.

Reload and pause requests are not designed yet.

## Published form

A published package is one archive, a file with the ending `.sndlib`. `sndl pack` writes it, and a line with `url` uses it. The archive holds the source of the package, and it is the same for every target. The binary sequent form in an archive is planned.

```
acme.billing-1.4.0.sndlib
  SNDLIB              sndlib 1
  LICENSE
  README.md
  docs/rounding.md
  package.toml
  src/billing/invoice.sndl
```

- The file is named after the group, the name and the version of the package.
- It is a zip archive, so any tool for zip files shows what is in it. The first entry is `SNDLIB`, not compressed. It holds the word `sndlib` and the number of the format, now 1.
- The other files follow in the order of their names, with a fixed time. The same files give the same bytes.
- In it are the manifest, the readme, the license and notice files, `src/`, `docs/`, what `[library] files` has a build copy, and what `[publish] files` names. Files of tests, `tests/`, `bench/` and files whose name begins with a dot are left out.
- The manifest is written anew. It has no comments and no `[dev-dependencies]` or `[include-dependencies]`, a version or a license of the workspace is written out, and a line with a `path` and a `version` keeps the version alone.
- The source that an `include` gives is beside the file it stands in: `src/billing/schema.included.sndl` for `src/billing/schema.sndl`. A program reads it and does not run the block. A block for another system is run too. No build compares the two again, so the code that runs is the one in `schema.included.sndl`.
- A program names a source file of the package as `acme.billing-1.4.0/src/billing/invoice.sndl`, in a trace too, wherever the cache is.

**What `pack` refuses:**

- a package that does not check, or does not check from the files of the archive alone
- a kind other than `library` and `native`, and a `native` package that holds its library
- a manifest with no `description` or no `license`
- a dependency with a `path` and no `version`, or with a `url`
- a file whose `SPDX-License-Identifier` line names a license that `license` does not
- a file that the code embeds and `[publish] files` does not name
- a symbolic link, and two paths that differ in case alone

**What a build refuses.** An archive is not trusted. The tool unpacks one only when every path in it is a plain path of the package: no `..`, no absolute path, no link, no name twice. Nothing in an archive is run.

**The notices of a program.** `sndl build` writes `<program>.notices.txt` beside a program that owes a notice.

```
$ sndl build
build: out/bin/billing
build: out/bin/billing.notices.txt
```

- It holds the texts a program with third-party code must carry: the C library's, as musl's for a self-contained Linux program, the `NOTICE` of each package with code in the program, and the license and notice of each bundled `native` package.
- Each part names its package and version.
- The license of Sendurel's own code is not in it. Its LLVM exception frees a compiled program of it.
- A package counts as a whole: its `NOTICE` is in when any of its code is linked.
- A `system` library owes nothing, and neither does a program with no third-party code. Then no file is written.
- The name is the program's whole name, so `app.exe` has `app.exe.notices.txt`.
- `sndl package` puts the file in the app's archive.

## What a program says of itself

**The list inside a program.** `sndl build` puts a list of its packages into every program. `sndl audit <program>` prints it.

```
format = 1
tool = "0.2.0"
target = "linux-x64-musl"
effects = ["Console", "Net"]
grants = ["native"]

[[package]]
name = "acme/http"
version = "2.1.0"
hash = "blake3:97ec0992[...]"
effects = ["Net"]

[[package]]
name = "ext/libz"
version = "1.3.1"
grants = ["native"]
link = "static"
```

The text is TOML.

| Key | Says |
| --- | --- |
| `format` | The number of this form, 1 |
| `tool` | The version of the toolchain, which is that of `std` and the runtime |
| `target` | The target of the build |
| `effects` | The effects of the host that the program may use |
| `grants` | The grants that the program has |

Each `[[package]]` is a package with code in the program, or a native package whose library the program links. The program's own package is among them.

| Key | Says |
| --- | --- |
| `name`, `version` | The package |
| `hash` | What the lockfile pins, for a package from an archive or a repository |
| `effects` | The effects that the lines of the manifests allow it |
| `grants` | The grants that the lines give it |
| `link` | For a native package: `static`, `shared` or `system` |

- **`effects` at the top** are those that `main` needs, those whose provider of the host the program's own code makes, and those that a line allows a package. It is a bound: the program uses no effect of the host outside it.
- The program's code makes a provider when it names one, as `fs.hostFs` or `net.outgoing`, or a function of a package that reaches one. A word of the code that is such a name counts, so the list may hold an effect that the program never uses.
- **`effects` of a package** are what its line allows, not what its code uses. In a workspace the lines of every member count.
- The packages of `std` and the runtime are not listed one by one. `tool` gives their version.
- A key with an empty list is left out of a package.
- The same source gives the same bytes: the list holds no time and no path of the machine.
- No key of a manifest leaves the list out. A runner of tests, which is not given away, has none.
- The list is in a section of its own that the system loads with the program, so `strip` leaves it:

```
.sndl.packages           Linux
.sndlpkg                 Windows
__TEXT,__sndl_packages   macOS
```

**The bill of materials.** `sndl audit --spdx` writes the packages of a project as an SPDX 2.3 document in JSON, which scanners of licenses and of known vulnerabilities read.

```
$ sndl audit --spdx -o billing.spdx.json
audit: billing.spdx.json
```

- It has each package of the program: its name, version and license, where the lockfile says it comes from, and the hash of its archive.
- An address is written without its user name, its password and what follows a `?`, since the document is given away. An address of this machine, as a path or `file://`, is `NOASSERTION`. The packages of `std` and the runtime are in it one by one, and so is musl for a self-contained Linux program.
- A native package is tied to each package that uses it by `STATIC_LINK` or `DYNAMIC_LINK`, and every other one by `DEPENDS_ON`.
- It comes from the lockfile and the manifests. A license that is no SPDX expression is written `NOASSERTION`, with the manifest's words as a comment. A name of the project's own, as `LicenseRef-Acme`, is listed with the packages that name it.
- `spdx = true` under `[build]` makes a release build write it beside each program, as `<program>.spdx.json`.
- The time in it is that of the build. The variable `SOURCE_DATE_EPOCH`, in seconds since 1970, sets it, and then the same packages give the same file.

**Allowed licenses.** `[licenses]` in the manifest of a program lists the licenses that a package of the program may have. `sndl build` and `sndl check` stop at a package with another license, or with none.

```
[licenses]
allow = ["MIT", "BSD-3-Clause",
  "Apache-2.0"]
"acme/yaml" = "checked"
```

```
package.toml: the package `acme/png` has
the license `GPL-3.0-only`, and `allow` of
[licenses] has not "GPL-3.0-only"; add it
to `allow`, or write the line
`"acme/png" = "checked"` under [licenses]
once you looked at it
```

- A license is an SPDX expression. `A OR B` passes when one side is allowed, and `A AND B` when both are. `AND` binds closer than `OR`, and parentheses group.
- `A WITH X` passes when the list has `A WITH X` or `A` alone, since an exception only permits more. `A+` passes when the list has `A+` or `A`.
- A license that is no SPDX expression stops the build, as one outside the list does.
- A line `"group/name" = "checked"` lets one package through, whatever its manifest says. `sndl audit` marks it.
- The packages of the toolchain count as any other: `std`, the runtime and the extended packages. Those of one license give one message.
- The program's own package is not asked.
- Without `[licenses]` nothing is checked.
- **The check trusts the manifests.** It reads what `license` says in each one, and no file of a package. [The promises](07-promises-and-trust.md) say so too.

**Native libraries with a stable binary interface are not supported** as a general form. They would freeze data layout, force generics into pre-built copies or runtime dictionaries, turn providers into indirect calls, and remove inlining across packages. Their code could not be checked for effects. The case that needs a native binary uses a narrow interface instead: `c-library`.
