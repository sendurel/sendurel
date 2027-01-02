# The Sendurel book

The documents of Sendurel, in the order a reader needs them: a first program, the language, the toolchain, the libraries, and how the compiler works inside.

Every page says what is true of this version. The syntax may still change before 1.0.

## 1. Start here

| Page | What it has |
| --- | --- |
| [Overview](overview.md) | What the language is, its goals, and the four mechanisms it is built on |
| [Getting started](getting-started.md) | Install, a first program, a test, a second package |
| [Guide](guide.md) | Packages from git, the extended packages, a release build, threads, files, C libraries, every command |
| [Confusing messages, explained](messages.md) | The messages of the checker that are hard to follow, each with a program that gets it and the repair |
| [Fast code with much state](fast-state.md) | Which form of a program with large tables and many counters is fast, and how to find a slow line |
| [Release notes of 0.1](release-notes/0.1.md) | The main features of the first version, and what it does not have yet |

## 2. The language

The reference, one topic per page. It is read in order, and each chapter groups related pages. [The syntax sheet](syntax-sheet.md) has one example of each construct, on one page.

**Source text**

- [Source text](spec/01-source-text.md)
- [Comments](spec/02-comments.md)
- [Literals](spec/03-literals.md)

**Values and types**

- [Primitive and built-in types](spec/04-primitive-types.md)
- [Text and bytes](spec/05-text-and-bytes.md)
- [Data and codata](spec/06-data-and-codata.md), the first core mechanism
- [Values and updates](spec/07-values-and-updates.md)
- [Data formats](spec/08-data-formats.md)

**Expressions and control flow**

- [Blocks and control flow](spec/09-blocks-and-control-flow.md)
- [Patterns](spec/10-patterns.md)
- [Operators](spec/11-operators.md)

**Functions and exits**

- [Functions and exits](spec/12-functions-and-exits.md), the second core mechanism
- [Railway-oriented style](spec/13-railway-style.md)
- [Bugs and assertions](spec/14-bugs-and-assertions.md)
- [Calling functions](spec/15-calling-functions.md)
- [Function values and blocks](spec/16-function-values.md)

**Effects and givens**

- [Effects and providers](spec/17-effects-and-providers.md), the third core mechanism
- [Handlers and generators](spec/18-handlers-and-generators.md)
- [Saved continuations](spec/19-saved-continuations.md)
- [Givens](spec/20-givens.md)

**Ownership and state**

- [Resources](spec/21-resources.md), the fourth core mechanism
- [State and borrowing](spec/22-state-and-borrowing.md)
- [Objects: codata and self](spec/23-objects.md)
- [Memory model](spec/24-memory-model.md)

**Concurrency and search**

- [Concurrency](spec/25-concurrency.md)
- [Cancellation](spec/26-cancellation.md)
- [Search and logic](spec/27-search-and-logic.md)

**Modules**

- [Modules and imports](spec/28-modules-and-imports.md)
- [Opaque types and views](spec/29-opaque-types-and-views.md)

**The edges**

- [Compile-time programming](spec/30-compile-time.md)
- [FFI and unsafe code](spec/31-ffi-and-unsafe.md)
- [API evolution](spec/32-api-evolution.md)
- [Diagnostics](spec/33-diagnostics.md)

**Putting it together**

- [Domain-specific languages](spec/34-domain-specific-languages.md)
- [Graphs: a worked example](spec/35-graphs.md)
- [GUI workloads](spec/36-gui-workloads.md)
- [Covered by libraries](spec/37-covered-by-libraries.md)

**The grammar**

- [Grammar](spec/38-grammar.md): the whole syntax in one place

## 3. The toolchain

What surrounds the language: the tool, packages, tests and builds.

| Page | What it has |
| --- | --- |
| [Language, runtime and standard library](toolchain/01-levels-and-distributions.md) | The levels of the toolchain, versions and package groups |
| [Tooling](toolchain/02-tooling.md) | The `sndl` tool, its commands and its settings |
| [Packages and project layout](toolchain/03-packages.md) | A package's folders, what it exports, what it may use |
| [The manifest](toolchain/04-manifest.md) | Every key of `package.toml`, the workspace and the lockfile |
| [Testing](toolchain/05-testing.md) | Test blocks, mocks, cases, fixtures, property tests, approved results |
| [Builds, targets and native libraries](toolchain/06-builds-and-targets.md) | The seven targets, debug and release, linking C libraries |
| [What the compiler promises and trusts](toolchain/07-promises-and-trust.md) | The promises of a build, what they rest on, the known holes |
| [Program files](toolchain/08-program-files.md) | A program of one file: its manifest, its lockfile, `#!` |
| [The built libraries of native packages](toolchain/09-built-libraries.md) | Where the library of a native package of ours is built, kept and fetched |
| [Documentation](toolchain/10-documentation.md) | `sndl doc`: the pages of a package, the model of its declarations, the check of links and examples |
| [Editors](toolchain/11-editors.md) | The language server `sndl lsp`: what it does, its settings, and how to set it up in Neovim, Helix and Sublime Text |

## 4. The libraries

[The libraries](libraries.md) lists every package of the standard library and of the extended packages, each with a link to its own pages. Those pages live in the package's folder, beside its source.

## 5. Inside the compiler

How source becomes a program. A user of the language does not need these pages. A reader of the compiler's source does.

| Page | What it has |
| --- | --- |
| [Compilation model](internals/01-compilation-model.md) | The path from source to machine code, and what is cached |
| [Core](internals/02-core.md) | The upper level of the intermediate code |
| [The sequent form](internals/03-sequent-form.md) | The lower level |
| [The text of the sequent form](internals/04-sequent-text.md) | Its spelling as text, with a grammar |
| [Passes over the sequent form](internals/05-sequent-passes.md) | What each pass rewrites |
| [From the sequent form to machine code](internals/06-native-code.md) | Values, frames, calls, effects and the runtime |
| [The kept compiler](internals/07-kept-compiler.md) | How the compiler is built on a new machine, by an earlier build of itself |

## 6. Releases

- [Release notes of 0.1](release-notes/0.1.md)
- [Roadmap](roadmap.md): what each later version is planned to bring, in short
- [History of language versions](language-history.md): what each version added to the language, feature by feature

## 7. Appendix

- [Known gaps](known-gaps.md): what the compiler is known to get wrong
- [Background](background.md): the calculi and logics behind the design
- [Related work](related-work.md): languages and papers with shared ideas
- [The name](names.md)
- [Skill for models](skill/SKILL.md): teaches an AI model to write Sendurel
