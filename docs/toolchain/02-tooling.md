# Tooling

One program provides every tool as a subcommand. It is called `sndl`, after the name of the language.

The compiler, formatter, test runner and package manager share one front end, and the planned language server will too. A single program means they always agree about the language, there is one version to install and pin, and each part can still be run on its own in a build pipeline.

| Area | Commands | What they do |
| --- | --- | --- |
| Project | `new`, `init` | Create a package |
| Build | `check`, `build`, `run`, `clean` | Type-check the package's `src/`, or the file it is given; build for a target (`--target linux-x64-glibc`) and mode; build and run |
| Interpreter | `repl`, `eval` | An interactive prompt; run a file or an expression without building |
| Test | `test`, `bench` | Run the tests of a package or a file; replay a seed; compare results with `baselines/`, and take new ones with `--accept`; run benchmarks |
| Source | `fmt`, `fix`, `doc` | Format; apply automated migrations; build documentation |
| Inspect | `api`, `explain`, `imports`, `expand` | Print or compare the exported surface; show why a function needs an effect or has an exit; show a file's effective imports; show generated code |
| Dependencies | `add`, `remove`, `update`, `tree`, `why`, `vendor` | Change and resolve dependencies; show the graph; show the path to one package; copy dependencies into the repository |
| Trust | `audit`, `approve` | Print the packages of a program with their effects, grants and licenses, or its bill of materials; approve a new grant into the lockfile |
| Publishing | `pack`, `publish` | Write the archive of a package; publish a release |
| Registry | `search`, `yank` | Find packages; hide a bad release |
| Toolchain | `toolchain`, `targets`, `config` | Install and pin a toolchain version; add targets; select a distribution; show and change the tool's settings |
| Editors | `lsp`, `debug` | The language server; the debugger |
| Deploy | `package` | Bundle an app and generate its service registration |

**A program of one file.** `run`, `build`, `check`, `eval`, `test` and `fmt` take a file, and `sndl count.sndl` is `sndl run count.sndl`. [Program files](08-program-files.md) has its manifest and its commands.

These commands are there: `new`, `init`, `check`, `build`, `run`, `clean`, `eval`, `test`, `fmt`, `doc`, `add`, `pack`, `audit`, `config`, `lsp`, `version` and `help`. The others are planned, and [the roadmap](../roadmap.md) says in short what each version brings.

**The language server** is the same program, started as `sndl lsp`. The editor and the compiler therefore share one front end and cannot disagree. [Editors](11-editors.md) says what it does and how an editor is set up for it. An editor extension is a thin launcher for it and is distributed separately. None is there yet.

**Tests by name or by tag**, and a report of what the tests cover, are planned. `sndl test` runs every test block of what it is given.

**Finding copies.** `sndl run --copies` runs the program and, when `main` has ended, writes to standard error the lines that copied a value because something else held it: a list, a map, a text or a record that was changed. It lists the ten lines with the most bytes, and how often each copied.

```
sndl run --copies src/app/main.sndl
```

- A list written in the source, as `[1, 2, 3]`, is part of the program file. The first change of one copies it.
- A line is one of the program or of a package it depends on. A copy inside the standard library counts for the line that called it.
- With several threads a second list follows: the ten lines that changed the most counts of values that threads share. Each such change is one step that the threads take in turn, so many of them make a program slower on more threads.
- A program that ends by a bug, by `quit` or by a signal writes no list.
- The program is built apart from the one without `--copies`, and runs a little slower.

**Finding cut chains.** A chain of `map`, `filter` and the like becomes one loop, with no list in between, where that cannot change what the program does. `sndl build --chains` builds, and writes to standard error each place where a chain is cut, with the reason.

```
sndl build --chains src/app/main.sndl
```

- At a cut the steps before it make a list.
- A line is one of the program or of a package it depends on, not of the standard library.
- [The page on the passes](../internals/05-sequent-passes.md) says what joins.

