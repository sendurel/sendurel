# The built libraries of native packages

A native package of ours, such as `ext/sndltls`, links a static library that is built from other people's source. The repository holds the source, or the pin of it, and the script that builds it. It does not hold the built library, which is 18 to 32 MB for a target.

The built libraries are files of a pre-release of the repository. A workflow builds them from the pinned source and publishes them, when a person starts it. `dist/release/LIBRARIES` names the pre-release and the sha256 of each file, and `tools/ci/libraries.py` fetches a file and checks it.

## A set

A set is one pre-release with the libraries of every native package for every target. Its name is `libraries-` and 16 hex digits.

The digits are a sha256 over what the libraries are built from:

- of each package the `package.toml`, `scripts/build.sh`, `scripts/prepare.sh` and the files under `source/`, and the targets that `LIBRARIES` asks of it,
- what builds them: the workflow, the version of Rust (`tools/ci/libraries-rust.txt`) and the tools from PyPI (`tools/ci/libraries-tools.txt`),
- the count `build` of `LIBRARIES`.

```
python3 tools/ci/libraries.py id
```

So a set belongs to one state of the source and the compilers, and another state has another name. One more in `build` gives the same source a new set, when a set was built wrong. Any change of a `package.toml`, such as its version, also makes a new set. A published release is locked: a set is never changed, and an older commit keeps the set it names.

A file of a set is `<package>-<target>.a`, as `sndltls-windows-x64.a`. The set also has `ROWS`, the lines for `LIBRARIES`, and `SHA256SUMS`.

## The file of hashes

```
repo sendurel/sendurel
set libraries-748775cc8a1e3fb4
build 1
ext/sndltls linux-x64-musl 5f0c...
ext/sndltls windows-x64 91ab...
ext/sndltls macos-arm64 -
```

- `set` is the set that this commit uses.
- A row names a package, a target and the sha256 of the library. `-` stands where the library is not published yet.
- `build` is the count that goes into the name.
- A package that the tree does not have is passed over.

## Fetching

```
python3 tools/ci/libraries.py fetch \
  linux-x64-musl
```

This puts each library of the target in `ext/<name>/native/<target>/`, where a build looks for it.

- A fetched file with another sha256 than its row is removed, and the command fails. CI and the release script stop there.
- When `set` is not the name that fits the source of the tree, or a row has `-`, that library is not fetched, and the command says so. In CI it is a warning on the run. The packages over it are then left out of the suite.
- A library that is in the tree already and is not the published one is replaced by the published one. Where none is fetched, because the set does not fit or the row has `-`, it stays, with a warning: it was built on the machine. An archive never carries it.
- `libraries.py check` fails in that case. The job of a release runs it, so the archive of a release lacks no library.

Three places fetch:

| Who | Where |
| --- | --- |
| CI | A step before the suite, on each target |
| The release script | `dist/release/make-archive.sh`, for the target of the archive. The archive carries the published libraries of its own target, and no other |
| A contributor | The command above. `ext/<name>/scripts/build.sh <target>` builds the same library on the machine instead |

## The workflow

`.github/workflows/libraries.yml` has two jobs.

| Job | Rights | What |
| --- | --- | --- |
| `build` | Reads the repository | Builds each package for its targets, and hands the files over as an artifact |
| `publish` | Writes releases | Takes the artifact and publishes the pre-release. It checks out nothing and runs no code of the tree |

- A person starts it by hand, on `main`. No push and no pull request starts it, from a fork or from the repository.
- Both jobs ask for the repository `sendurel/sendurel` and the branch `main`, so a run on another branch does nothing.
- A run ends early when the set of its source is published already.
- Each action is named by the hash of its commit, and the tools from PyPI by the sha256 of their files (`tools/ci/libraries-tools.txt`). Rust has its version (`tools/ci/libraries-rust.txt`).
- The C compilers of Ubuntu's packages, `musl-gcc`, `gcc` and MinGW, which build `ext/libsqlite3` for four targets, have no version here: they are those of the machine's image, and they are not in the name of a set.
- The source of the build's code runs in `build`, which cannot write. This includes the build scripts of the Rust crates.

## Changing pinned source

A change of pinned source, or of a compiler, takes two pull requests, because the hashes of a set are known only after CI built it.

1. The first changes the source. `LIBRARIES` still names the old set, so no library is fetched for this tree. Each run warns that the set is older than the source, and the suite leaves the packages over the native packages out. The author builds the library on a machine and runs their tests there.
2. After the merge a person starts the workflow on `main`. It publishes the new set. The summary of the run shows the lines for `LIBRARIES`, and the set has them as `ROWS`.
3. The second pull request writes `set` and the rows. `libraries.py rows` takes them from the published set. Its run fetches the new set and tests against it on every target.

The first set comes to be the same way: the workflow and `LIBRARIES` with `-` in each row are merged first, a person starts the workflow, and a second pull request writes the rows.

## A package without its source in the tree

A package such as `ext/libsqlite3` builds from a file that the tree only pins. Its `scripts/prepare.sh <folder>` fetches the source into the folder and checks its sha256. The workflow runs it and gives the folder to `build.sh` as `S`. A package that does not build stops the whole set.

## Not decided

- Whether an archive also carries the libraries of the other targets, for a build with `--target`. Each target adds 18 to 32 MB for `ext/sndltls`.
- Whether a pull request that changes pinned source builds the library in its own run, so that its tests run before the merge.
- Whether `publish` waits for a person, through an environment of the repository with a reviewer.
