# Grammar

The whole syntax in one place, in a compact notation. What a construct means, and which programs a rule refuses, is on the page of that construct. Source text explains layout and names with examples, and Literals explains the literals.

The grammar says what can be read. A form it allows may still be a compile error by a rule of another page.

## Notation

```grammar
a b       a, then b
a | b     a or b
( a )     grouping
[a]       a, or nothing
{a}       a, zero or more times
"if"      a word or a symbol, as written
name      a name with a lower-case first
          letter, or an underscore
Cap       a name with a capital
LINE      a line break; the next line is at
          the column of the block
BLOCK     an indented block, see Layout
list(a)   [a {"," a} [","]]
glued     no space before what follows
```

`list` may hold nothing and may end with a comma. It stands only inside brackets of some kind, where line breaks do not count.

## Characters and tokens

A file is UTF-8. A byte order mark at its start is skipped.

```grammar
comment    = "//" text to the line's end
doccomment = "///" text to the line's end
moduledoc  = "//!" text to the line's end
word       = letter {letter | digit}
letter     = "a".."z" | "A".."Z" | "_"
```

- Four slashes start an ordinary comment.
- `_` alone is not a name. It is a pattern, and it may stand for the name of a parameter.
- `$` starts no token. It is kept for generated names.
- A tab may not stand before the first token of a line.

**Reserved words** are never names, except of an annotation:

```grammar
fn let var use if then else orelse match
for in while loop break continue
return exit become import with
and or not is true false
defer handle supervise par race scope
```

Every other word of this page, such as `data`, `select` or `by`, is special only in its place.

**Symbols.** The longest one that fits is taken.

```grammar
...  ..=  +%=  -%=  *%=  <<=  >>=  **=
..  **  ::  ==  !=  <=  >=  =>  ->
+=  -=  *=  /=  %=  .=  |=  &=  ^=
+%  -%  *%  <<  >>
&  |  ^  ~  !  +  -  *  /  %  <  >  =
.  ,  :  ;  (  )  [  ]  {  }  @
```

Where type arguments close, `>>`, `>=` and `>>=` are split after their first `>`.

**Numbers.**

```grammar
int    = digits
       | "0x" hexdigits
       | "0b" bindigits
       | "0o" octdigits
float  = digits "." digits [power]
       | digits power
power  = ("e" | "E") ["+" | "-"] digits
```

- One underscore may stand between two digits.
- A letter may not follow a number directly.
- After a dot, digits are the index of a tuple: `p.1.0` is `p`, then `1`, then `0`.

**Text, characters and bytes.**

```grammar
string  = '"' {char | insertion} '"'
        | '"""' LINE lines '"""'
raw     = 'r"' text '"'
        | 'r#"' text '"#'
        | 'r"""' LINE lines '"""'
        | 'r#"""' LINE lines '"""#'
bytes   = 'b"' {char} '"'
char    = "'" one character or escape "'"
byte    = "b'" one character or escape "'"
insertion = "{" expr [":" spec] "}"
template  = name glued (string | raw)
escape  = "\n" | "\r" | "\t" | "\0"
        | "\\" | '\"' | "\'" | "\{"
        | "\u{" 1 to 6 hexdigits "}"
        | "\x" hexdigit hexdigit
```

- An `insertion` holds more than a string, unless it has a `spec` or stands in a template.
- A raw literal may have more `#` marks, the same number on both sides.
- `\x` stands only in `bytes` and `byte`, which hold ASCII characters. `\u` does not stand there.
- `"""` holds insertions and escapes. `r"""` holds neither.

```grammar
spec  = [[fill] align] ["+"] ["0"]
        [width] ["." digits] [kind]
align = "<" | "^" | ">"
kind  = "x" | "X" | "b" | "o" | "e" | "?"
```

- A specifier is not empty.
- `0` and `align` need a width.
- The digits stand alone or with the kind `e`.
- The specifier starts at the first `:` of the insertion that is not inside brackets.

```
let a = "{n:>8} {id:08x} {price:.2}"
let b = b"GET \x00"
let c = b'\n'
let d = r#"say "hi""#
let e = 0xFF_FF + 1_000
```

