# Core

Core is the upper level of the intermediate code. It is the checked program with the sugar removed, still in direct style. The compilation model names the two levels. This page describes core as the proper compiler builds it.

Core is a tree in memory: the data type of `compiler/core/src/core/core.sndl`, in the library `sndl.core`. It has no file format and no reader. It can be printed for a person to read: the print is a dump, for development.

- `sndl.core` makes core from the checked tree of `sndl.check`.
- What the checker found is the only answer. Core chooses no given, no overload and no order of its own. When the checked tree lacks something core needs, the checker records it; core does not work it out again.
- A form the checker leaves untyped becomes `Unsupported`, with its reason.
- The sequent form, the level below, is made from core. See The sequent form.

## The tree

Core has one data type for each group of forms, with a case for each form: `Decl` for a declaration, `ExprKind` for an expression, `StmtKind` for a statement and `PatKind` for a pattern. An expression, a statement and a pattern wrap their case:

```
Expr(at, ty, kind)
Stmt(at, kind)
Pat(at, ty, kind)
```

- `at` is where the form stands: an offset in its file.
- `ty` is the full type the checker found. `List<Int>` is `List<Int>`, not `List`.
- `kind` is the case.

A unit of core holds the declarations of each file of the unit, and counts what was not lowered, by its reason:

```
CoreUnit(files, unsupported)
CoreFile(file, path, decls)
```

**A local** where it is read is `ELocal(local, moved)`. The local is `Local(name, kind, captured)`:

```
LParam    a parameter
LLet      a let, or a name a
          pattern binds
LSlot     a var, or an in-out
          parameter
LHidden   a given or a descriptor
LFunc     a local function
```

- `captured` is true for a read inside a lambda, a clause or a local function that the binding stands outside of.
- `moved` is true where the uniqueness pass of the checker found that the read moves the value.

**A call** is one case, whatever it calls:

```
ECall(callee, args, exits, rest)
```

The callee is one of four:

```
FEntry(entry, name, tys)
FGiven(given, goal, op, name)
FValue(f)
FOp(op, name)
```

- `FEntry` is a declared function, a case, or a type the compiler supplies, by its entry in the checker's table, with the types put in for its type variables.
- `FGiven` is an operation of an interface, through the given the checker chose.
- `FValue` is a value of a function type.
- `FOp` is an operation of an effect, or of a provider value.

Each argument is `Arg(role, value)`, in the order the values are worked out: as written, then the rest list, the defaults, the givens and the descriptors. The role says what the argument is to the callee:

```
RParam(k)  the k-th parameter
RRecv      the receiver
RSelf      what the receiver sees as `self`
RGiven(k)  the k-th hidden given
RType(k)   the k-th descriptor
RConst(k)  the value of the k-th `const`
           parameter
RRun       worked out, not passed
```

`exits` names the exits the call can take, as the checker found them. `rest` says that the exits of a rest pass on.

**A given** is a value of its own:

```
GEntry(entry, name, args)
GHidden(name)
GSuper(from, text)
GBuilt(text, parts)
GMissing(text)
```

- `GEntry` is a given of the program or of a package. `args` are the givens it needs and a descriptor of each of its type variables.
- `GHidden` is a hidden parameter of the function.
- `GSuper` is a given that a hidden given brings: the interface's own need, by its text.
- `GBuilt` is a given the compiler builds: of a tuple, of unit.
- `GMissing` is a given the checker did not find.

## The dump

The tool of `sndl.core`, `compiler/core/tools/main.sndl`, prints the dump of a unit:

```
main core [--fn <name>] [--pos] <path>
```

- `--fn` keeps the declarations of one name. `--pos` ends each line with the line and column of what it shows.
- The checker's messages and a line of totals go to the error stream. The tool ends with 1 when the checker gave an error.

```
// src/half.sndl
fn half(n: Int): Int | odd: Int =
  if n % 2 != 0 then exit odd(n)
  n / 2
```

The dump, as the tool prints it:

```
// src/half.sndl
fn half(n: Int): Int %exits(odd) =
  if ((n % 2) != 0) then
    exit odd(n)
  else ()
  (n / 2)
```

The rules of the dump:

- It prints the tree, case for case. A reader sees what the lowering did: here the `if` got an `else ()`.
- A form that Sendurel source has is printed as source: `let`, `var`, `x = e`, `if`, `match`, `handle`, calls, operators and patterns.
- An operator is printed in parentheses, so the tree is plain. `++` joins two texts.
- A form that source cannot write is a word that starts with `%`.
- A form that holds a block puts its parts on the lines below it.
- A long call puts each argument on a line of its own, below `f(..)`, with its role: `#k:`, `$gk:`, `$typek:`, `%recv:`, `%run`.
- The dump is not read back. It is not a format, and it can change at any time.

The marked forms:

```
%move(x)        a read that moves
%exits(a, ..)   the exits of a function
                or a call; `..` a rest
%given(G = g)   the given g of goal G
%type(T)        a descriptor
%default(f.#k)  the default of
                parameter k
%hidden $g0: G  a hidden parameter
%show(e)        the text of a value
%op E.op        an operation of an
                effect
%super(g, G)    the given G that g
                brings; `G#2` is the
                second of its name
%built          a given the compiler
                builds
%missing        a given not found
%builtin        supplied by the compiler
%entry          the entry of a program
%set x =        a module var written
%obj T          an object
%delegate       what an object
                delegates to
%on, %orelse    a call and its clauses,
                below it
%par, %race     branches, below it
%select         arms, below it
%capture        the block of capture
%value(r)       r.value of a Captured
%scratch        the block of scratch
%walk g         the given a for walks
                its source with
%ord g          the Ord of a map's key
%braces         a block in braces
%match P        a pattern parameter
%keypath        a key path: its text,
                what reads, what writes
%callform       a call as data
%opform         an operation as a value
%unsupported    what was not lowered,
                with its reason
```

A form that does not fit on one line is its word with its parts below it: `%list`, `%tuple`, `%map`, `%range`, `%update`, `%field`, `%is`, `%not`, `%and`, `%or`, and the word of a primitive.

## Names are resolved

A name of the program means one binding in its declaration. In one declaration, two bindings with the same source name get two names: the first keeps the source name, the others get `$2`, `$3`.

```
// src/names.sndl
fn twice(n: Int): Int =
  let x = n
  let f = (x: Int) => x * 2
  f(x)
```

The dump:

```
fn twice(n: Int): Int =
  let x = n
  let f =
    (x$2: Int) =>
      (x$2 * 2)
  f(x)
```

- A declared thing is named by its entry in the checker's table: a function, a case, a given, a module value. The dump prints its name.
- A local carries its kind and whether it is captured, so no scope is needed to tell two bindings apart.
- Core finds the binding of each local by its own walk of the scopes of the checked tree.

## What the lowering removes

Each form on the left is gone from core. It becomes the form on the right.

| Source | Core |
| --- | --- |
| A statement function | `SFunc`, and a call of it |
| `x += e` | `x = x + e` |
| `p.total = v` | `p = p with (total: v)` |
| `xs[i] = v` | a store through the given of `IndexStore` |
| `x .= f(a)` | `x` read into a temporary that `.` names, and the call assigned |
| `a < b < c` | each operand in a temporary, and the comparisons joined by `and` |
| `.age >= 18` | a lambda of `$it` |
| `"n {x}"` | the parts joined, with the `show` of each insertion |
| Clauses in a block | `EObject` |
| A block in braces | a lambda marked `braces` |
| `&x` | `x` |
| `with X = p` with no block | `EProvide` over the rest of the block |
| `name = e` branches of `par` | one `let` of a tuple over `EPar` |
| `either` | an `EMatch` on `branchOf(n)` of `std/search` |
| `..xs` among the elements of a rest | the lists joined with `lcat` |
| `e note "text"` | `e` |
| `nameOf(x)` | the text `"x"` |
| An argument for a `Code<F>` | a call of the case `Quoted` of core: the function, its source, its `Site`, the tree as one text, and the values of the outside names |
| A parameter left out | `EDefault` |
| `callSite()` as a default left out | the `Site` of the call |
| A module value with no expression | `DBuiltin` |
| `Float.nan`, `Int.max` | a literal |
| `b'-'` | the whole number `45` |

- A place of a field or an index is written through its root. When the value is not a literal or a local, it is bound to a temporary first, so a call in it runs before the root is read.
- An index inside a place is read with the given of `Index` and written back with the given of `IndexStore`.
- A character literal holds the character itself: `'\n'` is one character.

```
// src/sugar.sndl
data P = (age: Int, n: Int)

