# The manifest: package.toml

Every package has a file `package.toml` at its root. It is the manifest: what the package is, what it exports, what it uses and how it is built. This page lists every section and every key. [Packages](03-packages.md) has what a package is, and the layout of its folders. A program of one file has its manifest in the file: [Program files](08-program-files.md) says which keys it takes.

```
# package.toml
[package]
name    = "acme/billing"
version = "1.4.0"
kind    = "library"
exports = ["billing", "billing.tax"]

[dependencies]
"acme/yaml"  = "1.0"
"acme/money" = { path = "../money" }
```

## The format

The manifest is TOML, version 1.1. A comment starts with `#` and runs to the end of the line.

- A key the tool does not know is an error, so a misspelled key is found.
- A name with a slash or a dot is quoted, as `"acme/yaml"` or `"encoding.text"`.
- A path is relative to the folder of the manifest, and is written with `/` on every system.
- A list or an inline table may span lines, and may end with a comma. TOML 1.1 allows both.

```
exports = [
  "core.list",
  "core.map",
]
```

## The sections

```
[package]           what the package is
[dependencies]      what the code uses
[dev-dependencies]  what tests use
[include-dependencies]
                    what `include` uses
[preludes]          names for import m { * }
[imports]           imports of every file
[vars]              build variables
[native]            a native package's lib
[build]             how a program is built
[build.TARGET]      the same, for a target
[app]               how an app runs
[app.TARGET]        the same, for a target
[app.service]       a service's registration
[library]           what a library brings
[library.TARGET]    the same, for a target
[publish]           what the archive holds
[licenses]          the licenses allowed
```

Only `[package]` is required. A section with no keys is the same as no section.

**A key that is not built is refused.** The tool reads every key of this page. A build stops at one that this version does not build, and names it, since a line that does nothing misleads:

```
package.toml: vars.port: a build variable
is not built yet in this version
```

These are refused in version 0.1, and come in a later version:

```
kind = "c-library"     [package]
toolchain              [package]
[vars]                 with a variable
entry, stopTimeout     [app], [app.TARGET]
interface              the same, but "console"
[app.service]
```

## [package]

```
[package]
name      = "acme/billing"
version   = "1.4.0"
kind      = "library"
exports   = ["billing", "billing.tax"]
toolchain = "1.4"
```

| Key | Type | Required | Says |
| --- | --- | --- | --- |
| `name` | text | yes | The group and the name |
| `version` | text | yes | The version, as `1.4.0`, or `workspace` |
| `kind` | text | no | `library`, `app`, `native`, `c-library` or `test` |
| `exports` | list of texts | no | The modules other packages see |
| `toolchain` | text | no | The toolchain version to build with |
| `entry` | text | no | Under `[app]`, not here |

**`name`** is a group and a name, joined by `/`: `acme/billing`. Each is lower case letters `a` to `z`, digits and `-`. In an `import` and in the names of the source folders a `-` is written `_`: the package `acme/time-zones` has `src/time_zones/`, and is imported as `acme/time_zones`. The manifest does not say who may use a group: a registry does. The project's own groups are `std`, `sndl` and `ext`, as [Levels and distributions](01-levels-and-distributions.md) lists.

