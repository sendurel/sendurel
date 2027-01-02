# lsp

What a language server answers from a checked unit: the messages, hover, the place of a definition, completion and the inlay hints.

```
import sndl/lsp
```

`sndl lsp` of [the tool](../../cli/README.md) is the server. It holds the texts and starts the checks. This library reads the table and the checked trees of [`sndl/check`](../check/README.md), and has no parser and no checker of its own. [Editors](../../docs/toolchain/10-editors.md) says what a user sees.

```
let (text, range) = lsp.hoverAt(!db, fi, at)
  orelse return nothing()
```

A place is a file of the table and a byte offset in its text. `offsetAt` makes one of a line and a character of the protocol, counted in bytes or in units of UTF-16.

## The files

- `wire.sndl` reads and writes the frames of the protocol, and has the helpers for JSON values.
- `texts.sndl` turns addresses into paths and the places of an editor into offsets, and puts a change into a text.
- `overlay.sndl` is the file system of a check: the open texts stand in place of their files, and a write goes through only under the cache.
- `messages.sndl` gives the messages of a check by file, each with its rule as its code and its second places.
- `places.sndl` walks the checked bodies to a place: the expression there, the pattern, and the locals in scope.
- `means.sndl` says what the word at a place means: a declaration, a local, a field, or a value.
- `decl.sndl` finds the text of a declaration, its signature and its doc comment.
- `hover.sndl` has hover and the place of a definition, and what the checker worked out for a function.
- `complete.sndl` has completion. It reads the text before the place to see what is asked for, so it answers in a line that does not parse.
- `hints.sndl` has the inlay hints.

## What the answers rest on

- **One check.** Every answer reads one table, of one check of the whole unit. Nothing is kept from an older check.
- **The bodies of every module.** `build.checkedUnit` is asked for `whole`, so a module whose last check gave no message is still read with its bodies.
- **A dependency's text.** A module of a dependency is in the table by its surface, which has the same lines as its file. Hover and go to a definition read the file itself for the text and the doc comment.
- **Completion after a dot** offers the fields, the operations of the type, the functions whose first parameter has the type, those of the type's own module, and the generic functions of an interface that the type has a given of.

## Checks

```
sndl check compiler/lsp
sndl test compiler/lsp
sh cli/scripts/check-lsp.sh
```

The last one plays a recorded session to the server and compares its answers.
