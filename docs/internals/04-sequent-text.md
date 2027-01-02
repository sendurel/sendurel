# The text of the sequent form

- The sequent form has three forms with the same content. The form in memory is what a machine runs and what passes transform. A binary form is what the build keeps in its cache, and what a published package may hold. A text form is for people and for tests.
- The text form is specified first. The binary form is built for the cache of the build, and a published package may hold it in a later version; the Compilation model has its layout.
- The text form is flat: one instruction per line, labels, and named values. A function's header lists its continuation parameters. A conditional jump has two targets and no fall-through, written `br $s2, L2, L3`. A `match` is a `switch`. A source position stands at the end of a line.

**Everything else on this page is a proposal.** It is version 2 of the text, as the proper compiler writes and reads it: `compiler/form/src/form/write.sndl` writes it and `read.sndl` reads it back to an equal tree. The sequent form has the decisions behind it.

## In one example

```
// src/half.sndl
fn half(n: Int): Int | odd: Int =
  if n % 2 != 0 then exit odd(n)
  n / 2
```

The tool of `sndl.form` prints, with `main lower --no-pos`:

```
sndl sequent text 2
module "src/half.sndl" "" ""

sym @I64 data "I64" in "std/core" "core"
sym @half fn "half"
sym @Bool data "Bool" in "std/core" "core"

fn half(n: I64) done(I64) odd(I64):
  join j1
  $s1: I64 = rem.i64 n, 2
  $s2: Bool = ne.i64 $s1, 0
  br $s2, L2, L3
j1(drop):
  $s3: I64 = div.i64 n, 2
  jump done($s3)
L2:
  exit odd(n)
L3:
  jump j1
```

- The table of names lists each declared thing the module names: here the types `I64` and `Bool` of core, and the function `half` itself.
- The header binds the parameter `n` and the covariable `done`, where the result goes, with its type. `odd(I64)` is the function's exit and the type of its value.
- `$s1: I64 = rem.i64 n, 2` binds a value of type `I64` for the rest. `.i64` is the class the operation works at.
- `join j1` binds `j1` with `mu` here. The label `j1` below is its consumer: `drop` throws the value away and goes on.
- `br` jumps to the block `L2` when `$s2` is true, else to `L3`.
- `exit odd(n)` gives `n` to the continuation the caller passed for `odd`. `jump done(...)` gives a value to `done`.

Each line stands for one node of the tree and its parts. The rest of this page gives the rules. On this page a line wider than the page is wrapped and indented; the tool writes it on one line.

## The file

A file holds one module, from one source file. The first line is the header, with the version of the text. The second names the source file, the package and the module.

```
sndl sequent text 2
module "src/half.sndl" "" ""
```

- The header is a line of its own, not a comment. A reader refuses a file without it, or with another version.
- The package and the module are the checker's: `"std/core" "core"` for core, `"" ""` for a program's own.
- Then come the table of names, the declarations of types and the units, each at the left margin. A blank line separates them.
- A line that starts with `//` is a comment.
- Indentation is two spaces a level, and it carries meaning: see "Units and blocks".
- Every position in the file refers to the source file of the `module` line.

The ending of a text file of the form is `.sndft`, and of a binary one `.sndf`.

## The table of names

A module names every declared thing it uses in a table, one `sym` line each: a function, a case, a given, a module value, a type, an effect, an operation, a member.

```
sym @half fn "half"
sym @I64 data "I64" in "std/core" "core"
sym @Some case "Some" on "Option"
    in "std/core" "core"
sym @ask op "ask" on "Ask"
```

- After `sym` comes the short name of the entry, then its kind, then its name.
- `on` names the type that tells two entries of one name apart: the type of a case, the codata type of a member, the effect of an operation.
- `in` names its package and module, when they are not the file's own.
- The kinds are `fn`, `case`, `given`, `value`, `data`, `codata`, `effect`, `op`, `member` and `extern`.
- The short name is the name, when no other entry of the table has it. Else it is the type it is on and the name, `` `P.P` ``, and `$2`, `$3` after a name already taken.
- A given's name is its head: `` sym @`Eq<P>` given "Eq<P>" ``.

An atom names an entry by its short name after `@`: `@half(n)`, `` @`Show<Money>`.show(m) ``. Modules are linked by the package, module, type and name of each entry.

## Lexical rules

**Names.** A name is a letter, `_` or `$`, then letters, digits, `_` and `$`.

