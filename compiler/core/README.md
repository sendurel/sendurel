# sndl.core

`sndl.core` lowers the checked tree of
`sndl.check` to Sequent core: a tree with one
case for each form that is left once the sugar
is gone, and the types, the givens and the
exits the checker found written out. It also
prints core as text, the dump.

Core chooses no given, no overload and no order
of its own: the checker's answer is the only
answer. A form the checker leaves untyped is
`Unsupported`, with its reason.

A kept compiler builds it when the proper
compiler is bootstrapped, so it uses only what
that one compiles. `docs/internals/02-core.md` has
the design of core.

## The surface

```
var db = check.checkUnit(path, StopAll)
let u = core.lowerUnit(!db)
let text = core.dumpUnit(db, u,
  DumpOpts(only: "", pos: false))
```

- `lowerUnit(db)` lowers the unit's own
  modules. It gives a `CoreUnit`: a `CoreFile`
  for each file, and the reasons of what was
  not lowered, counted.
- `lowerModule(db, m)` lowers any module, such
  as one the unit imports. It asks the checker
  for that module's bodies.
- `dumpUnit(db, u, opts)` gives the dump.
  `only` keeps the declarations of one name;
  `pos` ends each line with its line and column.

The tool `tools/main.sndl` runs it:

```
main core [--fn <name>] [--pos] <path>
```

It prints the checker's messages, if any, to
the error stream, then the dump, then one line
of totals and the reasons of `Unsupported`. It
exits with 1 when the checker gave an error.

## The tree

Each group of forms is one data type, with a
case for each form: `Decl`, `ExprKind`,
`StmtKind`, `PatKind`. An expression is
`Expr(at, ty, kind)`: where it stands, its type
and its form.

A declaration is one of these:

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
DValue(entry, name, ty, mutable, value)
DTest(name, body, marks)
DMain(main, body)
DUnsupported(name, reason)
```

`marks` are the marks of a test, `skip` and
`failing`. A derived given is a `DGiven` too, in
a file whose name ends in `#derived`.

A file that declares `main` gets `DMain`: the
entry of the program, which calls `main` with
the arguments when it takes them.

### Locals

A local is `Local(name, kind, captured)`. Its
kind is one of `LParam`, `LLet`, `LSlot` (a
`var` or an in-out parameter), `LHidden` (a
given or a descriptor) and `LFunc`. A name means
one binding in its declaration: a second
binding of `x` is `x$2`. `captured` is true for
a read inside a lambda, a clause or a local
function that the binding stands outside of.

A read is `ELocal(local, moved)`. `moved` is
true where the checker's uniqueness pass found
that the read moves the value.

### Calls

A call is one form:

```
ECall(callee, args, exits, rest)
```

The callee is one of these:

- `FEntry(entry, name, tys)`: a function, a
  case, or a type the compiler supplies.
- `FGiven(given, goal, op, name)`: an
  operation of an interface, through the given
  the checker chose.
- `FValue(f)`: a function value.
- `FOp(op, name)`: an operation of an effect.

Each argument is `Arg(role, value)`, in the
order the values are worked out: as written,
then the rest list, the defaults, the givens,
the descriptors. The role says which parameter
it fills:

```
RParam(k)  RRecv  RSelf  RGiven(k)
RType(k)   RConst(k)  RRun
```

`RSelf` is the `self` that a clause passes to an
object it wraps, and `RConst(k)` the value of
the k-th `const` parameter. `RRun` is worked out
and not passed.

- The elements of a rest parameter make one
  list. A spread `..xs` is its list; parts are
  joined with `lcat`.
- A parameter left out is
  `EDefault(entry, name, k)`, or an empty list
  for a rest.
- A function with needs takes a hidden given
  `$g0`... for each need that is not an
  effect, then a descriptor `$type0`... for
  each type variable, then `$const0`... for
  each `const` parameter. A call passes them.
- `exits` names the exits a call can take, as
  the checker found them; `rest` says that the
  exits of a rest pass on.

A given is a value of its own:

```
GEntry(entry, name, args)
GHidden(name)
GSuper(from, text)
GBuilt(text, parts)
GMissing(text)
```

An operator on numbers, `Bool`, `Char` or
`Str` whose given is built in is a primitive,
`EPrim(op, args)`. Any other goes through its
given.

### Other forms

```
ELit  EStr  EUnit  EGlobal  EField
EPrim  ELogic  ENot  EIs  ETuple
EList  EMap  ERange  EUpdate  ELambda
EBlock  EIf  EMatch  ELoop  EWhile
EFor  EBreak  EContinue  EReturn
EExit  EBecome  EOn  EOrElse  EHandle
EResume  EProvide  EObject  EPar
ERace  ESelect  ESupervise
ERestart
EScope  EComptime  ECapture
EValue  EScratch  ECallForm  EOpForm
EDesc  EGiven  EDefault
EUnsupported
```

`r.value` of a `Captured` is
`EValue(r, exits, rest)`: the value of
`Done`, or the exit it holds taken again,
with the exits its type names. A key path is
the primitive `keypath`: its text, a function
that reads and one that writes.

Statements: `SExpr`, `SLet`, `SVar`,
`SAssign`, `SSetGlobal`, `SUse`, `SDefer`,
`SFunc`, `SUnsupported`. Patterns: `PWild`,
`PName`, `PLit`, `PStr`, `PRange`, `PCase`,
`PTuple`, `PList`, `PField`, `PRecord`,
`PCons`, `PAlt`, `PAs`, `PCall`, `PView`,
`PTest`, `PUnsupported`. `PCall` is a function
in a record pattern, `PView` a case of a view,
and `PTest` a literal of a type whose equality
is a given, as `Decimal`.

## What the lowering removes

- A statement function is `SFunc`.
- `x += e` assigns the operation: `x = x + e`.
- `p.total = v` is `p = p with (total: v)`;
  `xs[i] = v` stores through `IndexStore`.
- `x .= f(a)` reads `x` into a temporary that
  `.` names, and assigns the call.
- `a < b < c` puts each operand in a temporary
  and joins the comparisons with `and`.
- `.age >= 18` is a lambda of `$it`.
- A text with parts joins them with `strcat`
  and the `show` of each part.
- Clauses in a block are an object, `EObject`.
- A block in braces is a lambda.
- `&x` is `x`.
- `with X = p` with no block of its own
  provides `X` to the rest of the block.
- `name = e` branches of `par` are one `let`
  of the tuple of its results.
- `e note "text"` is `e`.
- `nameOf(x)` is the text `"x"`.
- A value declared with no expression is
  `DBuiltin`.

## The dump

The dump is Sendurel, with a word that starts with
`%` for what source cannot write:

```
fn f(b: Box): Box =
  let c = keep(%move(b))
  %move(c)
```

- `%move(x)`: a read that moves.
- `%exits(a, b)`: the exits of a call.
- `%given(G = g).op(...)`: a call through a
  given; `%type(T)`, a descriptor.
- `%default(f.#k)`: the default of a
  parameter.
- `%hidden`: a hidden parameter.
- `%super(g, G)`, `%built`, `%missing`: a given
  that another brings, one the compiler builds,
  one the checker did not find.
- `%obj`, `%par`, `%race`, `%select`, `%on`,
  `%orelse`, `%capture`, `%scratch`, `%seq`:
  forms with parts on the lines below.
- `%value(r)`: `r.value` of a `Captured`.
- `%callform`, `%opform`: a call and an
  operation as data.
- `%unsupported "reason"`: what was not
  lowered.

A long call puts each argument on its own line
below it, with its role: `#k:`, `$gk:`,
`$typek:`, `%recv:`.

## Tests

- `tests/lower.sndl`: test blocks on the tree,
  one for each group of forms.
- `tests/cases/`: small programs, each with its
  pinned dump (`.core`).
- `scripts/check-core.sh` lowers every unit of
  the corpus of `check-outcomes.sh`, prints the
  totals and the reasons of `Unsupported`, and
  compares the pinned dumps.
