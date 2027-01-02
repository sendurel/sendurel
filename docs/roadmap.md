# Roadmap

What each version after 0.1 is planned to bring, in short. These are plans and not promises, and they have no dates. [The release notes](release-notes/0.1.md) say what 0.1 has.

| Version | Theme |
| --- | --- |
| 0.1 | The compiler, the library and the tool, for console programs on seven targets. For invited testers |
| 0.2 | Published packages and the registry, documentation, editor tools, the network, quoted code, a faster compiler. The public release |
| 1.0 | The promise of compatibility |

## 0.2

The public release. Many of these build on each other, so they come as one version. An item that proves too hard, or matters less than it seemed, can move to a later one.

Built already, and on `main`:

- **The language:** slices that read or store, borrows through calls and as results, five number interfaces in core, a value handed to a task, a channel that carries a unique value, a type that must be finished, background services, foreign code, inline `asm` as whole functions and as blocks with operands, vectors of 16 bytes, compile-time code that adds a file of source, and quoted code that a library reads (`Code<F>` with `std/code`).
- **The compiler:** a check for each module, machine code on several threads, `@specialize` with the generic functions of core, a chain of `map` and `filter` as one loop, small records of numbers held in line, and a `match` over numbers as a table.
- **Packages and the tool:** single-file programs, published packages as archives with their source, native packages that carry a library, every version of Semantic Versioning in a manifest, `sndl remove`, `--json`, the additions to `sndl test`, and `@matrix` for tests.
- **The library:** sockets, DNS and HTTP/1.1 for client and server, `ext/sqlite3`, more of `std/crypto`, Zstandard, watching a directory, locks on files, and the functions that the reviews of each package found missing.

Still to come:

- **Packages:** the registry as an index, with `publish`, `update` for dependencies, and a least age for a new version. Every program holds the list of its packages, and a project can name the licenses it allows.
- **Repairs:** each gap of [Known gaps](known-gaps.md) that names no version.
- **Documentation:** `sndl doc`, and a check that compares the public signatures of two releases, with types that a package marks as open.
- **Editors:** a language server, and lines and frames for native debuggers.
- **The language:** one handler over a set of effects, templates whose fixed parts are checked at compile time, and the rest of inline `asm` and of the vector types.
- **The network:** TLS 1.3 with https by default, HTTP/2, WebSocket and cookies.
- **The library:** record and replay of an effect's calls in tests, with the record kept in a file; fonts; a graph that owns its nodes, and signals; session types; linear programs; `Matrix<T>` and 3D math.
- **Speed:** a checker and a test runner on several threads, fewer counts of values, and the loops of the library nearer to plain C.
- **The interpreter:** core is loaded in checked form and no longer read from its text, so a program starts sooner.

## Before 1.0

Wanted before 1.0, with no version chosen: the binary form in a published package, arenas, a database interface, quoted code that compile-time code makes, and the site with several versions. Also the programs of other kinds, `service`, `desktop` and `c-library`; packages for one operating system; a sandbox from the effects of `main`; a toolchain manager; `bench` and fuzz tests; a debugger that shows values; a resolver of our own for DNS; and a `.pdb` for Windows programs.

Two more build on each other. First a faster interpreter, which turns a program into compact code when it loads it. Then a scripting host: a program loads scripts written in Sendurel, checks them against an interface of its own, and runs them with the effects it provides and limits of steps and memory.

## 1.0

Until 1.0 nothing is promised against breaking changes. From 1.0 on, versions are semantic, and the reference is a specification.