**Running without a build.** `sndl eval` runs a program on the interpreter of the Sequent form. With `-e` it takes an expression and prints its value.

```
sndl eval
sndl eval src/app/main.sndl -- in.txt
sndl eval -e '[1, 2].map(x => x * 2)'
```

The first `sndl eval` on a machine keeps the core library ready in the cache: its surface, and its form after compile time. A later one reads them, and neither reads the bodies of core nor lowers it. A program that did not change since its last `sndl eval` is read ready as a whole, and nothing of it is checked again. `--times` writes on stderr how long each part of the start took.

**The debugger** is planned. `sndl debug` runs the program in the interpreter of the sequent form and speaks the Debug Adapter Protocol to the editor. This is the first debugger: the interpreter knows every type, handler and task. Debug data for native code comes after it: DWARF on Linux, and on Windows CodeView records in the objects, from which the linker writes a `.pdb` file beside the program.

**Documentation.** `sndl doc` writes the pages of a package under `out/doc`, from its doc comments and its declarations. `--json` writes the model of every public declaration instead: its name, signature, effects, exits and doc comment. `--check` runs the examples and checks the links. [Documentation](10-documentation.md) has the pages, the model and the checks.

**Document pages in the registry** are planned. The registry builds the pages of a package from its archive alone: the hand-written pages of `docs/`, and the declarations with their doc comments from the binary form. It runs no code and no compiler.

**Shared behavior**

- `check`, `build`, `test` and `clean` work on one package or on a whole workspace. `run` and `eval` take one package, and `add` works on the package of the working folder.
- The exit codes are the same for every command, for build pipelines and for agents.
- `check`, `build`, `fmt`, `pack`, `remove`, `config` and `version` take `--json`. "Results as JSON" says what they write.
- `check` of a package reads its `tests/` too, as `test` does.
- An option that a command does not take, one with no value, and one word more than it takes are wrong use, and nothing is done. For an option it does not have, the message names the one that is close to it, or lists those it takes.
- A message has the form `file:line:col: text [code]`. A line below it that starts with two spaces belongs to it. It gives another place, as `first declared here  file:line:col`, or a step of a chain of calls.
- `sndl help` prints the commands and the options, and so does `--help` after a command.
- `sndl --version`, or `sndl version`, prints the version, the commit and the target. A tool built from the source does not know its commit.
- No command runs code from a dependency during a build, apart from compile-time code, which has no effects. There are no build scripts and no install hooks.
- `fmt` has no options for the layout. There is one layout, described below.
- `--offline` uses only the lockfile and the cache. A package that is not there is an error.
- `--locked` stops when `package.lock` is missing or does not fit the manifests, in place of writing it. A build on a server uses it, so it builds what was committed.
- The manifest pins the toolchain version, and the tool fetches and uses that version. The same number covers the standard library, so standard packages are not listed as dependencies. Not in version 0.1: a build refuses the key, as [The manifest](04-manifest.md) says.

```
[package]
toolchain = "1.4"
```

| Exit code | Says |
| --- | --- |
| 0 | All is well |
| 1 | A mistake was found: a message of the checker, a test that fails, a file `fmt --check` would change, or an input that is not there |
| 2 | Wrong use of the command |
| 101 | The program that `run` or `eval` ran ended in a bug |

Else `run` and `eval` end with the exit code of the program.

**Results as JSON**

With `--json` a command writes its result to standard output as one object on one line. Exit codes do not change. What stops a command before it has a result, such as a package that is not found, is still words on standard error.

```
$ sndl check --json
{"errors":1,"messages":[...],
  "ok":false,"target":".","warnings":0}
```

