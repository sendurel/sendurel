# doc

The documentation of a package: the model of its public declarations, that model as JSON, and the pages. `sndl doc` is a command over it. [The Documentation page](../../docs/toolchain/10-documentation.md) has what a user sees.

```
import sndl/doc
```

The names are called with the prefix, as `doc.modelOf(!db, package)`.

```
// src/app/pages.sndl
import sndl/check { Db }
import sndl/doc
import sndl/doc { PackageDoc }

fn pages(db: !Db): List<(Str, Str)> =
  let p = PackageDoc("acme/shop")
  let m = doc.modelOf(!db, p)
  doc.pagesOf(m, "", [])
```

The table comes from the checker, checked at least as far as the declarations: `build.declaredUnit` gives one.

## The model

```
pub fn modelOf(db: !Db,
               package: PackageDoc): Model
pub fn modelJson(m: Model): Str
```

- `modelOf` reads every module of the unit's own package: its `//!` comment, its public declarations and each given. Private names are left out.
- A signature is kept as written, from the tree of the file, so a page shows what the author wrote. `resolved` has the checked signature beside it, and `refs` the types that the written one names.
- A doc comment is split into its text and its tags. The text of `@param`, `@exit` and `@needs` goes to the parameter, the exit and the effect it names. `links` has what each name in brackets leads to, as the checker's rule for links found it (`check.docLinkTargets`).
- An id is `package:module:Name.part`. The modules of `std/core` are named by their folder, as `core.text`, which is how the manifest exports them. What the compiler gives with no source, such as `Int`, is in the module `core`.
- `modelJson` writes the keys sorted and leaves out a key whose value is empty, `false` or `0`. `formatNumber` is the number of the format.

The files: `model.sndl` has the types, `read.sndl` fills them, `json.sndl` writes them.

## The pages

```
pub fn pagesOf(m: Model, readme: Str,
               docs: List<(Str, Str)>)
    : List<(Str, Str)>
pub fn sharedFiles(): List<(Str, Str)>
pub fn searchIndex(m: Model): Str
pub fn brokenNames(m: Model,
                   text: Str): List<Str>
```

- `pagesOf` gives each file of a package with its path under the folder of all pages: the page of the package from `readme`, a page for each module, a page for each Markdown file of `docs`, and the index of the search.
- `sharedFiles` gives `style.css` and `search.js`, which every package shares.
- `brokenNames` gives the names in brackets of a Markdown text that start with a module of the package and name nothing of it.

A text is Markdown, read with `std/markdown`. Before it is written, its tree loses what could run: a block or a tag of HTML becomes text, a link other than `http`, `https`, `mailto` or a path is left out, and a picture becomes a link. A link to a Markdown file leads to its page only when the file has one: `README.md` and the files under `docs/`. Everything else is escaped where it is written.

A page has no time and no path of the machine, and a list is sorted or kept in the order of the source, so the same model gives the same bytes.

The files: `sig.sndl` lays out a signature in 45 columns, `text.sndl` turns a text into HTML and knows the addresses, `pages.sndl` builds the pages, and `assets.sndl` has the style sheet and the script of the search.

## Checks

`cli/scripts/check-doc.sh` runs the tool on the package under `data/shop` and compares the model and the pages with the kept texts under `data/kept`. `--accept` writes them anew.