```
n  total  $s4  $ty2  $v12  j3  P6
```

A name that is not of that form, or that is a word of the text, is written in backquotes. A backquote or a backslash inside is escaped with a backslash.

```
`take`   `drop`   `P.P`   `here#0`
```

- Hidden names start with `$`. They are written as they are, since `$` is a letter of a name here.
- The words of the text are listed under "Grammar". Every operation word is one, so a function named `take` is written `` `take` ``.
- After a dot, as a member, as a label and as an exit name, a word needs no backquotes: `c.next()`, `exit odd`.

**Literals.**

```
42  -7          a whole number
1.5  2.0e-3     a float
"a\n"           Str
'a'             Char
true  false     Bool
()              unit
none            no value
```

- A string has the escapes `\n`, `\r`, `\t`, `\"`, `\\` and `\u{hex}`. A character has those and `\'`.
- A literal whose text is not in one of these spellings is written as its kind and its text: `int"0x1F"`. The text is kept exactly, so it reads back the same.

**Units by number.** `#3` names a nested unit: a lambda, an object, a clause or a local function. See "Units and blocks".

## Types and classes

A line that binds a value writes its type. So do a parameter, a label's parameter and the result of a unit.

```
$s1: I64 = rem.i64 n, 2
$s2: Counter = @counter(0)
fn area(s: Shape [ptr]) done(F64):
```

- A class follows the type in brackets only where the type does not give it. `Shape` is a data type of the program, so its class is written; `I64` gives `i64`.
- The classes:

```
i8 i16 i32 i64   whole numbers, signed
u8 u16 u32 u64   whole numbers
f32 f64          floats
ptr              a counted pointer
(i64, i64)       a pair of two words
(f64, f64, f64)  three or four numbers
word             a word
unit             unit
```

- An operation names the class it works at after a dot: `add.i64`, `mul.f64`, `eq.i64`, `conv.i32`, `wrap.u8`, `read.u8`.
- A type is written as in Sendurel, with the short names of the table: `List<I64>`, `Seq<List<T> => T>`, `(I64, Str)`, `!List<I64>` for an in-out parameter, `&T` for a borrow.
- A function type is in braces when it has exits: `{(I64) -> () | ..}`.
- `_` is a type the lowering does not know.

## Positions

The text with positions ends each line with the position of its source, after two spaces.

```
fn half(n: I64) done(I64) odd(I64):  @1:4
  join j1  @2:3
  $s1: I64 = rem.i64 n, 2  @2:6
```

- `@2:6` is line 2, column 6 of the source.
- A line has one position. A label line has none.
- `main lower --no-pos` leaves out every position. A reader takes such a text too, and its lines get no position. The examples on this page are printed that way.

## Units and blocks

**A unit** is a function, a lambda, an object, a clause, a test, a module value or a given. A unit at the top is written at the left margin. A nested unit is written right after the line that makes it, at that line's indentation, with its number after its kind.

```
fn total(xs: List<I64>) done(I64) ..:
  sum: I64 = slot 0
  $s1: (I64) -> () = #1
  lam #1 (x: I64) r2(()) holds sum:
    $s3: I64 = load sum
    $s4: I64 = add.i64 $s3, x
    store sum, $s4
    jump r2
  drop @walk(xs, $s1), ..
```

- A unit's header ends with `:`. Its lines are indented two spaces more. Its labels stand at the indentation of its header.
- `holds` lists what a nested unit holds of the unit around it: a value, a slot or a label. Here the lambda holds the slot `sum`, and its `store` changes the variable of `total`.
- In the tree units are flat: each has its number and the number of the unit around it. A top unit takes the first free number when it is read.

The headers of the kinds of unit:

```
fn half(n: I64) done(I64) odd(I64):
fn #4 ev(k: I64) done(Bool) holds od:
lam #1 (x: I64) r2(()) holds sum:
obj #1 Counter holds n:
clause #2 .next(self: Counter)
    k2(I64) holds n:
test "c" k1(I64):
global base done(I64):
given `Show<Money>`() Show<Money>:
```

- After the parameters comes the unit's own continuation with its type, `done(I64)`, then its exits, then `..` when it passes on a rest.
- An object and a given have no continuation of their own: their clauses are their units.
- Words before the kind are marks: `@entry` on the entry of a program, `@derived` on a derived given, `@inline` and `@noinline` on a function that carries them, `@var` on a module `var`, `@skip` and `@failing` on a test.
- `fun ev: (I64) -> Bool = #4` binds a local function for the rest of the unit.

