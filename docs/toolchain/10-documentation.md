# Documentation

`sndl doc` builds the documentation of a package from its doc comments and its declarations. [Comments](../spec/02-comments.md) has the form of a doc comment and its tags.

```
sndl doc [input]
sndl doc --open [input]
sndl doc --json [input]
sndl doc --check [input]
sndl doc <group/name>
```

The input is a package's folder or a file, and the working folder by default. A folder with a `workspace.toml` and no package stands for its members. A folder with neither is refused.

The command checks the declarations and no body. A public function writes its exits and its needs, so every part of a signature is known without the bodies. A dependency is read by its surface.

## The pages

`sndl doc` writes plain HTML under `out/doc`.

```
out/doc/
  style.css
  search.js
  acme/shop/
    index.html
    shop.html
    shop.rates.html
    docs/guide.html
    search-index.js
    .written
```

- **The page of the package** is `index.html`. It has the description of the manifest, the text of `README.md`, the modules with the first sentence of each, the pages of `docs/` and the dependencies.
- **A module has one page,** named after it: `shop.rates.html`, and `_index.html` for a module named `index`. It comes with the text of its `//!` comment and its public declarations. They stand by kind: types, effects, functions, values, givens, annotations, foreign functions, and the names it passes on with `pub import`. In a kind they are sorted by name.
- **A declaration** shows its signature as written, its text, its parameters, what it returns, its exits with the text of each `@exit`, its effects with the text of each `@needs`, and its examples. A documented field, case or operation has its own part below its type.
- **A page of `docs/`** is each Markdown file under the package's `docs/` folder, at the same path. A symbolic link there is not followed.

The pages of every package stand under one `out/doc`, each under the name of its package. So a link from one package to another is the same wherever the two are built. The members of a workspace are written into the `out/doc` of the workspace.

`.written` lists the files that a run wrote for the package. The next run removes those and nothing else, so a page of a module that is gone goes too, and a file of another hand stays. The pages of a file alone stand under the name of the file. The same source gives the same bytes: a page has no time and no name of the machine.

A page is read on a narrow screen and a wide one, in light and in dark colors, after the setting of the system. The headings are in order, every link has a text, and the search field has a label. The pages load no script, font or picture from another place.

`--open` shows the page of the package in the browser when the pages are written.

## Links

A name in brackets in a doc comment is a link to its declaration. The name is one that the code at that place can use.

```
// src/shop/shop.sndl
/// The sum of the lines of an order.
///
/// See [Order.lines] and [rates.Rates].
pub fn total(o: Order): Money = ..
```

- `[Order]` links to a declaration, `[Order.lines]` to a field, a case or an operation, and `[rates]` to a module.
- A name of a dependency links into the pages of that package, which stand beside these once they are built.
- Every type in a signature is a link too.
- In `README.md` and in a page of `docs/`, a name in brackets is a link when it starts with a module of the package: `[shop.total]`. A link to `README.md` or to a Markdown file under `docs/` leads to its page, and any other address stays as written. Each heading of these pages has an `id`, as `#the-end` for "The end", so a link can lead to it.

A text of a comment or a page is Markdown. HTML in it is shown as text, and a link that would run a script is left out. A picture becomes a link to it.

## Search

Every page has a search field. It reads `search-index.js` of the package, which has one line for each module, declaration, field, case and operation: the name, the kind, the place and the first sentence.

A name that is the whole word comes first, then a name that starts with the word, then one that has it inside, then a first sentence that has it. The search works from files on the disk, with no server.

## The model

`sndl doc --json` writes the model of one package on the standard output, as JSON. The pages are made from the same model, and other tools read it.

```
{
 "format": 1,
 "modules": [ .. ],
 "package": { .. }
}
```

- `format` is the number of the format. It changes when a key changes its meaning or goes away. Until version 1.0 any release may change it.
- The keys of an object are sorted. A key whose value is empty, `false` or `0` is left out.
- The text has no time and no path from outside the package, so the same source gives the same bytes.

`package` has `name`, `version`, `kind`, `description`, `license`, `repository`, `homepage`, `exports` and `dependencies`.

A module has `name`, `file`, `doc` and `declarations`. A module of the package that the manifest does not export is there too. Only public declarations are listed, and each given.

A declaration has these keys.

| Key | What it holds |
| --- | --- |
| `id` | The name that links use: `acme/shop:shop:Order.lines` |
| `name`, `kind` | The name, and one of the kinds below |
| `modifiers` | `open`, `opaque`, `unique`, `resource` and the like, as written |
| `open` | `true` for a type that may grow |
| `typeParams` | Each with `name`, `written` and `doc` |
| `params`, `hasParams` | Each parameter with `name`, `type`, `default`, `hasDefault`, `rest` and `doc` |
| `result` | The type of the result, as written |
| `exits` | Each exit with `name`, `type` and `doc` |
| `needs` | Each effect with `type` and `doc` |
| `target`, `condition` | What an alias stands for, the type of a field or a value, the base of a refinement and its condition |
| `derives` | The interfaces after `derives` |
| `default`, `hasDefault` | The default of a field, as written |
| `places` | Where an annotation may stand |
| `members` | The fields, cases and operations, as declarations |
| `doc` | The comment: `summary`, `text`, `returns`, `examples`, `todos`, `tags` and `links` |
| `file`, `line`, `column` | Where the name stands, with the path from the package |
| `annotations` | Each with `name` and `args` |
| `obsolete` | `text` and `error`, for a declaration marked `@obsolete` |
| `refs` | The types that the signature names, each with `name` and the `id` it leads `to` |
| `resolved` | The checked signature, with every name in full |

The kinds are `function`, `data`, `codata`, `effect`, `alias`, `value`, `variable`, `given`, `annotation`, `foreign` and `passed`. A member is a `case`, a `field` or an `operation`.

An `id` is the package, the module and the name, with colons between. A second function of the same name in a module ends in `~2`. A type that the compiler gives, such as `Int`, is in the module `core` of `std/core`.

An example has its `code`, its `line` in the file, and `run`, which is `false` for one that is only compiled.

## Checking

`sndl doc --check` writes no page. It checks three things.

- **The comments.** A tag names what the declaration has, and a link names something.
- **The pages.** A name in brackets in `README.md` or under `docs/` that starts with a module of the package names something of it.
- **The examples.** Each `@example` is compiled and run, as `sndl test` runs it.

```
$ sndl doc --check
src/shop/shop.sndl:73:6: `[nowhere]` links
  to a name that is not seen here: .. [R31]
docs/guide.md: `[shop.nothing]` links to a
  name that the package does not have
doc: 2 errors in the comments and the pages
```

A failing example is reported with its declaration and its place. The exit code is 1 when anything fails. While a comment has an error the examples are not run, because the build of the tests stops at that error.

## The pages of a dependency

A word that is no folder names a dependency of the package in the working folder.

```
$ sndl doc acme/yaml
doc: out/doc/acme/yaml/index.html
```

The pages are made from the source that the cache has for the package, and are written beside the package's own, so the links between the two work. A package of the standard library is named the same way, as `sndl doc std/json`, in any folder: its pages are written under `out/doc` of the working folder.

An archive without source gives no pages: the command says so and ends with 1.
