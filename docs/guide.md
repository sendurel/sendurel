# Guide

What comes after [Getting started](getting-started.md): more on packages, a release build, threads, files, C libraries, and every command of the tool. Each section stands on its own.

## The targets

0.1 is made for seven targets.

| Target | State |
| --- | --- |
| Linux x64, musl | Works. The default |
| Linux x64, glibc | Works, with `--target linux-x64-glibc` |
| Linux arm64, musl and glibc | Works |
| Windows x64 | Works |
| Windows arm64 | Works |
| macOS arm64 | Works |

The tool builds for the machine it runs on. `--target` names another. On Linux the default is musl, whose programs run on every Linux. On a Mac, a program should run from macOS 11 on, and is tested on macOS 26.

## A package from git

```
sndl add --git https://example.org/csv
```

This takes the tag of the highest version, and writes the line into `package.toml`:

```
[dependencies]
"acme/csv" = {
  git = "https://example.org/csv",
  tag = "v1.2.0" }
```

`--tag` or `--rev` names another tag or a commit. The tool needs the program `git`. It writes `package.lock`, which pins the commit: commit that file with your source.

Several packages in one repository share a lockfile when a `workspace.toml` at its root lists them:

```
members = ["app", "greet"]
```

There, `sndl check`, `build` and `test` take each package in turn.

## An extended package

The packages of the group `ext` are the extended packages: official, and freer to change than `std`. They come with the toolchain, in `ext/` beside `std/`. A package of `std` needs no line in the manifest; an extended package needs one.

This program completes words, with a structure of `ext/text`:

```
sndl new acme/words
cd words
sndl add ext/text
```

It prints:

```
`ext/text` may use no effect;
  `sndl add ext/text --allow <effect,...>`
  changes that
ext/text = "0.1"
```

The first message is no error. A package may read no file and use no other effect until you allow it, and `ext/text` needs none. `add` writes the line into `package.toml`, with the version your toolchain has:

```
[dependencies]
"ext/text" = "0.1"
```

```
// src/words/main.sndl
import ext/text.trie { TrieSet, toTrieSet }

/// The words that begin with `start`.
pub fn complete(start: Str): List<Str> =
  let known =
    toTrieSet(["tea", "ten", "to"])
  toList { known.withPrefix(start) }

fn main(args: List<Str>) =
  let start = args.first orelse ""
  for w in complete(start)
    print(w)
```

```
// tests/words.sndl
import words { complete }

test "completes a word" {
  assert complete("te") == ["tea", "ten"]
}

test "knows no such word" {
  assert complete("x").isEmpty
}
```

`sndl run -- te` prints `tea` and `ten`, and `sndl test` passes both tests. The `README.md` of each folder in `ext/` says what the package has.

## A release build

```
sndl build
./out/bin/words te
```

- `build` makes a release program, `out/bin/words`. On Windows it is `words.exe`. It is one file, and needs nothing installed where it runs.
- Give `words.notices.txt` along with it, `words.exe.notices.txt` on Windows. It has the license texts that the program owes.
- `--target` builds for another system, with nothing to install:

```
sndl build --target windows-x64
```

The program is `out/bin/words.exe`.

## Threads

`par` runs its branches at the same time, and `parMap` of `std/sync` does so for a list. Tasks take turns on one thread unless `main` installs a pool:

```
import std/sync { parMap }

fn square(n: Int): Int = n * n

fn main() =
  with Async = threadPool()
  print([1, 2, 3].parMap(square))
```

```
[1, 4, 9]
```

- `threadPool()` takes as many threads as the program may use processors, and `threadPool(4)` takes 4.
- What two tasks may not share, such as a `var`, is a compile error. `Shared`, channels and the types of `std/sync` may be shared.
- `sleep` is in `std/time`, and `timeout` needs no import.

[Concurrency](spec/25-concurrency.md) has the rules.

## Files and packed data

A program that touches files says so in `main`, with `with Fs = hostFs`.

```
// pack.sndl
import std/fs { Fs, hostFs, path }
import std/fs { readBytes, writeBytes }
import std/io { IoError }
import std/compress.gzip as gzip

fn pack(from: Str, to: Str)
    | io: IoError needs Fs =
  let data = readBytes(path(from))
  writeBytes(path(to), gzip.pack(data))

fn main() =
  with Fs = hostFs
  pack("notes.txt", "notes.txt.gz")
    on io(e) => print("it failed: {e}")
```

[compress](../std/compress/README.md) has gzip, zlib and deflate, also piece by piece, and reads Zstandard. [archive](../std/archive/README.md) has zip and tar.

## A C library

A function of the C library needs a declaration, and `unsafe` at the call:

```
extern "C"
  fn abs(n: CInt): CInt

fn main() =
  print(unsafe abs(-5))
```

Another library comes through a package of kind `native`. `tests/foreign/` in the source is an example to copy: `zlib-system/` names the library, `zlib/` binds it and `app/` uses it. A program that loads a shared library on Linux is built for glibc:

```
sndl run --target linux-x64-glibc
```

[FFI and unsafe code](spec/31-ffi-and-unsafe.md) has the declarations, and [Builds and targets](toolchain/06-builds-and-targets.md) the linking.

## The commands

```
sndl new <group/name>
sndl new <group/name> --from <file>
sndl init [group/name]
sndl check [input]
sndl build [input] [-o program]
sndl run [input] [-- args...]
sndl <file> [args...]
sndl eval [input] [-- args...]
sndl eval -e <expression>
sndl test [input...]
sndl fmt [--check] [input...]
sndl add [group/name] --git <address>
sndl add [group/name] --path <folder>
sndl add [group/name] --url <file>
sndl add ext/<name>
sndl pack [folder]
sndl clean [input]
sndl config
sndl version
```

- An input is a package's folder or a file. The default is the working folder.
- `--target linux-x64-glibc` links with glibc instead of static musl. `--target` takes each of the seven targets, so a Windows program can be built on Linux. `run` and `test` take the machine's own target, or another when `SNDL_RUNNER` names a program that runs it, such as `qemu-aarch64`.
- `check` prints the checker's messages and builds nothing. It ends with exit code 1 when there is an error.
- `build` writes the program to `out/bin/<name>`. Beside it is `<name>.notices.txt`, the license texts to pass on with the program.
- `run` builds to `out/debug/` and runs, with the arguments after `--`.
- `build` builds for release, `run` and `test` for debug. `--debug` and `--release` name the other. A program means the same and has the same checks in both; `build.debug` says which it is. A release build leaves the lines of `debugPrint` out.
- A program can be one file, with its manifest at the top: [Program files](toolchain/08-program-files.md).
- `eval` runs on the interpreter, with no build.
- `test` builds one runner for the package, and runs it. `--name` and `--tag` choose the tests, and `--timeout` limits each one. `--values` and `--seed` set the values of a property test, and `--accept` takes new baselines. [Testing](toolchain/05-testing.md) has them.
- `clean` removes `out/`.
- `version` prints the version, the commit and the target. `sndl --version` does the same.
- `init` makes a package in the working folder. With no name it is `local/<folder>`.
- `--no-cache` makes every object again. `--verbose` says how many objects were made and how many came from the cache. A build with no change links the objects of the last one and checks nothing.
- `--offline` fetches no package, and `--locked` stops when `package.lock` would change.

A message looks like this:

```
src/hello/main.sndl:9:17: expected `Int`,
  found `Str` [B01]
```

It has the file, the line and the column, the text and a code.

When a name is not known and one that is known is close to it, the message asks for that one:

```
src/hello/main.sndl:9:3: no function
  `pritn` is known here: did you mean
  `print`? [B03]
```

A mistake that has two places, as a name declared twice, has a line below for the other one:

```
src/hello/main.sndl:6:6: the type `Item`
  is declared twice in the program [R01]
  first declared here
  src/hello/main.sndl:3:6
```

## Where things are

- `out/` beside the package holds what a build makes. It is not committed.
- The cache of objects is shared by all your projects. Past 2 GB, a build removes what was used longest ago. Delete the folder to start over. It is:

| System | The cache |
| --- | --- |
| Linux | `~/.cache/sndl`, or `sndl` in `$XDG_CACHE_HOME` when that is set |
| macOS | `~/Library/Caches/sndl` |
| Windows | `%LOCALAPPDATA%\sndl\cache` |

- `sndl config` shows your settings. `sndl config set cache.max-size "4 GB"` changes one, and `sndl config set cache.dir ~/elsewhere` moves the cache.
- `SNDL_HOME` is the folder with `std/` and `ext/`.

## How to report a fault

Open an issue at `sendurel/sendurel`. One fault, one issue. We want to hear of:

- A compiler message you cannot understand.
- A correct program that does not build, or a wrong program that does.
- A crash of the tool or of a program it built.
- A program that behaves in another way on one target, or with `sndl eval`.
- A page that says something the tool does not do.

Look first in [Known gaps](known-gaps.md). Then send:

- **The smallest program that shows it,** as text, with its `package.toml` when it needs one.
- **The command, and all it printed.** `echo $?` gives the exit code, and `$LASTEXITCODE` in PowerShell.
- **What you expected.** The line of the reference helps, if there is one.
- **What `sndl --version` prints:** the version, the commit and the target.
- **Your system:** its name and version, and the processor.
- Whether it still happens with `--no-cache`, and whether `sndl eval` does the same.

Send no secret: a trace and a message hold names of files and parts of your program.

## Where to read next

- [Syntax sheet](syntax-sheet.md): one example of each construct.
- [The language](README.md#2-the-language): the reference, one topic per page.
- [Tooling](toolchain/02-tooling.md), [Packages](toolchain/03-packages.md) and [Testing](toolchain/05-testing.md): the toolchain in full.
- [The libraries](libraries.md): every package of `std` and `ext`.