| Command | Fields |
| --- | --- |
| `check` | `target`, `ok`, `errors`, `warnings`, `messages` |
| `build` | `target`, `ok`, `messages`, and `program` and `notices` when they are made |
| `fmt` | `changed`, `failed`: lists of files |
| `pack` | `archive`, `hash`, `effects`, `grants` |
| `remove` | `file`, `removed`, and `imported`: each import that is left, with `package`, `file` and `line` |
| `config` | a field for each key, with `value` and `source` |
| `version` | `version`, `commit`, `target` |

- A message has `severity` and `text`, and `rule`, `file`, `line` and `column` when it has them.
- A workspace gives one line for each package.
- The format may change with any release until version 1.0.

**The layout**

`sndl fmt` puts the source files of a package, or the files it is given, in the one layout, and prints the name of each file it changed.

`sndl fmt --check` changes nothing. It prints each file that would change, then the lines that would, as a unified diff, and exits with 1 when there is one.

`sndl fmt -` reads the standard input and writes the text in the layout to standard output, for an editor. It takes the text for a file of the working folder. With `--check` it shows the diff.

```
sndl fmt
sndl fmt src/app/main.sndl
sndl fmt --check
sndl fmt - < main.sndl
```

It enforces no line width and does not rewrap lines: where a long line breaks is the author's choice. It decides how far in each line starts, and the blanks inside a line.

```
fn send(to: List<Str>,
        text: Str): Int
    | refused
    needs Net =
  if (to.isEmpty
      or text.isEmpty) then
    exit refused
  post(server, to,
    encode(text))
```

- A block goes two further in than the line that opens it.
- A line that continues a statement goes two further in. In a signature and in the header of an `if`, a `while`, a `for` or a `match` it goes four, to stand apart from the block below.
- In brackets, a wrapped argument or list item goes two further in than the line of the bracket. Parameters, fields and the parts of a pattern stand under the first one, when it follows the bracket on its line.
- A binary operator has one blank on each side. A range, a unary sign, a dot and the inside of brackets have none.
- A comment at the end of a line comes after two blanks.
- Arrows, `=` and end-of-line comments that are lined up on neighboring lines stay lined up.
- There is one empty line at most, and none at the start of a block. A file ends with one line feed.
- Imports are sorted: `std/` first, then other groups, then the package's own modules. An empty line between imports keeps them apart. The names in braces are sorted too.
- An import nothing in the file uses is removed. A type stays when one of its cases or operations is used, and an import stays when its module is not found. When a file uses the prefix of an import and none of its names, the names stay too, since the prefix would go with them.
- An effect after two dots in the argument of a type is the older spelling, and is moved behind `needs`: `Resume<Int, Int ..Ask>` becomes `Resume<Int, Int needs Ask>`. It is the one change of a word.
- In a doc comment, the lines that go on with a tag stand two further in than the tag. The lines of one tag move together.
- The words of a comment and the value of a text are never changed.
- A file with a syntax mistake is left as it is, with its messages.
- Folders named `out` and `data`, and those with a dot in their name, are passed over.

**The settings file**

The tool reads one file of settings for each user, `config.toml`, in TOML. It holds what belongs to a machine or a person: where things are kept, how much room they take, how output looks. It holds nothing that changes the program a build makes: every build input is in the manifest.

```
# ~/.config/sndl/config.toml
[cache]
max-size = "4 GB"

[new]
group = "acme"
```

- The file is `$XDG_CONFIG_HOME/sndl/config.toml`, else `~/.config/sndl/config.toml`, on Linux and macOS, and `%APPDATA%\sndl\config.toml` on Windows. `SNDL_CONFIG` names another file; set to an empty text, no file is read.
- There is no settings file in a project and none for the whole machine.
- A flag wins over an environment variable, which wins over the file, which wins over the default.
- The variable of a key is `SNDL_`, the table and the key, in capitals, with `_` for `.` and `-`: `cache.max-size` is `SNDL_CACHE_MAX_SIZE`.
- A key the tool does not know is a warning, and the key is skipped, since every toolchain on the machine reads the one file. A value of the wrong type is an error.
- A path is absolute or starts with `~/`.