## Layout

The column a line starts at decides what it belongs to. Source text has the rules with examples.

```grammar
BLOCK = statement {(LINE | ";") statement}
body  = BLOCK
      | statement {";" statement}
```

- A `BLOCK` starts on a new line, further in than the first line of the statement that opened it. Its first line sets its column.
- A `body` that does not start on a new line is the rest of the line.
- A line further in than its statement goes on with it. A line at the column of the block starts something new.
- Three words at the column of a statement belong to that statement: `else`, `orelse` and `on`.
- A line that ends with a binary operator goes on in the next line, at the same column or deeper.
- Inside `( )` and `[ ]`, line breaks do not count.
- The expression after `match`, `for .. in`, `while` or `handle` ends with its line, unless it is inside `( )`. In the grammar below it is a `header`.

```grammar
header = expr
```

**Touching tokens.** These need the bracket or the quote to touch what stands before it, on the same line:

- a call `f(x)` and an index `xs[i]`;
- type arguments: `f<Int>(x)`. A `<` after a space is a comparison;
- the fields of a case and the arguments of an annotation: `Circle(r)`, `@name("id")`;
- a template: `sql"..."`.

## Files

```grammar
file   = ["#!" text to the line's end]
         {moduledoc LINE}
         {(item | statement) LINE}
item   = {doccomment LINE} {annot}
         {modifier} decl
       | "@" "file" ":" name [args]
modifier = "pub" | "opaque" | "open"
       | "resource" | "unique" | "durable"
annot  = "@" [name "."] word [args]
decl   = import | fn | data | codata
       | given | alias | derive
       | include
       | annotation | test | extern
       | let | var
```

- Every declaration starts in column 1.
- A `statement` at the top is a line of the body of a program file, and starts in column 1 too. A file of a package has none.
- A comment that starts with `//:`, above the first line of code, is a line of the manifest of a program file.
- An annotation stands before its declaration, on the same line or above it.
- A modifier stands once, and only before a declaration it says something of:

```grammar
pub       fn data codata effect alias
          annotation let
opaque    data
open      data
resource  data codata
unique    data codata
durable   effect
```

- `durable` is read and has no meaning in this version.
- A doc comment also stands above a case, a field, an observation, a clause and a function of an `extern`.

```
@obsolete("use totalWithTax")
pub fn total(i: Invoice): Money = i.sum

@cli.flag("-v")
let verbose = false
```

**Doc comments.**

```grammar
doctext = {text | tag}
tag     = "@" word [args] [text]
```

The text is that of the `///` or `//!` lines, each without its mark and one blank after it. A tag starts a line of that text, so an `@` indented further is text. A tag's text runs to the next tag, or to the end of the comment. Comments has the tags.

**Imports.**

```grammar
import = ["pub"] "import" path
         ["as" name]
         ["{" list(import1) "}"]
path   = name {("/" | ".") name}
import1 = "*" | word ["as" word]
```

```
import std/time.calendar as cal
import billing { Invoice, total as sum }
import std/log { *, minLevel }
pub import billing.tax { Rate }
```

## Functions

```grammar
fn      = "fn" fnname [tparams]
          "(" list(param) ")"
          [":" type] {exit} [needs]
          ["=" (BLOCK | statement)]
        | "fn" name name ":" type
          {exit} [needs]
          "=" (BLOCK | statement)
fnname  = name | Cap "." name
param   = name [":" type] ["=" expr]
        | ".." name [":" type]
exit    = "|" name [":" type]
        | "|" ".." [Cap]
needs   = "needs" need {"," need}
need    = type | ".." Cap
tparams = "<" list(tparam) ">"
tparam  = ["unique" | "resource" | "pinned"]
          Cap [".." Cap]
        | "const" Cap ":" type
        | ".." Cap
```

- The second form of `fn` is a statement function. It is called with no parentheses: `require a != b`.
- At most one parameter has the `..`, and it has no default.
- An exit is not named `done`, `bug` or `cancel`.
- A function with no `=` has no body. It stands in an `extern` or below `@builtin`.

