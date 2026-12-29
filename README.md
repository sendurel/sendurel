# Sendurel

Sendurel is an experimental programming language with its compiler, standard library and tool.

It is built on four mechanisms: data and codata, functions with several named exits, effect handlers, and values that are used once when you ask for it. It has no exceptions: a failure is a named, typed exit that stands in the signature.

```
fn parsePort(s: Str): Int
    | notANumber
    | outOfRange: Int =
  let n = s.parseInt orelse exit notANumber
  if n < 1 or n > 65535 then
    exit outOfRange(n)
  n

fn main() =
  let port = parsePort("80800")
    on notANumber => 8080
    on outOfRange(n) =>
      print("{n} is no port")
      8080
  print("listening on {port}")
```

**Status:** an experiment. Version 0.1 is for testers. Every version before 1.0 may break your code. The compiler is written in Sendurel, builds itself, and writes programs for Linux and Windows on x64 and ARM64 and for macOS on ARM64, with no other compiler or linker installed.

The goals are memory safety in almost all cases, performance comparable to Go or to JIT-compiled C#, and modern code security features in every built program. The last two are goals and not where the compiler is today: [the overview](docs/overview.md) says more.

## Where to start

- [Getting started](docs/getting-started.md): install, a first program, a test, a package.
- [Overview](docs/overview.md): the summary, the goals and the four core mechanisms.
- [Release notes of 0.1](docs/release-notes/0.1.md): the main features of the first version, and what it does not have yet.
- [The book](docs/README.md): the contents of all documents. Its parts are [the language](docs/README.md#2-the-language), [the toolchain](docs/README.md#3-the-toolchain), [the libraries](docs/libraries.md) and [the compiler's inside](docs/README.md#5-inside-the-compiler).
- [Syntax sheet](docs/syntax-sheet.md): one example of each construct.
- [What the compiler promises and trusts](docs/toolchain/07-promises-and-trust.md), with the known holes.
- [Roadmap](docs/roadmap.md): what each later version is planned to bring.
- [Skill for models](docs/skill/SKILL.md): teaches an AI model to write Sendurel.
- [Syntax highlighting](editors/sublime/README.md), a preliminary definition in Sublime Text's format.

## Taking part

- [Contributing](CONTRIBUTING.md): how to report a fault, build the compiler and check a change.
- [Security](SECURITY.md): how to report a fault in private.

## What is in the repository

| Folder | Holds |
| --- | --- |
| [docs/](docs/README.md) | The book: getting started, the language, the toolchain, the compiler's inside |
| [std/](std/), [ext/](ext/README.md) | The standard library and the extended packages, one folder per package |
| [compiler/](compiler/) | The libraries of the compiler, one folder each |
| [cli/](cli/README.md) | The `sndl` tool |
| [tests/](tests/) | The test suite of the language |
| [dist/](dist/) | The scripts that make a release |
| [vendor/](vendor/README.md) | musl and compiler-rt, at pinned versions |
| [tools/](tools/) | CI, and the generator of random test programs |

## License

The code is under [Apache 2.0 with the LLVM exception](LICENSE), so a program you build owes no notice for Sendurel's own code in it. The documents are under [CC BY 4.0](LICENSE-docs), and the code examples in them under the code's license. [Third-party notices](THIRD-PARTY-NOTICES) has the texts of the code of others. [The logo and the name](resources/logo/README.md) are the author's, and neither license covers them.