fn f(p: P): Int =
  var q = p
  q.n += 1
  let ok = 0 < q.age < 99
  let name = "n {q.n}"
  q.n
```

The function in the dump:

```
fn f(p: P): Int =
  var q: P = p
  let $t1 = (q.n + 1)
  q = q with (n: $t1)
  let ok =
    let $t2 = 0
    let $t3 = q.age
    let $t4 = 99
    (($t2 < $t3) and ($t3 < $t4))
  let name = ("n " ++ %show(q.n))
  q.n
```

## Declarations

```
DFunc(entry, name, params, result,
      exits, rest, body)
DBuiltin(entry, name, params, result)
DExtern(entry, name, params, result)
DData(entry, name, cases, derives)
DRefine(entry, name, base, pred)
DCodata(entry, name, members)
DEffect(entry, name, ops)
DGiven(entry, name, head, params,
       clauses, value)
DValue(entry, name, ty, mutable,
       value)
DTest(name, body, marks)
DMain(main, body)
DUnsupported(name, reason)
```

- A function's parameters end with its hidden ones: a given for each need that is not an effect, then a descriptor for each type variable and the value of each `const` parameter. "What core carries" has them.
- `exits` are the function's exits, written or worked out by the checker. `rest` says that it passes on a rest.
- `DBuiltin` is a function or a module value that the compiler supplies, marked `@builtin` or written with no expression.
- `DRefine` holds the predicate of a refinement, over `it`.
- `DGiven` holds the clauses of a given, or the value it is.
- A derived given is a `DGiven` like any other, in a file of its own whose name ends in `#derived`. One whose derive did not work out is `DUnsupported`.
- `DValue` is a module value; `mutable` is true for a `var`.
- `DTest` keeps the marks `skip` and `failing`. The dump writes them before `test`.
- `DMain` is added to the file that declares `main`. It calls `main` with the arguments when `main` takes them.

The parts of a declaration:

```
Param(name, ty, kind, pat, dflt,
      goals)
CaseDecl(entry, name, fields)
MemberDecl(entry, name, params,
           result, default, hidden)
OpClause(op, name, params, body)
```

- A parameter written as a pattern has the pattern in `pat`. Its default is `dflt`. `goals` are the givens its default needs beyond the function's.
- A field of a case is a `Param` too, with its default.
- `hidden` holds the hidden parameters of a member's default.
- An `OpClause` is a clause of an object, a given or a handler: the operation's entry, its name, its parameters and its body.

## Statements

```
SExpr(value)
SLet(pat, value)
SVar(name, ty, value)
SAssign(name, value)
SSetGlobal(entry, name, value)
SUse(pat, value)
SDefer(body)
SFunc(name, params, result, body)
SUnsupported(reason)
```

- A block is the expression `EBlock(stmts)`. Its value is the value of its last statement.
- `SAssign` writes a slot only: a `var` or an in-out parameter. Every other place is written through its root.
- `SSetGlobal` writes a module `var`.

## Expressions

Values and names:

```
ELit(kind, text)
EStr(value)
EUnit
ELocal(local, moved)
EGlobal(entry, name, tys)
EGiven(given, text)
EDesc(text, name, parts)
EDefault(entry, name, param, givens)
```

- `ELit` holds a literal as written, of the kind `int`, `float`, `char`, `bytes` or `bool`. `EStr` is a text with no insertion.
- `EGlobal` is a module value, a function used as a value, or a case with no fields.
- `EDefault` is the default of a parameter a call leaves out. It reads the values the call gives the parameters before it.

Calls and data:

```
ECall(callee, args, exits, rest)
EField(recv, name)
EPrim(op, args)
ELogic(op, lhs, rhs)
ENot(value)
EIs(value, pat)
ETuple(items)
EList(items)
EMap(pairs, ord)
ERange(op, lo, hi)
EUpdate(value, fields)
```