| Key | Values | Default | Says |
| --- | --- | --- | --- |
| `cache.dir` | a path | by system | The folder of the shared cache |
| `cache.max-size` | a size, or `0` | `"2 GB"` | The size the cache is pruned to. `0` is no limit |
| `build.threads` | `auto`, or a number from 1 | `auto` | How many threads the tool works on: they read and check files, and make machine code. `sndl test` runs as many processes at once. `auto` is the processors the tool may use, at most 16. The program, the messages and the output are the same for every number |
| `warn.debugPrint` | `true`, `false` | `true` | Whether each use of `debugPrint` gives its warning |
| `term.color` | `auto`, `always`, `never` | `auto` | Color in messages. `auto` is color on a terminal. The tool reads the setting, and its messages have no color yet |
| `new.group` | a group | none | The group `sndl new` and `sndl init` give a bare name. With none, `init` takes `local` and `new` wants a group |
| `new.license` | a license | none | The `license` key `sndl new` writes |

A size is a number and a unit. `KB`, `MB` and `GB` count in thousands, `KiB`, `MiB` and `GiB` in 1024s. A bare whole number is bytes.

`sndl config` shows every setting, its value and where the value comes from. `set` and `unset` change the file and keep its comments, and `path` prints where the file is.

```
sndl config
sndl config cache.max-size
sndl config set cache.max-size "4 GB"
sndl config unset cache.max-size
sndl config path
```

Some variables are not settings. The tool starts from three of them: `SNDL_CONFIG`, `SNDL_HOME` for the folder of the toolchain, and `SNDL_OUT` for the build folder.

These are for work on the toolchain itself:

| Variable | Does |
| --- | --- |
| `SNDL_KEEP_OBJECTS` | Keeps the object files beside the program |
| `SNDL_SPECIALIZE` | With `off`, makes no copy for a function marked `@specialize`, so each call takes the function itself |
| `SNDL_NOT_BUILT` | With `run`, builds a program that reaches something native code does not have, which is then a bug where it runs |
| `SNDL_LINKER` | With `lld`, links with an lld of the machine |
| `SNDL_LLD` | Names that lld |
| `SNDL_MUSL` | Names another folder of musl |
| `SNDL_LINK_MAP` | Names a file for the map of a Linux link |

`run` and `test` start what they build, so they take the machine's own target. With `SNDL_RUNNER` they take another: its words are the command that runs such a program, and the program is its last argument.

```
SNDL_RUNNER=qemu-aarch64 sndl test \
  --target linux-arm64-musl
```

**The build folder.** Everything a build or a test run produces goes under `out/` in the project.

```
out/
  bin/app
  debug/app
  test/
  received/
```

- `out/bin/` holds the programs built for release, and `out/debug/` those built for debug. Beside a program are only `<name>.notices.txt`, the license texts it owes, and `<name>.spdx.json`, its bill of materials, when the manifest asks for it.
- A build writes a program into a file beside its place, `<name>.sndl-<number>.new` with the number of the process, and then gives it its name. So a program of the last build that still runs does not stop the build. It goes on as it was. On Windows the running one is moved to `<name>.sndl-old` first, and a later build removes it. When the output is a symbolic link, the program is written where the link leads, and the link stays. An output that is there and is no plain file, such as `/dev/null`, is written into as it is.
- `out/test/` holds the runners `sndl test` builds, and `out/received/` the results that differ from `baselines/`.
- Lowering happens in memory. Nothing intermediate is written.
- An option `--emit core,sequent` is planned. It writes the dump of core and the text of the sequent form, one file for each source file, under `out/emit/`.
- The intermediate code of dependencies and the native objects stay in the shared cache.
- `out/` is not committed. `clean` removes it. With `SNDL_OUT` set it removes only `bin`, `debug`, `test` and `received` of that folder, and the folder itself when nothing else is in it.

