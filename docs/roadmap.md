# Roadmap

What each version after 0.1 is planned to bring, in short. These are plans and not promises, and they have no dates. [The release notes](release-notes/0.1.md) say what 0.1 has.

| Version | Theme |
| --- | --- |
| 0.1 | The compiler, the library and the tool, for console programs on seven targets. For invited testers |
| 0.2 | Published packages and the registry, documentation, editor tools, the network, quoted code, a faster compiler. The public release |
| 1.0 | The promise of compatibility |

## 0.2

The public release. Many of these build on each other, so they come as one version. An item that proves too hard, or matters less than it seemed, can move to a later one.

- **Packages:** published packages as archives with their source, then the registry with `publish` and signatures. Native packages that carry a shared library, `remove` and `update` for dependencies, a toolchain manager.
- **Repairs:** each gap of [Known gaps](known-gaps.md) that names no version.
- **Documentation:** `sndl doc`, a check that compares the public signatures of two releases, and a page that explains the confusing messages of the compiler.
- **Editors:** a language server, debug information for native debuggers, a debugger over the interpreter and then one with values and types, plugins.
- **The language:** a slice lent for reading only, background services, an interface for a number, a channel that carries a unique value, a resource handed to a task, the rest of foreign code, quoted code (`Code<F>`), inline `asm`, vector types, and compile-time code that adds a file of source.
- **The network:** sockets, DNS, HTTP and TLS 1.3. It builds on native packages and on the signatures of `std/crypto`.
- **The library:** watching a directory, Zstandard, fonts, signatures and key agreement in `std/crypto`, record and replay of an effect's calls in tests, and the functions that the reviews of each package found missing.
- **Speed:** a compiler and a test runner on several threads, `for` over a list as a plain loop, small records of numbers held in line, generic code specialized per type, fewer counts of values, and the loops of the library nearer to plain C.
- **Single-file programs:** a file with no `main` and no manifest. Its lines are the body of the program, its declarations stand beside them, and `//:` lines at the top hold what a manifest would say. `sndl file.sndl` runs it.
- **Programs of other kinds:** `service`, `window` and `c-library`. A service builds on background services.
- **The interpreter:** core is stored in checked form, so a program starts without core being parsed and checked again, and small repairs make each line cheaper.
- **A sandbox** from the effects of `main`, Linux first.
- `bench`.

## Before 1.0

Wanted before 1.0, with no version chosen: the binary form in a published package, arenas, a database interface, and the site with several versions.

Two more build on each other. First a faster interpreter, which turns a program into compact code when it loads it. Then a scripting host: a program loads scripts written in Sendurel, checks them against an interface of its own, and runs them with the effects it provides and limits of steps and memory.

## 1.0

Until 1.0 nothing is promised against breaking changes. From 1.0 on, versions are semantic, and the reference is a specification.
