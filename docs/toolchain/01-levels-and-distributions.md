# Language, runtime and standard library

The system has three levels. Each one holds only what the level below it cannot provide.

| Level | What it is | How code reaches it |
| --- | --- | --- |
| Language | The syntax, the type checker and the list of intrinsics | Keywords and built-in forms |
| Runtime | Native support code linked into every executable | Never directly; the compiler and core call it |
| Standard library | The package `std/core` and the standard packages, released with the toolchain | `core` is imported into every file implicitly. Every other package needs an explicit `import` |

The standard library is called stdlib for short. Its packages are in the group `std`, so `json` is imported as `std/json`. The tables below give each name without the group. Third-party packages sit above it and come from the registry.

The core library is part of the standard library, not a level of its own. It is the one package that every file imports without writing it, and the one that needs no operating system.

**What decides the level**

- Language: only what a library cannot express, because the type checker or the compiler has to know about it.
- Runtime: only what needs native support while the program runs.
- Standard library: what a library can express and most programs of some kind need.
- Within it, `core` holds what nearly every file uses and what needs no operating system. Core works in compile-time code and on a target with no operating system.
- A standard package holds anything tied to an operating system or to one domain.
- Core is kept small. When in doubt, a declaration goes into a standard package. Core is split into modules, and the default imports bring in the prelude of each.

## Language

- Declarations: `data`, `codata`, `effect`, `fn`, `given`, `alias`, `annotation`, `test`, `derive`.
- The type system: primitives, generics, values in types, exits, effects, uniqueness and resources, and `keep` types for functions that are stored.
- Control: `if`, `match`, `for`, `while`, `loop`, `handle`, `par`, `race`, `select`, `scope`, `supervise`, `defer`, `return`, `exit`, `break`, `continue`, `become`.
- Compile time: `comptime`, `shape`, `Code`, `embed`, `callSite`.
- The fixed operator set and the list of intrinsics.

## Runtime

- Program startup and the system-call layer.
- The scheduler: tasks, timers and readiness of input and output.
- Memory: the allocator and reference counting.
- Continuations: capture, resume and abort.
- Exit traces and the handling of `bug`.
- Software implementations of intrinsics the processor lacks, such as `Decimal` arithmetic.

The runtime has no public interface. Programs use it through core.

## Standard library

### The core library

| Area | Contents |
| --- | --- |
| Numbers | Operator givens for the primitive types, conversions, `Decimal` |
| Text | `Str`, `Char`, `Bytes`, formatting |
| Collections | `List`, `Map`, `Set`, `Array`, `Range`, slices, and functions such as `map`, `filter`, `sortBy` |
| Outcomes | `Option`, `Result`, `capture` |
| Common interfaces | `Eq`, `Ord`, `Hash`, `Show`, `Codec` |
| Iteration | `Yield`, `toList` |
| Control helpers | `timeout`, `shield`, `lazy`, `assert` |
| Concurrency | `spawn`, `Shared`, `Weak`, `Duration` |
| Effect interfaces the language relies on | `Alloc`, `Async`, `Trace`, `Console` |
| Compile time | The data types behind `shape` and `Code`, `Site`, standard annotations such as `@when` and `@obsolete` |

### The standard packages

| Package | Contents |
| --- | --- |
| `archive` | Zip and tar, safe unpacking, an archive as a provider of `Fs` |
| `compress` | Deflate, zlib and gzip, and reading Zstandard, at once and as streams |
| `configuration` | Settings joined from files, the environment and arguments |
| `csv` | Rows of text fields |
| `fs` | Files, directories, links and paths |
| `os` | Processes, the environment, the standard streams |
| `time` | Providers of core's `Clock`, time zones, calendars, formatting |
| `log` | `Log`, sinks, structured fields |
| `json`, `toml`, `xml`, `yaml` | Parsing, writing, codecs |
| `markdown` | Markdown as a tree, as HTML and as Markdown |
| `text` | Regular expressions, grapheme segmentation and other Unicode data, templates, conversions between encodings |
| `search` | The search effect: `choose`, `require`, `search.first`, `search.all` |
| `test` | Mocks, fixtures, property tests |
| `math` | Big integers, rationals, complex numbers, linear algebra |
| `crypto` | Hashes, checksums, authenticated encryption, signatures, key agreement, keys from secrets and passwords, bytes for a key, a type for secrets |
| `io` | Reader and writer interfaces, buffering, in-memory streams |
| `cli` | Command-line arguments, flags, help text, exit codes |
| `encoding` | Base64, hex, URL encoding, numbers as bytes |
| `random` | Seedable random numbers behind an effect; `crypto` keeps the secure generator |
| `collections` | Structures for narrower uses: a priority queue, a flat hash table |
| `sync` | Channels, locks, latches, semaphores, atomic values, `background`, `parMap` |
| `semver` | Versions by Semantic Versioning: reading, order, ranges |
| `service` | Services that stop in order, restarts, `every` |