```
fn find<K, V, ..R>(m: Map<K, V>, key: K,
    ..more: K): V
    | missing
    | bad: Str
    | ..R
    needs Ord<K>, Log =
  ...

fn List.repeat<T>(x: T, n: Int): List<T> =
  ...

fn require ok: Bool | failed =
  if not ok then exit failed

fn push<pinned T>(xs: !List<T>, x: T) = ...
```

## Types

```grammar
type    = ["unique"] "keep" type
        | prim {".." Cap [targs]}
        | fntype
fntype  = prim "->" result
          {".." Cap} {exit} [needs]
result  = ["unique"] "keep" result
        | prim | fntype
prim    = ["resource"] named
        | "(" list([name ":"] type) ")"
        | "(" {type ","} "..." ")"
        | "{" [type] {exit} [needs] "}"
        | "[" type "]"
        | "&" "[" type "]"
        | "!" "[" type "]"
        | "&" prim
        | "!" prim
        | ".." Cap
named   = {name "."} Cap [targs]
```

- `(A, B) -> C` takes two arguments, and `((A, B)) -> C` one pair.
- `(A,)` stands only before `->`, and so does a list that ends in `...`, which is of a function of C.
- `resource` stands before the name of an effect.
- `..`, exits and `needs` after a function type belong to the nearest arrow. So a `result` has no `..` of its own.

```grammar
targs   = "<" (list(targ)
          | targ {"," targ}
            "=>" list(targ))
          {exit} [needs] ">"
targ    = typeby | int | constant
typeby  = type {"by" name}
constant = "true" | "false" | sum
```

- `constant` is a value in a type. A `sum` is read as an expression with `+ - * / %`. It is told from a type by its form: it starts with a minus, or it has an operator after its first part, or it is a constructor with arguments.
- `typeby` also stands as the type of a field and in an `alias`.

```
alias Handler =
  keep Request -> Response
    | fail: DbError
    needs Db

alias Tags = Set<Str by noCase>
alias Open = resource Db
alias Kept = Lazy<Int | bad: Str needs Fs>
alias Gen = Resume<(), () needs Yield<Int>>
alias Grid = Mat<A + 1, 2 * B>
alias Speed = Qty<Unit(m: 1, s: -1)>
alias Block = {Int | none needs Log}
alias Bytes2 = &[U8]
alias Window = ![U8]
alias Percent = Int where 0 <= it <= 100
alias Positive<T> = T where it > 0
    needs Real<T>
```

## Data and codata

```grammar
data    = "data" Cap [tparams] "="
          (cases | record | refined)
          [derives]
        | "data" Cap [tparams]
          ":" type "=" numcases
          [derives]
derives = "derives" type {"," type}
cases   = "|" case {"|" case}
numcases = "|" case [num]
          {"|" case [num]}
case    = {annot} Cap [fields]
num     = "=" ["-"] int
record  = fields | Cap fields
refined = type "where" expr
fields  = "(" list(field) ")"
field   = {annot} name ":" typeby
          ["=" expr]
        | {annot} typeby
```

- The type after the colon is the backing type. Only its cases have numbers.
- Below `@builtin` a `data` may end after its type parameters.

```
data Shape =
  | Circle(r: Float)
  | Rect(w: Float, h: Float = 1.0)
  derives Eq, Show

data Level: U8 = | Low = 1 | High = 2

data User =
  (@name("user_id") id: Int, name: Str)

data UserId = UserId(Int)

data Port = Int where 1 <= it <= 65535
```

```grammar
codata  = ("codata" | "effect") Cap
          [iparams] [needs] "="
          BLOCK of {observation | law}
iparams = "<" (list(tparam)
          | tparam {"," tparam}
            "=>" list(tparam)) ">"
observation = {annot} "." name [tparams]
          ["(" list(param) ")"]
          [":" type] {exit} [needs]
          ["=" body]
law     = "law" name "(" list(param) ")"
          "=" (BLOCK | statement)
```

