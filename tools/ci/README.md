# CI

The workflow is `.github/workflows/ci.yml`. Here are the scripts it calls. A guard on its jobs keeps it to `sendurel/sendurel`, so a fork runs nothing.

A second workflow, `libraries.yml`, builds and publishes the libraries of the native packages. [The built libraries of native packages](../../docs/toolchain/09-built-libraries.md) has its rule, and `libraries.py` fetches the files.

## The jobs

| Job | Where | What |
| --- | --- | --- |
| `quick` | Linux x64 | The linters of the workflow, the scripts and the pages, and for a pull request the `Signed-off-by` line of each commit. Nothing else starts when it fails |
| `changes` | Linux x64 | Plans the run: its level, and the reach of its change |
| `tool` | each target of the level but macOS | Fetches the kept compiler, builds the tool from it, and builds the tool with itself to the same bytes |
| `suite` | each target but macOS, in two parts | Each test block of `std/`, `ext/`, `tests/`, `compiler/` and `cli/`, the programs that must not compile, and the checker's messages. A full run builds and runs the native cases of `compiler/machine` in the first part, but on the targets of glibc (`native.sh`), and on `linux-x64-musl` each of them keeps the memory it frees and fills it. On Windows and macOS it then runs programs with a library that a native package carries. On `linux-x64-glibc` it runs with `SNDL_POISON=1`, which stops a program that uses freed memory. Nothing is given back then, so that one works on two targets at once, with two threads each |
| `archive` | each target but macOS | Makes the release archive, then uses it as a new user does |
| `mac`, `mac-2`, `mac-3` | macOS, at level `all` | What `tool`, `suite` and `archive` do, on one machine. The second and the third start only when the one before got no machine |
| `mac-free-1`, `mac-free-2` | Linux x64 | Whether the try before got a machine |
| `checks` | Linux x64 | The layout of the source, and the checks of the tool, the ready-built files and the cache |
| `docs` | Linux x64 | The examples of the pages, when no other job with them runs |
| `internals` | Linux x64, in five parts | The checks of the compiler's libraries over whole trees of source, its growth and its memory, and the encoders against LLVM |
| `shadow` | Linux x64, five tries, at level `all` | The native cases and the tests of the language with a shadow stack |
| `speed` | Linux x64 | The instructions the compiler takes, against the approved counts |
| `all` | Linux x64 | Passes when each job passed that the change needs. A branch rule names this one |
| `release` | Linux x64, for a tag `v*` | Makes a draft of a release with the seven archives and `SHA256SUMS` |

It runs on a pull request, for a group of the merge queue, on a push to `main`, on a tag `v*`, and by hand for any branch. A person publishes the draft.

## What a run does

A run has a level and a reach. `plan.py` turns the two into the jobs and their targets.

The level is how far the run goes:

| Level | When | Where |
| --- | --- | --- |
| `pr` | A pull request | Linux on x64 alone, the target `linux-x64-musl` |
| `all` | A group of the merge queue, a tag, a run by hand, a push to `main` that the queue did not test | The seven targets |
| `tested` | A push to `main` of a commit the queue tested | The tool for `linux-x64-musl`, and only when the cache lacks it |

The reach is what the files of the change can touch. `changes.sh` sorts them:

| Reach | The files | What runs |
| --- | --- | --- |
| `docs` | Pages only: `docs/`, the `docs/` of a package, a `README.md`, a `.md` file of the root | One tool, then `docs` |
| `ext` | Extended packages only, with or without pages | The tool, the tests of `ext/` on each target of the level, the layout of `checks`, one archive, and `docs` |
| `full` | Anything else | Every job but `docs`, whose checks `internals` has |

A pull request and a group of the queue are sorted. A tag is always full, and so is a push to `main` that did not come through the queue. A run by hand is full and on all targets unless it asks for less. A page under `data/`, `tests/`, `resources/` or `vendor/` is read by a test or a build, so it counts as code.

A pull request does not run `shadow`, nor the suite with `SNDL_POISON=1`, which is the one of `linux-x64-glibc`. A fault that shows only on Windows, on ARM64, on macOS or there is found in the merge queue.

The base of a pull request sorts it, not the script that the pull request brings. `bash tools/ci/changes.sh --self-test` and `python3 tools/ci/plan.py --self-test` try the rules.

## The merge queue

A pull request whose run passed is merged by the queue of GitHub, not by hand: "Merge when ready" puts it in. The queue makes the commit that `main` would get, for one pull request or for several together, and the workflow tests that commit at level `all` (the event `merge_group`). When `all` passes, `main` moves to that very commit. When it fails, or reports nothing in the time the rule gives it, the pull request leaves the queue and `main` stays.

- The reach of a group is that of all its changes: a group of pages alone builds one tool and reads the examples, and is merged in minutes.
- The push to `main` that follows finds the run of the queue for its commit and tests nothing again.
- An owner who merges past the queue gets the full run on `main`, as before.
- A target with no machine to be had fails its group like a fault does. The queue waits no longer than its rule says.

## A run without a Mac

GitHub cancels a job that waited 15 minutes for a machine. For macOS that happens. So one machine does all of macOS in the job `mac`, and a run waits for one Mac, not for four.

When `mac` got no machine, `mac-2` starts, and after it `mac-3`. `no-machine.sh` decides: the job was canceled, had no machine and ran no step. A try that failed, or that a person stopped, starts no other try.

`all` takes macOS as passed when one try passed and each try before it got no machine. A run can so wait 45 minutes for a Mac before its half hour of work.

## The tool from the cache

The tool is the same bytes while its source is. `tool-source.sh` prints one hash of that source: the compiler, the tool, the standard library, `vendor/`, the name of the kept compiler and the scripts that build, less pages and tests.

- A push to `main` keeps the tool for `linux-x64-musl` in the cache of GitHub Actions under that hash, and builds it first when the cache lacks it.
- A pull request takes it from there when the hash is the same, and builds it when not. It never writes to the cache.
- The queue, a tag and a full run on `main` never read the tool from the cache, so what is merged and what is released is built from the kept compiler in that run.

So a pull request that leaves the compiler and the library alone starts testing after a minute. GitHub lets a pull request read the cache of `main` and never the other way.

## The scripts

- `kept.sh <target>` downloads the archive that `dist/release/KEPT` names, checks its sha256 and unpacks it. `KEPT_ARCHIVE=<file>` takes a file on the machine.
- `tool.sh <target>` builds the tool from it with `cli/scripts/bootstrap.sh`.
- `changes.sh` reads the names of the changed files and prints `docs`, `ext` or `full`.
- `plan.py <level> <reach>` prints the jobs and targets of a run, for the job `changes`.
- `tool-source.sh` prints the hash the cache keeps the tool under.
- `tested.sh` says whether the merge queue tested a commit: the job `all` of its run on that commit passed.
- `no-machine.sh <job name>` says whether a job of the run ended because no machine came for it.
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