**Errors in dependencies**

- An error of the checker in a package the program depends on stops `build`, `run`, `test`, `check` and `eval`, as one in its own files does. The message names the place and the package:

```
src/geo/area.sndl:7:3: in the package
`acme/geo`: expected `Int`, found `Str` [B01]
build: the checker gives 1 message in
imported modules
```

- The packages of `std/` are dependencies too, and `std/core` is one of every program. An error in one stops the build in the same way.
- A module of the package's own that only a file of `tests/` imports is checked in the same way, and its errors stop `test`.
- Warnings of a dependency are not shown. They are for the people who write it.
- A module of a dependency is checked when a build first reads it. The cache keeps a mark for each module that has no error, so the next build checks only a module whose files changed.

**Package manager**

- The manifest states intent. The lockfile records exact versions, content hashes, approved grants and effect limits.
- A build contains one copy of each package per major version. Two copies of a type would break the rule that a given has one meaning.
- `update` is planned. It picks the highest compatible versions, and the lockfile then fixes them.
- A package comes from a git tag or commit, from the file of an archive, or from a local path. The registry is planned, with private registries and mirrors.
- Package names carry their owner, as in `acme/billing`, which limits name squatting and look-alike names.
- A published version will never change. `yank` hides a release from new resolutions without removing it.
- The cache is addressed by content and shared between projects. It is one folder per user: the one the setting `cache.dir` names, else `$XDG_CACHE_HOME/sndl` or `~/.cache/sndl` on Linux, `~/Library/Caches/sndl` on macOS and `%LOCALAPPDATA%\sndl\cache` on Windows. It holds a native object for each module, keyed by the compiler, the target, the surfaces the module reads and its own code, so a change inside a body builds one object again. It also holds the form of each module, so a build lowers again only the modules whose source, or the surface of a module they read, changed; the surface of each module, which the checker reads in place of the module's files; a mark for each module of a dependency that the checker found right, with the same key as its form; what the checker works out of the core library before it looks at the program, and the trees of the other surfaces, which it need not parse again; an index of each build, so a build with no change links the last one's objects and checks nothing; and the core library ready for `sndl eval`. Past the size `cache.max-size` gives, 2 GB unless set, a build removes the entries used longest ago. `--no-cache` builds without it. A registry or a team cache that serves compiled objects, keyed by compiler version, target and flags, is planned.

**Adding a dependency**

```
sndl add --git https://example.org/csv
sndl add acme/csv --tag v1.3.0
sndl add acme/money --path ../money
sndl add --url ../acme.csv-1.2.0.sndlib
sndl add acme/csv --allow Fs,Clock
sndl add ext/events
```

`sndl add` writes a line into the `package.toml` of the working folder, keeps its comments, and prints the line. It finds the package first and updates the lockfile, so a line that does not work is not written.

- `--git` takes an address, and `--tag` or `--rev` what to build. With neither, it takes the tag of the highest version, as `v1.2.0` or `1.2.0`. A pre-release, as `v2.0.0-rc.1`, is taken only when no tag is a release.
- `--path` takes a folder, relative to the working folder.
- `--url` takes the path of an archive, relative to the working folder. It pins the hash of the archive, also when another was pinned before. An address of the web is not supported yet.
- A name of the group `ext` with neither is an extended package that came with the toolchain. Its line is a version alone, the first two numbers of the one that is there.
- With no name, the name is the one of the package found there. A repository with several needs the name.
- `--allow` and `--grant` take names joined by commas. `--version` writes a `version` beside the rest. `--dev` writes under `[dev-dependencies]`, and `--include` under `[include-dependencies]`, where a line has no `allow` and no `grant`.
- For a package that has a line, it changes what the command names and keeps the rest.
- It allows no effect by itself. A build names the effects a package needs and the line does not allow.

**Removing a dependency**

```
sndl remove acme/csv
sndl remove acme/csv acme/money
sndl remove acme/csv --file count.sndl
```