**A block** is a statement that is a part: a branch of `br`, an arm of `switch`, a target of a jump. It has a label, `L2`, and it is written after the lines that use it, with its label at the unit's indentation. Block 0 is the entry and has no label line.

**A join label** is the consumer of a `mu` covariable. It has the name of the covariable.

```
  join j1
  ...
j1(drop):
  $s3: I64 = div.i64 n, 2
  jump done($s3)
```

- `join j1` is the line where the `mu` binds `j1`. The lines below it are the statement of the `mu`.
- The label `j1` holds the consumer the `mu` is cut against. Its parameter binds the value: a name with its type, `j1($s1: I64):`, `let` before a name the program wrote, or `drop`.

The lowering names its labels by what they are. The names carry no meaning for a reader:

```
L2   a block
j1   a join
F4   the next arm of a switch
C3   an exit made a captured value
P5   a pad
c2   the next round of a loop or for
r2   the continuation of a lambda
k1   the continuation of a test or a
     clause
```

The body of a `loop` or a `for` is the next block: the `loop` or `for` line ends its block, and no label line is written for the body. A jump to its label is the next round.

## Labels with several parameters

A label may take more than one value, and a loop or a `for` may carry values from one round to the next. The lowering makes neither; the pass `slots` makes both. From a case of the tests of `sndl.form`, written by hand:

```
fn downCarried(n: Int) done(Int):
  join j2
  loop c3($p1: Int = n, $p2: Int = 0)
  $s4: Bool = eq.i64 $p1, 0
  br $s4, j2((), $p2), L5
L5:
  $s6: Int = sub.i64 $p1, 1
  $s7: Int = add.i64 $p2, 1
  jump c3($s6, $s7)
j2(drop, $p3: Int):
  jump done($p3)
```

- `j2(drop, $p3: Int):` is a label with two parameters. `jump j2(a, b)` gives it two values. A branch names it the same way: `j2((), $p2)`.
- `loop c3($p1: Int = n, $p2: Int = 0)` names the carried values with their first values. `jump c3(a, b)` starts the next round.
- A `for` carries values in the same way, after its label: `for c3($p1: Int = 0) x: Int in xs -> [j2]`. Its end gives its consumer unit and the last values.
- The values of a jump are atoms.

## From the tree to lines

The form in memory is a tree. These rules say which line stands for which node. The reader rebuilds the tree by them.

A value meets a consumer on one line:

```
jump k(v)        <v | k>
jump k           <() | k>
jump ..(v)       <v | the rest>
exit e(v)        <v | exit e>
exit e           <() | exit e>
t: T = v         <v | bind t. rest>
let x: T = v     <v | bind let x. rest>
drop v           <v | bind drop. rest>
br v, L1, L2     <v | cond(L1, L2)>
switch v         <v | case { arms }>
fail "m" v       <v | fail "m">
```

- `exit` stands for a jump to an exit of the unit, `jump` for any other label.
- A line has one call at most. A value that a call needs is bound on a line of its own first.
- A jump and a branch give atoms only. A computation is bound to a value first.
- A statement that holds "the rest" is a line, and the rest is the lines below it: `slot`, `store`, `write`, `join`, `fun`, `hold`, `release`, `put`, `use`, `defer`, `close`, `cleanup`, `abort`, `with`, `supervise`, `taskscope`, and a bind.

## Calls and exits

A call is written as in Sendurel, and the continuations of its exits come after it:

```
$s6: I64 = @half(n), neg C3, odd C4
$s9: I64 = @half(n), neg neg, odd j6
drop f(x), ..
call @asked() done k1
```

- A call has an entry for each exit its callee lists, in the callee's order: the exit's name, then the label it goes to. `neg neg` passes the unit's own exit `neg`.
- `..` forwards the unit's rest. `.. P5` sends every exit not listed to the pad `P5`.
- `* j2` is the catch-all of a rest: every other exit goes to `j2` as a captured value.
- `bug P1` and `cancel P2` name the two hidden continuations. They are written only where they are pads. Elsewhere every call forwards them without a word.
- A call whose result goes straight to a covariable is written `call ... done k`, and its exits follow `k`.
- A function is called by its entry, `@half(n)`; a value of a function type by its name, `f(x)`; a member or an operation of a given after a dot, `c.next()`, `$g0.eq(a, b)`.
- Hidden arguments are named: `$g0:` for a given, `$type0:` for a descriptor. An argument the source left to its default is worked out before the call by the unit of the default, `` @`here#0`() ``.