- A codata type with one observation may write it on the line of the `=`.

```
codata Ord<T> needs Eq<T> =
  .less(a: T, b: T): Bool
  .atMost(a: T, b: T): Bool = not less(b, a)

  law irreflexive(a: T) =
    not less(a, a)

codata Index<C, K => V ..R> =
  .at(c: C, k: K): V ..R

effect Coin =
  @multishot
  .flip(): Bool
```

## Givens and derives

```grammar
given   = "given" [tparams] named
          ["as" name] [needs]
          ["=" (BLOCK of {clause}
           | clause | expr | "...")]
clause  = "." name ["(" list(cparam) ")"]
          "=>" body
cparam  = name ":" type | pattern
derive  = "derive" Cap "<" Cap ">"
          "=" (BLOCK | statement)
include = "include" "comptime"
          "{" BLOCK "}"
```

- `given` takes no `pub`.
- `include` and `comptime` are names elsewhere. Before a block they stand on one line.
- The form with an `expr` names the default provider of an effect.
- A `given` with no `=` ends with its line. It writes nothing: each operation has a default, or `@builtin` stands above it.
- In the `needs` of an alias `_` may stand after `=>`, for a type that is not named.

```
given<T> Show<List<T>> needs Show<T> =
  .show(xs) => xs.map(literal).join(", ")

given Eq<Str> as noCase =
  .eq(a, b) => a.lower == b.lower

given Number<Money>

given Trace = noTrace

derive Named<T> =
  .title(x) => typeName<T>()
```

## Other declarations

```grammar
alias   = "alias" Cap [tparams]
          "=" typeby
          ["where" expr [needs]]
annotation = "annotation" word
          ["(" list(param) ")"]
          ["as" Cap]
          "on" place {"," place}
place   = "type" | "case" | "field" | "fn"
        | "operation" | "given" | "test"
        | "let" | "var" | "file"
        | "doccomment" | "extern"
test    = "test" string
          ["(" list(param) ")"] braces
extern  = "extern" string
          [("lib" | "late") string]
          ["blocking"]
          (xfn | LINE xfn | BLOCK of {xfn})
        | "export" string [LINE] xfn
xfn     = {annot} fn
xparams = "(" list(param) ")"
        | "(" {param ","} "..." ")"
```

- A place stands once.
- A function of an `extern` has no `=`, unless its body is one `asm(...)`, and takes `xparams` for its parameters. The `...` is for a function of C with a variable number of arguments, and stands only there and in a function type.
- `export` stands before one function, which has a body.
- The name of a test is a string on one line, with no insertion.
- `let` and `var` are the statements below. Below `@builtin` a `let` has a type and no `=`.

```
annotation route(verb: Verb, path: Str)
  as Route on fn, field

test "adds" { assert 1 + 1 == 2 }

test "keeps the size" (xs: List<Int>) {
  assert xs.reverse.size == xs.size
}

extern "C" lib "z" blocking
  @symbol("crc32")
  fn crc(c: CULong, b: Ptr<U8>,
         n: CUInt): CULong

extern "C"
  fn printf(fmt: CStr, ...): CInt

export "C" fn answer(): CInt = 42
```

## Statements

```grammar
statement =
    {annot} statement
  | let | var | use
  | "defer" (BLOCK | expr)
  | "with" named "=" expr [BLOCK]
  | "scope" name BLOCK
  | fn
  | name or {handler}
  | expr
  | expr assign value
  | expr ".=" name {postfix}
  | clause
  | ".." expr ["as" "self"]
  | on
let     = "let" pattern [":" type]
          "=" value
var     = "var" (name | "(" pattern ")")
          [":" type] "=" value
use     = "use" (name | "(" pattern ")")
          "=" value
value   = BLOCK | expr
assign  = "=" | "+=" | "-=" | "*=" | "/="
        | "%=" | "**=" | "+%=" | "-%="
        | "*%=" | "|=" | "&=" | "^="
        | "<<=" | ">>="
```

