# Editors

`sndl lsp` is the language server. An editor starts it and talks to it with the Language Server Protocol, over the standard input and output. It is the same program as the compiler, so the editor and a build say the same.

This page says what the server does, its settings, and how to set it up in an editor.

## What it does

- **Messages as you type.** The server checks the text in the editor, not the file on the disk. A message has its rule as its code, as `B03`, and a second place where the checker names one.
- **Hover.** A declaration shows its signature and its doc comment. A local shows its type.
- **Go to a definition.** It goes to a declaration of the package or of a dependency, and to the place that binds a local.
- **Completion.** The names in scope, the members after a dot, the names of a module after its prefix, and the fields in a constructor. It answers in a line that is not finished.
- **While a file has a mistake,** hover and go to a definition answer from the last check that found no error, for every place outside the part of the text that changed since. In that part they answer from the newest check.
- **Formatting.** The whole file, in the layout of `sndl fmt`. A file with a mistake stays as it is.
- **Inlay hints.** The type of a `let` or a `var` that writes none, and the exits and effects that the checker worked out for a private function.

A hint looks like what the text would say. Here the editor shows `: Rate`, and the exit of `lineTax`:

```
fn lineTax(l: Line): Int | bad: RateError =
  let r: Rate = rates.rateOf(l.rate)
  r.taxOn(l.cents)
```

The text has only this:

```
fn lineTax(l: Line): Int =
  let r = rates.rateOf(l.rate)
  r.taxOn(l.cents)
```

- A `let` gets no hint when its value says the type: a number, a text, a constructor.
- A name that starts with `_` gets none.
- A type of more than 32 characters is cut, and the editor shows the whole on hover.
- Hover on the function says the same as its hints, in the lines that the checker worked out.

## What it checks

A file is checked with its package: the nearest folder above it that has a `package.toml`. A file with no package is checked as a program of one file.

- The texts that are open in the editor stand in place of their files. Every other file is read from the disk.
- The server waits until the text has rested for 150 milliseconds, then checks.
- A newer text ends a check that still runs.
- A mistake in `package.toml` stops the check. Each open file of the package then has one message at its start, with what `sndl check` says.
- The server reads the files of the package and the cache, and writes only the cache. It never fetches a dependency: run `sndl check` once in a new package.

An edit in a package of a few thousand lines is checked in less than half a second. In a module of tens of thousands of lines it takes seconds.

## Settings

The server has three settings. Each is `true` when it is not given.

| Setting | What it shows |
| --- | --- |
| `hints.types` | The type of a `let` or a `var` that writes none |
| `hints.exits` | The exits worked out for a function |
| `hints.effects` | The effects worked out for a function |

An editor gives them as the options of `initialize`:

```
{ "hints": { "types": false } }
```

It may change them later with `workspace/didChangeConfiguration`, under the key `sndl`.

## Setting up an editor

`sndl` must be on the `PATH` of the editor. The server takes no option: the command is `sndl lsp`.

These editors need only their own settings.

### Neovim

Neovim 0.11 or later has `vim.lsp.config`. Put this into `init.lua`:

```
vim.filetype.add({
  extension = { sndl = 'sendurel' },
})
vim.lsp.config['sndl'] = {
  cmd = { 'sndl', 'lsp' },
  filetypes = { 'sendurel' },
  root_markers = { 'package.toml' },
}
vim.lsp.enable('sndl')
vim.lsp.inlay_hint.enable(true)
```

`K` shows the hover, `Ctrl-]` goes to the definition, `Ctrl-X Ctrl-O` completes, and `gq` formats.

### Helix

Put this into `languages.toml`, in the configuration folder of Helix:

```
[language-server.sndl]
command = "sndl"
args = ["lsp"]

[[language]]
name = "sendurel"
scope = "source.sndl"
file-types = ["sndl"]
roots = ["package.toml"]
comment-tokens = ["//", "///", "//!"]
indent = { tab-width = 2, unit = "  " }
language-servers = ["sndl"]
```

The hints are off in Helix until `config.toml` says:

```
[editor.lsp]
display-inlay-hints = true
```

`hx --health sendurel` says whether Helix finds the server.

### Sublime Text

Sublime Text needs the package `LSP`, and the syntax of `editors/sublime/` for the scope `source.sndl`. Open "Preferences > Package Settings > LSP > Server Configurations" and add:

```
{
  "sndl": {
    "enabled": true,
    "command": ["sndl", "lsp"],
    "selector": "source.sndl"
  }
}
```

The settings of the server go under `initialization_options` there.

### Zed and VS Code

Zed and VS Code start a language server only from an extension. Sendurel has none for either yet.

## Not there yet

- Renaming, finding the uses of a name, and the outline of a file.
- Highlighting by the server. An editor highlights with a syntax of its own.
- The hints of a file while it has a mistake say what the checker still knows.
- Completion offers the generic functions of an interface only when the type has a given of it.