An exit that a catch-all takes, `orelse` or `capture`, goes to a block that makes it a captured value first:

```
C3($v2: _ [word]):
  $c3: _ [word] = captured "neg" $v2
  jump j2($c3)
```

## Cleanup

Inside a `use` or a `defer`, every continuation that leaves is a pad, bound with `join` before the line:

```
  $s1: File = @open(p)
  join P1
  join P2
  use f: File = $s1, bug P1, cancel P2
  ...
  drop f.write("x"), io P5
  cleanup $c4, ()
  close f, ()
  jump done
P1($v2: Bug [ptr]):
  close f, bug $v2
  jump bug($v2)
...
P5($v8: _ [word]):
  cleanup $c4, $v8
  close f, $v8
  exit io($v8)
```

Trimmed where marked: the `defer` and its pads. "The sequent form" has the whole function.

- The `use` line binds the resource and names the pads of `bug`, `cancel` and the rest. They are in force for the rest of the path, for a bug that does not come from a call. `defer bug P3, cancel P4` does the same for a `defer`.
- The normal way out runs the cleanups on its path, innermost first, before its jump.
- `close f, v` closes `f`, unless `v` is `f` itself, the value that leaves. `close f, bug v` attaches a bug of the close to the bug `v`.
- The block of a `defer` is a lambda bound once before its pads, `$c4: () -> () = #6`. `cleanup $c4, v` calls it, and the pad goes on where the call returns. `cleanup $c4, bug v` attaches a bug of it to `v`.
- `abort g, v` drops a generator that a `for` left, so its cleanups run. `abort g, bug v` is the pad of `bug`.

`supervise bug j5` sends every bug of the rest of the path to the label `j5`.

## Extents

A statement that wraps a statement covers its rest. In the text its extent is not marked by a closing line. It is the rest of the path: the lines below it, and the blocks they name, down to each jump. A jump to a covariable bound outside it leaves it.

Since exits are passed at the call and cleanup is substituted, few extents are left:

- `with`, a provider: an operation looks it up in the context.
- `for` over a generator, a prompt: a `yield` is captured up to it.
- `taskscope`, which waits for its tasks and cancels them.
- The `use`, `defer` and `supervise` lines, which bind `bug`, `cancel` and the rest for the code after them. Nothing walks them; a jump that leaves them goes to a pad.

A handler is no extent in the text: its block is a unit of its own. See "Handlers".

## Slots and places

A `var` is a slot. Three lines make, read and write it:

```
  n: I64 = slot start
  $s3: I64 = load n
  $s4: I64 = add.i64 $s3, 1
  store n, $s4
```

- Every read of a slot is a `load` where it stands.
- A parameter or a `let` that the function assigns is a slot too.
- A module `var` is written by the operation `set`, not a slot.

An argument may lend a slot to an in-out parameter:

```
  $s4: I64 = @pop(place t), empty C3
```

- `place t` lends the slot of `t`. A place may have a path of fields and indexes of any depth: `place s.rows[$s3].cells`. An index is an atom.
- In the callee, an in-out parameter is the lent slot, written `xs: !List<I64>`. Its body loads and stores it; nothing is written back.

## Counts

Six lines hold, release and test the holders of a value. The lowering writes none. The pass `counts`, in `sndl.passes`, places all but `only`, which nothing writes yet. From a case of the tests of `sndl.form`, written by hand: `xs = xs + [x]` on an in-out list.

```
fn grow(xs: !List<Int>, x: Int)
    done(()):
  $s1: List<Int> = take xs
  $s2: Bool = only $s1
  br $s2, L3, L4
L3:
  $s5: List<Int> = @pushInPlace($s1, x)
  put xs, $s5
  jump done
L4:
  hold $s1
  $s6: List<Int> = @pushCopy($s1, x)
  release $s1
  release $s1
  put xs, $s6
  jump done
```

- `take xs` reads the value out of a slot or a place and leaves it empty. A value with no count, such as a number, stays in a place. `put xs, v` fills it again.
- `takefield p.kids` reads a field out of a record that the frame holds, and leaves the field empty when no other holder sees it. `update p.kids, v` fills it again.
- `only v` is true when the value has one holder.
- `hold v` adds a holder, and `release v` takes one away. The last one frees the value.

