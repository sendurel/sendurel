# The kept compiler

The compiler is written in Sendurel, so a new machine needs a compiler to build it. That one is kept: an archive with the tool, the standard library and the runtime of an earlier commit. It is made only for this and is not a release for users.

## Building from it

`cli/scripts/bootstrap.sh <kept>` builds a tree in three steps:

1. The kept tool builds the compiler of the tree, `compiler/machine/tools/main.sndl`. It uses its own library and runtime, those of the archive.
2. That compiler builds the tool, `cli/`, with the library and the runtime of the tree.
3. The tool builds itself, twice. Both must have the same bytes.

The kept tool cannot build `cli/` at once. The library and the runtime belong to the compiler that generates the code, so they are kept together.

## The rule

- **The source under `compiler/` uses only what the kept archive has:** its syntax, its checker's rules and its library.
- **The source under `std/`, `compiler/runtime/` and `cli/` is free.** The compiler of step 1 is new, so it knows every new form.
- **CI holds the rule.** It always starts from the kept archive, so a commit that breaks the rule fails there.

## When the compiler needs something new

A change of the language or the library that `compiler/` itself wants to use takes two commits:

1. The first adds it, and `compiler/` does not use it yet.
2. A new archive is made from that commit with `dist/release/make-archive.sh --kept`, and the pin moves to it.
3. The second uses it.

The pin is `dist/release/KEPT`: the repository and the tag that hold the archives, and the sha256 of each target's archive. To move it is one commit, so the history says which archive builds which tree. An archive that a pin once named is never deleted.

A machine with no network needs the archive once, by any way. `bootstrap.sh` takes a folder and fetches nothing.
