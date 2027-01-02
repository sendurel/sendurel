# build

The build of a program: it checks a package or a file, lowers it with the runtime, writes one object for each module, or takes it from the cache, writes the object of the program, and links them. The `sndl` tool (`cli/`) is a program over it.

```
import sndl/build
```

```
// src/app/make.sndl
import std/fs { Fs }
import std/os { Env, Process }
import sndl/build
import sndl/build { Options }

fn make(dir: Str)
    | bad: Str
    needs Fs, Process, Env, Clock,
      Console =
  let o = Options(dir, "out/bin/app",
    cache: "/home/me/.cache/sndl")
  let r = build.build(o)
    on bad(f) => exit bad(f.text)
  print("{r.made} made, {r.kept} kept")
```

## Options

```
pub data Options = (
  input: Str,
  output: Str,
  target: Target = host,
  cache: Str = "",
  compiler: Str = "",
  runtime: Str = "compiler/runtime",
  std: Str = "",
  ready: Str = "",
  testing: Bool = false,
  notBuiltRun: Bool = false,
  more: List<Str> = [],
  bound: Int = defaultBound,
  times: Bool = false,
  run: TestRun = TestRun(),
  packages: Map<Str, Str> = [:],
  git: Str = "",
  release: Bool = false,
  ext: Str = "",
  keepObjects: Bool = false,
  specialize: Bool = true,
  threads: Int = 1,
)
```

- `input` is a package's folder or a file.
- `output` is the program. Its object is beside it, as `<output>.o`, until it is linked.
- `target` is what the program runs on. `targetNamed` gives one by its name, as `linux-x64-glibc`; `host` is the machine's own, as `linux-x64-musl`.
- `cache` is the folder of the cache. With `""` each module's object is made again, and is beside the output as `<output>.m<i>.o` until it is linked.
- `compiler` names the compiler in every key, so another build of the compiler makes objects of its own. The tool gives the hash of its own program.
- `std` is the folder of the standard library. With `""` it is `std/` under the working folder.
- `ready` is the folder of what a toolchain carries ready-built, or `""` for none. A build with no cache does not read it.
- `testing` builds a runner of the test blocks of the input's files instead of `main`. A block the checker refuses is refused alone.
- `notBuiltRun` makes what the program reaches and is not built a bug where it runs, instead of a reason to stop.
- `keepObjects` leaves those objects beside the output, to look at them.
- `specialize` makes a copy of a function marked `@specialize` for each set of types it is called with. Without it each call takes the function itself.
- `threads` is how many threads parse and check files, and how many modules are made into machine code at once, each on a thread of its own. The program and the files of the cache are the same for every number, and so are the messages. The largest modules are begun first. The lowering and the passes over the whole program run on one thread.
- `bound` is the size of the cache in bytes past which it is pruned; 0 is none. `sizeOf` reads a size as `"2 GB"`.
- `times` prints how long each part of the build took.
- `run` says which laws a runner of tests tries, and how it generates values.
- `packages` has the folder of each package the input depends on, by name, as `findPackages` gives them. A dependency with a `path` that is not in it is found by its path.
- `git` is the folder of the sources from git repositories, `<cache>/git`. A program names a file of one from there, so no path of the machine is in it.
- `release` is the mode of the build, release or else debug. `build.debug` says it to the program, and nothing else differs.
- `ext` is the folder of the extras, as `extPlace` gives it, or `""` for none. A program names a file of one from there.

`targetFor(target, input)` gives a target with what the manifest of the input's package says for it under `[build]`: `signReturns`, `shadowStack`, `symbols` and `maxStack`. `build` does not read them itself. It reads `spdx`.

`build` gives a `Report`: the number of modules, how many objects it made and how many it took from the cache, how many forms of modules it lowered and read, the warnings, the blocks refused, and the file of notices when there is one. It stops with a `Failure`: the checker's messages, or another reason.

## What a program says of itself