`sndl remove` takes the line of a package out of the `package.toml` of the working folder, under `[dependencies]`, `[dev-dependencies]` or `[include-dependencies]`, and prints `removed` with its name. It finds the packages that are left and updates the lockfile.

- It takes several names. Each must have a line, or nothing changes: the message names the lines the file has.
- The comments directly above the line go with it. A comment above an empty line stays, since it is the title of a group. The rest of the file stays as it is, and so does a table that is left empty.
- The lockfile loses the package, and each package that only it asked for. A package that another line or another member of the workspace still asks for stays.
- A file that still imports the package is named on standard error, as `src/app/main.sndl:3`, and so is an entry of `[imports]`. The line is taken out all the same, and the next check says what is missing.
- A line written as a table of its own, `[dependencies."acme/csv"]`, is not changed: the command says so, and the file is edited by hand.
- `--file` takes the line out of the `//:` lines of a program file. `--offline` fetches no package.

**Sources from git** are in the cache, under `git/`: a folder for each repository, and in it one for each commit. They are not counted in `cache.max-size` and not removed by a build. `--no-cache` still uses them.

**Sources from archives** are in the cache too. `archives/` has each archive that a build read, under its hash, and `packages/` the files of each, in a folder named after the package, its version and the hash. They are not counted in `cache.max-size` and not removed by a build, and `--no-cache` still uses them.

**Showing included source**

```
$ sndl expand
pub data Customer = (id: Int, name: Str)
```

`sndl expand` prints the source that each `include` of a package, a folder or a file gives. Nothing is checked and no file is written, so source with a mistake is shown too. With more than one, a comment with the name of the file stands above each.

**Packing a package**

```
$ sndl pack
check: 0 errors, 0 warnings
pack: out/pack/acme.csv-1.2.0.sndlib
pack: blake3:97ec0992[...]
pack: uses the effect Fs
```

`sndl pack` writes the archive of the package in the working folder, or in the folder it is given. It publishes nothing. A package takes the file with a line `{ url = "<path>" }`.

- The package is checked first, then once more from the files of the archive alone, as a program that depends on it reads them.
- It prints the hash that a user's lockfile will hold, and the effects and grants that a user's line needs.
- The same files give the same bytes, on every system.
- It does not run the tests.
- [Packages](03-packages.md), "Published form", has what the archive holds and what is refused.

**What a program says of itself**

```
$ sndl audit out/bin/billing
format = 1
tool = "0.2.0"
target = "linux-x64-musl"
effects = ["Console", "Net"]
grants = []

[[package]]
name = "acme/billing"
version = "0.3.0"

[[package]]
name = "acme/http"
version = "2.1.0"
hash = "blake3:97ec0992[...]"
effects = ["Net"]
```

`sndl audit <program>` prints the list of packages that a built program holds. It reads a program for Linux, Windows or macOS, on any of them, and runs nothing. A control character in the list of a program is printed as `\u{1b}`, so a program of someone else writes nothing over the terminal.

- `sndl audit`, with a package's folder or a program file, prints the same list for the program that a build would make. Each package has its `license` there, and `checked = true` when a line of `[licenses]` lets it through.
- `--target` names the target, as for `build`.
- `sndl audit --spdx` writes the bill of materials of the project to standard output, or to the file after `-o`.
- It looks up no known vulnerability. A scanner that reads SPDX does that.
- [Packages](03-packages.md), "What a program says of itself", has the list, the bill of materials and the allowed licenses.

**What `publish` checks.** The command is planned.

- The version number against the exported surface of the previous release.
- That the declared grants and effects match the code.
- That the intermediate code verifies.
- That tests and documentation examples pass.
- A signature that ties the release to its publisher.

**Extending the tool** is planned. `sndl name` then runs a program called `sndl-name` if one is installed. Such a program is an ordinary executable with no special trust.
