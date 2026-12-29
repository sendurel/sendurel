# Sendurel

This repository holds Sendurel: the language, its compiler, the standard library and the `sndl` tool. Source files end in `.sndl`. `README.md` says what is in each folder.

## State

- The language is an experiment. No decision is final, and until version 1.0 it promises nothing against breaking changes.
- The compiler is written in Sendurel and builds itself. The pages of `docs/internals/` describe it, and each library under `compiler/` has a `README.md`.
- `dist/release/KEPT` names the kept compiler, an earlier build that builds the tool on a new machine: `tools/ci/kept.sh <target>`, then `tools/ci/tool.sh <target>`. The source under `compiler/` uses only what the kept archive has. `docs/internals/07-kept-compiler.md` has the rule.
- The checks compare with kept outcomes: `tests/outcomes/`, and `tests/outcomes/` of `compiler/check` and `compiler/syntax`. `CONTRIBUTING.md` has the commands.

## Where things are

- The documents under `docs/` are one book, and `docs/README.md` is its contents. `docs/spec/` describes the language, one topic per file, `docs/toolchain/` the tool, packages, tests and builds, and `docs/internals/` the compiler's inside. The pages of a package are in its own folder. `docs/syntax-sheet.md` has one example of each construct: give it as context whenever tests or examples are generated.
- `std/` is the standard library and `ext/` the extended packages, one folder per package. A new package starts as a copy of `std/.template/`. `docs/toolchain/03-packages.md` has the layout and `04-manifest.md` the manifest.
- `tests/` is the suite, as packages of the kind `test`. Programs that must not compile are under `tests/reject/data/`. `tests/list.md` lists every program, and `tests/README.md` has the rules for a test file.
- `tools/generated/` writes random valid programs and compares the interpreter, native code and a model.
- `docs/roadmap.md` says in short what each later version brings. The records of the decisions, with their reasons, are not in this repository.
- `.workspace/` is for plans, briefs, logs and trackers. It is not committed.

## Working on the design

- The author decides. Propose a change and say what it costs. Do not record something as decided unless the author said so.
- Write the rule of a decision into its page under `docs/`. Put anything undecided under a "Not decided" list there. When a question is settled, remove it there in the same change.
- When the syntax of a construct changes, update its page and `docs/syntax-sheet.md` in the same commit.
- Check the syntax of a construct in its own page before using it in an example.
- Test a new feature against the design principle: one construct per concept, so there is usually one obvious way to write something.
- A name, tool or language mentioned as existing is checked, not recalled.

## Writing conventions

- A living page, under `docs/` or in a package, says the current state only, as a reference or a book does. It has no dated notes and no "decided on" history.
- Plain, short sentences. State a rule, then show a small example.
- A line in a code block is at most 45 columns, because the documents are often read on a phone. Test files may use up to 80, and so may a line that quotes one.
- Never put a pipe character inside a table cell. Show operator lists in a code block instead.
- Example files use paths as comments, such as `// src/billing/invoice.sndl`.