`programListText(o, db, clibs)` gives the list of packages that the linker puts into the program, as `Job.packages`: each package with a module in the checked program, and each native package whose library it links, with what the lockfile of `Options.locked` pins, allows and grants. `Options.tool` is the version it names. The text has no time and no path, and the index of a build keeps it. A runner of tests has none. `listed.sndl` has the rule.

`licenseStops` gives the messages for the packages whose license `[licenses]` of the program's manifest does not allow, and `build` stops at them. `licenseMessages` is the same for a program that was only checked. `auditOf` gives what `sndl audit` prints, and `packagesIn` reads the list of a built program.

`spdxText` writes the bill of materials, an SPDX 2.3 document in JSON (`spdx.sndl`). A release build writes it as `<output>.spdx.json` when `[build]` says `spdx = true`, and `Report.spdx` names the file. `spdxSecond` is the time in it: `SOURCE_DATE_EPOCH` when it is set.

## Notices

A build writes `<output>.notices.txt` when the program owes the texts of others: musl's for a static program, the `NOTICE` of each package with a module in it, and the license and the `NOTICE` of each static library of C. With nothing owed it removes an older one. `notices.sndl` has the rule.

## Files beside the program

`filesPlan` reads the key `files`: that of `[app]` in the manifest of the program, and that of `[library]` in the manifest of each library with a module in the program. It gives the files to copy, each with its place under the folder of the program, and stops the build for a file that is not there, for two files with one place, and for a library with files that the app gives no folder. It runs before an object is made.

`putFiles` works after the link. It keeps a record in the cache, under `files/` and the hash of the folder's path: a line for each file it copied, with the place, the source, the date and size of the source, and the programs in the folder that have the file. It first removes the files of this program that the plan no longer has and no other program has, with a folder they leave empty. Then it copies a file that is not there, or whose line names another source, date or size. A file with no line is not the build's: it is written only when its source is newer, and never removed. A file that is its own place is left alone, and a file that an entry of the plan found is never removed, so a copy that became the source stays. A place that is a link, or that has a link on its way, stops the build, and nothing is removed behind a link. A name with a tab or a line break is refused, since the record could not hold it. With no cache there is no record: a file is copied when it is absent or older, and nothing is removed.

`resolve` refuses a link on the way to a source. A search by a pattern or through a folder does not enter the folder of the program, and a pattern does not enter `out` of the package.

The folder of each library's files goes into the program as a text, a line for each library: `lowerRest` of `sndl/machine` takes it, and `filesDir` of `std/os` reads it. A runner of tests, and a program with no manifest of an app, gives each library `files/` and its name.

The index of a build keeps the libraries with files, so a build that links the kept objects copies too.

## The packages

```
pub data Sources =
  (cache: Str, offline: Bool)
pub data Finding =
  (sources: Sources,
   manifest: Str = "",
   locked: Bool = false,
   ext: Str = "",
   renew: Str = "")

pub fn findPackages(target: Str,
    f: Finding): Map<Str, Str>
    | bad: Str
    needs Fs, Process, Clock, Console
pub fn members(dir: Str): List<Str>
    | bad: Str needs Fs
```

- `findPackages` reads the manifest of the target's package and of every package it depends on, fetches those from git repositories that are not in the cache, unpacks those from archives into it, and gives the folder of each. It writes `package.lock` when it changes, beside the manifest or beside the `workspace.toml` the package is a member of.
- A program file is a package of its own: its manifest is its `//:` lines, and its lockfile stands beside it, as `count.sndl.lock` (`program.sndl`). The lockfile is written when a line names a package by git or by an archive, or grants something.
- `manifest` is a text to take in place of the target's own `package.toml`, or of the whole program file, which `sndl add` tries before it writes.
- `locked` makes a `package.lock` that would change an error, for a build on a server.
- `ext` is the folder of the extras that come with the toolchain, or `""` for none.
- `renew` names the package whose pinned archive is not kept, as `sndl add --url` asks, or is `""`.
- `members` gives the folders of the packages of a workspace.

A commit is kept under the cache, its files as git holds them:

```
<cache>/git/<name>-<hash>/<commit>/
<cache>/git/<name>-<hash>/<commit>.hash
```

`<name>` is the last part of the address, and `<hash>` a hash of all of it. The file `.hash` is written last, so a commit is there when it is. Pruning leaves these alone. [The manifest page](../../docs/toolchain/04-manifest.md), "Dependencies by git", has the rules.

## Archives of packages

```
pub fn packingOf(dir: Str): Packing
    | bad: List<Str> needs Fs
pub fn packedManifest(p: Packing,
    effects: List<Str>,
    grants: List<Str>): Str
pub fn packFiles(
    files: List<(Str, Bytes)>): Bytes
    | bad: Str
pub fn filesIn(data: Bytes)
    : List<(Str, Bytes)> | bad: Str
pub fn archiveHash(data: Bytes): Str
```

- `packingOf` gathers what goes into the archive of a package, and gives each reason it cannot be packed.
- `packFiles` makes the archive, and `filesIn` reads one. `filesIn` refuses what the tool does not write.
- `readArchive` takes one from its file into the cache. It refuses an address of the web.

```
<cache>/archives/<hash>.sndlib
<cache>/packages/<name>-<version>-<hash>/
<cache>/packages/<name>-<version>-<hash>.hash
```

`<name>` is the group and the name of the package, as `acme.billing`. The file `.hash` is written last, so a package is there when it is. Pruning leaves these alone. [The manifest page](../../docs/toolchain/04-manifest.md), "Dependencies by an archive", has the rules, and [Packages](../../docs/toolchain/03-packages.md), "Published form", the layout.

## Libraries of C

`foreign.sndl` finds the library of each function that an `extern "C"` declares. The files of the program say `lib "z"`, and a package of kind `native` with `lib = "z"` says what the library's file is called. The package of the file must list that package under `[dependencies]`.

- A function with no `lib` is one of the target's C library.
- A DLL that every Windows has, as `user32`, needs no package. `windowsLibraries` of [`sndl/link`](../link/README.md) lists them.
- The way of a library on the target, `manifest.wayFor`, says what it is: static or shared, of the package or of the system.
- A shared library of the system (`provider = "system"`) is named by the key `system`. The build does not read its file. A self-contained program for musl cannot load one.
- A static library is a file of its package, `native/<target>/lib<name>.a`, or `<name>.lib` for Windows, and goes into the program. The static libraries of the packages it depends on come with it. `neededOf` checks the libraries of `needs` and gives them as the program names them: a file of glibc, a DLL that every Windows has, a full path or the file of a framework of macOS.
- A shared library of the package, `native/<target>/lib<name>.so`, `<name>.dll` or `lib<name>.dylib`, is read for the names it gives (`link.sharedNames`), so a declared function that it lacks is an error. `putBeside` copies the file into the folder of the program after the link, and the program looks there first: one for macOS asks for it at `@executable_path/`. It is for a program that loads libraries, so not for a self-contained one for musl.
- A build is self-contained unless the manifest of the program says `link = "system"`, which `targetFor` reads into `Target.system`. A self-contained build names only the libraries of the system that every machine of the target has: `partOfSystem`. A build on the system takes any, and the system's copy of a carried library where its package names one. For a musl target it makes a program that loads the machine's musl: `loadsMusl`.
- The index of a build keeps the carried files and the needed libraries, so a build that only links puts the files beside the program again.
- One name of C is one function in a program, so two libraries with one name are an error. So is a name that the runtime calls, when it comes from another library or from an `export "C"`.

A message about a library has the rule `LIB`. [The manifest page](../../docs/toolchain/04-manifest.md), "[native]", has the keys.

## Targets

```
linux-x64-musl
linux-x64-glibc
linux-arm64-musl
linux-arm64-glibc
macos-arm64
windows-x64
windows-arm64
```

`linux-x64` alone is `linux-x64-musl`, and `linux-arm64` is `linux-arm64-musl`. The default, `host`, is the target of the machine the tool runs on, with musl on Linux. `targetNames` has the list.