- `name or {handler}` is a statement call, as `assert x == 1`. After the name and a space, on the same line, stands a name, a literal, `not`, `if`, `match`, `(`, `[`, or a minus that touches what follows it.
- `..expr as self` forwards with the object around it as `self`. A `clause` and `..expr` stand at the end of a block, which is then an object. An `on` on its own stands at the start of a `supervise` block.
- The first member of `x .= f(a).g` is called on `x`.
- A `let` that names a case needs an `orelse`, unless the case always fits.

```
let (a, b) = pair
let Num(n) = token orelse return 0
var (lo, hi) = bounds
use (p, f) = createTemp("a", ".o")
defer status("idle")
defer
  count -= 1
with Clock = fixed(t)
  overdue(42)
assert lo < hi
xs[0].size += 1
xs .= push(4)
```

## Expressions

From the loosest to the tightest:

```grammar
expr    = or {handler}
handler = "orelse" fallback
        | on {LINE on}
        | "note" string
fallback = BLOCK | or [assign value]
on      = "on" name ["(" pattern ")"]
          "=>" body

or      = and {"or" and}
and     = not {"and" not}
not     = "not" not | compare
compare = cons {cmpop cons}
        | cons "is" pattern
cmpop   = "==" | "!=" | "<" | "<="
        | ">" | ">="
cons    = range ["::" cons]
range   = bitor [(".." | "..=") [bitor]]
bitor   = bitxor {"|" bitxor}
bitxor  = bitand {"^" bitand}
bitand  = shift {"&" shift}
shift   = sum {("<<" | ">>") sum}
sum     = product {("+" | "-"
          | "+%" | "-%") product}
product = unary {("*" | "/" | "%"
          | "*%") unary}
unary   = ("-" | "~" | "&" | "!") unary
        | "unsafe" unary
        | postfix1 ["**" unary]
```

- A `range` leaves out its end only when it is the whole index: `xs[1..]`. Its start is left out right after the `[` of an index.
- `-x ** 2` is refused. Write `-(x ** 2)` or `(-x) ** 2`.
- A literal takes no `orelse`.
- A `handler` after `return x` belongs to `x`. A `return` with no value takes no `orelse` and no `note`. An `on` after it belongs to the expression around it.
- `!` stands only before an in-out argument, as in `sort(!xs)`. The checker refuses it anywhere else.
- `unsafe` is a prefix when a name, `(` or `!` follows it on its line, after a space.

```grammar
postfix1 = primary {postfix}
postfix = "." member [targs] [args]
          [braces]
        | args [braces]
        | braces
        | "[" index {"," index} "]"
        | "with" "(" list(set) ")"
        | "with" "[" list(pair) "]"
member  = name | Cap | int
index   = expr | (".." | "..=") bitor
args    = glued "(" list(arg) ")"
arg     = [name ":"] expr | ".." expr
set     = (name | int) ":"
          (expr | "(" list(set) ")")
pair    = expr ":"
          (expr | "(" list(set) ")")
braces  = "{" [bparams "=>"]
          (BLOCK | [statement
           {";" statement}]) "}"
bparams = name | lparams
```

- `braces` come after a name or a call, on its line.
- A block in braces is all on one line, or its `{` ends the line, after the parameters if it has any.

```
let r = parse(s)
  on bad(e) => log(e); 0
  orelse 1
let c = load(p) note "loading {p}"
let ok = 1 <= x <= 9 and not s is Off
let y = xs[2..].map(.age + 1)
let u = a with (b: (c: 1), d: 2)
let m = n with ["k": 1]
let z = retry(3) { fetch(url) }
let q = run("git", ..flags, dir: home)
let w = neutral<Int>()
```

```grammar
primary = int | float | string | raw
        | bytes | char | byte | template
        | "true" | "false"
        | word [targs]
        | "(" ")" | "(" expr ")"
        | "(" expr "," expr {"," expr}
          [","] ")"
        | "[" list(expr | ".." expr) "]"
        | "[" list(pair) "]" | "[" ":" "]"
        | lambda | dotfn | keypath | braces
        | if | match | for | while | loop
        | handle | supervise | par | race
        | select | either
        | "break" | "continue"
        | "return" [expr]
        | "exit" name ["(" expr ")"]
        | "become" expr
        | "comptime" braces
        | "shape" "<" type ">"
        | "..."
lambda  = (name | lparams) "=>" body
lparams = "(" list(lparam) ")"
lparam  = name [":" type] | pattern
        | ".." name [":" type]
dotfn   = "." member {postfix} and any
          operators after it
keypath = "." member {"." member}
```

