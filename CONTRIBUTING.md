# Contributing

Sendurel is an experiment. The language may change in any version before 1.0, and its author decides what goes in.

## What helps most

- **A fault:** a program, what you expected, what happened, the name of the archive you use. The smaller the program, the sooner it is fixed.
- **A place in the documents** that is wrong or that you had to read twice.
- **An idea for the language:** open an issue before you write code. The test for a new feature is that each concept has one construct, so there is usually one obvious way to write something.

Please ask in an issue before a pull request that is more than a small repair.

## Building

You need `bash`, `curl` and `python3`. On Linux x64, from the root:

```
tools/ci/kept.sh linux-x64-musl
tools/ci/tool.sh linux-x64-musl
export SNDL=$PWD/out/ci/sndl
export SNDL_HOME=$PWD
```

The first line fetches an earlier build of the compiler, and the second builds the tool from it, which takes some minutes. [The kept compiler](docs/internals/07-kept-compiler.md) says why it is done so, and what the source under `compiler/` may use.

A package such as `std/tls` links a library that the repository does not hold. This fetches the libraries of a target and checks each:

```
python3 tools/ci/libraries.py fetch \
  linux-x64-musl
```

Without it, the checks leave those packages out. [The built libraries of native packages](docs/toolchain/09-built-libraries.md) says where they come from, and what a change of their source needs.

## Checking a change

```
bash tools/lint/check.sh
```

This takes about a minute and needs no build: the linters of the workflow, the scripts and the pages. CI runs it first, and nothing else when it fails. `just hook` has git run it before each push. [The quick checks](tools/lint/README.md) has the rules.

The tests, with the tool built:

```
bash tools/ci/fmt.sh
sh tests/check-suite.sh
sh compiler/check/scripts/check-outcomes.sh
```

- `check-suite.sh std/json` runs one group. CI tests a pull request on Linux x64, and all seven targets before it is merged.
- A script compares with kept outcomes. When a change is meant, `--accept` writes the new ones; read them in the diff before you commit.
- A change of the language changes its page under `docs/spec/`, the [syntax sheet](docs/syntax-sheet.md) and a test in the same commit.

## Signing off

Each commit carries a line that says you may give the work under the project's license, by the [Developer Certificate of Origin](https://developercertificate.org/):

```
Signed-off-by: Your Name <you@example.com>
```

`git commit -s` writes it. CI looks for it in each commit of a pull request, with the address of the commit's author; `git rebase --signoff main` adds it afterwards. When a tool wrote the commit, its author is still the person who gives the work, and signs. You keep your copyright, and there is no other agreement to sign.

## Licenses

Code, with the examples inside documents, is under [Apache 2.0 with the LLVM exception](LICENSE). Documents are under [CC BY 4.0](LICENSE-docs). Code taken from another project says so on its first lines and in the `NOTICE` of its package. The logo and the name are under neither license; [their page](resources/logo/README.md) says how to use them.
