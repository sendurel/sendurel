# markdown

Markdown as a tree, as HTML, and as Markdown again.

```
import ext/markdown { parse, toHtml }
```

```
// src/app/main.sndl
import ext/markdown { parse, toHtml }

fn main() =
  let page = parse("# Hi\n\nA *b* <i>")
  print(page.toHtml)
  // <h1>Hi</h1>
  // <p>A <em>b</em> &lt;i&gt;</p>
```

- It reads CommonMark 0.31.2, and GitHub's tables, task lists, struck text, footnotes and plain addresses.
- It takes the front matter off a page, in YAML or TOML: see [Front matter](#front-matter).
- The HTML is safe to show when the text comes from a stranger. A text you trust can keep its own HTML: see [HTML](#html).
- The package does no I/O, and needs no `allow` line.

A program lists it in its manifest:

```
[dependencies]
"ext/markdown" = "0.1"
```

## Reading

```
pub fn parse(s: Str,
    dialect: Dialect = GitHub): Document

pub data Dialect = | CommonMark | GitHub

pub data Document =
  (blocks: List<Block>,
   front: Option<FrontMatter> = None,
   notes: List<Note> = [])
```

- Every text is Markdown, so `parse` has no exit. A mark that means nothing stays as text.
- `CommonMark` is the standard and nothing more.
- `GitHub` adds to it:

| Added | Written |
| --- | --- |
| A table | Cells between bars, with a line of `---` under the titles |
| A task | `- [ ] to do`, `- [x] done` |
| Struck text | `~~gone~~` or `~gone~` |
| A footnote | `text[^a]`, and `[^a]: the note` on a line of its own |
| A link with no marks | `https://…`, `http://…`, `ftp://…`, `www.…`, `ann@example.org` |

- `GitHub` also reads front matter. `CommonMark` has none, and shows its lines as a part of the page.
- Quotes and lists nest at most 100 deep, and so do marks in a line. Deeper marks stay as text.
- The time grows with the size of the text, for hostile texts too.

## Where a block stands

```
pub fn parsePlaced(s: Str,
    dialect: Dialect = GitHub): Placed

pub data Placed =
  (page: Document, places: List<Place>,
   notes: List<Place>)

pub data Place =
  (first: Int, last: Int,
   inside: List<Place>)
```

`parsePlaced` reads as `parse` does, and says on which lines each block stood. An editor can then go from a block to its text and back.

- Lines are counted from 1, the front matter included.
- `places` has one place for each block of `page.blocks`, in the same order, and `notes` one for each of `page.notes`.
- `inside` follows the tree: the blocks of a quote, the items of a list, and the blocks of an item. Other blocks have none.
- A block ends on the last line that holds something of it: the closing marks of code, the line under a heading, but no empty line after it.
- A link target that stood before a paragraph is no part of it.
- There are no places of the parts inside a line.

```
let p = parsePlaced("- a\n- b\n\n> c")
// p.places[0]: lines 1 to 2, with the items
//   at 1 and at 2
// p.places[1]: line 4
```

## Front matter

```
pub data FrontMatter =
  | YamlFront(Str)
  | TomlFront(Str)
```

A page can start with facts about itself. Lines of `---` stand around YAML, and lines of `+++` around TOML.

```
---
title: A trip
tags: [walks, hills]
---
# The first day
```

- `front` has the lines between the marks, as they were written. They are not in `blocks`, and `toHtml` does not show them.
- This package does not read the YAML or the TOML itself, so a mistake in it stops no page. `std/yaml` or `std/toml` reads it into a data type:

```
import std/yaml
import ext/markdown {
  FrontMatter, parse,
}

data Page =
  (title: Str, tags: List<Str> = [])
  derives Codec

fn pageOf(s: Str): Page | bad: Str =
  match parse(s).front
    Some(YamlFront(text)) =>
      yaml.decode<Page>(text)
        on bad(e) => exit bad(e.message)
    _ => exit bad("no YAML in front")
```

- The first mark is the first line of the text, with nothing before it. YAML may also end with `...`.
- `---` is a rule in Markdown too. So the lines after it are YAML only when the first one that is no comment starts with a key, such as `title:`, or when there are none. A key with a space in it needs quotes there.
- With no closing mark, all of it is Markdown.

## The tree

```
pub data Block =
  | Paragraph(text: List<Inline>)
  | Heading(level: Int,
      text: List<Inline>)
  | Quote(blocks: List<Block>)
  | CodeBlock(info: Str, text: Str)
  | Bullets(items: List<Item>,
      tight: Bool)
  | Numbered(items: List<Item>,
      start: Int, tight: Bool)
  | Table(columns: List<Align>,
      head: List<List<Inline>>,
      rows: List<List<List<Inline>>>)
  | HtmlBlock(text: Str)
  | Rule

pub data Item =
  (blocks: List<Block>,
   done: Option<Bool>)

pub data Align =
  | Plain | Left | Center | Right
```

- `info` is what stands after the opening marks of code. Its first word is the language.
- A `tight` list has no empty lines between its items.
- `done` is `None` for an item that is no task.
- Each row of a table has as many cells as there are columns.

```
pub data Inline =
  | Text(Str)
  | Emphasis(text: List<Inline>)
  | Strong(text: List<Inline>)
  | Struck(text: List<Inline>)
  | CodeSpan(Str)
  | Link(text: List<Inline>, to: Str,
      title: Str)
  | Image(text: List<Inline>, to: Str,
      title: Str)
  | HtmlTag(Str)
  | LineBreak
  | SoftBreak
  | NoteRef(Str)
```

- Escapes and names such as `&copy;` are read already: a `Text` has the characters themselves.
- A link by a label has its address in `to`, so the labels are not in the tree. With no title, `title` is `""`.
- `LineBreak` was asked for with two spaces or a backslash. `SoftBreak` is only the end of a line.

- `NoteRef` names a footnote: see [Footnotes](#footnotes).

A program walks the tree with `match`, and can change it before it writes HTML.

```
// the titles of a page
fn titles(d: Document): List<Str> =
  toList {
    for b in d.blocks
      if b is Heading(_, text) then
        yield(plainText(text))
  }
```

```
pub fn plainText(text: List<Inline>): Str
```

`plainText` gives a line with no marks. An image gives its description. An HTML tag and the mark of a footnote give nothing.

## Footnotes

```
pub data Note =
  (label: Str, blocks: List<Block>)
```

```
Tea is old[^1].

[^1]: Older than coffee.
    A second line of the note.

    A second paragraph of it.
```

- A `NoteRef` stands where the text names a footnote. `notes` has the footnotes, in the order in which the text names them first. Both have the label, here `"1"`.
- HTML counts the footnotes from 1, whatever their labels are, and shows them at the end with a way back to each place.
- A label has no spaces, and its letters may be large or small. The lines of a note after the first are indented by four spaces.
- `[^a]` with no such footnote stays as text. A footnote that nothing names is left out.
- A footnote's mark is a link, and a link can't hold another. So a link whose text holds a mark is no link.

## Contents

```
pub fn headings(d: Document): List<HeadingEntry>

pub data HeadingEntry =
  (level: Int, text: List<Inline>,
   id: Str)

pub fn contents(d: Document,
    deepest: Int = 3): List<Block>
```

`headings` gives the headings from top to bottom, and `contents` makes a list of links to them. The list is a block like any other, so it goes where the program puts it.

```
let d = parse("# Tea\n## Green\n## Black")
let page = d with
  (blocks: d.contents + d.blocks)
page.toHtml(anchors: true)
// <ul>
// <li><a href="#user-content-tea">Tea</a>
// …
```

- `deepest` is the last level that is listed. `contents` gives an empty list when there are no headings.
- An `id` is GitHub's: the text in small letters, with `-` for a space and with no signs. A second `tea` is `tea-1`. A heading with no letters is `section`.
- `anchors: true` writes the ids into the HTML. Without it no heading has one, as in CommonMark's examples, and the links lead nowhere.
- With `Untrusted`, `user-content-` stands before each id, and in links such as `[up](#tea)` too. So a stranger's heading can't take a name that the page around it uses.
- Headings in footnotes have no id and are not listed.
- The ids of footnotes are `fn-x` and `fnref-x`, as on GitHub. Where two texts stand on one page, give each its own `notePrefix`.

## HTML

```
pub fn toHtml(d: Document,
    trust: Trust = Untrusted,
    anchors: Bool = false,
    notePrefix: Str = ""): Str

pub data Trust = | Untrusted | Trusted
```

| | `Untrusted` | `Trusted` |
| --- | --- | --- |
| HTML in the text | Shown as text | Goes into the page |
| `[a](javascript:…)` | Only the text `a` | A link |
| For | A text from anyone | A text you wrote |

- With `Untrusted`, an address stays when it is relative, or starts with `http:`, `https:`, `mailto:` or `tel:`. A picture keeps its address by the same rule, so a page can still load one from another site.
- A `Trusted` text can run a script in the page. GitHub's rule that refuses some tags, such as `<iframe>`, is not applied.
- The result has no `<html>` or `<body>` around it.
- Code has the class `language-…`, as CommonMark's examples do.

```
let d = parse("[a](javascript:x) <b>c</b>")
d.toHtml
// <p>a &lt;b&gt;c&lt;/b&gt;</p>
d.toHtml(Trusted)
// <p><a href="javascript:x">a</a>
// <b>c</b></p>
```

## Markdown

```
pub fn toMarkdown(d: Document): Str
```

A program can read a page, change its tree and write it back.

```
let d = parse("Tea\n===\n* __a__")
d.toMarkdown
// # Tea
//
// - **a**
```

- `parse` reads the result as the same tree, when the tree came from `parse`.
- The text can differ from the source, since each thing is written in one way: `#` before a heading, `-` for a list, `*` for emphasis, three backticks around code. An address by a label is written in the link.
- Signs that would mean something get a backslash, and only where they would.
- Some trees can't be written exactly:
  - A tree that a program made can hold what Markdown can't say, such as a line break in a table.
  - A few odd sources give one too, such as `www.a.org_`, or a link target that made a list loose. The text stays, but a mark or a gap can change.

## Not there

Math is not read.

## Prelude

None. A program imports the names it uses.

## The data and the checks

- `src/markdown/entitytable.sndl` has HTML's named characters, from the WHATWG's list. `NOTICE` has the license, and `scripts/entities.py` writes the file.
- `scripts/fetch.sh <folder>` downloads the list and the texts of the two standards. `scripts/check-spec.sh <folder>` runs their examples. They are under CC BY-SA 4.0, so they are not in this repository.