- Type arguments after a name are followed at once by `(`, `.` or a block.
- What follows `become` is a call.
- `.age >= 18` is a function of one argument. Inside it, an operand that starts with a dot is that argument again: `.a and .b`. A path alone, `.address.city`, is also a key path. A member that is a number names an item of a tuple: `.0`, `.at.1`.
- `.find(42)` is also a call as data, for an operation `find`.
- No lambda is read in the guard of a `match` or in the operation of a `select`, except inside brackets.
- `...` stands for code that is left out.

```
let f = (a: Int, b: Int) => a + b
let g = ((a, b)) => a * b
let h = (..args) => run(..args)
let xs = [1, ..ys, 9]
let m = ["a": 1, "b": 2]
let p = address + .city
let crc = comptime { buildTable() }
```

## Constructs with a block

```grammar
if      = "if" expr "then" body
          ["else" (if | body)]
match   = "match" header
          BLOCK of {arm}
arm     = pattern ["if" expr] "=>" body
for     = "for" pattern "in" header BLOCK
while   = "while" header BLOCK
loop    = "loop" BLOCK
handle  = "handle" header
          BLOCK of {clause | done | on}
done    = "done" ["(" pattern ")"]
          "=>" body
supervise = "supervise" BLOCK
par     = "par" BLOCK
race    = "race" BLOCK
select  = "select" BLOCK of {sarm}
sarm    = [pattern "="] expr ["if" expr]
          "=>" body
either  = "either" BLOCK
          LINE "or" BLOCK
          {LINE "or" BLOCK}
```

- The `then` body on the lines below `if` is a `BLOCK`. After it, `else` stands at the column of the `if`.
- A line of `par` is a branch: `name = expr`, `pattern = expr` or an expression.
- `either` and `select` are names when no block follows them.

```
if n < 0 then "less" else "more"

match event
  Click(at) | Tap(at) if on => press(at)
  Key(code: c, ..) => typed(c)
  _ => ()

handle body()
  .yield(x) => x :: resume()
  done(v) => [v]
  on bad(_) => []

par
  u = fetchUser(id)
  o = fetchOrders(id)

select
  j = jobs.receive() orelse return
    => run(j)
  out.send(next) if ready => sent()

either
  "heads"
or
  "tails"
```

## Patterns

```grammar
pattern = alts ["as" name]
alts    = pcons {"|" pcons}
pcons   = pprim ["::" pcons]
pprim   = "_" | name
        | literal
        | literal ("..=" | "..") literal
        | {name "."} [Cap "."] Cap
          ["(" list(part) ")"]
        | "." name ["(" list(part) ")"]
        | "(" list(part) ")"
        | "[" list(part) "]"
part    = pattern
        | ".." [name]
        | name ":" pattern
        | name args ":" pattern
literal = ["-"] (int | float)
        | string | raw | bytes
        | char | byte
        | "true" | "false"
```

- A capitalized name is a case. A lower-case name binds the value.
- `(a, b)` is a tuple, `()` the unit value, and `(p)` is `p`. `(p,)` is refused. With a `name:` among its parts it is a record.
- `name args:` calls a pure function of the value: `(stripPrefix("x"): rest, ..)`.
- `.find(id)` matches a call as data.
- A string in a pattern has no insertion.

```
match value
  -1 | 0 => "small"
  'a'..='z' => "letter"
  log.Level.Info => "info"
  Node(l, _, Node(k, ..) as r) => "node"
  x :: (rest as r) => "list"
  [first, .., last] => "ends"
  (name: n, stripPrefix("x"): s, ..) => n
  .find(id) => "a call"
  _ => "other"
```
