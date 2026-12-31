# The test suite

The list of the test programs, and the rules for a test file.

| List | Ids | What it is |
| --- | --- | --- |
| [Test programs](list.md) | `T-…` | The programs of the test suite, one file each |
| [Known gaps](../docs/known-gaps.md) | | The test blocks that do not pass, each with its reason, and what the compiler is known to get wrong, with what is right |

Agent plans, briefs, logs and status trackers do not go here. They go to `.workspace/`, which is not committed.

## Rules for an agent

- Read `CLAUDE.md`, then `docs/overview.md`, then `docs/syntax-sheet.md`.
- Before using a construct, read its reference file. The syntax sheet shows the spelling, and the reference gives the rules.
- Use the declarations of `std/`.
- When the design does not answer a question, do not guess silently. Write the test with the most cautious reading, and report the question. The open questions are updated from the report.
- An expected value that comes from a standard, such as a test vector of a hash, is copied from its source and the source is named in a comment. It is never recalled. The same holds for the inputs of such a vector.

When several agents work at once, each keeps to its own test files and does not edit the documents. Whoever started them checks the result and commits it.

## The form of a test file

- One program per file, in the folder of its topic.
- The first line has the id of the program and what it shows, as `// T-049: break and continue in nested loops`. A longer text goes on in the lines below, indented by two spaces more. [The list](list.md) is made from these lines: run `python3 tests/list.py` after a change.
- The line `// reference:` names the page that has the rule.
- Test code may use up to 80 columns. The limit of 45 is for code blocks in documents, except one that quotes a test file. A longer line is wrapped: a signature breaks after a comma or before its result, and the continuation is indented four spaces.
- A program of several modules is a folder with its own manifest, under `data/`. The line with the id is at the top of the manifest, as `# T-114: ...`.
- A test installs every provider it needs, apart from the defaults. A single-file program with no manifest is a console app, so it is given `Console`, `Env` and the other default providers. A test that checks what was printed installs its own `Console` that records the output.
- A single-file test has no manifest, so it imports what it uses from `std/test` by name, for example `import std/test { expectBug }`.
- A test states what it expects with `test` blocks and `assert`. The runner reports each block as passed or failed.
- A test that must end in a `bug` wraps the code in `expectBug { }`.
- A test with setup is laid out as arrange, act, assert, with a blank line between the parts.
- Test files are named in lower case with underscores, and grouped in directories by area.

**A program that must not compile** stands in `tests/reject/data/`.

```
// T-225: A value may not be dropped
// expect: its value of type `List<Int>` is dropped
// reference: 09-blocks-and-control-flow.md

fn main() =
  let xs = [1, 2]
  xs.push(3)   // error
  print(xs)
```

- Each line with a mistake is marked `// error`, and the check wants a message at that line. A mark in a comment of its own is about the next line of code.
- The line `// expect:` has the part of the message that the program is about. The whole message is kept in `tests/reject/baselines/`, and `sndl test tests/reject` compares with it. `--accept` writes it.
- The file breaks one rule and holds nothing else that could fail. A few break the same rule in several places.
- It has no `test` blocks.
- A program that needs two modules, such as a client of a hidden constructor, is a folder. The lines are at the top of the file that holds the mistake.

## Ids

An id never changes, and a new item gets the next free number. `python3 tests/list.py` prints it. The id of a program that was removed is not used again.

Not decided:

- A few smoke programs with a `main` and printed output, to check the test runner itself.
