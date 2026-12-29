# NAME

One sentence that says what the package is for.

```
import std/NAME
```

Say in a line or two what a program does with it most often, and show it.

```
// src/app/main.sndl
import std/NAME

fn main() =
  ...
```

## Contents

| Page | What it holds |
| --- | --- |
| [topic](docs/topic.md) | One topic |

A small package keeps everything on this page and has no `docs/`. A larger one gets a page per module or per topic in `docs/`, listed here.

## Types

Each type: one sentence, its declaration, then its rules as a list.

```
pub data Thing = ...
```

## Functions

Group by what the reader wants to do, not by the alphabet. For each group: the declarations, a rule, then a small example.

```
pub fn verb(x: Thing): Thing
    | none
```

- What it gives.
- When it takes each exit.
- What is a `bug`.

## Effects and providers

The effects the package declares, the providers it ships, and the provider for tests.

## Exits

The exits the package's functions take, and what each means here.

| Exit | Meaning |
| --- | --- |

## Prelude

The names that `import std/NAME { * }` brings.

```
```

## How to write this page

Delete this section in a copy.

- Describe the package as it is now. No dates, no history, no "proposed".
- Plain, short sentences. A rule, then a small example.
- A line in a code block is at most 45 columns.
- No pipe character inside a table cell.
- Every declaration on the page is in `src/`, with the same signature.

## The folders of a copy

Delete this section in a copy.

```
README.md       this page
package.toml    the manifest
LICENSE         when the package has its own
NOTICE          the same
src/            the code
tests/          tests through the exports
docs/           more pages
data/           files read with embed
scripts/        scripts for the authors
resources/      other files the code uses
tools/          programs for the authors
```

- `README.md`, `package.toml` and `src/` are in every package. The other folders are there only when they hold a file.
- Each empty folder of the template holds a file `.gitkeep`, so that git keeps the folder. It shows the pattern. A copy does not take it.
- A package of `std/` has no license file of its own: the repository's covers it.
- [Packages](../../docs/toolchain/03-packages.md) has the rules of the layout.
