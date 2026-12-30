# Syntax definition for Sublime Text

`Sendurel.sublime-syntax` is a preliminary syntax definition for Sendurel, in the [format of Sublime Text](https://www.sublimetext.com/docs/syntax.html), version 2. Tools that read the format, such as syntect and bat, can use it to highlight code blocks.

It is built from the [grammar](../../docs/spec/38-grammar.md) and the [syntax sheet](../../docs/syntax-sheet.md). The syntax of the language is not final, so the file changes with it.

## Use

- Sublime Text: copy the file into the `Packages/User` folder. Files that end in `.sndl` then use it.
- Another syntax: `include: scope:source.sndl`, or `embed: scope:source.sndl` for a code block.

## What it marks

| Part | Scope |
| --- | --- |
| Reserved words | `keyword.control`, `keyword.declaration` |
| `data`, `codata`, `effect`, `alias` before a type name | `keyword.declaration.type` |
| The name a declaration gives | `entity.name.function`, `entity.name.type` |
| The name of an exit, after a bar, `exit` or `on` | `entity.name.label` |
| An observation or a clause, `.name` first on its line | `entity.name.function.observation` |
| A capitalized name: a type or a case | `support.type`, `storage.type` for core's |
| A call | `variable.function` |
| `!x`, an in-out argument, and `&x`, a lend | `keyword.operator.inout`, `keyword.operator.borrow` |
| Text, with insertions marked as code | `string.quoted`, `meta.interpolation` |
| An annotation | `variable.annotation` |
| The format after `:` in an insertion | `constant.other.format-spec` |
| A doc comment, its links and its tags | `comment.line.documentation`, `markup.underline.link`, `keyword.other.documentation` |

## Limits

- It reads tokens, not the grammar. Words such as `data`, `needs` and `done` are names elsewhere, and the file marks them by their place, with simple tests.
- `resume` is always marked as a keyword, also where a program uses it as the name of a value.
- `| name` is an exit from the name of a function or an observation to its `=` or `=>`, and inside `<...>`. Elsewhere it is an exit when it stands alone on its line, or before `:`, `=` or `needs`. Otherwise the bar is the operator.
- `.name()` first on a line, with no parameters, no result and no exits, is marked as a call. It may be an operation that gives nothing back.
- A `<` starts type arguments when it is glued to a name and a type, a rest or a number follows. Otherwise it is a comparison.
- Layout is not checked.

## Tests

`syntax_test_sndl.sndl` holds the tests, in the [form of Sublime Text](https://www.sublimetext.com/docs/syntax.html#testing). In Sublime Text, put both files into `Packages/User`, open the test file and run the build. The example program `syntest` in syntect's source runs the same file.