A Linux program's objects are the same for both C libraries; only the link differs. A program for Windows is checked and lowered for Windows, so it has objects of its own. A module's object calls a function of Windows through its thunk, `sndl_w_<name>`, and asks for the thunk; the object of the program has one of each.

## The objects

Each module of the program has one object. It holds the code of every unit of the module, whether `main` reaches it or not, so it does not depend on the program it is in. What its code asks for that the program shares is written in the object of the program, which is made on every build: the objects of functions, the tables of givens and objects, the descriptors, the module values, the routines of the runtime, the entry and the names of the exits.

Exits and members are numbered by a hash of their names, so objects made apart agree. When two names of one program have one number, the build tries the next seed of the hash, and every object is made again under it.

## The cache

The cache is a folder of objects, each kept under its key:

```
<cache>/obj/<k0k1>/<key>.o
<cache>/obj/<k0k1>/<key>.meta
```

The key of a module's object is a hash of:

- the compiler,
- the system and the processor of the target,
- whether its functions sign their return addresses,
- whether its test blocks are kept, when it has some,
- the seed of the numbers,
- the surface of each module the module names, of core and of the runtime,
- the surface of each copy of a `@specialize` function that it names,
- the hash of the module's binary form, after the pass `counts`.

A `comptime` block runs before the keys are made, and its value is in the form of its module. So a change to a function the block calls makes the object again when the value changes, also when the module's own files did not.

The surface of a module is what another module's lowering reads of it: each unit at the top and each clause, without its body, and each type declaration. A change inside a body changes only the key of its own module. The binary form keeps positions, so a line added above a function makes its module's object again, and no other.

The `.meta` file holds what the program object needs from the module: the things it wants, the names of its exits and members, the symbols each of its symbols names, and what is not built in each. A key is in the cache when its `.meta` file is. Each file is written under another name, then renamed.

## The forms

The cache also keeps the form of each module of the checker, in the binary form (`.sndf`), so a build lowers again only the modules that changed:

```
<cache>/forms/<k0k1>/<key>
```

The key of a module's forms is a hash of:

- the compiler and the system,
- the manifest of the module's package,
- the text of every file of the module,
- the surface of each module it reads: those it imports, again and again, those of its own package, and core,
- the answers of the interpreter to the known calls of the unit's derives.

So a change inside a body lowers its own module again, and no other. A change to a signature lowers the modules that read it too. Nothing in a form is a number of the table of the whole program, so an entry serves every program that has the module.

An entry has the same bytes whatever program made it, so a build gives the same program with an empty cache and with a filled one. What else a form depends on is part of its key: a build with no copies of marked functions (`SNDL_SPECIALIZE=off`) has keys of its own. The runtime is lowered with the options of the program, since both keep core under one key.

An entry is a few lines of text, then each form after a line `file <bytes>`. It lists the modules its lowering reached, so the order of the modules is the one a full lowering gives. The form of a copy of a function marked `@specialize` that the module calls follows a line `copy <bytes>`: each module that calls a copy keeps it, and the program takes one. A module that calls `embed` is not kept. A form that is damaged, or of another version of the format, is not read, and its module is lowered again. `formBytes` and `formOf` are the only functions that know the format. The tool of `compiler/form` prints an entry as text, with `main print <entry>`.

An empty file `<key>.<mods>.none` says that no form of a program that loads the modules `<mods>` reached the module.

## The surfaces

The cache keeps the surface of each module (`compiler/check/README.md`), under a hash of the compiler and of the texts of the module's files, with the hash of the surface itself:

```
<cache>/surface/<k0k1>/<key>
```

`surfaceHash` gives that hash. The keys of the other modules hold it and not the text of the module.

`sndl build`, `check`, `test`, `run` and `eval` load a unit in one way (`surfaces.sndl`):