The memory of the machine level has two lines too, which nothing writes yet: `read.u8 p, k` reads a value of a class at an address and an offset, and `write.u8 p, k, v` writes one.

## Switches

A `switch` tests the constructor of one value. It has an arm for each constructor it tests, and a last arm, `_` or a name, for every other value:

```
  switch s
  | Circle(r: F64) => L2
  | Rect(w: F64, h: F64) => L3
  | _ => F4
```

- The parts of an arm are names with their types, or `_`. A part that is a pattern is a value of its own, and a switch on it.
- A literal is an arm too: `| 0 => L2`. Alternatives that are literals, `6 | 7`, are an arm each, which go to one join label.
- An arm names a block, or a label with the values it takes.
- The arms of a `match` that test the constructor of the value, one after another, are one switch. The machine tries its arms in order.
- An arm that can fail after its constructor fits, by a part that is a pattern or by a guard, ends its switch. Its failure, and the last arm, jump to a join label, `F2`, that holds the arms after it.
- A guard is `br.guard v, L4, F2`. Its false side jumps to the arms after it.
- When no arm fits, a visible line raises the bug, with `{}` for the value:

```
F4(drop):
  fail "no case of the match fits {}" s
```

**A case built by its fields** is the line `make`, with the case and the values of its fields: `` $s9: P [(i64, i64)] = make `P.P` 1, 2 ``. It runs no program code. `update p.y, 0` gives a copy of `p` with the field `y` changed.

## Operations

The operations the compiler or the runtime supplies are a word, an optional text, and atoms:

```
$s3: Str = show $s2
$s4: Str = strcat $s3, "c"
$s2: List<Str> = list "" "a"
$s1: (I64, Str) = tuple a, "a"
$ty7: _ [ptr] = type @List, $ty6
```

- A leading string literal of an operation is its text. A writer puts `""` before a first atom that is a string, as in `list "" "a"`.
- The words: `list`, `map`, `tuple`, `strcat`, `range`, `len`, `index`, `slice`, `type`, `super`, `given`, `new`, `default`, `refine`, `captured`, `handle`, `show`, `template`, `assert`, `coerce`, `par`, `race`, `task`, `arm`, `pow`, `cons`, `lcat`, `push`, `format`, `set`, `provider`, `missing`, `arith`, `const`, `callform`, `withself`, `keypath`, `probe`, `twin`, `scoped` and `own`.
- `type` makes the descriptor of a type, from its entry and the descriptors of its arguments.
- `keypath` makes a key path: its text, a function that reads the part and one that gives the value with the part replaced.
- `own` gives the list at a place, and makes it unshared there first: `$s1: List<I64> = own place xs`. A slice of it that stores changes the list of `xs` alone.
- `withself` gives an object whose clauses see another `self`, as `inner.f(self: self)` asks: `$s4: Greeter = withself inner, self`. A call of the result calls the object's own clause, and the clauses that name `self` get the second atom.
- `probe` does the part of a change that can end in a bug, before the change: `drop probe "slice" $s1, 0, n` checks the bounds, `"text"` and `"bytes"` check those of `x[a..]`, `"item"` one index, `"map"` and `"set"` compare the key, and `drop probe "value" @limit` makes a module value. The passes `counts` and `early` write it, and it gives nothing.
- `twin` names two places, a variable and the copy of its value that the next call works on: `drop twin place v, place $b4.`0`.$box`. A record of two to four numbers goes into such a tuple for a function value or generic code. When a block waits in the call, the variable gets the value of the copy, and when the block goes on, the copy gets that of the variable. With the text `"part"` the first place is a field on a path of the variable. It gives nothing.
- `scoped` gives a function with the handlers of a place, for a function whose type leaves its effects open (`needs ..E`). Its second atom says when: `scoped f, 0` before the call of an operation that `f` is an argument of, with the handlers in force there; `drop scoped f, 3` when that call is over; `scoped f, 1` in a clause of a `handle`, before the block of the handle can go on; and `scoped f, 2` for an object that keeps `f`.
- `const` gives the value a `comptime` block gave. Its text holds the value, each part a letter and its parts: `const "L3;i1;i4;i9;"` is the list `[1, 4, 9]`. `compiler/eval/src/eval/ctconst.sndl` has the letters. In a native build the text says how the value lies in memory, and `ctnative.sndl` beside it has those letters.

