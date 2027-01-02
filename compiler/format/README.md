# format

The formatter of Sendurel: one layout, with no options. `sndl fmt` runs it on files. [The Tooling page](../../docs/toolchain/02-tooling.md) has the layout.

```
import sndl/format
```

The names are called with the prefix, as `format.format(text)`.

```
// src/app/main.sndl
import sndl/format

fn main() =
  let text = "fn f( )=1 // one"
  let out = format.format(text)
    on broken(_) => return
    on changed => return
  print(out)   // fn f() = 1  // one
```

## Formatting a text

```
pub fn format(text: Str): Str
    | broken: List<Message>
    | changed
```

- `broken` has the parser's messages. A file with a mistake is not formatted.
- The result is parsed again and its tree compared with the first one: every token, every comment and the value of every text. `changed` means they differ, which is a fault of the formatter, so a caller leaves the file as it is.
- Formatting a result gives the same text.

In two steps, so that imports can be left out:

```
pub opaque data Opened

pub fn openFile(text: Str): Opened
    | broken: List<Message>

pub fn laidOut(
    file: Opened,
    drop: List<Imported> = []): Str
    | changed
```

## Imports a file does not use

A text alone does not say which cases an imported type has, so the caller reads the type's module.

```
pub data Imported =
  (path: Str, name: Str)

pub fn unnamedImports(file: Opened,
                      names: Set<Str>)
    : List<Imported>

pub fn namesOf(file: Opened)
    : Set<Str>

pub fn typesOf(text: Str)
    : Map<Str, List<Str>>
```

- `unnamedImports` gives the imports whose name is not among `names`, those of the file. The name is `""` for the module itself. `{ * }` is never among them.
- `namesOf` gives every name in the file outside its imports.
- `typesOf` gives the types a file declares, each with the names that come with it: the cases of a data type, the operations of an effect, the members of an interface. An alias is not among them.
- An imported type is unused when neither its name nor a name that comes with it is in `namesOf`.

## How it works

- `places.sndl` walks the lossless tree of `sndl/syntax` and gives each token that starts a line a place, said by another token: two further in than the line of the `fn` whose body it starts.
- `gaps.sndl` gives the blanks between two tokens of a line, by the kind of the lowest node that holds both.
- `lines.sndl` works out the columns from the top down, lines up what was lined up, and writes the lines.
- `imports.sndl` sorts and drops imports, before the layout.
- `spell.sndl` moves an effect that stands after two dots in the argument of a type behind `needs`, before the layout too. A name after two dots is a rest variable when the file declares it in the brackets of a declaration.
- `same.sndl` compares the two trees.

## Checks

`compiler/format/scripts/check-corpus.sh` formats a copy of every source file of the repository and says how many stay as they are. It fails when a result is another program or changes when formatted again. Run it from the root.
