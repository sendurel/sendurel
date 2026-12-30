# syntax

The syntax of Sendurel: tokens, a lossless tree that gives the source back byte for byte, and a typed tree for the checker. It reads every file, also a broken one, and says what is wrong with `source.Message`.

```
import sndl/syntax
```

The names are called with the prefix, as `syntax.parse(text)`. Ranges and messages come from `sndl/source`.

```
// src/app/main.sndl
import sndl/source
import sndl/syntax

fn main() =
  let text = "fn f() = 1\n"
  let src = source.source("a.sndl", text)
  let p = syntax.parse(text)
  let tree = syntax.typedTree(p, text)
  print(syntax.dumpTree(src, tree))
```

This prints:

```
file 1:1-2:1
  fn 1:1-1:11 "f"
    tparams 1:5-1:5
    params 1:5-1:5
    exits 1:8-1:8
    needs 1:8-1:8
    block 1:10-1:11
      int 1:10-1:11 "1"
```

Offsets count bytes of UTF-8 from 0. A line and a column count from 1, and a column counts characters.

## Tokens

`lex` cuts a text into tokens. Every byte is in exactly one token, so the tokens joined are the text. The last token is `EndOfText`, with no bytes.

```
pub data Token = (
  kind: TokenKind,
  start: Int,
  end: Int,
)

pub data Lexed = (
  tokens: List<Token>,
  messages: List<Message>,
)

pub fn lex(text: Str): Lexed
```

- Blanks, line breaks, comments, doc lines and a byte order mark are tokens too: the trivia. `isTrivia` tells them.
- A text literal comes in pieces: `QuoteOpen`, `TextPiece`, `SpliceOpen`, the tokens of the code, `FormatSpec`, `SpliceClose` and `QuoteClose`.
- A byte that starts no token is an `Unknown` token with a message, and the lexer goes on after it.
- `tokenKindName` gives the short name of a kind, as `word` or `linebreak`.

```
let l = syntax.lex("x = \"a{n}\"")
l.tokens.size   // 11, the end included
```

`dumpTokens` writes one line for each token: its line and column, the name of its kind, and its text in quotes.

```
pub fn dumpTokens(src: Source,
                  toks: List<Token>): Str
```

## Parsing

`parse` reads a file. `parseFragment` reads a block of code from a document, where statements may stand at the top and `;` may join them.

```
pub fn parse(text: Str): Parsed
pub fn parseFragment(text: Str): Parsed

pub data Parsed = (
  tree: Syntax,
  tokens: List<Token>,
  starts: List<Int>,
  messages: List<Message>,
  tags: Map<Int, Tag>,
)
```

- `messages` holds those of the lexer and the parser, in the order of their places. The parser goes on after a mistake: it takes what is missing as a missing node, and keeps tokens it skips in a skipped node.
- `starts` holds the start of each token that is not trivia, in order.
- `tags` holds the tree of the `@tag` that starts a doc line, by the index of the doc line's token.

`printTree` gives the text back from the tree. It is the text that was read, byte for byte, also for a broken file.

```
let text = "fn f( = \n"
let p = syntax.parse(text)
p.messages.isEmpty  // false
syntax.printTree(p, text) == text
    // true
```

## The lossless tree

```
pub data Syntax =
  | Leaf(lo: Int, hi: Int, main: Int)
  | Node(kind: SyntaxKind,
         kids: List<Syntax>)
```

- A leaf holds the tokens from `lo` up to `hi`: at most one significant token, at `main` (-1 for none), and the trivia it owns.
- A blank or a comment after a token on its line belongs to that token. Line breaks and whole-line comments belong to the token after them.
- A node has a kind, as `SynFn` or `SynCall`, and its kids in source order. An optional part that is not written is an empty node of kind `SynAbsent`, so each part keeps its place.
- `kindOf`, `isLeaf`, `childrenOf`, `childNodesOf` (the kids that are nodes), `partAt` and `isAbsent` read a node.

```
// the first part of `fn f() = 1`
let f = syntax.partAt(p.tree, 0)
syntax.kindOf(f) == syntax.SynFn
    // true
```

## The typed tree

`typedTree` builds the typed tree from a parse. It is a pass of its own over the lossless tree.

```
pub fn typedTree(p: Parsed,
                 text: Str): FileTree

pub data FileTree = (
  range: Range,
  moduleDoc: Option<DocComment>,
  decls: List<Decl>,
)
```

- A declaration is a case of `Decl`: `DFn`, `DData`, `DCodata`, `DGiven`, `DImport`, `DAlias`, `DAnnotation`, `DDerive`, `DTest`, `DExtern`, `DLet`, `DStmt`, `DFileAnnot` or `DBroken`. Each holds a record, as `FnDecl` or `DataDecl`.
- A declaration starts with a `Head`: its doc comment, its annotations and its modifiers, as `pub`.
- `Expr`, `Type`, `Pat` and `Stmt` are each a range with a kind: `e.range` is at hand for every expression, and a match is on `e.kind`.
- A name is an `Ident`: its text and its range.
- An optional part that is not written keeps the offset where it would stand, in a field that ends in `At`, as `resultAt`. A message about it points there.
- A part the parser found missing is a hole: `EMissing`, `THole`, `PHole`, `SBroken`, `HBroken` or `DBroken`.
- A doc comment has its summary and its tags; a tag is an annotation with its text. A tag is an `@` at the start of the line, after one blank at most, in `///` and in `//!`.

```
match tree.decls[0]
  DFn(f) =>
    f.name.text        // "f"
    f.params.items     // []
  _ => ()
```

A text literal is `EText`, with its pieces: a `Piece` has the text as written and its value with the escapes read; an `Insert` has the code and its format specifier.

## A program file

```
pub fn programFile(tree: FileTree)
    : Option<ProgramFile>
pub fn topLines(text: Str): TopLines
pub fn manifestLines(text: Str): Str
pub fn manifestInPlace(text: Str): Str
pub fn asModule(text: Str, result: Str,
  bare: List<Int>, falls: Bool): Str
```

- `programFile` gives a file with a body as a program: its declarations, and its other lines as the function `main(args: List<Str>)`. It is `None` for a file of declarations alone. [Modules and imports](../../docs/spec/28-modules-and-imports.md) says which lines are the body.
- `topLines` finds the `#!` line and the `//:` lines, `manifestLines` gives their TOML, and `manifestInPlace` the same with each key at its offset in the file.
- `asModule` writes a program file as a file of a package, with the body in a `fn main`.

## The dump

`dumpTree` writes the typed tree as text: one line for each node, with its kind, its range as `line:col-line:col`, and its text in quotes when it has one. Each level indents two spaces. A part with no range shows `-`.

```
pub fn dumpTree(src: Source,
                f: FileTree): Str
```

`compiler/syntax/scripts/check-outcomes.sh` compares the dumps of a set of files with the kept ones.

## Format specifiers

`readSpecifier` reads the specifier of an insertion, as the `>8.2` of `"{x:>8.2}"`.

```
pub fn readSpecifier(text: Str)
    : FormatSpecifier | bad: Str
```

It takes `bad` with the reason when the text is not a specifier.

```
syntax.readSpecifier(">8")
    // align ">", width "8"
```
