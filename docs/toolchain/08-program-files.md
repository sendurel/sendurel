# Program files

A program can be one file, with no folder, no manifest and no `fn main`. Its lines outside the declarations are what it runs.

```
#!/usr/bin/env -S sndl run
// count.sndl
//: [dependencies]
//: "ext/glob" = { version = "0.1",
//:   allow = ["Fs"] }

import std/fs
import std/fs { Fs, path }
import ext/glob

let g = glob.glob(args.first orelse "**")
  orelse return 2

with Fs = fs.hostFs
let all = list(path(".")) orelse return 2
let found = all.filter(p =>
  g.matches(fs.name(p)))
print("{found.size} files")
```

```
sndl run count.sndl "*.md"
```

[Modules and imports](../spec/28-modules-and-imports.md) has the rules of the body: which lines are part of it, what a function of the file sees, and what the program gives as its exit code. This page has its manifest and the commands.

A file is a program file when it has a body, or a line `//:` or `#!` at its top. It is not one when it is under `src/` or `tests/` of a package. A file with a `fn main` may have the lines at its top too.

**Nothing above the file is read.** A `package.toml` or a `workspace.toml` in a folder above it is for other code. What a program file needs, it says itself.

## The manifest in the file

A line that starts with `//:` is a line of the manifest. After the mark and one blank stands TOML, with the sections and keys of a [package.toml](04-manifest.md).

```
//: [package]
//: version = "1.2.0"
//:
//: [dependencies]
//: "acme/csv" = { path = "../csv" }
//: "acme/net" = { path = "../net",
//:   allow = ["Net"] }
```

- The lines stand above the first line of code. Comments and empty lines may stand between them. A `//:` line below the first line of code is a compile error.
- A path is from the folder of the file.
- With no manifest the program uses `std/` alone. A package of `std/` needs no line.
- Nothing in it is required. Without `name` the program is named after the file.

| Section | In a program file |
| --- | --- |
| `[dependencies]` | As in a package, with `allow` and `grant` |
| `[dev-dependencies]` | For the test blocks of the file |
| `[include-dependencies]` | For the block of an `include` in the file |
| `[build]`, `[build.TARGET]` | As in a package |
| `[vars]`, `[imports]` | As in a package |
| `[package]` | `name`, `version` and the describing keys |
| `[app]` | `interface = "console"` and `files`, whose paths start at the folder of the file |

`kind`, `exports`, `[preludes]`, `[native]` and `[publish]` are refused: they are for a package with a `package.toml`. The name may have no group, as `name = "count"`.

`sndl add` writes a line of the manifest:

```
sndl add ext/glob --file count.sndl
```

With `--file`, the path after `--path` or `--url` is still from the working folder, and the line has it from the folder of the file.

`sndl remove` takes one out:

```
sndl remove ext/glob --file count.sndl
```

## The lockfile

A program file gets a lockfile only when a line names a package by git or by the file of an archive, or grants something. It stands beside the file, as `count.sndl.lock`, and has the form of [package.lock](04-manifest.md). `--locked` stops when it is missing or would change.

## The commands

| Command | With a program file |
| --- | --- |
| `sndl run count.sndl a b` | Runs it with the arguments `a` and `b` |
| `sndl count.sndl a b` | The same |
| `sndl build count.sndl` | Writes `out/bin/count` beside the file |
| `sndl check count.sndl` | Gives the messages |
| `sndl eval count.sndl -- a` | Runs it with no build |
| `sndl test count.sndl` | Runs its test blocks, and not its body |
| `sndl fmt count.sndl` | Puts it in the one layout, and keeps the order of its lines |

**The words after the file are the program's.** An option of the tool stands before the file, as in `sndl run --release count.sndl a`. One `--` right after the file is left out, so `sndl run count.sndl -- a` is `sndl run count.sndl a`. A file with a `fn main` and no line at its top takes its arguments after `--`, as a package does.

**`run` leaves nothing beside the file.** It keeps the program it built in the cache of the user, under the path of the file, and builds again only what has changed. With `SNDL_OUT` set, the program goes there.

**A name that is a command is the command.** `sndl run` is never the file `run`; `sndl ./run` is.

## As a script

On Linux and macOS a first line that starts with `#!` lets the system run the file:

```
#!/usr/bin/env -S sndl run
print("Hello, {args.first orelse "you"}!")
```

```
chmod +x hello.sndl
./hello.sndl Ann
```

- The compiler skips the line. It is allowed on the first line of a program file only.
- The line ends with a line feed alone. The system would read a carriage return as part of the name of the program, so one is a compile error, and `sndl fmt` removes it.
- The name of such a file needs no ending: `./hello` runs too. The tool takes a file whose name has no dot.

## A package from a program file

A program that outgrows its file becomes a package:

```
sndl new acme/count --from count.sndl
```

It makes the folder `count/`, with the manifest lines as its `package.toml` and the file under `src/`, where the body stands in a `fn main`. Each path in the manifest is changed to be from the new folder. The file itself stays. A program with a mistake is not converted.

## Not decided

- Whether `sndl run -` reads a program from standard input.
- Whether a prompt that reads lines one by one takes the lines of a body.
