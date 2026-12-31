# Getting started

This page takes you from nothing to a tested program in about fifteen minutes. You need a terminal and a text editor.

## What you get

- `sndl`, one program with the commands `new`, `init`, `check`, `build`, `run`, `eval`, `test`, `fmt`, `add`, `clean`, `config` and `version`.
- The standard library, as source under `std/`.
- A linker and a C library (musl) that the tool uses itself. You install no compiler and no linker.

The proper compiler is inside `sndl`. It checks types, exits, effects, givens and uniqueness, and the programs it builds free their memory. [What it promises and what it trusts](toolchain/07-promises-and-trust.md) says where the limits are.

## Install

Each release has one archive for each target, on the releases page of `sendurel/sendurel`. The archive holds the tool with its linker, the standard library, the extended packages, the runtime and musl. Take the one for your machine:

| Machine | Archive |
| --- | --- |
| Linux on x64 | `sendurel-0.1.0-linux-x64-musl.tar.gz` |
| Linux on arm64 | `sendurel-0.1.0-linux-arm64-musl.tar.gz` |
| Linux on x64, glibc | `sendurel-0.1.0-linux-x64-glibc.tar.gz` |
| Linux on arm64, glibc | `sendurel-0.1.0-linux-arm64-glibc.tar.gz` |
| Mac with an Apple processor | `sendurel-0.1.0-macos-arm64.tar.gz` |
| Windows on x64 | `sendurel-0.1.0-windows-x64.zip` |
| Windows on arm64 | `sendurel-0.1.0-windows-arm64.zip` |