A `comptime` block is a unit of kind `global` of its own, marked `@comptime`, with a symbol of its own, `comptime#<file>#<n>`, and is read where it stood. Its one exit, `$comptime`, takes an exit that leaves the block. The compiler runs the unit before the program, and its blocks become one `const` line. The constant of a refinement, as `Port(80)`, is such a unit too, marked `@check` beside it:

```
  $c: List<I64> = const "L2;i1;i4;"
  jump done($c)
```

The check of a template literal is such a unit as well, marked `@template:<name>` with the name of the template function. It holds the call of the check with the fixed parts, and gives nothing.

## Select

A `select` is one line that waits, then a branch on the number of the arm:

```
$a: _ [ptr] = arm "receive" ch
$s: _ [ptr] = task "select" $a, $b
```

- `arm` makes the operation of an arm. Its text is `receive`, `send`, `sleep` or `wait`, and its atoms are the operands. An arm whose guard is false is `none`.
- `task "select"` gives a tuple: the number of the arm, whether its channel was closed, and the value of its operation.

## Handlers

The handled block and each clause are units. One line starts the handler:

```
  $s7: I64 = handle "tail ::Ask.ask"
      $s1, $s4, ..
```

- The text of the line is the mode, `tail`, `co`, `multi` or `for`, then the key of each operation that a clause handles, in the order of the units, then `done` when a `done` clause follows, and `on:x` for each `on` clause of the exit `x`.
- `tail` says that each clause always ends with its one `resume`, and leaves in no other way, so it can run as a call. A clause that can leave by an exit or a `return`, or that has a `defer` or a `use` to run after its `resume`, makes the handle `co`. `multi` says that a clause may resume more than once or keeps `resume`.
- `last:0` in a `co` handle names a clause, by its place among the operations, that does nothing after its `resume`: `"co ::Ask.ask last:0"`. It may also end without one. Native code ends such a clause before the block goes on.
- The word `lent` follows `tail` or `co` when a clause may use a variable that the block has in-out: `"tail lent ::Ask.ask"`. Native code then keeps what the addresses of the block point into while the block waits.
- A `for` whose body may use a variable that its generator has in-out is a handler too, with the mode `for`: `"for std/core:core:Yield.yield"`. Its atoms are the generator and the body. The end of the body goes on with the generator, and no `resume` is called. Native code treats it as `lent`.
- The atoms are the units: the block, a clause per operation, then `done` and the `on` clauses.
- A clause is a lambda that takes `resume` first, then the operation's parameters: `lam #3 (resume: _ [ptr]) r5(I64):`.
- `resume(20)` is an ordinary call of that parameter.
- The exits after the line are those of the block that no `on` clause takes.

A generator under `for` is the `for` line with a lambda as its source, and pads:

```
  for c4 let x: I64 in $s1 -> [j3],
      bug P1, cancel P2, .. P5
```

## Declarations

A data type, a codata type and an effect are declared with their class, and their cases or operations below:

```
data Shape [ptr]:
  | Circle(r: F64)
  | Rect(w: F64, h: F64)

unique codata Counter [ptr]:
  | .next(): I64

effect Ask [ptr]:
  | .ask(): I64
```

- Words before the kind are its marks: `unique`, `resource`.
- Type variables follow the name: `data Box<T> [ptr]:`.
- A case of a type with numbers has its number after it: `| Up = 1`.

The other declarations are units:

```
@entry fn $entry() done(()):
given `Show<Money>`() Show<Money>:
  clause #1 .show(m: Money [i64])
      k1(Str):
@derived given `Eq<P>`() _ [ptr]:
global base done(I64):
fn `here#0`() done(Site [ptr]):
```

- The entry of a program calls `main`, with `$entryArgs()` when `main` takes the arguments, and gives its result to `$entryDone`.
- A given with clauses has a clause unit for each operation. Its parameters are its needs.
- A derived given has no clauses: the machine answers it from the structure of the value.
- A module value is a `global` unit, run on its first read.
- The default of parameter k of `f` is the unit `` `f#k` ``. Its parameters are the parameters before k and the hidden ones.

## Grammar

A sketch in the notation of the grammar page: `?` optional, `*` any number, `+` one or more, quotes for words. A line ends at the end of a text line.

