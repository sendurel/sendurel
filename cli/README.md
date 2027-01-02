# cli

The package that builds the `sndl` program: the tool of [the Tooling page](../docs/toolchain/02-tooling.md). It holds the commands and calls the compiler through `sndl/build`.

```
sndl new acme/hello
cd hello
sndl run
sndl test
```

## The commands

```
sndl new <group/name> [--from <file>]
sndl init [group/name]
sndl check [input]
sndl build [input] [-o program]
sndl run [--copies] [input] [-- args...]
sndl <file> [args...]
sndl eval [input] [-- args...]
sndl eval -e <expression>
sndl test [--accept] [input...]
sndl fmt [--check] [input...]
sndl add [group/name] --git <address>
  [--tag <tag> | --rev <commit>]
sndl add [group/name] --path <folder>
sndl add [group/name] --url <file>
sndl add ext/<name>
sndl add <group/name> --allow <effect,...>
sndl add ... --file <file>
sndl remove <group/name>... [--file <file>]
sndl expand [input] [--target <name>]
sndl doc [--open | --json | --check] [input]
sndl doc <group/name>
sndl pack [folder]
sndl clean [input]
sndl config [key]
sndl config set <key> <value>
sndl config unset <key>
sndl config path
sndl lsp
sndl version
sndl help
```