1. Each file of the unit and its dependencies is read, and each module of a dependency takes its surface from the cache.
2. The key of each module is worked out. A module is read from its files when the cache has no mark that it is right, or, where the program is lowered, not its form.
3. The unit is checked, then the modules of its dependencies that were read from their files.
4. When a rule or the lowering asked for a body that was cut, that module is read from its files too, and the unit is checked again.

So a build checks and lowers only what changed. A module of the unit itself has a mark of its own, an empty file under `checked/`, once a check of the unit found no error and no message in that module. While its key holds, the module is read by its surface as well. These are always read from their files: the module with `main`, a module with a warning, one that calls `embed` outside an `include`, and every module of a run of tests. The key of a module holds the surfaces of all modules of its package, so the rules that look at several modules see each change of a declaration. When a derive of the unit has a known call, every module is.

Beside the surfaces are the tables of the checker (`tablesIn`): core's part of a table, worked out, and the trees of each other surface.

```
<cache>/table/<k0k1>/<key>
```

An entry lies there as it lay in the memory of the compiler that made it (`imageOf` of `compiler/source`), so reading one costs no more than a copy. The hash of the compiler is in its key, since no other compiler may open it. An entry holds the sum of its words, and one with a wrong sum is not used.

The cache also keeps the text that the block of each `include` gave (`include.sndl`):

```
<cache>/include/<k0k1>/<key>
```

The key is a hash of the compiler, the target, the manifest, and the block with the imports it sees. The entry has the lines of an index for the packages the block used and the files it embedded, then the text. The block runs again when a line no longer holds. The index of a program has the same lines.

`checkedUnit` gives a unit that is checked, and `programOnMachine` one that is ready for the interpreter too. With no cache they read every module from its files.

## The declarations alone

`declaredUnit` loads a package or a file as a build does, with its dependencies read by their surfaces, and checks it as far as the declarations. No body is checked. `sndl doc` reads the table it gives: a public function writes its exits and its needs, so a signature is whole without its body.

```
pub fn declaredUnit(o: Options): Db
    needs Fs, Process, Env, Clock,
      Console
```

## The dependencies

An error of the checker in a dependency stops a build, as one in the unit's own files does, and its message names the package. A package of `std/` is a dependency, and so is core. Warnings of a dependency are not shown. The cache keeps a file for each module of a dependency that has no error:

```
<cache>/checked/<k0k1>/<key>
```

The key is made as that of the module's forms, so a module is checked when a build first meets it, and again when a file of it or a surface it reads has changed. A module that uses `@total` is checked again for any change of a module it reads, since the rule follows calls. The file holds the facts of the module, which X17 and X22 ask for, so these rules read no body of a dependency.

## The index

Two indexes let a build skip the checker:

```
<cache>/front/<k0k1>/<key>
<cache>/unit/<k0k1>/<key>
```

- The front index keeps the forms of the runtime, as binary forms, with the files and folders its check read. While none changed, the runtime is not checked.
- The unit index of a build keeps the objects it linked and its program object, under a key of the options, of what `[build]` in the manifest changes, and of the working folder. While no file or folder the build read has changed, the next build links them and checks nothing.

A file is known by the hash of its text, a folder by the names in it, from the folder of each file up to its package's root, so a new file or module is seen. A unit whose files call `embed` has no index.

## The start of the interpreter

The cache keeps the core library ready for a run
on the interpreter, so `sndl eval` neither reads
the bodies of core nor lowers it:

```
<cache>/start/<k0k1>/<key>
```

The key is a hash of the compiler, the target,
the working folder and the folder of the standard
library. An entry holds the surface of core with
its hash, the forms of core after compile time,
as binary forms, the names `@when` gave, and the
files and folders the check of core read. It is
read while none of those changed.

```
pub data Start = (
  core: List<check.SurfaceFile>,
  hash: Str,
  ready: eval.Ready)

pub fn keptStart(o: Options): Option<Start>
    needs Fs, Clock
pub fn keepStart(o: Options, db: check.Db,
    ct: eval.Compiled)
    needs Fs, Clock
pub fn surfaceHash(
    files: List<check.SurfaceFile>): Str
```

