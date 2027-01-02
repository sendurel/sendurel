# Source text

What a source file is made of: its encoding, its lines, its indentation and its names. How values are written is described under Literals, and [Grammar](38-grammar.md) has the whole syntax in one place.

```
data Order = (id: Int)   // capital
let maxSize = 100        // lower case
let _unused = 0          // underscore
```

- **Encoding.** A source file is UTF-8. There is no option for another encoding. Invalid UTF-8 is a compile error.
- **Byte order mark.** A mark at the start of a file is skipped, and `sndl fmt` removes it.
- **A `#!` line.** The first line of a [program file](28-modules-and-imports.md) may start with `#!`, and is skipped. It names the program that a system runs the file with, and ends with a line feed alone.
- **Line endings.** A line feed, or a carriage return followed by a line feed, ends a line. `sndl fmt` writes line feeds.
- **Indentation.** Blocks are indented with spaces. A tab in indentation is a compile error, because its width is not defined. A step may be any number of spaces, and the lines of one block start at the same column. `sndl fmt` writes two.
- **Hidden direction controls.** The Unicode characters that reorder text on screen are a compile error outside an escape, so code cannot be made to display differently from how it compiles.
- **Identifiers** use ASCII letters, digits and the underscore, for now. Allowing more letters later breaks no code. Strings and comments may hold any Unicode text.
- A name cannot start with a digit. It can start with an underscore. A leading underscore has no special meaning. A lone `_` is not a name: it discards a value.
- The names of types and cases start with a capital letter. Every other name starts with a lower-case letter or an underscore. A pattern relies on this to tell a case from a name that binds.
- A provider is a value or a function that gives one, so its name is lower case: `systemClock()`, `noTrace`, `deterministic(seed: 1)`.
- A name with the wrong first letter is a compile error where it is declared. This holds for functions, parameters, fields, exits, types and cases. In a `let`, a capitalized name is read as a case, so `let Total = 5` is reported as a binding that needs a lower-case name.
- After a dot, digits are a tuple index and never the start of a number. `p.1.0` reads field `1` of `p`, and then field `0` of that. If it causes trouble, named fields are the way out.
- **Reserved words.** The words of statements and expressions are never names:

```
fn let var use if then else orelse match
for in while loop break continue
return exit become import with
and or not is true false
defer handle supervise par race scope
```

- Every other special word is special only in its place, and is a name elsewhere. So `let data = load()` is fine. The words and their places:

```
data codata effect given alias test
annotation derive extern export
    start a declaration
pub opaque open durable unique
resource
    before a declaration or a type parameter
law
    a law in an interface
lib late blocking
    in the header of an extern
unsafe
    before an operand
comptime
    before a block
either select
    before a block below it
const pinned unique
    before a type parameter
keep
    before a function or block type
needs
    after a signature or a type's name
derives where
    in a data type; `where` in an alias too
as
    after a pattern, a given's type, an
    import or an annotation's name
by
    after a type argument, or the type
    of a field or an alias
```

- `unique` also stands before `keep`, as in `unique keep () -> Int`, and `resource` before the name of an effect, as in `resource Db`.
- A few words have a meaning only inside one construct: `on` and `note` after a call, `done` and `resume` in a handler, `restart` in a `supervise` clause, `it` in a condition after `where`. Outside that construct they are ordinary names.
- `with` is reserved, so no parameter is named `with`: `replace` takes `old` and `new`. The last line of the list holds six words that start a statement or an expression with a body.
- A reserved word is not a field name either: `blk.loop` and `(in: 3)` are refused. The rule stands for now.
- A reserved word may name an annotation: after `@`, and after the word `annotation`, any word is a name. Core declares the doc tags `@exit` and `@needs` so.
- The dollar sign is reserved for names the compiler generates, so such a name can never clash with one in source. `$` cannot be written in an identifier.

## Layout

Indentation gives a program its structure. There are no closing words and no braces around the body of a function or a loop. The rules go by the column a line starts at, never by the token it starts with.

**A block** is a run of statements that start at one column.

```
fn classify(n: Int): Str =
  let size = n.abs
  if size > 100 then
    info("large")
    "large"
  else
    "small"
```

- A block opens after a line that ends with `=`, `=>`, `then`, `else`, `orelse` or `defer`, and after the header of a construct such as `for`, `while`, `loop`, `match`, `handle`, `select`, `either`, `scope` or a `with` line.
- Its first statement sets the block's column, further in than the first line of the statement that opened it. So the body of a wrapped `if` may stand at the column of its continuation lines.
- It ends at the first line that starts further left.
- Two statements may share a line, with `;` between them: `n += 1; n`.
- After `then`, `else` and `=>`, the rest of the line is the block. In `if c then a; b`, both `a` and `b` belong to the branch.
- An `orelse` may end its line. The indented lines below are then its block, as after the `else` of an `if`. Functions and exits has the rule.
- By convention this is not written. A branch with more than one statement goes on lines of its own, because the one-line form is easy to misread.

**A line that is indented further than the first line of its statement continues that statement.** What it starts with does not matter.

```
let emails = users
  .filter(.age >= 18)
  .map(.email)

let total = price
  - discount

let user = find(id)
  on fail(e) => return unavailable(e)
  orelse return notFound()
```

**A line at the same column starts something new:** a statement, an arm of a `match`, or a clause of an object or a handler. The exceptions are `else`, `orelse`, `on`, and the `or` of an `either`. A line that starts with one of them at the column of a statement belongs to that statement: an `else` closes an `if`, an `orelse` handles the exits of the call above it, and an `on` takes the local exits of a `for`, a loop or another statement with a body.

```
fn rect(w: Int, h: Int): Shape =
  .area => w * h
  .name => "rect"   // a new clause

match n
  0  => "zero"
  -1 => "minus one" // a new arm

fn negated(a: Int): Int =
  let b = a + 1
  -b                // the result

for r in rows
  for c in cols
    if hit(r, c) then exit found(r)
// belongs to the `for`
on found(p) => return p
```

- A block is not a continuation. When the line above opened a block, the indented lines are that block.
- A line at the same column that cannot start a statement, such as one that begins with `or` or `+`, is a compile error. The message says to indent the line to continue the one above.
- A line that ends with a binary operator continues on the next line, at the same column or deeper. An operator at the end of a line cannot end a statement.

```
let total = price +
  tax +
  shipping

let ok = isOpen and
hasStock
```

**Inside `( )` and `[ ]`, line breaks do not count.** An argument list and a list literal wrap freely.

```
let p = Point(
  x: 10,
  y: 20)

let primes = [
  2, 3, 5, 7,
  11, 13]
```

A lambda body or a block in braces that starts on a new line there is still a block, at the column of its first statement.

**A block in braces** is code handed to a function. The same rules hold inside it. It is all on one line, with `;` between its statements, or its `{` ends the line, after the parameters when it has any. A statement cannot start on the line of the `{` when the block goes on below.

```
retry(3) { attempts += 1; fetch(url) }

transaction { tx =>
  tx.insert(order)
  tx.commit()
}
```

**A header that does not fit on a line wraps inside parentheses.** A `while`, a `for` and a `match` have no closing word as `if` has `then`, so an indented line after the header is the body. Inside `( )` line breaks do not count.

```
while (ts[0].tok is Sym(c)
    and (c == '+' or c == '-'))
  ts .= drop(1)
```