- An input is a package's folder or a file. The default is the working folder. A folder with a `workspace.toml` and no package stands for its members in `check`, `build`, `test` and `clean`; `run` and `eval` take one package.
- An input that is not there is an error with exit code 1. One word more than a command takes, an option it does not have and an option with no value are errors with exit code 2, and nothing is done.
- `lsp` is the language server, which an editor starts: [Editors](../docs/toolchain/11-editors.md) says what it does. It reads the protocol on the standard input and ends with 0 after `shutdown` and `exit`, and with 1 when the input ends without them.
- `config` shows each setting with its value and where the value comes from, changes the settings file, or prints its path. The keys and the file are on the Tooling page, under "The settings file".
- `new` makes a folder with an app: its manifest, `src/<name>/main.sndl`, a test under `tests/`, a README and a `.gitignore`. `init` does the same in the working folder; with no name the name is the folder's. A name with no group takes the group `new.group` sets; `init` takes `local` when none is set, and `new` then refuses it. A license set in `new.license` goes into the manifest.
- `check` prints the checker's messages and builds nothing. For a package it reads `src/`. `sndl test`, or `check` with a file, checks a file of `tests/`.
- `build` writes the program to `out/bin/<name>`, where the name is the last part of the package's name, or the file's name.
- `build` builds for release, and `run` and `test` for debug. `--release` and `--debug` name the mode on each; both together are refused. A debug program is in `out/debug/<name>`, from `run` and from `build --debug`. [Builds and targets](../docs/toolchain/06-builds-and-targets.md), "Debug and release", has what a mode is.
- `build` also writes `<program>.notices.txt` beside the program: the texts that the code of others in it asks for. They are musl's for a program with static musl, and the `NOTICE` of each package with a module in the program, by name and version. The file goes with each copy of the program that is given away. It is removed when a program no longer owes a notice, and the runner of `sndl test` has none. [Packages](../docs/toolchain/03-packages.md) has the rule.
- `build` writes `<program>.spdx.json`, the bill of materials, beside a release program when the manifest says `spdx = true` under `[build]`.
- `audit` prints the list of packages inside a built program, or, for a package or a program file, the list that a build would make, with the licenses. `audit --spdx` writes the bill of materials. [Packages](../docs/toolchain/03-packages.md), "What a program says of itself", has the rules.
- `run` builds and runs the program with the arguments after `--`, on the tool's own streams, so its output shows as it runs. With `--copies` the program lists at its end the lines that copied most; [Tooling](../docs/toolchain/02-tooling.md) has the rule.
- A program can be one file with no `fn main`. `sndl count.sndl a` is `sndl run count.sndl a`: the words after such a file are the program's, and `run` keeps the program in the cache. `add --file` writes into the `//:` lines at its top, and `new --from` makes a package of it. [Program files](../docs/toolchain/08-program-files.md) has the rules, and `src/cli/programs.sndl` the code.
- `eval` runs without building, on the interpreter of the Sequent form: the `main` of an input, or with `-e` an expression, whose value it prints. The expression sees what every file sees with no import. It takes no `--target` and ends with `main`'s exit code, or 101 for a bug. It builds nothing; the cache keeps only the core library ready for the next run, and `--times` prints how long each part of the start took.
- `test` builds the test blocks of every file under the package's `src/` and `tests/` into one runner under `out/test/`, and runs it: a heading for each file, a line for each block, then the totals. A runner that crashes or ends before its totals is reported, with its exit code or signal, and fails the run. It also tries the laws of every given of the package, or of the file it is given, on generated values, and runs the examples of its doc comments. `--values <n>` says how many values a law or a test takes, 100 by default, and `--seed <n>` picks other values.
- `test` also compares approved results, as [the Testing page](../docs/toolchain/05-testing.md) says. A result that differs from its file under `baselines/`, or has none, is under `out/received/<name>/`. `--accept` writes the results into `baselines/` and removes the files no test asks for; without it such a file fails the run of a package.
- A package of kind `test` is checked by `build`, which makes nothing, and refused by `run`.
- `fmt` puts source files in the one layout and prints the names of those it changed. With `--check` it changes nothing, and exits with 1 when a file would change. An input is a folder, with every file under it, or a file.
- `add` writes a dependency into `package.toml` of the working folder. It finds the package first, and writes nothing when that fails. `--allow` and `--grant` name what the package may do, `--version` the versions the line takes, and `--dev` writes it under `[dev-dependencies]`. The options are on the Tooling page, under "Adding a dependency".
- `expand` prints the source that the blocks of `include` give, as `<path>#included`. It checks nothing and writes no file.
- `doc` writes the pages of a package under `out/doc/<group>/<name>/`, with `--json` prints the model of its declarations, and with `--check` checks the links and runs the examples. A word that is no folder names a dependency. It checks the declarations and no body (`build.declaredUnit`); the library `compiler/doc` makes the model and the pages, and `src/cli/doc.sndl` has the command. [Documentation](../docs/toolchain/10-documentation.md) has the rules.
- `remove` takes the line of a dependency out of `package.toml` of the working folder, and brings the lockfile in step. It takes several names, and changes nothing when one has no line. A file that still imports the package is named. The rules are on the Tooling page, under "Removing a dependency", and `src/cli/remove.sndl` has the code.
- `pack` writes the archive of a package to `out/pack/<group>.<name>-<version>.sndlib` and prints its hash. The Packages page has what it holds, under "Published form".
- `clean` removes `out/`. Of a folder that `SNDL_OUT` names it removes only what the tool makes, `bin`, `debug`, `pack`, `test` and `received`, and the folder itself when nothing else is in it.
- `version` prints the version, the commit and the system. `help` prints the commands and the options, as `--help` after a command does.

`--target <name>` builds for another system. The names are those of the Packages page:

```
linux-x64-musl   the default
linux-x64-glibc
linux-arm64-musl
linux-arm64-glibc
windows-x64
windows-arm64
macos-arm64
```

`linux-x64` alone is `linux-x64-musl`, and `linux-arm64` is `linux-arm64-musl`. A program for Windows ends in `.exe`. On Windows the default is `windows-x64` or `windows-arm64`, by the processor, and on macOS `macos-arm64`. `run` and `test` refuse a target the machine cannot run.

Before it reads the source, a command finds the packages the target depends on: it fetches those from git that are not in the cache, reads those from archives, and updates `package.lock`. With `--offline` it fetches nothing, and a package that is missing is an error. With `--locked` it stops when `package.lock` is missing or would change, for a build on a server.

