# manifest

The files that say what a package is and what a build used: `package.toml`, `workspace.toml` and `package.lock`, as values.

```
import sndl/manifest
```

The tool and the build read them through this library. It reads TOML with `std/toml` and versions with [`std/semver`](../../std/semver/README.md), and checks every key and its value as [the manifest page](../../docs/toolchain/04-manifest.md) says. It reads no file, so a rule that takes other files or packages to check is checked by [`sndl/build`](../build/README.md): whether a path is there, which addresses of git are taken, and which kinds of packages may stand under `[dependencies]`.

```
let m = manifest.parse(text)
  on bad(e) =>
    return failed(e.message, e.key)
for (name, d) in m.dependencies
  print(name)
```

## Mistakes

```
pub data ManifestError =
  (message: Str, key: Str, at: Int)
```

- `message` says what is wrong, as `unknown key alow`.
- `key` is the way to the key, as `dependencies."x/y".alow`, or empty.
- `at` is the byte offset of a mistake of TOML, or -1 for any other.
- A key the tool does not know is a mistake, and so is a value of the wrong type.

## package.toml

```
pub fn parse(text: Str): Manifest
    | bad: ManifestError
pub fn parseProgram(text: Str, stem: Str)
    : Manifest | bad: ManifestError
pub fn write(m: Manifest): Str
pub fn minimal(name: Str,
               v: Version): Manifest
pub fn isPackageName(text: Str): Bool
pub fn notBuilt(m: Manifest)
    : Option<ManifestError>
```

`parseProgram` reads the manifest of a [program file](../../docs/toolchain/08-program-files.md), what stands after each `//:`. It takes fewer sections and requires nothing: `stem`, the name of the file, names a program that has no `name`.

`Manifest` has a field for each section:

```
pub data Manifest = (
  package: Package,
  dependencies: Map<Str, Dependency>,
  devDependencies:
    Map<Str, Dependency>,
  preludes: Map<Str, List<Str>>,
  imports: Imports,
  vars: Map<Str, Var>,
  native: Option<Native>,
  build: Map<Str, Build>,
  app: Option<AppSettings>,
  publish: Publish,
  library: Map<Str, List<FileEntry>>,
  includeDependencies:
    Map<Str, Dependency>,
)
```

- `[package]` is `Package`: the name, the version, which is `None` for `version = "workspace"`, the `Kind`, the exports, the toolchain, and the describing keys in `About`.
- A line of `[dependencies]` is a `Dependency`: a `Range` of versions, a path, a `Git` with a `Tag` or a `Rev`, the `url` of an archive, the effects it may use and its grants. `allow` is `None` when the line has none.
- A line is checked: it has a version, a path, git or a url; not two of path, git and url; git with a tag or a rev, one of the two; grants among the five.
- `[vars]` gives each a `Var`, with its type from its value or from `type`.
- `[native]` is `Native`: the library's name, `static` or `shared`, and `bundled` or `system`. A package of kind `native` has it, and no other does. Each `[native.TARGET]` is a `NativeTarget` in `targets`, by its name. `wayFor` gives the `Way` of a target by its full name, as `linux-x64-musl`: the pair of `link` and `provider`, the carried file's name, the system's copy and what the library needs, each from the longest section that has it.
- `[app]` is `AppSettings`, with `[app.TARGET]` in `targets` and `[app.service]` in `service`. It is a mistake on a package that is not an app.
- `write` writes the sections and keys in the order of the manifest page, and leaves out a key that has its default. `parse` of the text gives the same manifest, but for a `[build.TARGET]` or an `[app.service]` with no keys, which is left out. It keeps no comments: `std/toml`'s `Document` changes a file and keeps them.
- `minimal` is a library with only its name and version.
- `notBuilt` names the first key that this version of the tool reads and does not build. A build refuses it.

## The options of a build

```
pub data Build = (
  link: Option<Link>,
  signReturns: Option<Bool>,
  shadowStack: Option<Bool> = None,
  symbols: Option<Bool> = None,
  maxStack: Option<Int> = None,
)
pub data Link =
  | SelfContained | System

pub fn buildFor(m: Manifest,
                system: Str,
                processor: Str): Build
pub fn parseSize(text: Str): Int
    | bad: Str
```

- `Manifest.build` has a `Build` for each section `[build.TARGET]`, and the one of `[build]` itself under `""`.
- `buildFor` gives what a manifest says for a target, as `buildFor(m, "linux", "arm64")`. Each key comes from the longest name that has it: `linux-arm64`, then `linux`, then `[build]`. A key that no section has is `None`.
- `parseSize` reads a size, as `"2 GB"`, `"500MiB"` or a bare number of bytes. The units are `KB`, `MB` and `GB` in thousands, and `KiB`, `MiB` and `GiB` in 1024s.

## Licenses and the list of a program

`Manifest.licenses` is the section `[licenses]`: the allowed licenses and the packages that pass. `licenseVerdict(expression, allow)` says whether an SPDX expression passes a list: `Allowed`, `Outside` with the licenses that are missing, or `Unreadable` (`licenses.sndl`).

`ProgramList` is the list of packages that a program holds, and `Listed` one package of it. `writeList` gives its text, with the packages in the order of their names, and `parseList` reads one (`list.sndl`).

## workspace.toml

```
pub data Workspace =
  (members: List<Str>,
   exclude: List<Str>,
   license: Option<Str> = None,
   licenseFiles: List<Str> = [],
   version: Option<Version> = None)

pub fn parseWorkspace(text: Str)
    : Workspace | bad: ManifestError
pub fn writeWorkspace(w: Workspace): Str
pub fn matches(pattern: Str,
               folder: Str): Bool
pub fn memberFolders(w: Workspace,
    folders: List<Str>): List<Str>
```

- `version`, `license` and `licenseFiles` are of the table `[package]`: what the members share.
- A `*` stands for any part of one folder's name.
- `memberFolders` takes the folders that hold a `package.toml`, found by the caller, and keeps the members. The library reads no file.

## package.lock

```
pub data Lock = (packages: List<Locked>)
pub data Locked = (
  name: Str,
  version: Version,
  origin: Origin,
  hash: Option<Str>,
  effects: List<Str>,
  grants: List<Str>,
  uses: List<Str>,
)
pub data Origin =
  | Registry
  | Folder(path: Str)
  | Repo(url: Str, commit: Str,
         tag: Option<Str>)
  | Archive(url: Str)

pub fn parseLock(text: Str): Lock
    | bad: ManifestError
pub fn writeLock(l: Lock): Str
pub fn find(l: Lock, name: Str)
    : Locked | none
pub let lockFormat: Int
```

- `parseLock` refuses a format other than `lockFormat`, which is 1, a package locked twice, and a `url` with no `hash`.
- `writeLock` writes the packages in the order of their names.

## Checks

From the root of the repository:

```
sndl test compiler/manifest
sndl build -o out/manifest \
  compiler/manifest/tools/main.sndl
compiler/manifest/scripts/check-manifests.sh
```

The script reads every `package.toml` of `std/` and `compiler/`, writes it again and reads that back to the same text.