These are planned, and not there: `net` (sockets, DNS, TLS, HTTP) and `db`. `logic` is a proposal.

- A standard package is an ordinary package. It declares its effects, passes the same `allow` checks, and can be replaced by another package.
- One version covers the language, the `sndl` tool, the runtime and the standard library. They are released together, and a package pins that version in its manifest.
- A package therefore does not list standard packages as dependencies. An `import std/json` is enough.
- A program that never imports `net` contains no networking code.

### What stays out

The standard library holds no application framework. A full user-interface toolkit, a web application framework and an object mapping layer for databases are separate packages, released on their own schedule. The split follows .NET, where the base libraries ship with the SDK and ASP.NET, Entity Framework and WPF are separate.

General pieces that such frameworks build on can live in the standard library.

A package belongs in the standard library only if all of these hold:

- Most programs of some kind need it.
- Its interface can stay compatible for as long as the toolchain's major version.
- There is one obvious design for it, not several competing ones.
- It does not track something that changes fast.

Web frameworks, object mapping layers and user-interface toolkits fail the third test. Once a package is in the standard library it can hardly change, so a new one starts in the extended group.

## Versions and groups

| What | Version | In the manifest |
| --- | --- | --- |
| Toolchain: compiler, tool, runtime and `std` | One number, released together | Pinned once. `std` packages are not declared |
| Compiler libraries: parser, syntax tree, intermediate code | The toolchain's number | Declared by name, with no version |
| Official groups: web, user interface, database, extended | One number for each group | Declared with a version |
| Third-party packages | Each package its own | Declared with a version |
| Language edition | A year or a small number, changed rarely | One optional line, later |

- **Compiler libraries follow the toolchain.** A syntax-tree library at version N describes the language of toolchain N, as the Roslyn packages follow the C# compiler. They are not part of `std`: they are large, and their interface cannot carry the same promise of stability. They form a group of their own. A package that uses one declares it, and the pinned toolchain fixes its version.
- **An official group shares one version.** Every package of a group is released at the same number, so a framework has one version to reason about and no matrix inside it. Each group moves at its own speed and states the oldest toolchain it works with.
- **The extended group** is official, but outside the compatibility promise of `std`. It is the proving ground for packages that may move into `std` later. Go's `golang.org/x` repositories play the same part. `resilience`, `events`, `terminal` and snapshot testing start there.
- **The project's groups** are `std` for core and the other standard packages, `sndl` for the compiler's libraries, the `sndl` tool and the runtime, and `ext` for the extended packages, named to mirror `std`. More may come, as for web or user interface.

```
std/json      a standard package
sndl/syntax   a compiler library
sndl/runtime  what a program links
ext/events    an extended package
```

- **The edition is the version of the language.** It lets syntax change without breaking old packages, because every toolchain keeps compiling the older editions. It is not needed before the first such change.

## Toolchain

The tools: compiler, interpreter, build tool and package manager, formatter and test runner. An interactive prompt, a documentation generator and a language server are planned. The toolchain and the standard library are released together.

## Distributions

Nothing is special because of its name. A distribution is a toolchain together with a runtime, a core library, standard packages and a distribution file. The file says which package plays each role.

```
# distribution file
[roles]
core    = "std/core"
runtime = "runtime"

[imports]
all = ["std/core { * }"]

[approved]
core    = ["unsafe", "builtin", "asm"]
runtime = ["unsafe", "asm", "native"]
os      = ["unsafe"]
```

- The compiler knows roles, not names. The core library is whichever package the file names, and intrinsics are bound by whichever package holds the `builtin` grant.
- The implicit import of the core library is the distribution's default import.
- The core library and the runtime declare their grants in their own manifests. The distribution file approves them in advance so that every application does not have to. An audit still lists them.
- Another distribution can replace any part: a core library for a target with no operating system, a hardened one with no `asm`, or a different runtime. To select one on the command line or in the manifest is planned, and not there: the tool has the one distribution it comes with.

```
sndl build --dist ./embedded.dist
```