`--no-cache` makes every object again. `--verbose` says how many objects a build made and how many it took from the cache, and how many forms of modules it lowered and read. `--times` prints how long each part of a build took.

## Making a toolchain

`sndl ready-built` is for making a release. `dist/release/make-archive.sh` calls it, as its last step. It is run in the folder of a toolchain, with `bin/sndl`, `std/` and `runtime/` in place, and writes `ready-built/<system>-<processor>/`: the forms of the runtime, and the objects of the runtime and the library. With them the first build on a machine makes only the program's own objects.

```
cd sendurel-0.1.0
./bin/sndl ready-built
```

- It is the last step. The files name the program that made them, so a change to `bin/sndl` afterwards, as signing or stripping it, makes the tool refuse them. So does a change to `runtime/` or `std/` for the files it touches.
- `--target <name>` makes them for another system. `--as <program>` makes them for a tool that runs on another machine, built from the same source.
- Packages of `std/` as arguments carry only those, with core.

`compiler/build/README.md` has the layout and when the files are used.

## Where things are

- The output is under `out/` beside the input, or under the folder `SNDL_OUT` names.
- The cache is shared by every project of a user: the folder `cache.dir` sets, else `$XDG_CACHE_HOME/sndl` or `~/.cache/sndl` on Linux, `~/Library/Caches/sndl` on macOS, `%LOCALAPPDATA%\sndl\cache` on Windows. `clean` leaves it. Past `cache.max-size`, 2 GB unless set, a build removes the entries used longest ago.
- Every command but `clean`, `fmt`, `version` and `help` reads the settings.
- The standard library is under the folder `SNDL_HOME` names, else two folders above the program when `std/` is there, else under the working folder. The program's own file counts, links followed, so it does not matter how the tool is started. So in the repository the tool runs from the root, or with `SNDL_HOME` set to it.
- A build leaves no object beside the program. `SNDL_KEEP_OBJECTS=1` keeps `<program>.o` there, and with `--no-cache` the object of each module, `<program>.m<i>.o`.
- `SNDL_NOT_BUILT=run` builds a program that reaches something native code does not build yet, which is then a bug where it runs.

## Source

`src/cli/` holds the commands. `src/cli/testparts.sndl` runs the blocks of a runner in several processes: its head says how. `SNDL_TEST_PAUSE` is the time in milliseconds after which a run counts as long, 200 when it is not set, for checks. `src/settings/` reads and changes the settings, and `src/approve/` keeps the approved results of tests. `tests/settings.sndl` and `tests/approve.sndl` check them.
 `src/cli/lsp.sndl` is the language server: it holds the texts of the editor and checks nothing itself. Each check is a process of its own, `sndl lsp worker` (`src/cli/lspwork.sndl`), which answers from its table until a newer text ends it. What an answer says comes from [`sndl/lsp`](../compiler/lsp/README.md).

## Checks

`cli/scripts/fixed-point.sh` has the tool build itself: the tool builds gen 1, gen 1 builds gen 2, once from an empty cache and once from the cache. Gen 1 and both gen 2 must have the same bytes.

`cli/scripts/bootstrap.sh` builds the tool from a kept one, with no other compiler.

`compiler/build/scripts/check-cache.sh` checks the cache with the tool.

`cli/scripts/check-usage.sh` checks wrong use: a path that is not there, a word too many, an option with no value, a command the tool does not have. It also checks `help` and `clean`, and that the tool finds the standard library however it is started.

`cli/scripts/check-copies.sh` checks `sndl run --copies`, and the message of a tool that finds no standard library.

`cli/scripts/check-tests.sh` checks `sndl test` on small packages: the kind `test`, blocks in `src/`, approved results and `--accept`.

`cli/scripts/check-packages.sh` checks dependencies by git, the lockfile, workspaces, `sndl add` and `sndl remove`, on repositories it makes in a temporary folder. It needs git and no network.