```
file   = "sndl sequent text 2"
         "module" str str str
         sym* decl* unit*
sym    = "sym" "@" name skind str
         ("on" str)? ("in" str str)?
skind  = "fn" | "case" | "given"
       | "value" | "data" | "codata"
       | "effect" | "op" | "member"
       | "extern"
decl   = mod* dkind name tvars?
         cls ":"
         ("|" case)*
dkind  = "data" | "codata" | "effect"
case   = name ("(" fields ")")?
         ("=" num)?
       | "." name "(" fields? ")"
         (":" type)?
```

Units and labels:

```
unit   = mod* head holds? ":"
         line* (label ":" line*)*
head   = "fn" ("#" num)? name params
           cont
       | "lam" "#" num params cont
       | "mu" "#" num cont
       | "obj" "#" num type cls?
       | "clause" "#" num "." name
           params cont
       | "test" str cont
       | "global" name cont
       | "given" name params
           type cls?
cont   = name "(" type cls? ")"
         (name ("(" type cls? ")")?)*
         ".."?
params = "(" (param ("," param)*)? ")"
param  = name ":" "!"? type cls?
holds  = "holds" name ("," name)*
label  = name ("(" bparam
           ("," bparam)* ")")?
bparam = "drop" | "let"? var
var    = name ":" type cls?
cls    = "[" class "]"
```

Lines:

```
line = var "=" val ("," exits)?
     | "let" var "=" val
         ("," exits)?
     | "drop" val ("," exits)?
     | var "=" "slot" atom
     | "store" name "," atom
     | "write." class atom ","
         atom "," atom
     | "join" name
     | "fun" var "=" "#" num
     | ("hold" | "release") atom
     | "put" place "," atom
     | "use" var "=" atom
         ("," pads)?
     | "defer" pads
     | ("close" | "cleanup"
       | "abort") atom ","
         "bug"? atom
     | "with" name "=" atom
     | "supervise" "bug" name
     | "taskscope" var
     | "unsupported" str
     | end
end  = ("jump" | "exit") name
         ("(" atoms ")")?
     | "call" val "done" name
         ("," exits)?
     | "br" tag? atom ","
         target "," target
     | "switch" tag? atom arm*
     | "fail" str atom?
     | "loop" name ("(" carry ")")?
     | "for" name ("(" carry ")")?
         bparam "in" atom
         "->" "[" name "]"
         ("," exits)?
     | "become" atom ("." name)?
         "(" args? ")" "done" name
```

Values, exits and the rest:

```
val   = atom
      | aword "." class atoms
      | ("conv" | "wrap") "." class
          atom
      | "read." class atom "," atom
      | "load" name
      | "take" place
      | "only" atom
      | "make" name atoms?
      | atom "." name
      | "update" atom "." name ","
          atom
      | atom "(" args? ")"
      | atom "." name "(" args? ")"
      | oword str? atoms?
atom  = name | "@" name | literal
      | "#" num | "place" place
place = name ("." name
        | "[" atom "]")*
args  = arg ("," arg)*
arg   = atom | name ":" atom
exits = exit ("," exit)*
exit  = name name | "*" name
      | "bug" name | "cancel" name
      | ".." name?
pads  = pad ("," pad)*
pad   = ("bug" | "cancel" | "..")
          name
arm   = "|" apat "=>" target
apat  = name ("(" part
          ("," part)* ")")?
      | literal | "_" | var
part  = "_" | var
target = name ("(" atoms ")")?
carry = bparam "=" atom
        ("," bparam "=" atom)*
tag   = "." name
```

`aword` is an operation of arithmetic or a comparison, and `oword` an operation word of "Operations". The arithmetic and the comparisons:

```
add sub mul div rem neg
addw subw mulw
band bor bxor shl shr bnot not
eq ne lt le gt ge
```

`addw` is `+%`, `bor` is the bitwise or.

The words of the text, which a value's name must put in backquotes:

```
sndl module sym in on data codata
effect fn lam mu obj clause test
global given holds join jump exit
call done br switch fail loop for
become slot load store take put
takefield only hold release make
update use
defer close cleanup abort with
supervise taskscope unsupported
fun let drop place bug cancel none
true false conv read write wrap
```

and every operation word.

**`done` in three places.** The continuation a unit returns to is `done`, written bare: in a header, `fn half(n: I64) done(I64)`, after `jump`, and after the word `done` in a `call` or a `become` line, so `become @run($s3) done done` names the word, then the continuation. A name of the program spelled `done` is a value and is written in backquotes, as every name that is a word. Covariables and values never stand in the same place, so the reader takes a bare `done` as the continuation.
