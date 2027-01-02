# diff

The differences of two texts or two lists, and patches in the unified format.

```
import ext/diff { diffLines, diffWords }
import ext/diff.patch {
  unifiedDiff, parsePatch, apply,
}
```

A program shows what changed, or sends it as a patch:

```
// src/app/main.sndl
import ext/diff.patch { unifiedDiff }

fn main() =
  print(unifiedDiff("a\nb\n", "a\nc\n",
    "f.txt", "f.txt"))
```

```
--- a/f.txt
+++ b/f.txt
@@ -1,2 +1,2 @@
 a
-b
+c
```

## Contents

| Module | What it holds |
| --- | --- |
| `diff` | The differences of lists, lines, words and characters |
| `diff.merge` | Two changed copies put together by their base |
| `diff.patch` | Patches: made, written, read, applied, reversed |

## Differences

```
pub data Change<T> =
  | Keep(item: T)
  | Delete(item: T)
  | Insert(item: T)

pub fn diff<T>(a: List<T>, b: List<T>,
    minimal: Bool = false): List<Change<T>>
    needs Eq<T>, Ord<T>
pub fn diffLines(a: Str, b: Str,
    minimal: Bool = false)
    : List<Change<Str>>
pub fn diffWords(a: Str, b: Str,
    minimal: Bool = false)
    : List<Change<Str>>
pub fn diffChars(a: Str, b: Str,
    minimal: Bool = false)
    : List<Change<Str>>
pub fn textLines(s: Str): List<Str>
```

- The `Keep` and `Delete` items, in order, are the old side. The `Keep` and `Insert` items are the new one.
- Where items are deleted and others inserted, the deleted ones come first.
- A line has its line feed. So `"b"` and `"b\n"` differ, and a `\r` before the feed is part of the line.
- `diffWords` and `diffChars` are for showing what changed within a line. They join neighbors of one kind of step.
- A word is a run of letters, digits and `_`, a run of white space, or any other one character.

```
diffWords("x = old(1)", "x = new(1)")
// Keep("x = "), Delete("old"),
// Insert("new"), Keep("(1)")
```

## Large inputs

The algorithm is that of Myers, in linear space. The result is a shortest one, except where two long inputs differ very much: then a search stops early, and the result may be longer than need be. So the time grows about as the size times its square root, not as its square.

`minimal: true` never stops early. It is for when the shortest result is worth any time.

## Merging

```
pub data Part<T> =
  | Agreed(items: List<T>)
  | Conflict(ours: List<T>, base: List<T>,
      theirs: List<T>)
pub data Merged = (text: Str, conflicts: Int)

pub fn merge<T>(base: List<T>, ours: List<T>,
    theirs: List<T>): List<Part<T>>
    needs Eq<T>, Ord<T>
pub fn mergeLines(base: Str, ours: Str,
    theirs: Str, oursName: Str = "ours",
    theirsName: Str = "theirs"): Merged
```

- A place that one side changed gets that change. So does one that both changed in one way.
- Changes of the two sides that overlap or touch are one place. It is a conflict when the sides differ there.
- `mergeLines` writes a conflict between the marks `<<<<<<<`, `=======` and `>>>>>>>`, as git does.

## Patches

```
pub data FilePatch =
  (oldName: Str,
   newName: Str,
   hunks: List<Hunk>,
   kind: FileKind = Changed,
   oldMode: Str = "",
   newMode: Str = "")

pub data Hunk =
  (oldStart: Int,
   oldSize: Int,
   newStart: Int,
   newSize: Int,
   changes: List<Change<Str>>,
   section: Str = "")

pub data FileKind =
  | Changed
  | Created
  | Deleted
  | Renamed
  | Copied

pub open data BadPatch =
  (line: Int, message: Str)
```

- One `FilePatch` is the changes to one file. Names have no `a/` or `b/` in front.
- A created or a deleted file has its path in both names.
- A mode is one of git, as `100755`, or empty.

### Making and writing

```
pub fn filePatch(oldName: Str, newName: Str,
    a: Str, b: Str, context: NonNegInt = 3,
    minimal: Bool = false): FilePatch
pub fn createdFile(name: Str, text: Str)
    : FilePatch
pub fn deletedFile(name: Str, text: Str)
    : FilePatch
pub fn writePatch(patches: List<FilePatch>)
    : Str
pub fn unifiedDiff(a: Str, b: Str,
    oldName: Str = "old",
    newName: Str = "new",
    context: NonNegInt = 3): Str
```

- `writePatch` writes what `patch -p1` and `git apply` read.
- Equal texts give no hunks, and `unifiedDiff` of them is empty.
- A header of git is written when a file is created, deleted, renamed or copied, or changes its mode. Then each file of the patch has one.
- A rename is a patch with `kind: Renamed`:

```
filePatch("old", "new", a, b)
  with (kind: FileKind.Renamed)
```

- `git apply` wants `--unidiff-zero` for a patch made with `context: 0`.

### Reading and applying

```
pub fn parsePatch(text: Str)
    : List<FilePatch> | bad: BadPatch
pub fn apply(p: FilePatch, text: Str,
    fuzz: NonNegInt = 0): Str
    | conflict: Int
pub fn reverse(p: FilePatch): FilePatch
```

- `parsePatch` reads what `diff -u` and `git diff` write. Text around the patches, as the message of a mail, is left out.
- `apply` works on one text. Reading and writing the files is for the caller, who looks at `kind`, the names and the modes.
- A hunk goes where its head says, or else to the nearest place where its old lines stand.
- `fuzz` lets that many lines of context at each end of a hunk differ, as `patch` does. `git apply` allows none, and so does `apply` by default.
- `reverse` gives the patch that undoes one. A copy has none, and is a `bug`.

```
for p in parsePatch(patch)
  let new = apply(p, read(p.oldName))
    on conflict(n) => return failed(p, n)
  store(p.newName, new)
```

A patch from someone else may name any path. A program that writes files by these names checks them first, or writes through a file system that is held to one folder.

## Exits

| Exit | Meaning |
| --- | --- |
| `bad: BadPatch` | `parsePatch`: a hunk is broken, or a file is binary. `line` counts from 1 |
| `conflict: Int` | `apply`: the number of the first hunk that fits nowhere, from 1 |

## Limits

- Texts are `Str`, so UTF-8. A patch of a binary file is not read.
- The combined diff of a merge is not read.

## Prelude

`import ext/diff { * }` and `import ext/diff.patch { * }` bring these names:

```
diff        Change diff diffLines
            diffWords diffChars
diff.patch  FilePatch Hunk unifiedDiff
            parsePatch writePatch
```

## Checking against the tools

`scripts/check_tools.py` compares the patches of the package with `patch`, `git apply`, `diff -u` and `git diff`, on many pairs of texts.