`cli/scripts/check-program.sh` checks program files: the body and its exit code, the manifest in the file, its lockfile, `#!`, `sndl <file>`, `add --file` and `new --from`. It needs git and no network.

`cli/scripts/check-archives.sh` checks `sndl pack` and dependencies by the file of an archive. It needs python3, and no network.

`cli/scripts/check-include.sh` checks `include comptime { .. }` with the tool: `sndl expand`, the cache of the texts, the messages, `[include-dependencies]`, and packages from a folder, an archive and a repository. It needs git and python3, and no network.

`cli/scripts/check-ext.sh` checks the extended packages on a toolchain it makes with two of them: the line with a version alone, the messages, `sndl add ext/<name>`, the notice, a version taken from the workspace, and the same bytes wherever the toolchain is.

`cli/scripts/check-ready.sh` checks the ready-built files: that they are used on every target and after the toolchain has moved, that nothing stale or damaged is, and that the program always has the same bytes.

`cli/scripts/check-notices.sh` checks the notices beside a program: on each kind of target, from the cache, and after a package gains, changes or loses its `NOTICE`.

`cli/scripts/check-audit.sh` checks what a program says of itself: the list of packages in programs for Linux, Windows and macOS, after `strip` and from the cache, the builds that `[licenses]` refuses, and the bill of materials, which pyspdxtools validates when it is installed.

`cli/scripts/check-eval.sh` checks `sndl eval` on small programs.

`cli/scripts/check-examples.sh` checks the examples of doc comments that `sndl test` runs.

`cli/scripts/check-doc.sh` checks `sndl doc` on the package under `compiler/doc/data/shop`: the model and the pages against the kept texts of `compiler/doc/data/kept`, the same bytes from two runs, the links, `--check` with a broken link and a failing example, the pages of a dependency and of a package of the standard library, that a run removes only the pages of an earlier one, a folder that is no package, a module named `index`, and the script of the search, when node is there. `--accept` writes the kept texts anew.

`cli/scripts/check-modes.sh` checks the debug and the release build: where each writes, what `build.debug` says, and the signs of a debug program.

`cli/scripts/check-debug.sh` checks the lines, names and frames of a program for a debugger: the sections, that two builds give the same bytes, `--strip`, and what gdb and lldb show at four breakpoints, also gdb for a program of ARM64 that qemu runs and for one of Windows that Wine runs, and for a program of macOS what lldb reads from the file. It leaves out the points of a tool that is not installed.

`cli/scripts/check-foreign.sh` checks functions of C in a program, through a package of kind `native`, and the messages when a library is not found. `cli/scripts/check-foreign-sample.sh` checks the sample binding under `tests/foreign/`; it fetches the source of zlib. `cli/scripts/check-native-run.sh` builds and runs programs with a library that a package carries, on Windows and macOS.

`cli/scripts/check-shared-cache.sh` builds several copies of a first package at once into one empty cache, some rounds of it: every build must end well. On Windows it shows a build that cannot replace a file another build has open.

`cli/scripts/check-arm64.sh` runs test blocks for Linux on ARM64 under `qemu-aarch64`, through `SNDL_RUNNER`: three packages of `std/` when none is named, against the kept outcomes. It is one of the checks before a merge, since only a runner shows some faults of the ARM64 back end.

`cli/scripts/check-fmt.sh` checks `sndl fmt` on a small package: what it prints, its exit codes, the imports it leaves out and the files it passes over.

`cli/scripts/check-lsp.sh` plays a recorded session of an editor to `sndl lsp` and compares the answers with `cli/data/lsp/session.txt`: open, a mistake and its repair, a message with two places, hover, go to a definition, both also while a line above has a mistake, completion in unfinished lines, the hints and formatting. A second session, `spelled.jsonl`, is of an editor that spells its addresses in its own way. It plays a session on a file of `std/json` and one of `compiler/check` too, and prints their times. `--accept` keeps new answers.
