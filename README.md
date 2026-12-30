# Sendurel

Sendurel is an experimental programming language with its compiler, standard library and tool.

**Status:** an experiment. Version 0.1 is for testers. Every version before 1.0 may break your code.

## What you get

- **A signature that says everything.** A failure is a named, typed exit, and there are no exceptions. A public function lists its exits and the effects it needs.
- **Dependencies without wiring.** Code asks for a clock, a file system or a logger, and a scope provides it. A test puts another one in its place with one line.
- **One mechanism where other languages have several.** Generators, async, dependency injection and search are handlers, written as library code.
- **Safety without a garbage collector.** Data is immutable and shared. A resource is closed on every way out. What two tasks may not share is a compile error, and there are no lifetime annotations.
- **Packages that do only what you allow.** A dependency uses files or the network only when your manifest says so. If an update starts to need more, the build fails.
- **One tool and nothing else to install.** The compiler is written in Sendurel and builds itself. It writes native code and links it, for Linux and Windows on x64 and ARM64 and for macOS on ARM64, each from any of them.

Sendurel leaves out exceptions, null, inheritance, implicit conversions and macros.

## Two examples

A function returns, or leaves through a named exit. The caller answers an exit with `on`, gives one value for all with `orelse`, or passes it on.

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

A function asks for what it needs, here the clock and a way to send mail. A test provides both.

```
import std/test { mock, any }
import std/time { fixed, date }

effect Mail =
  .send(to: Str, text: Str)

data Invoice =
  (id: Int, owner: Str, due: Instant)

pub fn remind(i: Invoice)
    needs Clock, Mail =
  if i.due < now() then
    send(i.owner, "Invoice {i.id} is due")

test "an overdue invoice sends one mail" {
  let mail = mock<Mail>()
  mail.on(.send(any, any)).returns(())
  with Mail = mail.provider
  with Clock = fixed(date("2027-02-01"))

  remind(Invoice(7, "ann@example.com",
                 date("2027-01-15")))

  assert mail.count(.send(any, any)) == 1
}
```

## How it is built

Four mechanisms carry the language, and every other feature is built from them: data and codata, functions with several exits, effects with providers and handlers, and values that are used once when you ask for it. [The overview](docs/overview.md) explains each, and says [what the design costs](docs/overview.md#what-it-costs).

The goals are memory safety in almost all cases, performance comparable to Go or to JIT-compiled C#, and modern code security features in every built program. The last two are goals and not where the compiler is today.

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