- `keptStart` reads the entry, or gives `None`.
- `keepStart` writes it after a run that lowered
  core or read its form from the cache. It writes
  none when core is the unit.
- `surfaceHash` is the hash of a surface.

The forms of core do not depend on the program,
since core is the first module of every table.

A program itself is kept there as well, after a
start that found no message:

```
pub fn keptProgram(o: Options)
    : Option<eval.Compiled> needs Fs, Clock
pub fn keepProgram(o: Options,
    p: OnMachine, ct: eval.Compiled)
    needs Fs, Clock
```

- The entry has the forms of the program after
  compile time, with the units alone that a run of
  `main` can reach (`eval.shaken`), and the files
  and folders the check read. While none of those
  changed, the next start checks and lowers
  nothing.
- A program whose files call `embed` has no entry.

## The name of the compiler

Every key holds a hash that names the compiler.
`programId` gives it for a program file: the build
id that our linker writes into a program for Linux,
which is in the first two pages of the file, or a hash of
the whole file.

## Ready-built files

A toolchain can carry the first entries of the cache, so the first build on a machine does not make them:

```
<ready>/linux-x64/index
<ready>/linux-x64/front
<ready>/linux-x64/obj/<key>.o
<ready>/linux-x64/obj/<key>.meta
```

- `front` is the front index: the forms of the runtime.
- `obj/` has the objects of the runtime and of the library, under the keys of the cache.
- `index` names the compiler that made them, and the hash of each file. Its last line is the hash of the index itself.

There is one folder for each system and processor. Linux has one for both C libraries.

A build looks in the cache first, then here, and copies what it uses into the cache. It never writes here.

Nothing stale is used:

- The folder is refused as a whole when another compiler made it.
- The front holds only while every file and folder it was made from is the same.
- An object is found by its key, which holds the text of its module's form and the surfaces it reads.
- A file that does not have its hash is left out.

What is not used is made, as with no such folder, and the program has the same bytes. `--verbose` says how much of a build was ready-built, or why nothing was.

The hashes find damage, not an attacker. The folder is trusted as the compiler beside it is.

The paths in it are those of the toolchain, as `runtime/src/...` and `std/...`, so it holds wherever the toolchain is put. A program names the files of the runtime in the same way.

`makeReady` makes the folder of a target.

## Pruning

Past the bound, at most once an hour, a build removes the entries used longest ago until the cache is three quarters of the bound. An entry is the files of one key. A build that uses an entry writes its meta file again when it is more than an hour old, so the time of an entry is when it was last used. A temporary file older than a day goes too.

## Checks

`compiler/build/scripts/check-cache.sh` builds a small app and a library after each of a list of edits: a body, a new function, a field, a line in core. Each time the program built with the cache must have the same bytes as the one built with none, and print what it should. It prints how many objects each build made.

`compiler/build/scripts/check-options.sh` checks the keys of `[build]` in a manifest on Linux x64: what each one changes in a program, that a target's section wins, and that a changed key builds again with the same cache.

`compiler/build/scripts/check-threads.sh` checks `threads`: the same program and the same cache for 1, 2, 3 and 9 threads, the same messages of the checker for 1 and 4 threads with a cache and with none, the same output of `sndl test` for 1 and 4, the same message when an object cannot be written, and a build that is interrupted.

`compiler/build/scripts/check-files.sh` checks the key `files` on Linux x64: where an app's and a library's files land, that a program and a library find them, what a second build copies and removes, and what stops a build.

`compiler/build/scripts/check-growth.sh` checks that a check and a build of twice the source take about twice the time, over programs it writes itself. It fails above a ratio of 3.4, where a straight line is near 2 and a square near 4.

`cli/scripts/check-ready.sh` checks the ready-built files with the tool.

`sndl test compiler/build` runs the tests of the hash, the meta files, the index of the ready-built files, the names of targets, the files of notices, the index of a build, and the addresses, commits and paths of packages from git.