- `EPrim` is an operation the compiler supplies: arithmetic and comparisons on numbers, `Bool`, `Char` and `Str`, `strcat`, `show`, `lcat`, `index`.
- `ELogic` is `and` or `or`: the second side runs only when it is needed.
- `EMap` keeps the `Ord` of its key. `ERange` keeps the operator as written, `..` or `..=`, and a missing end.

Functions and control:

```
ELambda(params, body, braces)
EBlock(stmts)
EIf(cond, yes, no)
EMatch(subject, arms)
ELoop(body)
EWhile(cond, body)
EFor(pat, source, walk, body)
EBreak
EContinue
EReturn(value)
EExit(name, value)
EBecome(call)
EOn(subject, clauses)
EOrElse(subject, fallback)
ECapture(body)
EValue(captured, exits, rest)
```

- `braces` marks a block in braces: a `return` inside it leaves the function around it.
- An arm is `Arm(pat, guard, body)`. A clause of `on` is `OnClause(name, pat, body)`.
- `EFor` has the given that walks its source. It has none when the source is a generator.
- `EValue` is `r.value` of a `Captured`: the value of `Done`, or the exit it holds, taken again, with the exits the checker found for it.

Effects, tasks and the rest:

```
EHandle(subject, ops, done, ons)
EResume(value)
EProvide(effect, provider, body)
EObject(clauses, delegates)
EPar(branches)
ERace(branches)
ESelect(arms)
ESupervise(body, onBug)
ERestart
EScope(name, body)
EComptime(body)
EScratch(body)
ECallForm(op, name, args)
EOpForm(op, name)
EUnsupported(reason)
```

- `EHandle` holds the handled block, a clause for each operation, `done`, and the `on` clauses.
- `EProvide` is `with E = p` over the code it covers.
- `ECallForm` is `.op(args)` where a `Call<E>` of core is expected: the call as data. `EOpForm` is `Db.op` where an `Op` is expected. A pattern of a mock, `.op(any)` where a `Pattern` or a `Match` of `std/test` is expected, is no form of its own: the checker writes it as a call of `Pattern` and `Match` with a lambda that matches the call.

`spawn`, `shield` and `timeout` are not forms. They are functions of core, called with a lambda.

## Patterns

```
PWild
PName(name)
PLit(kind, text)
PStr(value)
PRange(op, lo, hi)
PCase(entry, name, args)
PTuple(items)
PList(items, rest, after)
PField(name, pat)
PRecord(fields)
PCons(head, tail)
PAlt(alts)
PAs(name, pat)
PView(given, pat)
PTest(given, member, other,
      swapped, want)
PCall(name, call, pat)
PUnsupported(reason)
```

- `PCase` names a case by its entry, with a pattern for each field in order. It also matches the cases of a captured value: `Missing` matches the exit `missing`, and `Done` the result.
- `PList` has the items, then the rest. The last `after` items stand behind the rest.
- `PTest` is a literal of a type whose equality and order are givens, as `Decimal`: the pattern fits when `member` of the given, called with the value and the literal, answers `want`.
- `PView` is a case of a view: the given of `View` makes the value that the pattern is matched with.
- `PCall` is a function in a record pattern: the value is bound to the name, the call reads it, and the pattern is matched with what the call gives.

## Hidden names

The lowering makes names that the source cannot write, since they start with `$`.

```
$t1, $t2     temporaries
$it          the argument of a dot
             function
$g0, $g1     hidden givens
$type0       hidden descriptors
$const0      hidden values of `const`
             parameters
$p0, $p1     the parameters of a
             lambda that core makes
$entryArgs   the arguments of main
$entryDone   takes what main gave
```

- Core makes a lambda for a function used as a value when the function takes hidden arguments. The lambda passes them.
- A resolved name, as `x$2`, is not hidden: it is a name of the program that the resolution gave a second binding.

```
// src/main.sndl
fn main(args: List<Str>) =
  print(args.size)
```

The entry, in the dump:

```
%entry =
  $entryDone(main($entryArgs()))
```

## An example

The source:

```
// src/fo.sndl
fn f(n: Int): Int =
  let a = half(n) orelse 0
  let b = half(n)
    on odd(v) => v
  a + b
```

The dump of `f`, from `main core --fn f`:

```
fn f(n: Int): Int =
  let a =
    %orelse
      half(n) %exits(odd)
    orelse
      0
  let b =
    %on
      half(n) %exits(odd)
      on odd(v) =>
        v
  (a + b)
```

- `orelse` is a case with two parts, the call and the fallback. `on` is a case with the call and one clause.
- Each call names the exit it can take, `odd`.

## What core carries

Core carries four things a run cannot work out without types.

**A given is an argument.** A `needs` on a function becomes a hidden parameter, and a call passes the given the checker chose.

```
// src/g.sndl
fn same<T>(a: T, b: T): Bool
    needs Eq<T> =
  a == b

fn f(): Bool = same("a", "b")
```

The dump. A line wider than the page is wrapped here; the tool writes it on one line.

```
fn same(a: T, b: T,
    %hidden $g0: Eq<T>,
    %hidden $type0): Bool =
  %given(Eq<T> = $g0).eq(a, b)

fn f(): Bool =
  same("a", "b",
    $g0: %given(Eq<Str> = Eq<Str>),
    $type0: %type(Str))
```

- A function takes a hidden given, `$g0`, `$g1`, for each need that is not an effect.
- A `const` parameter of the function or the given is a hidden `$const0`, `$const1`. The name of the parameter in the source reads it.
- An operation of an interface is called through its given: `%given(Eq<T> = $g0).eq`. A given known at the call is an entry, so the call is direct.
- An operator on two values of a number type, `Bool`, `Char` or `Str`, whose given is built in, is a primitive.
- A comparison through a given uses the operation of `Ord` for it, `less`, `greater`, `atMost` or `atLeast`, so no operand is swapped. `!=` is `not` of `eq`.

**A copy for a set of types.** For a function or a given marked `@specialize`, the checked body is written again for each set of types a call names, before core is made: each type variable is replaced, each given is found again for the types, and a call of a marked function inside goes to its copy. The types of a call have no named given in them, since `Int by wrap` is an `Int` at run time. Its goals do, so the names are read from those, and the name of the copy has them. Core lowers the copy as a function with no type variable, in a file of its own beside the file of the function. So its operators on number types are primitives, and its calls through a given are direct. A `const` parameter is replaced by its value. A given that the call does not know, since its caller was passed it, stays a need of the copy.

- A module that calls a copy lowers it. Two modules that call the same copy lower the same file, and the program keeps one.
- A generic given that the body of a copy uses has a copy for its types too, when its own needs are known. It is a given with no needs, in a file of its own.
- A given that is marked itself has copies for calls from plain code too. Inside a copy, the mark is not needed.
- A copy of a function that shares its name with another one of its file has the type of its first parameter in its name.
- A copy is made only when every given in the body has an answer for the types. Otherwise the call goes to the function itself.
- The interpreter and the tools of the compiler's libraries make no copies.

**A type is a descriptor.** A function takes a hidden descriptor, `$type0`, `$type1`, for each type variable, after its givens. A call passes `%type(T)`. A case takes none. A descriptor of a type with parts holds the descriptors of its parts; inside a generic function, a type variable is the hidden parameter that holds it.

**A move is marked.** A read that moves a unique value is `ELocal` with `moved` true.

```
// src/mv.sndl
unique data Box = (n: Int)

fn keep(b: Box): Box = b

fn f(b: Box): Box =
  let c = keep(b)
  c
```

The dump of `f`:

```
fn f(b: Box): Box =
  let c = keep(%move(b))
  %move(c)
```

- The marks are those of the uniqueness pass of the checker, on the read it names.
- A value that moves into a kept lambda is not marked on the lambda.

**Exits are named.** A function lists its exits, written or worked out by the checker, and whether it passes on a rest. A call lists the exits it can take. No exit is searched for at run time: the sequent form passes a continuation for each.

## What is not lowered

- The forms the checker leaves untyped: core makes them `Unsupported`.
- `@when`: core lowers every declaration of a name, and the compiler keeps one for the build after the lowering. For the interpreter and compile time it keeps the one with no condition where there is one.
- A `comptime` block stays `EComptime`, wherever it stands; the form makes it a unit the compiler runs.
- The effects a function needs: its hidden givens are there, its effects are not listed.
- `unique` and `resource` on a data type.
- The last use of a value: the pass `counts` of the sequent form finds it.
