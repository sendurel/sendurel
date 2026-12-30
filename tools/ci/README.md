# CI

The workflow is `.github/workflows/ci.yml`. Here are the scripts it calls. A guard on its jobs keeps it to `sendurel/sendurel`, so a fork runs nothing.

## The jobs

| Job | Where | What |
| --- | --- | --- |
| `quick` | Linux x64 | The linters of the workflow, the scripts and the pages, and for a pull request the `Signed-off-by` line of each commit. Nothing else starts when it fails |
| `changes` | Linux x64 | Plans the run: its level, and the reach of its change |
| `tool` | each target of the level | Fetches the kept compiler, builds the tool from it, and builds the tool with itself to the same bytes |
| `suite` | each target, in two parts | Each test block of `std/`, `ext/`, `tests/`, `compiler/` and `cli/`, the programs that must not compile, and the checker's messages. On `linux-x64-glibc` it runs with `SNDL_POISON=1`, which stops a program that uses freed memory |
| `archive` | each target | Makes the release archive, then uses it as a new user does |
| `checks` | Linux x64 | The layout of the source, and the checks of the tool, the ready-built files and the cache |
| `docs` | Linux x64 | The examples of the pages, when no other job with them runs |
| `internals` | Linux x64, in five parts | The checks of the compiler's libraries over whole trees of source, its growth and its memory, and the encoders against LLVM |
| `shadow` | Linux x64, five tries, at level `all` | The native cases and the tests of the language with a shadow stack |
| `speed` | Linux x64 | The instructions the compiler takes, against the approved counts |
| `all` | Linux x64 | Passes when each job passed that the change needs. A branch rule names this one |
| `release` | Linux x64, for a tag `v*` | Makes a draft of a release with the seven archives and `SHA256SUMS` |

It runs on a push to `main`, on a tag `v*`, on a pull request, and by hand for any branch. A person publishes the draft.

## What a run does

A run has a level and a reach. `plan.py` turns the two into the jobs and their targets.

The level is how far the run goes:

| Level | When | Where |
| --- | --- | --- |
| `pr` | A pull request | Linux on x64 alone, the target `linux-x64-musl` |
| `all` | A push to `main`, a tag, a run by hand | The seven targets |

The reach is what the files of the change can touch. `changes.sh` sorts them:

| Reach | The files | What runs |
| --- | --- | --- |
| `docs` | Pages only: `docs/`, the `docs/` of a package, a `README.md`, a `.md` file of the root | One tool, then `docs` |
| `ext` | Extended packages only, with or without pages | The tool, the tests of `ext/` on each target of the level, the layout of `checks`, one archive, and `docs` |
| `full` | Anything else | Every job but `docs`, whose checks `internals` has |

A pull request is sorted. A push to `main` and a tag are always full, so `main` is tested whole after each merge. A run by hand is full and on all targets unless it asks for less. A page under `data/`, `tests/`, `resources/` or `vendor/` is read by a test or a build, so it counts as code.

A pull request does not run `shadow`, nor the suite with `SNDL_POISON=1`, which is the one of `linux-x64-glibc`. A fault that shows only on Windows, on ARM64, on macOS or there is found by the run at level `all`.

The base of a pull request sorts it, not the script that the pull request brings. `bash tools/ci/changes.sh --self-test` and `python3 tools/ci/plan.py --self-test` try the rules.

## The tool from the cache

The tool is the same bytes while its source is. `tool-source.sh` prints one hash of that source: the compiler, the tool, the standard library, `vendor/`, the name of the kept compiler and the scripts that build, less pages and tests.

- A run on `main` builds the tool and keeps the one for `linux-x64-musl` in the cache of GitHub Actions under that hash.
- A pull request takes it from there when the hash is the same, and builds it when not. It never writes to the cache.
- A run on `main` or for a tag never reads the cache, so what is released is built from the kept compiler in that run.

So a pull request that leaves the compiler and the library alone starts testing after a minute. GitHub lets a pull request read the cache of `main` and never the other way.

## The scripts

- `kept.sh <target>` downloads the archive that `dist/release/KEPT` names, checks its sha256 and unpacks it. `KEPT_ARCHIVE=<file>` takes a file on the machine.
- `tool.sh <target>` builds the tool from it with `cli/scripts/bootstrap.sh`.
- `changes.sh` reads the names of the changed files and prints `docs`, `ext` or `full`.
- `plan.py <level> <reach>` prints the jobs and targets of a run, for the job `changes`.
- `tool-source.sh` prints the hash the cache keeps the tool under.
- `fmt.sh` fails when a source file is not in the layout of `sndl fmt`.
- `internals.sh [part]` runs the checks of the job `internals`, all or one part.
- `signoff.sh <base> [<head>]` looks for the line in each commit that the base does not have.
- `shadow.sh [check]` says whether a Linux machine on x64 gives programs a shadow stack, and with `check` runs the native cases with it and without it, and the tests of the language. Not every runner has one: look for `shadow stack: TESTED` in the jobs `shadow`. Where it says `NOT TESTED`, a job that passed proves nothing about it.
- `host.py` prints the target of the machine. `SNDL_HOST` overrides it.

The same on one machine:

```
export KEPT_ARCHIVE=path/to/archive
tools/ci/kept.sh linux-x64-musl
tools/ci/tool.sh linux-x64-musl
export SNDL=out/ci/sndl
sh tests/check-suite.sh
```

## macOS

The tool links a macOS program itself. The runner also installs LLVM's `ld64.lld` with `brew install lld`. When a program does not start, `SNDL_LINKER=lld` links it with lld, which shows whether the linker is at fault.

