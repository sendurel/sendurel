# glob

File patterns such as `src/**/*.sndl`: match a path against one, walk a folder with one, and follow the rules of `.gitignore` files.

```
import ext/glob { glob }
```

```
// src/app/main.sndl
import std/fs
import std/fs { Fs }
import ext/glob { glob }

fn main() =
  with Fs = fs.hostFs
  let g = glob("src/**/*.sndl")
      orelse return
  for file in g.walk()
    print(file)
  on io(e) => print("cannot read")
```

## Contents

| Module | What it has |
| --- | --- |
| `glob` | `Glob`: matching and walking |
| `glob.ignore` | `IgnoreRules`: the rules of `.gitignore` |

## Patterns

```
*      any run of characters in one name
?      one character
[abc]  one of these characters
[a-z]  one in this range
[!a-z] one that is not in it, also [^a-z]
**     any number of names
{a,b}  one of these
\      the next character as it is
```

A pattern with braces is written `r"*.{c,h}"` in a program, since a plain string takes `{..}` for an insertion.

- A pattern is matched against the whole path. `*.sndl` fits `a.sndl` and not `src/a.sndl`.
- `*`, `?` and `[..]` never take a `/`.
- `**` is special when it is a whole name: between two slashes, or at an end. `src/**/a` also fits `src/a`. `a/**` is all that is in `a`, and not `a`. Inside a name it reads as `*`.
- A class may hold a name: `[[:digit:]]`, `[[:alpha:]]` and the others of git. They are of ASCII.
- `{a,b}` may stand anywhere and may nest. All the braces of a pattern together give at most 256 patterns. Thousands of braces in one pattern are refused too, since each is taken apart on its own.
- A `/` at the end asks for a directory.
- A name that starts with a dot is taken only where the pattern writes the dot: `.*` or `.git/*`. With `hidden: true` it is a name as any other.
- Matching takes time that grows with the path times the pattern. Many stars do not make it slow.

## Matching

```
pub opaque data Glob

pub fn glob(
    text: Str, hidden: Bool = false,
    ignoreCase: Bool =
      build.target.os is Windows)
    : Glob | bad: ParseError
pub fn matches(g: Glob, path: Str,
    isDir: Bool = false): Bool
```

- `glob` takes `bad` for an empty text, a `[` or `{` that is not closed, a `}` with no `{`, a class name that is not there, a `\` at the end, a pattern that starts with `/` or holds `..`, and braces that give too many patterns.
- A path is relative and is written with `/`. A path that ends in `/` is a directory.

```
let g = glob(r"src/**/*.{c,h}")
    orelse return
g.matches("src/a/b.h")     // true
g.matches("test/a.h")      // false
```

A name that comes from outside is put into a pattern with `escape`, so its characters mean themselves:

```
pub fn escape(text: Str): Str
```

```
let g = glob("**/" + escape(name))
    orelse return
```

## Walking

```
pub fn walk(g: Glob,
    root: Path = fs.path("."),
    gitignore: Bool = false,
    follow: Bool = false)
    | io: IoError
    needs Fs, Yield<Path>
```

- It yields each file under `root` whose path from there fits. The paths begin with `root`, but for `.`.
- A pattern that ends in `/` yields directories and no files.
- The entries of a directory come in sorted order, and a directory's contents right after it.
- Only directories that can hold a match are listed.
- A link is a file to the walk, also one that leads to a directory. With `follow: true` such a link is entered, but not one that leads back to a directory it is in. A junction of Windows is a link.
- A directory that cannot be read ends the walk with `io`. An entry that is removed during the walk is left out.

```
let g = glob("**/*.sndl")
    orelse return
let files =
  toList { g.walk(gitignore: true) }
    on io(e) => return
```

## Windows

- A `\` in a pattern or a path is a `/`. A special character is written in a class: `[*]`, `[{]`, as `escape` does.
- `ignoreCase` is on: `*.TXT` fits `a.txt`. Elsewhere it is off.
- In a `.gitignore` file a `\` stays an escape, as git reads it.

macOS does not tell capitals apart either on most disks. A program that wants that there passes `ignoreCase: true`.

## Ignore rules

```
import ext/glob.ignore { ignoreRules }
```

```
pub opaque data IgnoreRules

pub fn ignoreRules(text: Str = "",
    ignoreCase: Bool =
      build.target.os is Windows)
    : IgnoreRules
pub fn add(rules: IgnoreRules,
    dir: Str, text: Str): IgnoreRules
pub fn ignores(rules: IgnoreRules,
    path: Str, isDir: Bool = false): Bool
pub fn ignoresEntry(rules: IgnoreRules,
    names: List<Str>, isDir: Bool): Bool
pub fn pathNames(path: Str): List<Str>
```

The rules are those of git: a `#` line is a comment, `!` takes a path back, a `/` at the start or in the middle ties a rule to the directory of its file, a `/` at the end asks for a directory, and the last rule that fits wins. They have no braces.

- `add` adds the file of a directory below the top. Its rules win over those of the directories above.
- A path in an ignored directory is ignored. No `!` rule takes it back.
- A line that is no pattern ignores nothing.
- `ignoresEntry` is for a program that walks a tree itself. It takes the path as names, as `pathNames` cuts it, and looks at the last entry only: its directories are known not to be ignored.
- A name is read byte by byte, as git does: `?` is one byte.
- `ignoreCase` is for ASCII, as `core.ignorecase`.

```
var rules = ignoreRules("*.o\n!keep.o\n")
rules = rules.add("src", "/gen/\n")
rules.ignores("a.o")            // true
rules.ignores("keep.o")         // false
rules.ignores("src/gen/x")      // true
rules.ignores("gen/x")          // false
```

`walk` with `gitignore: true` reads each `.gitignore` under `root`, and `root/.git/info/exclude`. It leaves out `.git`. It does not read:

- a `.gitignore` above `root`,
- the file that `core.excludesFile` of git names,
- the index, so a file that git tracks and a rule ignores is left out.

Names that start with a dot are a matter of the pattern. To see all that git sees, take `hidden: true`.

```
let all = glob("**", hidden: true)
    orelse return
for f in all.walk(gitignore: true)
  print(f)
on io(e) => return
```

## Effects

`walk` needs `Fs`, so a test gives it `memoryFs`. Matching needs nothing.

## Prelude

`import ext/glob { * }` brings `Glob` and `glob`. `import ext/glob.ignore { * }` brings `IgnoreRules` and `ignoreRules`.