- On Linux, take the musl archive. It runs on every Linux. The glibc one holds the same tool as a glibc program, for glibc 2.34 or newer. Both build programs for either.
- On a Mac, the tool should run from macOS 11 on. It is tested on macOS 26.
- `SHA256SUMS` on the same page has the sum of each archive. Compare it before you unpack.
- The tool finds its library from its own place. There is nothing to set but the path.
- An archive holds one folder, `sendurel-0.1.0`. To remove Sendurel, delete it and the cache. [Where things are](guide.md#where-things-are) has the cache's folder on each system.

### Linux

```
sha256sum -c SHA256SUMS --ignore-missing
tar xzf sendurel-0.1.0-linux-x64-musl.tar.gz
export PATH=$PWD/sendurel-0.1.0/bin:$PATH
sndl
```

`sndl` alone prints the list of commands. Put the `export` line, with the full path, into your shell's start file to keep it.

### macOS

Download in the terminal. A browser marks what it downloads, and macOS then refuses a program that Apple has not checked, as this one. `curl` sets no mark.

```
V=https://github.com/sendurel/sendurel
V=$V/releases/download/v0.1.0
curl -LO $V/sendurel-0.1.0-macos-arm64.tar.gz
shasum -a 256 sendurel-0.1.0-macos-arm64.tar.gz
tar xzf sendurel-0.1.0-macos-arm64.tar.gz
export PATH=$PWD/sendurel-0.1.0/bin:$PATH
sndl
```

Compare the sum with the line in `SHA256SUMS`. If you used a browser, remove the mark before you unpack:

```
xattr -d com.apple.quarantine \
  sendurel-0.1.0-macos-arm64.tar.gz
```

The tool and the programs it builds are signed with no name of a developer.

### Windows

In PowerShell, in the folder of the download:

```
$Z = "sendurel-0.1.0-windows-x64.zip"
Get-FileHash $Z
Unblock-File $Z
Expand-Archive $Z -DestinationPath .
$env:Path = "$PWD\sendurel-0.1.0\bin;$env:Path"
sndl
```

- Compare the sum with the line in `SHA256SUMS` before `Unblock-File`, which removes the mark of a downloaded file. The program carries no name of a publisher, so Windows may warn about it with the mark.
- `$env:Path` holds for this window. To keep it, add the folder to `Path` in the environment variables of your account.

### From the source

You need this only to change the compiler itself, or to try a commit that has no release.

Each compiler is built by one before it. The source is built with the **kept compiler**: an archive of an earlier commit, made for this and not as a release. `dist/release/KEPT` names it and its sha256. You need `bash`, `curl` and `python3`. On Linux x64, from the root of the source:

```
tools/ci/kept.sh linux-x64-musl
tools/ci/tool.sh linux-x64-musl
export SNDL_HOME=$PWD
```

- The first script downloads the kept archive, checks its sum and unpacks it under `out/ci/`.
- The second builds the tool from it, and then the tool builds itself. The result is `out/ci/sndl`.
- `SNDL_HOME` is the folder that holds `std/`.

Check it:

```
sndl
```

It prints the list of commands.

## A first program

```
sndl new acme/hello
cd hello
```

`new` takes a group and a name, joined by `/`. It makes a folder named `hello`.

```
hello/
  .gitignore
  package.toml
  README.md
  src/hello/main.sndl
  tests/hello.sndl
```

Run it:

```
sndl run
```

```
Hello
```

The first run takes some seconds, because every module is built. After a change, only the modules that need it are built again.

`src/hello/main.sndl` holds the program.

```
// src/hello/main.sndl

/// The greeting.
pub fn greeting(): Str = "Hello"

fn main() =
  print(greeting())
```

- `main` is where the program starts.
- `pub` makes a function visible to other modules and to tests.
- `///` is a doc comment. Code under `@example` in it is run by `sndl test`.

## A test

`tests/hello.sndl` holds a test.

```
// tests/hello.sndl

import hello

test "the greeting" {
  assert hello.greeting() == "Hello"
}
```

```
sndl test
```

```
== tests/hello.sndl
pass       the greeting
tests: 1 blocks, 1 passed, 0 failed,
  0 not built, 0 skipped,
  0 failed as expected
```

A failed assertion fails its block and the run goes on. `sndl test` ends with exit code 1 when a block fails, so a script can use it.

## A program with an exit

Change the program to read a number from the arguments. A function says in its signature how it can fail. Here `bad` is an exit.

```
// src/hello/main.sndl

pub data Shape =
  | Circle(r: Float)
  | Rect(w: Float, h: Float)

/// The area of a shape.
pub fn area(s: Shape): Float =
  match s
    Circle(r) => 3.0 * r * r
    Rect(w, h) => w * h

/// Reads a whole number.
pub fn parseSide(text: Str): Int | bad: Str =
  parseInt(text)
    on bad(_) => exit bad("not a number")

fn main(args: List<Str>) =
  let first = args.first() orelse "3"
  let side = parseSide(first)
    on bad(m) =>
      print(m)
      return
  print("area: {area(Rect(w: 2.0, h: 4.0))}")
  print("side: {side}")
```

```
sndl run -- 5
```

```
area: 8.0
side: 5
```

With `sndl run -- x` the program prints `not a number`, because `main` handles `bad` where it calls.

A test can catch an exit with `capture`:

```
// tests/hello.sndl

import hello { Shape, area, parseSide }

test "a rectangle's area" {
  assert area(Rect(w: 2.0, h: 4.0)) == 8.0
}

test "a bad side is an exit" {
  let r = capture { parseSide("x") }
  assert r is Bad(_)
}
```

## When a program has a bug

A bug, such as an index out of range, is a mistake in the program and not an exit. It ends the program with exit code 101, after a trace:

```
// bug.sndl
fn main() =
  let xs = [1, 2]
  print(xs[5])
```

```
sndl run bug.sndl
```

A program of one file needs no package, and no `fn main` either: [Program files](toolchain/08-program-files.md) has more.

```
bug: index out of range: 5
  at bug.sndl:4:9 in main
```

`supervise` catches a bug, and `expectBug` of `std/test` expects one in a test. [Bugs and assertions](spec/14-bugs-and-assertions.md) has both.

## A second package

A package is a folder with a `package.toml`. A library has `kind = "library"`. An app depends on it by a path.

```
// greet/package.toml
[package]
name    = "acme/greet"
version = "0.1.0"
kind    = "library"
exports = ["greet"]
```

`exports` lists the modules that other packages may import.

```
// greet/src/greet/greet.sndl
pub fn hello(name: Str): Str =
  "Hello, {name}!"
```

```
// app/package.toml
[package]
name    = "acme/app"
version = "0.1.0"
kind    = "app"

[dependencies]
"acme/greet" = { path = "../greet" }
```

```
// app/src/app/main.sndl
import acme/greet

fn main() =
  print(greet.hello("Ada"))
```

Run `sndl run` in `app/`. It prints `Hello, Ada!`.

A dependency may use no effect unless the manifest allows it. A dependency that reads files needs `allow = ["Fs"]` in its line. `docs/toolchain/04-manifest.md` has the manifest.

## Where to read next

- [The guide](guide.md): packages from git, the extended packages, a release build, threads, files, a C library and every command.
- [Overview](overview.md): the four mechanisms.
- [Syntax sheet](syntax-sheet.md): one example of each construct.
- [The language](README.md#2-the-language): the reference, one topic per page.
- [The libraries](libraries.md): every package of `std` and `ext`.
- [Release notes of 0.1](release-notes/0.1.md): what this version has, and what it does not have yet.
