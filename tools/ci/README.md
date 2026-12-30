# CI

The workflow is `.github/workflows/ci.yml`. Here are the scripts it calls. A guard on its jobs keeps it to `sendurel/sendurel`, so a fork runs nothing.

## The jobs

| Job | Where | What |
| --- | --- | --- |
| `tool` | all seven targets | Fetches the kept compiler, builds the tool from it, and builds the tool with itself to the same bytes |
| `suite` | all seven, in two parts | Each test block of `std/`, `tests/`, `compiler/` and `cli/`, the programs that must not compile, and the checker's messages. On `linux-x64-glibc` it runs with `SNDL_POISON=1`, which stops a program that uses freed memory |
| `archive` | all seven | Makes the release archive, then uses it as a new user does |
| `checks` | Linux x64 | The checks of the tool, the notices, the ready-built files and the cache |
| `internals` | Linux x64 | The checks of the compiler's libraries over whole trees of source, its growth and its memory, and the encoders against LLVM |
| `speed` | Linux x64 | The instructions the compiler takes, against the approved counts |
| `all` | Linux x64 | Passes when each job passed. A branch rule names this one |
| `release` | Linux x64, for a tag `v*` | Makes a draft of a release with the seven archives and `SHA256SUMS` |

It runs on a push to `main`, on a tag `v*`, on a pull request, and by hand for any branch. A person publishes the draft.

## The scripts

- `kept.sh <target>` downloads the archive that `dist/release/KEPT` names, checks its sha256 and unpacks it. `KEPT_ARCHIVE=<file>` takes a file on the machine.
- `tool.sh <target>` builds the tool from it with `cli/scripts/bootstrap.sh`.
- `fmt.sh` fails when a source file is not in the layout of `sndl fmt`.
- `internals.sh [part]` runs the checks of the job `internals`, all or one part.
- `shadow.sh [check]` says whether a Linux machine on x64 gives programs a shadow stack, and with `check` runs the native cases with it and without it, and the tests of the language. Not every runner has one: look for `shadow stack: TESTED` in the jobs `suite linux-x64-*` and `internals`. Where it says `NOT TESTED`, a job that passed proves nothing about it.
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