**`version`** is a version of [Semantic Versioning 2.0.0](https://semver.org): three numbers, major, minor and patch, then a pre-release after `-` and a build after `+`, if it has them. The author writes it, and the compiler checks it against the exported surface: if the surface changed incompatibly and only the patch number was raised, the build fails. Until 1.0 a raised minor number may break.

```
version = "1.4.0"
version = "2.0.0-rc.1"
version = "0.9.0-dev.20261231+a1b2c3d"
```

- A pre-release is before its release: `2.0.0-rc.1` is before `2.0.0`, and after `2.0.0-beta`.
- The build does not count when two versions are compared. The lockfile and the notices keep it.
- `version = "workspace"` takes the version from the `[package]` table of `workspace.toml`, so the number of a repository with many packages stands once. It is an error in a package that is no member of a workspace, or of one that gives no version.
- The package [`std/semver`](../../std/semver/README.md) reads and compares versions, for any program.

**`kind`** is what the build makes. It is `library` when absent. [Packages](03-packages.md), "Package kinds", has what each produces.

```
library         the sequent form
app             an executable
native          a C library's built files
c-library       a C library from Sendurel
test            nothing: tests and helpers
```

**`exports`** lists the modules another package may import, by their path under `src/`, as `billing.tax`. A `pub` declaration of a module not listed is seen inside the package only. A library with no `exports` exports nothing.

- An import of a module that is not listed is a compile error, which names the package and the module.
- The tests of a package, also those under `tests/`, import any module of it.
- A package of kind `test` lists the helper modules that others import.

**`toolchain`** pins the toolchain version. The tool fetches and uses that version. The same number covers the standard library, so `std` packages are not listed as dependencies.

### The describing keys

They say what a package is, for the registry, the document site and `sndl audit`. The compiler reads none of them.

```
[package]
description = "Invoices and totals"
license     = "Apache-2.0"
authors     = ["Ada Example"]
repository  = "https://example.org/b"
homepage    = "https://example.org"
keywords    = ["invoice", "tax"]
readme      = "README.md"
license-files = ["LICENSE-MIT"]
```

| Key | Type | Says |
| --- | --- | --- |
| `description` | text | One line of plain text |
| `license` | text | An SPDX license expression |
| `authors` | list of texts | The authors |
| `repository` | text | Where the source is |
| `homepage` | text | The package's site |
| `keywords` | list of texts | Words to find it by |
| `readme` | text | The page a registry shows first |
| `license-files` | list of texts | License files with other names |

- `description` and `license` are required by `sndl pack`. No key is needed to build.
- `license` is an expression such as `MIT OR Apache-2.0`.
- `readme` is `README.md` when the key is absent.
- `license` names every license in the package, joined with `AND`, the licenses of third-party code included. A long expression may span lines.
- The files at the package root named `LICENSE`, `LICENCE`, `NOTICE` or `COPYING`, with any ending and in any letter case, are found without a key. `license-files` adds others.
- `license = "workspace"` takes `license` and `license-files` from the `[package]` table of `workspace.toml`. Its paths are read from the workspace root. Publishing copies the files into the archive, so each archive stands alone.
- `NOTICE` holds the texts that a program with the package's code must carry: those of third-party code. A file with such code says so on its first lines, with `SPDX-License-Identifier` and `SPDX-FileCopyrightText`. Publishing checks that each license a file names is in `license`.

```
# std/math/package.toml
[package]
name    = "std/math"
license = """
  Apache-2.0 WITH LLVM-exception
  AND SunPro AND BSD-2-Clause"""
```

## [dependencies]

Each line names a package the code imports, and says where it comes from.

```
[dependencies]
"acme/yaml" = "1.0"
"acme/http" = { version = "2.1",
                allow = ["Net"] }
"acme/money" = { path = "../money" }
"acme/csv" = {
  git = "https://example.org/csv",
  tag = "v1.2" }
"dbkit/sqlite" = {
  version = "0.9",
  allow = ["Fs"],
  grant = ["native", "unsafe"] }
```

The key is the package's name. The value is a version, or a table with these keys:

| Key | Type | Says |
| --- | --- | --- |
| `version` | text | The versions it accepts |
| `path` | text | Its folder, in place of a version |
| `git` | text | The address of its git repository |
| `tag` | text | With `git`: the tag to build |
| `rev` | text | With `git`: the commit to build, by its whole name: 40 digits, or 64 in a repository of SHA-256 |
| `url` | text | The path of its archive, a file `.sndlib` |
| `allow` | list of texts | The effects it may use |
| `grant` | list of texts | What it may do beyond checking |

- A bare text is the same as `{ version = "..." }`.
- **`version`** accepts the same major number, at or above what is written: `"1.0"` takes 1.0.0 up to, not including, 2.0.0. Before 1.0 the minor number counts as the major: `"0.9"` takes 0.9.0 up to 0.10.0. The lockfile pins the one picked.
- **A pre-release is taken only by a line that names one** of the same three numbers. `"2.0.0-rc.1"` takes 2.0.0-rc.2, 2.0.0 and 2.1.0, and not 2.1.0-rc.1. `"2.0"` takes no pre-release. An extended package has a rule of its own, below. A build in the line, after `+`, is allowed and does not count.
- **`path`** is the folder of the package, relative to this manifest. The tool reads the manifest there, in turn, and builds the package from its source.
- A line may have both `version` and `path`. The build uses `path`, and the published package keeps `version`. A package with a `path` line that has no `version` cannot be packed.
- **`git`** fetches the package from a git repository, at a `tag` or a `rev`, one of the two. A branch is not accepted: the build says exactly which code it took. The lockfile pins the commit. "Dependencies by git", below, has the rest.
- **`url`** takes the package from one archive, a file. The lockfile pins the hash of the archive. "Dependencies by an archive", below, has the rest.
- `path`, `git` and `url` exclude each other.
- **`allow`** caps the effects the package may use. If it starts needing another in an update, the build fails.
- A dependency with no `allow` may use no effect. A package that needs one fails the build until the line names it. The lockfile records what the lines allow each package.
- An effect counts when the toolchain supplies a provider for it, as `Fs`, `Clock`, `Random`, `Entropy` or `Console`. A package uses one when a function of it needs it, or when its code reaches such a provider, as `fs.hostFs`, itself or through a function it calls. An effect whose provider only a caller can write, as `Yield` or an effect the package declares, needs no line.
- **A list of the toolchain names the effects that need no `allow`.** Today it has one, `Log` of `std/log`. A dependency that needs `Log` builds with no line for it, and `sndl pack` does not list `Log` among the effects of a package. It stays a need in the signatures, and the program chooses where the entries go. Another effect of the same package, as `Fs`, still needs its line. The list is the file `resources/no-allow.toml` of `std/core`, and a package cannot add to it.
- **A call of `debugPrint` counts as a use of `Console`.** A dependency that calls it needs `allow = ["Console"]`. The package that is being built calls it with no line.
- What a dependency's own dependencies use counts as its own: its line names everything that comes with it.

```
the package `acme/yaml` uses the effect
`Net`, and its line in [dependencies] does
not allow it: `fetch` needs it; write
allow = ["Net"]
```
- **`grant`** permits linking native code, `unsafe` and the others. [Packages](03-packages.md), "Grants", has the four: `native`, `unsafe`, `builtin` and `asm`.
- A grant that is missing fails the build. As with `allow`, what a dependency's own dependencies use counts as its own. The lines of `[dev-dependencies]` need their `allow` and `grant` too, for what the tests use.

```
the package `dbkit/sqlite` needs the grant
`unsafe`, and its line does not give it: it
uses `unsafe`; write
grant = ["native", "unsafe"]
```
- A package of `std` is not listed. Its version is the toolchain's. `sndl/runtime` is part of the compiler, and no line may name it. A package of `ext` is listed, with a version alone.

Inside a package, an import names a dependency by the name the line gives it:

```
// src/billing/totals.sndl
import acme/money { Money }
```

An import of a package that only a dependency lists is an error, since the package may leave the build with that dependency's next version. A package you import has a line of its own:

```
`acme/money` is not in the [dependencies]
of this package: a package it depends on
uses it; add a line for it
```

**A path dependency** is how the packages of one repository use each other. The compiler's libraries do:

```
# compiler/syntax/package.toml
[package]
name    = "sndl/syntax"
version = "0.1.0"
kind    = "library"
exports = ["syntax"]

[dependencies]
"sndl/source" = { path = "../source" }
```

### Dependencies by git

```
[dependencies]
"acme/csv" = {
  git = "https://example.org/csv",
  tag = "v1.2.0" }
```

`sndl add` writes such a line. The first command that needs the package fetches it, with the program `git`, which must be on the machine.

- The address is `https://`, `ssh://`, `file://` or `user@host:path`. An address with `http://` or `git://` is refused, since nothing says who answers.
- The package is the one of that name at the root of the repository, or a member of the `workspace.toml` there. So one repository may hold several packages, and a line names no folder.
- A path dependency of a package from a repository is read from the same commit. A path that leaves the repository is an error.
- The files are the bytes git holds. No setting of the machine, line ending or filter changes them. A symbolic link is a file with its target as text, and a submodule is left out.
- The lockfile pins the commit. A tag that is moved later changes nothing until the line changes.
- With `version` beside `git`, the version of the package found must be one it accepts.

### Dependencies by an archive

```
[dependencies]
"acme/csv" = {
  url = "../dist/acme.csv-1.2.0.sndlib" }
```

The archive is a file that `sndl pack` wrote. [Packages](03-packages.md), "Published form", has what it holds. `sndl add` writes such a line.

- The address is the path of the file, relative to this manifest.
- An address of the web is not supported yet, and a build refuses it. Fetching from `https://` comes when the standard library has it.
- The first command that needs the package writes the hash of the archive into `package.lock`. From then on an archive with another hash stops the build. The line itself holds no hash.
- `sndl add acme/csv --url <file>` takes the archive as it is now, and pins it anew.
- With `version` beside `url`, the version of the package found must be one it accepts.
- An archive that is damaged, or is no archive of a package, is refused, and nothing of it is used.
- Each build reads the file while it is there, so a change of it is seen. Without it, the build takes the package from the cache.
- Only a package in a folder may have such a line. One that is itself from an archive or from git may not.

```
the address `https://example.org/csv.sndlib`
is not supported yet: [...]
```

**One name is one package in a build.** What a package you depend on asks for is fetched too. When two of them ask for a different tag, commit or archive of one package, the build stops and names both. A line for the package in your own `[dependencies]` settles it: the lines of your own manifest win over those of the packages it uses. That line may also be a `path`, to work on a package in place.

```
two different packages `acme/csv` are
asked for: [...] a line for it in your own
[dependencies] settles it
```

**A version alone** names a package of a registry. None is there, so such a line is an error, but for a package of the group `ext`.

**A package of `ext`** is named by a version alone. The extended packages come with the toolchain, in the folder `ext/` beside `std/`, and the tool takes the package from there. The version must fit the one that is there.

```
[dependencies]
"ext/events" = "0.1"
```

```
this toolchain has no package
`ext/event`; it has `ext/events`
```

- An extended package is a dependency as any other: it has a line, it may use no effect that the line does not allow, and its notices go with the program.
- An extended package names another extended package the same way, in its own manifest.
- A package that moved from `ext/` into `std/` needs no line any more. A line or an import that still names it under `ext/` is told of the package of that name in `std/`. An import of a package that `ext/` has, with no line for it, is told of the line.
- `sndl add ext/events` writes the line, with the version of the one that is there: its first two numbers.
- A pre-release of the toolchain's own package fits where its release will: `"0.2"` takes 0.2.0-dev. The line can bring no other, since the toolchain settles which one is there.
- The line stays as it is when the extended packages come from a registry.

## [dev-dependencies]

The same lines as `[dependencies]`, for the tests only: the `tests/` folder and `.test.sndl` files. The build of a program does not read them.

```
[dev-dependencies]
"acme/testkit" = "1.2"
```

**A package of kind `test`** may stand here and not under `[dependencies]`, so its helpers reach no release program. Only another `test` package lists it under `[dependencies]`. A `test` package has no `[dev-dependencies]` of its own: all it uses is under `[dependencies]`.

## [include-dependencies]

The packages that only the blocks of `include comptime { .. }` use, such as one that makes source from a schema. Compile-time programming has the construct.

```
[include-dependencies]
"acme/schema" = { path = "../schema" }
```

- A line is as one of `[dependencies]`, with no `allow` and no `grant`: a block uses no effect of the host.
- The imports of such a package stand in files with an `include`, and the block alone sees them.
- A package under `[dependencies]` is there for the blocks too, and does not stand here as well.
- `sndl pack` leaves the section out. An archive holds the source the blocks gave, so a program that depends on it does not get these packages. A package from a folder or a repository runs its blocks in your build, and its lines are followed. A file `<name>.included.sndl` there must hold what the block gives.

## [preludes]

For a module, the names another package gets from `import m { * }`. Modules and imports, in the reference, has the rule.

```
# std/encoding/package.toml
[preludes]
encoding          = []
"encoding.text"   = ["base64", "hex"]
"encoding.binary" = ["uvarint", "varint"]
```

- The key is the module's path. The value lists bare names it declares.
- A module with no entry has no prelude, and `*` on it from another package is a compile error. An empty list is a prelude with no names.
- Adding a name to a prelude is a breaking change.
- The text `"all"` in place of the list is every public name of the module. Any other text is an error.

```
# a package of bindings
[preludes]
numpy = "all"
```

- With `"all"`, each new public name of the module is a breaking change: it may hide a name in a file that imports `*`.
- A name that `*` brings and that hides one of core is a warning in the file that imports it, as for any prelude.

## [imports]

Imports that every file of the package has, as if written at its top.

```
[imports]
all   = ["std/log",
         "billing.money { Money }"]
tests = ["std/test { * }"]
```

| Key | Applies to |
| --- | --- |
| `all` | Every source file |
| `tests` | `.test.sndl` files and `tests/` |

- Each entry is written as the text after `import` on an import line.
- A file's own imports and declarations come first.
- An entry that would bind a prefix or a name that the file's own imports bind is left out, and so is the module of the file itself.
- They apply to this package only, never to the packages that use it.

## [vars]

Build variables: values that compile-time code reads as `build.vars.NAME`. Builds and targets has the rule.

```
[vars]
telemetry = false
apiBase   = "https://x.example"
retries   = 3
port      = { type = "U16",
              default = 8080 }
```

- The value is the default, and its type comes from it: `true` and `false` are a `Bool`, a text a `Str`, a whole number an `Int` and a number with a point a `Float`.
- A table gives a type the value does not: `{ type = "U16", default = 8080 }`.

## [native]

Only for `kind = "native"`. A native package holds a C library and no Sendurel code: its built files for each target, its license and notice files, and data it needs. A package that binds the library depends on the native package, and its `extern "C" lib "NAME"` finds the library through that dependency.

```
# ext/zlib/package.toml
[package]
name    = "ext/zlib"
version = "1.3.1"
kind    = "native"
license = "Zlib"

[native]
lib      = "z"
link     = "static"
provider = "bundled"
source   = "https://example.org/z.tar.gz"

[native.windows]
link     = "shared"
provider = "system"
system   = "zlib1.dll"

[native.macos]
link     = "shared"
provider = "system"
system   = "/usr/lib/libz.1.dylib"
```

| Key | Type | Says |
| --- | --- | --- |
| `lib` | text | The name `extern "C" lib` uses |
| `link` | text | `static` or `shared` |
| `provider` | text | `bundled` or `system` |
| `source` | text | Where the carried files came from |
| `hash` | text | The hash of what is at `source` |

- `lib`, `link` and `provider` are required, and a package of another kind has no `[native]`.
- `link` and `provider` together are the way the library links. The pair of `[native]` is for each target that gives none of its own.
- Three ways link: a `static` library that is `bundled`, a `shared` one that is `bundled`, and a `shared` one of the `system`. A static library of the system is an error.
- One native package provides a library in a build. Two that name the same `lib` are an error, so two bindings share one copy and one version.
- The version is the library's own. A rebuild from the same source adds build data: `3.4.1+2`.
- A package that binds the library needs the grant `native` from its users. The native package has no code to grant.
- The build does not read `source` and `hash`.

**`[native.TARGET]`** says what differs on a target. `TARGET` is `linux`, `windows` or `macos`, one with the processor, such as `linux-arm64`, or the full name of a Linux target, such as `linux-x64-musl`. The longest name wins.

| Key | Type | Says |
| --- | --- | --- |
| `link` | text | `static` or `shared`, for this target |
| `provider` | text | `bundled` or `system`, for this target |
| `file` | text | The carried file's name in the folder of the target |
| `system` | text | The name the system's loader looks for |
| `needs` | list of text | Libraries of the system that the carried one calls |
| `source` | text | Where the files of this target came from |
| `hash` | text | The hash of what is at `source` |

- A section that gives `link` gives `provider` too. The pair comes from the longest section that has one, then from `[native]`.
- `file` is for a file that the package carries. It counts from the section that gives the way and from the longer ones.
- `system` and `needs` each come from the longest section that has the key.

**A carried library** is in the package, one file in the folder of its target:

| | Static | Shared |
| --- | --- | --- |
| Linux | `lib<NAME>.a` | `lib<NAME>.so` |
| macOS | `lib<NAME>.a` | `lib<NAME>.dylib` |
| Windows | `<NAME>.lib` | `<NAME>.dll` |

```
ext/zlib/
  package.toml
  LICENSE
  native/
    linux-x64-musl/libz.a
    linux-x64-glibc/libz.a
    linux-arm64/libz.a
    macos-arm64/libz.a
    windows-x64/z.lib
    windows-arm64/z.lib
```

- The folder is `native/<target>/`, by the full name, such as `linux-x64-musl`. With no such file, `native/linux-x64/` serves both C libraries of that processor.
- A `file` replaces the usual name. It may name folders below the target's, and no others.
- The license and notice files of the package go into the notices file of a program that links a carried library.
- A static library links into every program. It is an archive of objects in the target's own format: ELF, COFF or Mach-O. An archive that MinGW made, `libz.a` with COFF inside, is named with `file`.
- A shared library goes beside a program that loads libraries: any but a self-contained one for musl. A program for Windows needs no import library, since the build reads the DLL. A library for macOS is of arm64 alone, not a universal file.

**A library of the system** has no files in the package. `system` is the name the system's loader looks for, and on macOS a full path. A target whose way is the system's and that has no `system` is an error of the build. A program owes no notice for the library.

A section may have `system` beside a carried file. A build on the system, with `link = "system"` under `[build]`, then names the system's copy and leaves the carried file out.

**`needs`** lists the shared libraries of the system that a static library calls:

```
[native.linux]
needs = ["libm.so.6", "libdl.so.2"]

[native.windows]
needs = ["kernel32", "ws2_32"]

[native.macos]
needs = ["Security.framework",
  "/usr/lib/libz.1.dylib"]
```

- **On Linux** an entry is the name the loader looks for. A program for glibc names them. With musl the list is not read: the C library is inside the program, or is the one file of the machine's musl.
- **On Windows** an entry is one of the DLLs that every Windows has, by its name without `.dll`. The toolchain has a list of the names that each gives, `vendor/windows/names.txt`. A function of the C library needs no entry. A function of a DLL that the list lacks is an error of the build, which names the DLL.
- **On macOS** an entry is a full path, or the name of a framework of the system, as `Security.framework`. The program loads each, and a name is looked for in all of them when the program starts.
- A self-contained build takes only what is a part of the system: the files of glibc itself, a DLL of Windows, a path under `/usr/lib/` or `/System/` of macOS. Another one needs `link = "system"`.

Builds and targets, "Native libraries", has the rest.

## [build] and [build.TARGET]

How a program is built. `[build]` is for every target, and `[build.TARGET]` for one, as `[build.linux]`.

A target is `linux`, `windows` or `macos`, alone or with a processor: `-x64` or `-arm64`, as `linux-x64`. A name alone covers every processor. For each key the longest name that has it wins: `[build.linux-x64]`, then `[build.linux]`, then `[build]`. The same names stand in `[app.TARGET]`. Any other name is an error, and so is a value of `link` or `restart` that its table does not list.

```
[build]
symbols = false
maxStack = "256 MB"

[build.linux]
link = "self-contained"
shadowStack = false

[build.linux-arm64]
signReturns = false
```

| Key | Values | Says |
| --- | --- | --- |
| `link` | `self-contained`, `system` | A program that needs nothing installed, or one over the system's libraries |
| `signReturns` | `true`, `false` | Whether functions sign the return addresses they put on the stack |
| `shadowStack` | `true`, `false` | Whether the program asks the system for a shadow stack |
| `symbols` | `true`, `false` | Whether the program's file holds the names of its functions and the data for a debugger |
| `maxStack` | a size, as `"256 MB"` | How much the stack may hold |
| `spdx` | `true`, `false` | Whether a release build writes the bill of materials beside the program |

`self-contained` is the default. Builds and targets, "Executables and the system interface", has what each means.

**`signReturns`** is `true` when absent. It is for Linux and Windows on ARM64. A program that needs the last bit of speed may turn it off, and then a return address that was overwritten is not caught. [Native code](../internals/06-native-code.md), "ARM64", has what signing does.

**`shadowStack`** is `true` when absent. It is for Linux and Windows on x64, where the processor can keep the return addresses a second time. With `false` a program for Linux does not ask the kernel for one, and a program for Windows is not marked as one that works with them. A program needs that when a library of C it links leaves frames in its own way, since a shadow stack stops such a program: one that switches stacks by itself, or calls `longjmp` of a C library that does not know shadow stacks. A return address that was overwritten is then not caught. [Native code](../internals/06-native-code.md), "The marks of the program", has the rest.

**`symbols`** is `true` when absent. With `false` the file of a program for Linux or macOS has no table of the names of its functions and data, and no lines and frames for a debugger, which makes it smaller. A program for Windows never has that table, and with `false` it has no lines and frames for a debugger. `sndl build --strip` does the same for one build.

- The program runs the same. The trace of a bug names functions, files and lines from tables of the program's own, which stay.
- A debugger, a profiler and `nm` show addresses where they showed names.

**`maxStack`** is how much all segments of the stack may hold together, 1 GiB when absent. Past it is the bug "the stack is full". It bounds the stacks that run, and those of tasks and generators that wait. A kept continuation that waits is memory of the program, as an object is: when many wait, the oldest are put away, and they do not count. It is a text: a whole number and a unit, `KB`, `MB` and `GB` in thousands, or `KiB`, `MiB` and `GiB` in 1024s. The least is `"1 MB"`.

- The variable `SNDL_STACK_MB`, in megabytes, wins over the manifest when the program runs, since who runs a program knows the machine.

**`spdx`** is `false` when absent. With `true` a release build writes `<program>.spdx.json` beside each program: the document of `sndl audit --spdx`. [Packages](03-packages.md), "What a program says of itself", has what it holds.

**Where a key stands.** A key under a target where it would do nothing is an error, since such a line misleads: `signReturns` under a name that is only x64 or macOS, and `shadowStack` under one that is only ARM64 or macOS. `[build]` may hold any of them; it says something only for the targets that have the thing.

**Whose manifest counts.**

- The manifest of the program decides, for all of its code: the packages it uses, `std` and the runtime. The same key in the manifest of a dependency does nothing there, so a library cannot take a protection from a program.
- The tests of a package are built as its own manifest says.
- A file that is in no package is built with every key absent, but for those in its own `//:` lines.

## [app]

Only for `kind = "app"`.

```
[app]
interface   = "service"
entry       = "tools.migrate.main"
stopTimeout = "30s"

[app.linux]
interface = "console"
```

| Key | Type | Says |
| --- | --- | --- |
| `interface` | text | `console`, `window` or `service` |
| `entry` | text | Another function to start at |
| `stopTimeout` | text | For a service: how long a stop may take |
| `files` | list | Files that the build copies beside the program |

- `interface` is `console` when absent.
- `entry` is `main` of the root module when absent.
- `[app.TARGET]` takes the same keys for one target, as `[app.linux]` or `[app.windows]`, and wins over `[app]` there.

**`files`** names what the build copies beside the program. An entry is a path, a pair of `from` and `to`, or a line for the files of a library.

```
[app]
files = [
  "settings.toml",
  { from = "assets/levels", to = "levels" },
  { from = "assets/**/*.png", to = "img" },
  { package = "acme/fonts", to = "fonts" },
  { package = "acme/maps", skip = true },
]
```

| Entry | Says |
| --- | --- |
| A path | A file, a folder or a pattern of the package. It keeps its path from the root of the package |
| `from` and `to` | `from` is a file, a folder or a pattern of the package. `to` is its place under the folder of the program |
| `package` and `to` | The folder for the files of that library. `"."` is the folder of the program |
| `package` and `skip = true` | The files of that library are left out |

- A path is written with `/`. `from` stays in the package, and `to` stays under the folder of the program: a path from the root, a drive or a `..` that leaves is an error.
- For a file or a folder, `to` is its new path, with its name. For a pattern, `to` is a folder, and `"."` is the folder of the program.
- Two files or folders with one `to` are an error, and so are two entries for one library.
- `files` under `[app.TARGET]` replaces the list of `[app]` on that target.

[Packages](03-packages.md), "Files beside the program", has the rules.

**`[app.service]`** is what the build tool writes into the registration of a service: a systemd unit, a launchd list or a Windows service entry.

```
[app.service]
name        = "acme/billing"
description = "Billing API"
restart     = "on-failure"
```

| Key | Type | Says |
| --- | --- | --- |
| `name` | text | The service's name |
| `description` | text | One line for the service manager |
| `restart` | text | When it is started again: `never`, `on-failure` or `always` |

[Packages](03-packages.md), "App interface" and "Services", has the rules.

## [library]

Only for `kind = "library"`.

```
[library]
files = [
  "data/names.txt",
  { from = "data/glyphs/*.bin", to = "glyphs" },
]

[library.windows]
files = ["data/names-windows.txt"]
```

| Key | Type | Says |
| --- | --- | --- |
| `files` | list | Files of the library that a build copies for a program that uses it |

- An entry is a path, or a pair of `from` and `to`, as under `[app]`. A library has no entry for another package.
- `to` is a place under the folder that the app gives the library's files.
- `[library.TARGET]` replaces the list for one target.

[Packages](03-packages.md), "Files beside the program", has the rules.

## [publish]

What the archive of a package holds, as `sndl pack` writes it.

```
[publish]
docs  = true
files = ["data"]
```

| Key | Type | Default | Adds |
| --- | --- | --- | --- |
| `source` | true or false | true | `src/` |
| `docs` | true or false | true when `docs/` exists | `docs/` |
| `files` | list of texts | empty | Other paths, each a file or a folder |

- The manifest, the readme and the license files are always in. Tests and benchmarks never are.
- A file that the code reads with `embed` must be named in `files`, itself or by its folder. `pack` names each one that is not.
- `source = false` is refused by `pack`: a package is published with its source.

Two more keys stand in the manifest of an archive. `pack` writes them, and an author does not:

| Key | Type | Says |
| --- | --- | --- |
| `effects` | list of texts | The effects the package uses |
| `grants` | list of texts | The grants it needs |

They tell a reader what to write into `allow` and `grant`. No build trusts them: the checker finds the uses in the code.

[Packages](03-packages.md), "Published form", has the archive.

## [licenses]

The licenses that a package of the program may have. `sndl build` and `sndl check` stop at a package with another one.

```
[licenses]
allow = ["MIT", "Apache-2.0"]
"acme/yaml" = "checked"
```

| Key | Type | Says |
| --- | --- | --- |
| `allow` | list of texts | The allowed licenses, each an SPDX name, or a name with its exception as `A WITH X` |
| a package's name | `"checked"` | The package passes, whatever its manifest says |

- `allow` is required when the section is there.
- Only the manifest of the program counts. The section in the manifest of a dependency does nothing.
- A program file takes it in its `//:` lines.
- [Packages](03-packages.md), "What a program says of itself", has how an expression is read and what the toolchain's own packages need.

## Files beside the manifest

- **`package.lock`**, beside `package.toml`, pins the exact version, content hash and approved grants and effects of every package in the build. The tool writes it.
- **`workspace.toml`**, at the root of a repository, groups several packages under one lockfile, which stands beside it.
- **A distribution file** says which packages a toolchain brings and which grants it approves. Levels and distributions has it.

The library `sndl.manifest` reads and writes the three files: the manifest, the workspace and the lockfile.

### workspace.toml

```
# workspace.toml
members = ["compiler/*", "std/*"]
exclude = ["std/core"]

[package]
version = "1.4.0"
license = "Apache-2.0 WITH LLVM-exception"
license-files = ["LICENSE"]
```

| Key | Type | Says |
| --- | --- | --- |
| `members` | list of texts | The member folders |
| `exclude` | list of texts | Folders left out |
| `[package]` | table | What the members share: `version`, which a member takes with `version = "workspace"`, and `license` and `license-files`, which it takes with `license = "workspace"` |

- A path is relative to the file, written with `/`. It has no `..`, since a member stands under the folder of the file.
- A `*` stands for any part of one folder's name: `std/*` is every folder right under `std`.
- A member is a folder with a `package.toml` that fits a pattern of `members` and none of `exclude`. A package at the root itself is a member when `members` has `"."`.
- The members are resolved together, so each package outside the workspace has one version in all of them.
- A line that names a member, in any package of the build, gets the member's folder.
- A package under the folder of a `workspace.toml` that is no member stands alone, with a lockfile of its own.
- In the folder of a `workspace.toml` with no `package.toml`, `check`, `build`, `test` and `clean` take every member in turn. `build` checks a member that is a library.
- No other key is known, so another is an error.

### package.lock

The lockfile is TOML too. The tool writes it whole, and a person does not edit it.

```
# package.lock: written by sndl
version = 1

[[package]]
name = "acme/csv"
version = "1.2.0"
git = "https://example.org/csv"
tag = "v1.2.0"
commit = "0a1b2c"
hash = "blake3:ff00"

[[package]]
name = "acme/http"
version = "2.1.4"
hash = "blake3:abcd"
effects = ["Net"]
dependencies = ["acme/csv"]
```

- `version` at the top is the format of the file, now 1. A tool refuses a format it does not know.
- Each package of the build is one `[[package]]`, in the order of their names, so two tools write the same text.

| Key | Type | Says |
| --- | --- | --- |
| `name` | text | The package |
| `version` | text | The exact version picked |
| `path` | text | Its folder, for a path dependency |
| `git` | text | Its repository, for a git dependency |
| `tag` | text | With `git`: the tag the manifest names |
| `commit` | text | With `git`: the commit built |
| `url` | text | The path of its archive, from the lockfile |
| `hash` | text | The hash of its content |
| `effects` | list of texts | The effects it was approved to use |
| `grants` | list of texts | The grants it was given |
| `dependencies` | list of texts | The packages it uses |

- A package with none of `path`, `git` and `url` comes from a registry, or is an extended package that came with the toolchain. An extended package has no `hash`: the pinned toolchain fixes its content.
- For a package from an archive, `hash` is BLAKE3 over the bytes of the archive, written `blake3:` and hex. The tool `b3sum` prints the same digits.
- For a package from a repository, `hash` is over the files of the commit: BLAKE3 over one line for each file, in the order of the paths, with the file's own BLAKE3 in hex, two blanks and the path. The tool `b3sum` prints such lines. Files with another hash stop the build.
- A package from a folder has no `hash`: it is built from its source.
- `effects` and `grants` are what the lines of your own manifest allow and grant: to the package a line names, and to every package that one uses.
- The tool writes the file when a package of the build comes from a repository or an archive. A build of folders only has nothing to pin, and gets no lockfile.
- The packages of `[dev-dependencies]` and `[include-dependencies]` are in it too.
- Commit the file. `check`, `build`, `run`, `test` and `add` update it when the manifest changes, and print each commit and each hash they pin.
- A name is locked once.

## A whole manifest

```
# package.toml
[package]
name        = "acme/invoicer"
version     = "0.3.0"
kind        = "app"
toolchain   = "0.1"
description = "Sends the month's invoices"
license     = "Apache-2.0"

[dependencies]
"acme/billing" = { path = "../billing" }
"acme/http" = { version = "2.1",
                allow = ["Net"] }

[dev-dependencies]
"acme/testkit" = "1.2"

[imports]
tests = ["std/test { * }"]

[vars]
dryRun = false

[build.linux]
link = "self-contained"

[app]
interface = "console"
```

