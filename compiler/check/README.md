# sndl.check

`sndl.check` is the checker of the proper
compiler. It reads the typed tree of
`sndl.syntax`, works out what each name means and
the type of each expression, and gives the
messages of the rules and a checked tree.

A kept compiler builds it when the proper compiler
is bootstrapped, so it uses only what that one
compiles.

## The surface

One call checks a unit: a file, a folder or a
package.

```
// src/app/main.sndl
import std/fs
import std/fs { Fs }
import sndl/check
import sndl/check { Stop }

fn main() =
  with Fs = fs.hostFs
  let db = check.checkUnit("std/json",
    StopAll)
  for d in check.ownMessages(db)
    printError(check.renderDiag(db, d))
```

```
pub fn checkUnit(
    target: Str, stop: Stop,
    allow: List<Str> = [],
    os: Str = "Linux",
    known: Map<Str, Known> = [:],
    std: Str = "",
    more: List<Str> = [],
    run: TestRun = TestRun(),
    arch: Str = "X64",
    given: Map<Str, Str> = [:],
    core: List<SurfaceFile> = []): Db
    needs Fs
```

- `checkUnit` loads the unit and asks the table
  for what the stop needs. It gives the table, a
  `Db`.
- `Stop` says how far it goes: `StopDecls`,
  `StopBodies`, `StopExits` or `StopAll`.
- `allow` has the ids of rules to leave out, as
  `R16`. Not every pass asks it, so give the same
  list to `ownMessages`.
- `os` and `arch` are the system and the processor
  the program is for, as `build.target` gives
  them.
- `known` has the answers of the known calls of
  derives (below).
- `std` is the folder of the standard library.
  With `""` it is `std/` under the working folder.
- `more` adds test files of the same package, each
  a module of its own.
- `run` says which laws a run of tests tries, and
  how it generates values.
- `given` has the folders of packages, by name.

What a check gives:

```
pub fn ownMessages(db: Db,
    allow: List<Str> = []): List<Diag>
pub fn buildMessages(db: Db): List<Diag>
pub fn dependencyModules(db: Db)
    : List<Int>
pub fn dependencyErrors(db: !Db,
    modules: List<Int>): List<Diag>
    needs Fs
pub fn buildErrors(db: !Db): List<Diag>
    needs Fs
pub fn packageOf(db: Db, d: Diag): Str
pub fn moduleBodies(db: !Db, m: Int)
    : List<CFileOut>
pub fn renderDiag(db: Db, d: Diag): Str
```

- `ownMessages` gives the messages of the unit's
  own files, once each, in file order, without
  those of the rules in `allow`.
- `buildMessages` gives the messages that stop a
  build at once: the unit's own, and of every
  other file it loads the parse messages and a
  name declared twice (R01).
- `dependencyModules` gives the modules of the
  packages the unit depends on, those of `std/`
  and core among them, and `dependencyErrors`
  checks such modules as the unit's own are and
  gives their errors, no warnings. These stop a
  build too. `packageOf` names the package a
  message is in.
- `buildErrors` gives the errors of both, for a
  build that keeps no cache.
- `moduleBodies` gives the checked bodies of a
  module, also of one that is not the unit's own.
  The lowering reads them.
- `renderDiag` gives one line,
  `file:line:col: text [rule]`. A message that
  follows a chain of calls has a line more for
  each call, and one with a second place has a
  line for it (`also`), as
  `  first declared here  file:line:col`.
- A name that is not known is compared with those
  that could stand there (`near.sndl`), and the
  message ends with the nearest, as
  `: did you mean `count`?`.
- `db.checked` holds the checked tree of each own
  file, once the bodies are checked.

`tools/main.sndl` runs the checker by hand, with
options that `sndl check` does not have:

```
main check [--decls|--bodies|--exits]
           [--allow R]... <path>...
```

## The surface of a module

```
pub data SurfaceFile =
  (path: Str, text: Str)

pub data KeptSurface =
  (texts: List<Str>, id: Str,
   key: Str = "")

pub fn moduleSurface(
    db: Db, m: Int): List<SurfaceFile>
pub fn surfaceOfTexts(texts: List<Str>)
    : Option<List<Str>>
pub fn surfaceOfText(text: Str): Str
pub fn surfaceText(
    files: List<SurfaceFile>): Str
```

- `moduleSurface` gives the surface of module
  `m`: each of its files with the body of every
  top-level function replaced by `= ()` and with
  no comment. A token that stays is on its line
  and at its column. A file that compile time
  added is not in it.
- `surfaceOfTexts` does the same for the texts of
  a module's files, or gives `None` when one does
  not parse. `surfaceOfText` takes one text.
- `moduleSurfaces` does it for a module of a table,
  from the trees the table has.
- `surfaceText` is the text a hash of the surface
  is taken of: each path and text in order, with
  no blank line and no blank at the end of a
  line. A change inside a body or a comment
  leaves it as it was. A file with a function
  marked `@specialize` keeps its blank lines,
  since the copies of the function name lines.

```
// before
/// Says whether there is a value.
pub fn isSome<T>(o: Option<T>): Bool =
  o is Some(_)

// its surface
pub fn isSome<T>(o: Option<T>): Bool = ()
```

A module that reads another needs a few bodies of
it, and these stay in the surface:

- that of a function marked `@specialize`, which is
  checked again for each set of types;
- that of a private function that such a body names,
  or the default of a parameter, and so on from
  there: its needs and exits are worked out from
  its body.

`checkUnit` with `core` reads the core library
from these files and not from its folder. The
package `std/core` itself, and a file of it, is
always read from its files.

A caller that keeps surfaces does the steps of
`checkUnit` itself:

```
var db = check.loadUnit("app",
  kept: texts => surfaceFrom(cache, texts))
check.readWhole(!db, m)
check.checkLoaded(!db, StopAll)
```

- `loadUnit` reads the files of the unit and of
  what it imports. `kept` is asked for the surface
  of each module that is not the unit's own, by the
  texts of its files, and gives `None` for one to
  read from its files.
- `tables` keeps what the checker worked out of a
  surface, as bytes by a key: core's part of the
  table, and the trees of each other surface. `key`
  of a `KeptSurface` names the surface there. With
  none of it, or in a compiler that makes no such
  bytes, the same is worked out each time.
- A module read by its surface is marked `surface`
  in the table, `surfaceId` has the hash that `kept`
  gave with it, and `diskText` gives the text of a
  file as it is on disk. The bodies that were cut
  are not checked, and the lowering leaves the
  module out.
- `readWhole` reads the files of a module after all.
  Core's part of the table is then taken back.
- `readSettled` reads a module of the unit itself by
  its surface, when the caller knows that a check of
  it gives no message. The module is then `settled`
  and not `own`; `inUnit` is true for both.
- `checkLoaded` checks the unit. When a rule or the
  lowering asked for a body that was cut, the table
  has the module in `wants`. The caller then reads
  that module whole in the table that `loadUnit`
  gave, and checks again.

## The facts of a module

X17 asks what each body of a dependency names and
needs, and X22 the grants its files use. Both read
the facts of a module (`facts.sndl`) and not its
bodies. The facts are lines of text that hold in
every table with the module.

- `dependencyErrors` checks modules of the
  dependencies and puts the facts of each in
  `facts` of the table.
- A caller that keeps them puts the facts of a
  module it does not check there itself. The facts
  hold while the module, and the surface of each
  module it reads, stay as they were.
- `dependencyRules` runs X17 and X22 from the
  facts. A caller that keeps facts leaves the two
  out of the check of the unit with `allow`, and
  asks for them after `dependencyErrors`.

## The files

The first letter of a file says its subject.

| Files | Subject |
| --- | --- |
| `check`, `load`, `manifest`, `builtin` | the entry; the files of a unit; what it reads of `package.toml`; what the compiler declares for core |
| `surface` | the surface of a module |
| `ready` | core's part of the table, worked out before the files of the unit are read |
| `ahead` | texts parsed on several threads, and trees that are kept |
| `include` | the text of an `include` as a file of its module, and the unit that runs the block |
| `passes` | what a module passes on with `pub import`, and R116 |
| `facts` | what X17 and X22 ask of the bodies of a module |
| `db`, `table`, `entries`, `decls` | the table of answers and the declarations in it |
| `tyops`, `kinds` | resolved types; plain, unique, resource and pinned |
| `r*` | a rule of declarations: `rnames`, `rdata`, `rgivens`, `rnamed`, `rannot`, `rcond`, `rforeign`, `rdoc`, and `rrest` for the others |
| `cvals` | values in types (V) |
| `b*`, `localdef`, `localvar` | bodies (B): `bodies` runs the pass, `benv` has its state, `bexpr`, `bstmt`, `bcall`, `bdot`, `blambda`, `bflow` and `bpat` a form each, `bgoals` finds givens, `blookup` functions, `bcover` missing cases, `bquote` wraps an argument for a `Code<F>` as the form `quoted`, and the others one rule or form each |
| `ctree`, `cwalk` | the checked tree, and a walk over it |
| `special` | the copies of the functions marked `@specialize`: a checked body written again for a set of types |
| `d*` | code added at compile time (D): `dgen` adds it, `dshape`, `dexpand` and `dblock` work it out, `dask` asks the interpreter, `dneeds` finds its needs |
| `notetype` | the record type of an annotation |
| `cases`, `fixtures`, `examples`, `laws` | what a run of tests adds |
| `tcheck` | the `@checked` mark of a template function: what it names, and which function a literal's check is |
| `u*` | uniqueness (U): `urec` writes the record, `ucheck` walks it, `ureach`, `ulocal`, `uleave` and `uwrite` say what a local reaches, uses, leaves and changes |
| `x*`, `passon` | exits and effects (X): `xrec`, `xhook` and `xheld` write the record, `xsets` and `xsolve` work out the sets, `xcheck` checks them, `xfar`, `xpinned`, `xtask` and `xtemps` follow calls |
| `xallow`, `xgrant` | what a dependency may reach (X17, X22), and R32 and R34 |
| `total`, `tround` | `@total` (B40) |

`bodies` and `builtin` share only their letter,
and so do `db`, `decls` and the files of derives,
and `check`, `cases`, `ctree` and `cvals`.

## The table of answers

The checker works on demand. Each answer is asked
by a function and kept in the table, so it is
worked out once.

| Answer | Asked with | Kept for |
| --- | --- | --- |
| The types a module declares | `typesOf` | a module |
| The other names of a module | `namesOf` | a module |
| What a file's imports bring | `scopeOf` | a file |
| The declarations, filled | `tableOf` | a module |
| The kinds of the types | `workOutKinds` | the unit |
| The checked bodies | `checkBodies` | own files |
| The exits and effects | `checkExits` | the unit |

Checking one file asks for the declaration tables
of the modules it imports, not for their bodies.
One case asks for bodies: a call that leaves out a
default of another module's function, where the
default can have an effect or an exit
(`xfar.sndl`). An entry has an id for the whole
table; a type's entry is made when its name is
first asked, and filled when its module's table
is.

The loader reads the unit's files and follows
their imports first, in this order: core, then
each import, depth first. Core's declarations and
derives are worked out before the unit's files are
read, when core is read by its surface
(`ready.sndl`): they ask nothing of the unit.

With `threads` of `loadUnit` above 1, several
threads parse the files and check the bodies. Each
round over the bodies reads a table that does not
change, and its answers are joined in the order of
the files. So the messages and the checked tree do
not depend on the number. A large file is cut into
parts of whole declarations. The rules on the whole
unit, and the exits, run on one thread.

`Db` may have no more than 79 fields, for the kept
compiler counts the holders of a later one wrong. A
new field goes into a record of its own, as those of
`Reading`.

## The checked tree

The bodies pass gives a `CBody` for each body: a
function, a test, a module value, a clause of a
given, the default of an operation, the predicate
of a refinement.

```
CBody(entry, file, at, params, block,
      moves)
```

`moves` lists where each read that moves a local
stands, as the uniqueness pass found.

Each expression is a `CExpr`:

- `range`: where it stands.
- `ty`: its type, with every slot filled.
- `kind`: what it is, with its parts.
- `ref`: the entry a name or a call means.
- `tys`: the types put in for the type variables
  of `ref`.
- `givens`: the goals asked, each with the given
  that answers it and how.

A call names its function in `ref` and lists its
arguments in the order written, with the parameter
each one fills. A spread `..xs` is the form `..`
around its value. A pattern is a `CPat` with its
type and the case it names.

The tree holds what was found; no table is keyed
by place in the source.

## Exits, effects and uniqueness

The walk of a body also writes two records. The
record of exits has frames, which remove exits or
effects or bound them (`orelse`, `on`, `handle`,
`with`, a lambda, a local function, `defer`, a
clause), and uses, which bring them in (a call,
`exit`, a call of a value). `checkExits` works out
the set of each frame: the private functions of
the unit in groups that call each other, to a
fixed point. Then it checks the signatures,
`main`, each `orelse`, `on`, `for`, `defer` and
clause.

The record of uniqueness is a list of events in
the order of the text: a binding, a use, a move,
the start and end of a branch, a loop or a lambda.
One walk over it finds a value used after it
moved, a borrow that escapes, and a resource that
is dropped.

A message that follows a chain of calls gives one
line for each call after its first line.

## The text of an include

`include comptime { .. }` adds a file of source to
its module (`include.sndl`). The loader needs the
text before any name is resolved, and the checker
has no interpreter. So `loadUnit` takes a `maker`,
which gets an `Include` and gives an `Included`: the
text, or its mistakes.

- `includeUnit` makes the unit that runs the block:
  the imports of its file that name other packages,
  and the block as the module value `$included`.
  `sndl/eval` has `runInclude`, and `sndl/build` a
  maker that keeps the texts.
- The text is the file `<path>#included`. It is no
  made file, as `#derived` is: the surface and the
  keys of the module hold it.
- A mistake of a block is put into the table with the
  messages. While there is one, the messages on
  unknown names are left out.
- Where a dependency has `<path>.included.sndl`
  beside the file, as an archive has, that is the text
  and no block runs. In the unit itself the block
  runs, and the two must be equal.

## Code added at compile time

Before the declarations are read, one pass adds
the code compile time makes (`dgen.sndl`):

- the given of each `derives D` whose interface
  has a `derive` written in Sendurel;
- the lists `package.functions(annotated: a)` and
  `package.tests()`.

The code goes in a file beside the type's file,
`<path>#derived`, in the same module, with that
file's imports. It is checked as any code is.

A `derive` is worked out on known values
(`dshape.sndl`, `dexpand.sndl`): the shape of the
type, its fields and cases, their names, indexes
and notes, and what is computed from them. A
`match` or an `if` on a known value keeps its
branch, a `for` over a known list is copied for
each element, and a `let` of a known value leaves
no line. The rest is the text of the derive with
each known part a constant.

```
derive Same<T> =
  match shape<T>
    Record(fs) =>
      .same(a, b) =>
        for f in fs
          if f.of(a) != f.of(b) then
            return false
        true

// for data Coin = (cents: Int, year: Int)
given Same<Coin> =
  .same(a, b) =>
    if a.cents != b.cents then
      return false
    if a.year != b.year then
      return false
    true
```

- `f.of(x)` reads the field: `x.cents`, or for a
  field of a case
  `(if x is Step(got, _) then got else bug(..))`.
- `c.holds(x)` is `(x is Step(_, _))`.
- `make(fs, f => e)` and `c.make(f => e)` call the
  constructor with `e` worked out for each field.
- A copy with `continue` under a late condition is
  put in a loop of one turn. A `break` under a
  late condition puts all the copies in a loop of
  one turn.
- Eq, Ord, Hash and Show are derived by the
  derives of core (`std/core`, compare.sndl), as
  any other: none is built in. A type of a
  dependency gets its derived givens too.
- Every tuple of 2 to 8 parts derives the four:
  the file of added code beside compare.sndl has
  `given<T0, T1> Eq<(T0, T1)>` and the rest. The
  unit type's givens stay built in.
- `derives` on a refinement is R24 at the
  `derives` line: it has its base's givens.

A known value may come from a call of a function:
`snake(f.name)`, `f.name.lower()`. Such a call,
with every argument known, where the derive needs
a known value (a `let`, what a `for` walks, a
known `match` or `if`, a text insertion), is a
question (`dask.sndl`). The type keeps its place,
and a file `<path>#known` in the derive's module
holds each question as a `comptime` value. The
tool of `sndl.eval` runs them and checks the unit
again with the answers (`Db.dvKnown`). A call with
no argument, or in a statement, stays code.

A derived given writes no `needs`. They are the
goals of its copied body (`dneeds.sndl`): a goal
on a type variable is a need, worked out over all
the derived givens of generic types until none is
added. A goal with no given is B29 at the field
that asks for it.

```
data Box<T> = (x: T, n: Int)
  derives Eq

// needs Eq<T>, from `a.x != b.x`
given<T> Eq<Box<T>> =
  .eq(a, b) => ...
```

The added file sees every name of the module where
the derive is written, private ones and types too,
as its own.

A message in the added code is shown at the
`derives` line, with the line of the code that
failed. `reject(text)` is D01 there; a mistake of
the derive itself, as a field left in the code, is
D02.

A declaration that reads `package` in a `comptime`
block moves to the added file, with a list in
place of the call. `package` outside a `comptime`
block is B02. So does one whose `comptime` block
reads `shape<T>` (`dblock.sndl`): the block is
worked out as the body of a derive is, for one
type. `shape` outside a derive and a `comptime`
block is B02.

For `package`, each element is core's
`Annotated<N, F>`: `name`, `module`, `position`,
`note` and `call`. `N` is the record type the
annotation names with `as Route`: `noteTypesAll`
(notetype.sndl) adds it to the annotation's file
as a data declaration before any pass reads the
tree, and the list builds it, through an import
when it stands in another module. With no `as`,
`N` is a record of the arguments added once for
each module that reads it as `Note_<a>`, shown in
messages by the annotation's name (`dvNoteNames`).
`F` is the type the functions share; when they
differ, `call` is `()`. A test is core's
`TestInfo`: `name`, `module`, `position`.

`dvAddedTexts(db)` gives the added code, which the
tool of `sndl.eval` prints with `derived`.

## The rules

Each message names its rule in brackets. The
letter is the subject, and the number has no
order. A message of the parser has `[parse]`, and
one about finding a file or a package `[load]`.
The page is that of the reference.

### Declarations: R

| Rule | What it refuses | Page |
| --- | --- | --- |
| R01 | a name declared twice in a module, or a case, a field, a parameter or a type variable twice in one declaration | [Data and codata][data] |
| R02 | a type that is not known or not public here, or one with the wrong type arguments | [Modules][mod] |
| R03 | two imports that give one prefix | [Modules][mod] |
| R04 | a data type no value of which can be built | [Data and codata][data] |
| R05 | a field that every case has, with two types | [Data and codata][data] |
| R06 | a backing type that is no integer type, or numbers of cases that do not fit it or repeat | [Data and codata][data] |
| R07 | a data type that declares `needs` | [Data and codata][data] |
| R08 | a data type that holds a resource and is not `resource data`, or a resource type with no plain `close` | [Resources][res] |
| R09 | a borrow that is stored or returned, or a unique type or a resource for a type variable that does not take it, in a declaration | [State and borrowing][bor] |
| R10 | a given in a module that declares neither its interface nor one of its types | [Givens][giv] |
| R11 | a type variable of a given that stands in no type before `=>` | [Givens][giv] |
| R12 | a need of a given that is an effect, names another type variable, or is not smaller than the head | [Givens][giv] |
| R13 | two givens that match one type | [Givens][giv] |
| R14 | a given of an interface that requires another, with no given of that one | [Givens][giv] |
| R15 | a function with the name of a field, an observation or an operation that its first parameter's type has; not a public one for an opaque type of its own module, whose fields a caller does not see | [Modules][mod] |
| R16 | a `var` of a module, or a `pub` value that writes no type | [Modules][mod] |
| R17 | an annotation that is not declared or not imported, that stands in the wrong place, that has wrong arguments or names in them that nothing declares, or that has none and stands twice on one declaration | [Compile time][ct] |
| R18 | `@multishot` on anything but an operation of an effect | [Saved continuations][saved] |
| R19 | an operation that leaves out the type of a parameter or of its result | [Data and codata][data] |
| R20 | a `main` whose result is not `U8`, `U32` or nothing | [Packages][pkg] |
| R21 | a `derive` outside the module of its interface, or a `derives` of an interface that has none | [Compile time][ct] |
| R22 | an exit named `bug` or `cancel` | [Functions and exits][fn] |
| R23 | a `//!` comment outside the file named after its module | [Comments][com] |
| R24 | `derives` on a refinement | [Givens][giv] |
| R25 | a name after `by` that no named given has | [Givens][giv] |
| R26 | a name after `by` that gives nothing to its type | [Givens][giv] |
| R27 | a named given with no given of the same name for an interface it requires | [Givens][giv] |
| R28 | a function with both `@inline` and `@noinline` | [Compile time][ct] |
| R29 | a name in the braces of an import that the module does not declare or keeps private, or that comes with its type | [Modules][mod] |
| R30 | a tag of a doc comment that does not fit the declaration, or stands twice | [Comments][com] |
| R31 | a link of a doc comment to a name that is not seen there | [Comments][com] |
| R32 | an import of a package that the manifest does not list | [Manifest][man] |
| R33 | a wrong `@fixture` or `@uses` | [Testing][test] |
| R34 | an `extern` with a name that begins with `sndl_`, outside the runtime and `std` | [FFI][ffi] |
| R35 | `resource` before a type that is no effect | [Resources][res] |
| R36 | a type that a function of an `extern` does not take or give, a body on one that is no `asm(...)`, a word or mark that does not go with one, or an `extern "none"` outside the runtime or with a parameter or a result | [FFI][ffi] |
| R37 | an `export "C"` function that C cannot call | [FFI][ffi] |
| R38 | a type marked `@layout(C)` or `@layout(CUnion)` that has no layout in C | [FFI][ffi] |
| R39 | `CStr` anywhere but as a parameter of a foreign function | [FFI][ffi] |
| R40 | `@systemError` for a target that is not Windows, or beside `@lastError` | [FFI][ffi] |
| R41 | an in-out parameter of an operation | [State and borrowing][bor] |
| R42 | a function with no body, outside an `extern` and with no `@builtin` | [FFI][ffi] |
| R43 | an alias with a condition anywhere but as the type of a parameter, or over a type that is not plain | [Data and codata][data] |
| R44 | an alias that names itself | [Data and codata][data] |
| R45 | a test whose parameters and `@cases` do not fit | [Testing][test] |
| R47 | a `View` whose target is a codata type or an effect | [Opaque types and views][opq] |
| R48 | a rest parameter that is in-out | [Calling functions][call] |
| R49 | an effect with two default providers in one program | [Effects][eff] |
| R50 | `@omit` on a field that is no `Option` | [Data formats][fmt] |
| R51 | two imports of a file that bring one name for two types, two values, or two functions whose first parameters have one outer type. One for any type, `<T>(x: T)`, may stand beside one for a particular type | [Modules and imports][mod] |
| R52 | a statement outside a declaration, in a file of a package or beside a `fn main` | [Modules and imports][mod] |
| R53 | a `//:` line below the first line of code, or a `//:` or `#!` line in a file of a package | [Modules and imports][mod] |
| R54 | an operation of an effect whose `needs` names an effect | [Effects][eff] |
| R96 | the versions of a function or a value for different targets, and its default, that differ in their signature | [Builds and targets][bld] |
| R55 | the item of a `Set` or the key of a `Map`, in a declaration, that has no `Ord` | [Givens][giv] |
| R66 | `@finish` on a type that is no resource, or a data type that holds a value that must be finished and is not marked | [Resources][res] |
| R116 | a `pub import` with no names or with `*`, or of a name that the module declares or passes on already | [Modules and imports][mod] |
| R117 | a law with the name of an operation of its interface, with an in-out parameter, or with a default for one | [Givens][giv] |

### Values in types: V

| Rule | What it refuses | Page |
| --- | --- | --- |
| V01 | a type where a value is expected, or a value where a type is | [Compile time][ct] |
| V02 | an expression in a type that has no value | [Compile time][ct] |
| V03 | a value that does not fit the type of its parameter | [Compile time][ct] |
| V04 | a `const` parameter of a type that holds no small values, or where none may stand | [Compile time][ct] |
| V05 | a literal of an array or a vector with another length than its type | [Primitive types][prim] |
| V06 | a `const` parameter read in a default, which has no value of it | [Compile time][ct] |

### Bodies: B

| Rule | What it refuses | Page |
| --- | --- | --- |
| B01 | a value of another type than its place expects |  |
| B02 | a name that is not known; also `package` and `shape` outside a `comptime` block | [Compile time][ct] |
| B03 | a call for which no function is found | [Modules][mod] |
| B04 | a type that nothing fixes |  |
| B05 | a goal with no given, or one whose givens need one another without end | [Givens][giv] |
| B06 | a goal on a type variable that the function's `needs` does not list | [Givens][giv] |
| B07 | a `match` that leaves a case out | [Blocks][blk] |
| B08 | a pattern that can fail in a `let` with no `orelse`, in a `for`, in a `select` or in the place of a parameter | [Patterns][pat] |
| B09 | a value that is dropped | [Blocks][blk] |
| B10 | an empty list or map with no type expected | [Literals][lit] |
| B11 | too few or too many arguments, or a lambda with another number of parameters | [Calling functions][call] |
| B12 | a field that the type, or one of its cases, does not have | [Data and codata][data] |
| B13 | a clause for an operation that is not there | [Objects][obj] |
| B14 | an object that lacks a clause, also one that `..` cannot forward because it takes the object over | [Objects][obj] |
| B15 | a literal that does not fit its type; an insertion of a template whose type is no value of the template; a `@checked` mark that does not name a check | [Literals][lit] |
| B16 | a last line with a value, in a function that writes no result type | [Functions and exits][fn] |
| B17 | a named argument that names no parameter or names one twice, or a positional one after it that is not allowed | [Calling functions][call] |
| B18 | a parameter of a lambda whose type is not known | [Function values][fv] |
| B19 | a function used as a value where nothing fixes its type | [Function values][fv] |
| B20 | a case that several types have, with nothing that says which | [Data and codata][data] |
| B21 | a pattern that does not fit the type it matches | [Patterns][pat] |
| B22 | a case or a field of an opaque type, outside its module | [Opaque types][opq] |
| B23 | some of the type arguments of a call, or too many | [Calling functions][call] |
| B24 | a module value that calls a function or depends on itself | [Modules][mod] |
| B25 | a call that may reach a local function before its line | [Blocks][blk] |
| B26 | a spread for a function with no rest parameter | [Calling functions][call] |
| B27 | an assignment to what is no `var`, field or item | [Values and updates][val] |
| B28 | a name after a type that the type does not have | [Data and codata][data] |
| B29 | a `derives` that finds no given for a field | [Compile time][ct] |
| B30 | `resume` outside a clause of a handler | [Handlers][hand] |
| B31 | `with` for an interface that has givens | [Effects][eff] |
| B32 | a number beside an operator, where no given or several fit the other operand | [Literals][lit] |
| B33 | a use of what is marked `@obsolete` with `error: true` | [API evolution][api] |
| B34 | `nameOf` of what has no name | [Compile time][ct] |
| B35 | a copy of the `resume` of an operation that is not `@multishot` | [Saved continuations][saved] |
| B36 | a call whose named arguments name the first parameters of two functions | [Calling functions][call] |
| B37 | an `@inline` function that calls itself | [Compile time][ct] |
| B38 | an arm of `select` that waits on nothing `select` knows | [Concurrency][conc] |
| B39 | an `@inline` function whose body cannot take the place of a call | [Compile time][ct] |
| B40 | a function marked `@total` that may not end | [Functions and exits][fn] |
| B41 | a `return` in a test | [Testing][test] |
| B45 | a new array whose items have nothing to start as | [Primitive types][prim] |
| B46 | a call of a built-in type that builds no value | [Primitive types][prim] |
| B47 | a function of C, one that works on an address, or a block of assembly, with no `unsafe` | [FFI][ffi] |
| B48 | a variadic argument that C does not take | [FFI][ffi] |
| B49 | an item of a `Ptr` that has no size or layout in C, or the address of an array whose items do not lie as in C | [FFI][ffi] |
| B50 | a function given to C that is no `export "C"` function | [FFI][ffi] |
| B51 | an in-out argument, or one for a slice that stores, with no `!`, or a `!` where nothing is passed in-out | [State and borrowing][bor] |
| B52 | a written number that breaks the condition of its parameter | [Data and codata][data] |
| B53 | `break` or `continue` with no loop around it in the same function | [Blocks and control flow][blk] |
| B54 | a bare name that operations of two effects fit, or an operation and a function of core, or functions of two imported modules | [Effects][eff] |
| B55 | one literal key twice in an update | [Values and updates][val] |
| B56 | a step `by(0)` with the zero written as a literal | [Blocks and control flow][blk] |
| B57 | a name twice in one pattern | [Patterns][pat] |
| B58 | two clauses for one observation or operation | [Objects][obj] |
| B59 | a call through a `Ptr` of a type that no function of C has | [FFI][ffi] |
| B60 | a `bindLate` whose table is no literal, or none of the package | [FFI][ffi] |
| B62 | a lambda over several lines that is not the last argument | [Function values][fv] |
| B63 | a clause that names `self` where its observation does not, or leaves it out where the observation takes the object over | [Objects][obj] |
| B64 | a dot call without parentheses of a function that changes its receiver or needs an effect | [Calling functions][call] |
| B65 | a `Kept` of a type that is not written out | [FFI][ffi] |
| B66 | a union not built from one member, or a member changed alone | [FFI][ffi] |
| B67 | a `p.field` that does not name a field of data with C's layout | [FFI][ffi] |
| B90 | a `var` whose value is a borrow or a slice | [State and borrowing][bor] |
| B61 | a store through a slice that reads, or `!` before one | [State and borrowing][bor] |
| B110 | a function marked `@cpu` where the program has not asked for the feature, or a marked `main` | [FFI][ffi] |
| B140 | a clause `call` of a `handle` whose parameter names neither one effect nor a rest, a second one, or a clause of one operation beside the one for a rest | [Handlers and generators][hand] |
| B141 | a clause `call` of a `handle` that would answer an operation with a unique value | [Handlers and generators][hand] |
| B142 | a rest whose calls a clause `call` takes, filled with an effect that has an operation with a unique value | [Handlers and generators][hand] |
| B143 | a call of a set of effects for a type variable that stands for one effect | [Handlers and generators][hand] |
| B150 | a block of assembly whose operands are not written as `input`, `output`, `inout`, `table` or `number`, or one of a type that no register holds | [FFI][ffi] |
| B151 | a use in Sendurel of a routine of an `extern "none"` | [FFI][ffi] |
| B160 | a `Simd` or a `Mask` whose lane is no number type, or whose size is not 16, 32 or 64 bytes | [Primitive types][prim] |
| B161 | a lane, a cast or a container that does not fit the vector | [Primitive types][prim] |
| B162 | a `debugPrint` on a line of its own whose argument changes a variable, needs an effect, takes a resource over or can leave through an exit | [Bugs and assertions][bug] |

### Compile time: D

| Rule | What it refuses | Page |
| --- | --- | --- |
| D01 | what a derive itself refuses, with `reject(text)` | [Compile time][ct] |
| D02 | a derive or a `comptime` block that cannot be worked out | [Compile time][ct] |

### Exits and effects: X

| Rule | What it refuses | Page |
| --- | --- | --- |
| X01 | an exit that leaves a function whose signature does not name it | [Functions and exits][fn] |
| X02 | an effect that a function needs and its signature does not name | [Effects][eff] |
| X03 | one exit of a function with two types | [Functions and exits][fn] |
| X04 | a clause that binds the value of an exit which has two types | [Functions and exits][fn] |
| X05 | an `orelse` after what takes no exit | [Functions and exits][fn] |
| X06 | an `on` clause, or a case of a captured value, for an exit that cannot come | [Functions and exits][fn], [Railway style][rail] |
| X07 | an exit that leaves `main` | [Effects][eff] |
| X08 | an effect with no provider, in `main` or in a test | [Effects][eff] |
| X09 | an exit that leaves a `defer` | [Resources][res] |
| X10 | a clause of an object or a given that takes an exit or an effect its operation does not declare | [Objects][obj] |
| X11 | a function that does more than the function type of its place names, or a `return`, a `break` or a `continue` that leaves a block that is kept | [Function values][fv] |
| X12 | a `with` or `handle` around a call of a parameter, for an effect or a type variable that the parameter's type does not name | [Effects][eff] |
| X13 | one effect needed at two type arguments | [Effects][eff] |
| X14 | a clause that binds the value of an exit whose type is still being worked out | [Functions and exits][fn] |
| X15 | a `for` over a call that yields and gives a value too | [Handlers][hand] |
| X16 | a value that leaves by an exit declared with no type | [Functions and exits][fn] |
| X17 | a host effect of a dependency that its line in the manifest does not allow | [Manifest][man] |
| X18 | a provider that keeps state and waits | [Effects][eff] |
| X19 | a law that needs an effect or takes an exit | [Givens][giv] |
| X20 | a cleanup, or a value that is not plain and is used afterwards, held where a block may run more than once | [Saved continuations][saved] |
| X21 | an operation in a task whose handler is outside that task | [Concurrency][conc] |
| X22 | a dependency that uses `unsafe`, foreign code or `@builtin` with no `grant` | [Manifest][man] |
| X23 | a condition of a refinement or an alias that has an exit or needs an effect | [Data and codata][data] |

### Uniqueness: U

| Rule | What it refuses | Page |
| --- | --- | --- |
| U01 | a value used after it moved | [State and borrowing][bor] |
| U02 | a borrow that is moved, stored or returned, or an item that is not plain and moves by an index | [State and borrowing][bor] |
| U03 | a value moved inside a loop, which the next round needs | [State and borrowing][bor] |
| U04 | a value moved out of a block, a kept function or a clause that may run again | [State and borrowing][bor] |
| U05 | a borrow captured by a kept function, an object or a task | [State and borrowing][bor] |
| U06 | a kept function or an object that captures a `var` or a unique value, with a type that is not `unique` | [State and borrowing][bor] |
| U07 | a resource captured by a kept function or an object | [Resources][res] |
| U08 | a resource bound with `let` or `var` | [Resources][res] |
| U09 | a resource that is dropped | [Resources][res] |
| U10 | one place lent or passed in-out twice in one call, or used by a function of the call; a list given to a call beside a slice that stores into it | [State and borrowing][bor] |
| U11 | a borrow, a unique type or a resource for a type variable that does not take it, at a call | [State and borrowing][bor] |
| U12 | a `become` that is not the last thing its function does, or that lends a local | [Blocks][blk] |
| U13 | a `close` that leaves a captured resource open | [Resources][res] |
| U14 | a pinned value that leaves its task | [State and borrowing][bor] |
| U15 | a pinned type for a type variable not marked `pinned` | [State and borrowing][bor] |
| U16 | what a block borrows from outside, when a clause keeps `resume` | [Saved continuations][saved] |
| U17 | a pinned value held across an operation whose clause keeps `resume` | [Saved continuations][saved] |
| U18 | a branch of `par` or `race` that changes a `var` from outside, or shares a value that is not plain | [Concurrency][conc] |
| U19 | `use` of a value that is no resource | [Resources][res] |
| U20 | a second use of the value of an `@inplace` variable, which would copy it | [Memory model][mem] |
| U21 | a place that gets a new value, or is passed in-out, while a borrow of it with a name is still used; an item stored into an array while a slice of it with a name is still used; a list used while a slice that stores into it has a name that is still used, or by a clause around the block | [State and borrowing][bor] |
| U22 | a function that gives back a borrow of what it owns or made, or a name for a borrow of a value that has none | [State and borrowing][bor] |
| U32 | a value that must be finished, still owned at a normal end of its block | [Resources][res] |
| U33 | `close` by name of a type marked `@finish`, outside its module | [Resources][res] |
| U34 | an object that captures a value that must be finished, of a type not marked `@finish` | [Resources][res] |

### Warnings: W

| Rule | What it warns about | Page |
| --- | --- | --- |
| W01 | an arm that is never reached | [Patterns][pat] |
| W02 | an exit a private function writes and never takes | [Functions and exits][fn] |
| W03 | an effect a private function writes and never uses | [Effects][eff] |
| W04 | a use of what is marked `@obsolete` | [API evolution][api] |
| W05 | a `debugPrint` left in the code | [Bugs and assertions][bug] |
| W06 | one `orelse` for exits of different names from several calls, or for `none` and another exit of one call | [Functions and exits][fn] |
| W07 | an operator or a `for` that uses the default given, on a local whose type names another | [Givens][giv] |
| W08 | a clause that only passes its operation on and yet stays as a level | [Handlers][hand] |
| W09 | a `note`, whose text is never shown | [Diagnostics][diag] |
| W10 | `pub` in a program file | [Modules and imports][mod] |
| W11 | parentheses on a dot call that only gives a value | [Calling functions][call] |
| W71 | a `notImplemented()`, with the type that is expected there | [Bugs and assertions][bug] |
| W72 | a `*` that brings a name of core, which it hides | [Modules and imports][mod] |
| W73 | a name that hides one further away: a local, a function, a value or a type with the name of the prefix of an import; a name of the module over one that an import brings; a name in braces over one that `*` brings | [Modules and imports][mod] |

## More about declarations

R17 checks where an annotation stands, and its
arguments against its declaration: their number,
their names, a parameter with no default, a text
with no insertion, no call of a function, and a
literal or a case of the parameter's type. A
parameter of type `Code<F>` takes any code.

```
annotation route(method: Method, path: Str)
  on fn

@route(Got, "/x")   // `Got` is not a case
fn f() = ()
```

R23 checks where a `//!` stands: only in the file
named after its module, never in a file directly
in `src/`. A file given alone may have one.

```
// src/billing/tax.sndl
//! Taxes.   // R23
```

A target that is one file may be a program file
(`program.sndl`): its lines outside a declaration
become the function `main`. `sndl/syntax` finds
them. The bodies pass reads that `main` once more,
before the others, to find what it gives, `U8`,
`U32` or nothing, and writes it into its entry.
R20 is for a program that gives another type, and
R52 and R53 for lines that stand where they are
not read.

R28 and B37 are for the annotations of inlining. A
function may not carry both, and an `@inline` one
may not call itself.

```
@inline
fn count(n: Int): Int =
  if n == 0 then 0
  else count(n - 1) + 1   // B37
```

R29 checks the names in the braces of an import.
Each is a public declaration of the module. A
case, an operation or an observation comes with
its type and is not named alone.

```
import std/fs { Fs, opn }   // R29
```

`pub import` passes a name on (`passes.sndl`).
Once every file is loaded, the import of a name
that a module passes on is read as one of the
module that declares it. So the later passes see
the declaring module alone. A name behind a
prefix asks `passedFrom`. R116 checks the
`pub import` lines themselves.

Two rules are for doc comments (`rdoc.sndl`). They
run last, since a private function has its exits
and effects worked out, and not for the packages a
unit depends on.

- R30: a tag names what the declaration has, once,
  `@returns` stands on what gives a value, and
  indented code stands under `@example`.
- R31: a link, a name in brackets, is a name seen
  where the comment stands.

```
/// Adds the tax of [rates].   // R31
///
/// @param(amount) The net.    // R30
fn withTax(net: Int): Int = ...
```

`docLinkTargets` gives what each link of the
unit's own doc comments leads to, by the place of
its comment: a declaration with the field, case
or operation named after it, a module, or
something that has no place of its own, such as a
parameter. `typeByName` finds a type by a name
written in a file, bare or behind a prefix, and
reports nothing. The library `compiler/doc` asks
both.

In a run of tests each `@example` is a test block
(`examples.sndl`). The blocks go in files of added
code, `<path>#examples`, while the unit is loaded,
so what an example imports is loaded too. Each is
a module of its own: for a public declaration it
sees the exported names of the module
(`DvGen.shows`), for a private one all of them
(`sees`). A line of code keeps the number it has
in the source.

R32 is an import of a package that the manifest of
the file's own package does not list
(`xgrant.sndl`), also in a dependency.

R45 is for the tests with parameters
(`cases.sndl`): `@cases` gives their values, as
rows or with `from:`. Such a test is written as a
function of its body and a call of `runCases` of
`std/test` before the declarations are read, so
the rows are checked as any value is. R45 is a
test with parameters and no `@cases`, `@cases` on
a test with none, and `@cases` with no row, or
with rows and `from:`.

R33 is for fixtures (`fixtures.sndl`): what
`@fixture` and `@uses` take. A test is checked,
and built, with a `with` for each of its fixtures
at the top of its body. What `per: Module` and
`per: Run` keep is a module value that the checker
adds, which is made where it is first read.

## More about values in types

The rules are in `cvals.sndl`. V04 takes a whole
number, a truth value or small data: a data type
of these with a given of `Eq`.

```
data Vec<const N: Int> =
  (items: List<Int>)
let v: Vec<true>    // V03
let w: Vec<4 / 0>   // V02
```

## More about bodies

B07 is a `match` that leaves a case out. For
`open data` of another package it also asks for an
arm that takes the cases added later.

A number literal has the type `T` of a type
variable where the function needs `IntLiteral<T>`,
or `FloatLiteral<T>` for a literal with a point.
`for` walks through `Each<C => T>` where the type
has one, else through `Seq<C => T>`.

B35: in a clause of an operation that is not
marked `@multishot`, its `resume` has no copy, nor
has a local bound from it with `let`. A copy of a
kept continuation elsewhere is not checked.

```
effect Ask =
  .ask(): Int

handle body()
  .ask() =>
    let c = resume.copy()   // B35
    c.resume(1) + resume(2)
```

B38 is for `select`: an arm of `select` waits on
`receive` or `send` of a channel, `sleep`, or
`wait` of a latch, called in the arm itself.

```
select
  x = next(c) => x   // B38
```

B39 is an `@inline` function that cannot be put in
place of a call: `binline.sndl` has the list, the
same as that of the pass `inline` of
`sndl.passes`.

```
@inline
fn bump(n: !Int) =   // B39
  n = n + 1
```

B40 is a function, an operation or a given marked
`@total` that may not end. `total.sndl` reads the
bodies: what may not end, and the calls, with the
parameter each argument is a part of.
`tround.sndl` judges the calls that go round.
Bodies of private functions and derived givens are
read too, and the marks of other packages are
believed.

```
@total
fn wait(n: Int): Int =
  wait(n - 1)   // B40
```

B45 is for a new array (`barray.sndl`): the items
need a start, and one value cannot fill an array
of a type that is not copied.

```
Array<Str>(3)            // B45
Array<Array<U8>>(2, fill: r)   // B45
```

B46 is for a call of a built-in type
(`bctor.sndl`): only `Str(chars)`, `Bytes(xs)`,
`Set(xs)`, `Shared(x)`, `List<T>(capacity: n)` and
`Array` build a value. `Bytes()` and `Set()` are
empty.

```
Str()     // B46: empty text is `""`
U8(5)     // B46: write `x.toU8`
```

B51 is for the mark `!`. A call leaves it out
(`bcall.sndl`), or it stands where nothing is
passed in-out, or before what is no `var`
(`markMsgs` in `bodies.sndl`).

```
bump(n)       // B51: write `bump(!n)`
if !ok then   // B51: write `not ok`
bump(!(1+2))  // B51: no place
```

## More about exits and effects

X08 is for `main` and for a test: an effect that
has no provider there. A test also gets
`Baselines` and `Draws` of std/test, which the
runner provides.

X12 leaves out an effect that is not public in a
public function: no caller of another file can
perform it.

Two more rules of what a call needs:

- `supervise` runs a task, so it needs `Async`.
- A rest of a call that a type argument's row
  fills takes that row: `get` on a value of
  `lazy { ... }` takes the exits and needs of its
  block, and `get` on a value whose type writes
  `Lazy<Int | bad: ParseError>` takes `bad`.

```
let v = lazy { parseInt(s) }
v.get() orelse 0
```

X17: a dependency of the unit's package uses no
host effect that the `allow` of its line in
[dependencies] or [dev-dependencies] does not
name. A host effect is one whose provider the
toolchain supplies: a `@builtin` value or function
of its type, a default provider in a package of
std/ other than core, or `Console` and `Clock` of
core. An effect that the list of the standard
library names is none:
`std/core/resources/no-allow.toml` has them by
package, and the checker has no name of one. A
package uses a host effect when a declaration of its
loaded modules needs it, or when its code names a
provider of it, itself or through functions of
std/ it names. A call of core's `debugPrint` is a
use of `Console`. What its own dependencies use
counts too. A package of std/ is not checked. The
code of a dependency is checked for this only
where it can reach an effect that some line does
not allow, so a manifest with the right lines
costs little.

```
[dependencies]
"acme/yaml" = { path = "../yaml",
                allow = ["Fs"] }
```

The message points at the line in the manifest,
with a second line for the witness:

```
app/package.toml:8:1: the package
  `acme/yaml` uses the effect `Net`, ...
```

X22 is the same for `grant`: a dependency uses
`unsafe`, a function of an `extern` or an
`export`, or `@builtin` only when its line names
the grant. It reads the trees of the
loaded files, and the lines of [dev-dependencies]
too.

X18: a provider that keeps state does not wait. An
object of an effect type that captured a `var` or
a value that is not plain may not need `Async` in
a clause. The uniqueness walk finds the clauses of
such an object (`XBody.stateful`), and the exits
pass reads the needs of each. The message names
the clause and what the object captured. A handler
is not an object.

A clause of such an object may not run a function
whose type leaves its effects open (`..R` after
its result) either, since that function may wait.
One that may only exit, `{T | ..X}`, is allowed.
The function given to `read` or `update` of a
`Shared` has the same two rules, also when another
function passes it on (`lockedCheck`).

```
fn counting(): Lines =
  var n = 0
  .add(line) =>
    giveWay()   // X18
    n += 1
  .count() => n
```

X19: a law of an interface uses no effect and
takes no exit. The checker writes each law of the
unit's interfaces as a private function in the
added code beside its file (laws.sndl), so the
other rules read it as any function.

```
law spoken(x: T) = says(x)  // X19
```

The function has the needs of the interface, and
`Eq` besides where the law compares with `==`
(dneeds.sndl). Any other given it lacks is B06.

X20: no `use`, `defer`, `par` or `scope` may be
pending where a `@multishot` operation is
performed, in the block or in a function it calls.
A second `resume` would run the cleanup twice. Nor is
a local held there that is not plain and is used
afterwards, or that is a resource: `waitStep`
(ucheck.sndl) finds it in the walk of the body, and
`heldTemps` (xtemps.sndl) a value with no name. What
counts as used afterwards is in `heldAfter`.

W08, a warning: a clause of a handler that only
passes its operation on, and stays as a level
because the operation has an exit. `passOnOf`
(`passon.sndl`) decides it, and the lowering asks
the same function for the clauses it leaves out.

A `with` for a type variable `A` installs an
effect that the caller chooses. Its provider needs
the given `Effect<A>`, B05 when it has none. In
the frames of a call `A` is held as an effect is:
X02 is for a block that needs `A` where no `with`
around the call installs it, and X12 for a block
whose type does not name `A`. A call of a function
with `needs A` needs the effect it gives `A`, as if
the signature named that effect.
A kept lambda may run after the `with`, so its type
names `A`, X11 when it does not (`keptOver`,
xsolve.sndl).
A call of any function value whose type has
`needs A` is X02 too where no `with`, no signature
and no type of a lambda around it names `A`
(`varsLeft`, xsolve.sndl).
An alias of an effect or of a type variable is
replaced where a type is read (`openLent`,
tyops.sndl), so these checks never meet one.

```
fn run<A>(body: {Int needs A}): Int =
  body()   // X02
```

W09 is a `note` after a call. Its text is never
shown, since an exit has no trace.

## More about uniqueness

A type marked `@pinned` is unique, and a type that
holds a pinned one is pinned too (`pinnedTy`,
kinds.sndl).

- U14: a pinned value does not leave its task. It
  does not fill a type variable marked `resource`, as
  that of `spawn`. It is not captured by `spawn`, not
  used in a branch of `par` or `race` when it was bound
  before, not a type argument that a call or a type
  puts in a `Channel`, and not stored in a `Shared`.
  The message names the pinned type.
  A kept function captures none, and an object only
  when its type is pinned (`lamEnd`, ucheck.sndl).
- U15: only a type variable marked `pinned` takes
  a pinned type, at a call (in place of U11) and
  in a type (in place of R09). In the body of a
  `<pinned T>` function, `T` is pinned for both
  rules.

```
@pinned
data Window = (id: Int)

fn hold<unique T>(x: T): T = x

let w = Window(1)
scope s
  s.spawn { print(w.id) }   // U14
let v = hold(Window(2))     // U15
```

`List`, `Map`, `Set`, `Option` and `Result` mark
their variables `pinned`.

A variable marked `resource` or `pinned` takes a
resource too (`takesResource`, urec.sndl), and only
one marked `pinned` a pinned one.

- R09 and U11: a variable marked `unique` takes no
  resource, in a type and at a call.
- In the body of a function with either mark, `T` is a
  resource (`uResVars`, urec.sndl): U08 refuses a
  `T` bound with `let` or `var`, U09 one dropped,
  U07 one captured. The message names the
  variable.
- `+` whose value is a resource takes its
  operands, so `xs + [x]` moves `xs`.
- `s.spawn(conn) { c => ... }` is a call of
  `spawnWith` of core (`withHandOver`,
  blookup.sndl), since a function is found by its
  name and first argument alone. The message says
  `spawn`. Its `T` is marked `resource`, and a call has
  no rule of its own. The block in its body runs once,
  so there it owns the value (`UCtx.hands`).

```
fn forget<resource T>(x: T) = () // U09
```

What a block may use from outside, and what a call
may lend:

- U16: where a clause keeps `resume`, the block
  may go on after the names around it are gone. It
  may not use a borrow or a `var` from outside, or
  lend a value that is not plain, unless the
  function binds it at its top and no continuation
  leaves the function. A function of a library
  takes the block as `body: unique keep { ... }`
  (`uleave.sndl`).
- U18: a branch of `par` or `race` changes no
  `var` from outside it: not by an assignment, by
  `!`, or by a local function or a lambda that
  does. It uses no borrowed function parameter,
  also not through one of those (`uwrite.sndl`). A
  value that is not plain is used by one branch at
  most, but any number may read a `Lazy`, which
  has a lock. What counts is the state that a
  local reaches (`ureach.sndl`), by any name: an
  element of a loop, a function, a parameter of a
  lambda.
- U10: two values lent in one call reach no common
  state, nor does the function called. A use of a
  local has the way to the part that is used
  (`uSteps`, urec.sndl), so two places that part at
  a field before any index do not meet: a lambda, a
  block or a local function of a call may use the
  fields that the call does not hold (`usesPlace`).
- U21: a borrow with a name, `let c = &s.child`,
  holds its place from its `let` to its last use
  (`holdsOf`, ureach.sndl). A change or a move of
  the place, of what holds it or of a part of it is
  refused when the body can come from it to a use
  (`usedAfterEvent`): the other arms of its
  alternatives are skipped, a `return` ends the
  way, and the end of a loop around a use stands
  for the next round. A change in a local function
  runs where the function is used. Through a slice
  an item may be stored. A list that a slice stores
  into (`&!` in the checked body) is not read either
  (`storedRead`), nor used by a clause around the
  block (`storedClause`). Core makes the list of the
  place unshared once, when the slice is made, so a
  second holder would see the stores.
- A view, a data type with a slice in a field, has
  `view` in its entry (`workOutViews`, tyops.sndl).
  `openLent` writes `&Column` for its name wherever a
  value of it goes, so the rules of a borrow hold for
  it. `slice` and `stores` of a local say that there
  is a slice in its type.
- U22: a call whose result is a borrow counts as a
  local with no name (`uGives`, urec.sndl). `made`
  has the arguments that the call is lent, and the
  local reaches what they reach, so U02, U10 and
  U21 hold for it as for a borrow with a name. In
  the body of such a function each value that it
  gives back (`blend.sndl`) must reach parameters
  only that are lent to it (`fromParam`,
  ureach.sndl).
- U04: a kept function or a clause of an object
  gives away nothing that it captured.

A use of a local function is a use of each local
from outside that it reaches, also through another
local function (`ulocal.sndl`). So U01, U05, U06,
U16 and U18 hold for a block that calls one. One
that is stored, returned or given to a `keep`
parameter is checked as a kept lambda is.

A resource that a pattern takes out of a value is
owned by its name, and U09 asks at the end of its
block that it went on (`scopeEnd`, ucheck.sndl). A
pattern with no part, as `None` or `[]`, shows that
the value matched is empty (event 85).

A type marked `@finish` has rules of its own
(`finishTy`, kinds.sndl). The walk that finds a
dropped parameter looks at the names of a `use` too
when their type must be finished, also a `T` marked
`resource` or `pinned`. The bodies of std/sync are left out: the
end of a scope closes what a channel holds.

U19 is for a `use` of a value that holds no
resource (`bstmt.sndl`).

```
use n = 5   // U19: bind it with `let`
```

## Named givens

`given ... as name` declares a named given. It is
in the table as an entry of the given's interface
with `gname` set to the entry of its name
(`WNamed`, one for each module and name, in
`rnamed.sndl`). A named given is never found by
its type: only `T by name` reaches it.

```
given Ord<Str> as noCase =
  .less(a, b) => a.lower < b.lower

fn f(xs: List<Str by noCase>) = ...
```

The checker's type `YBy(inner, name)` holds a
name. At the head of a type the name is not seen:
`Str by noCase` has the methods and fields of
`Str`, and a value of it is a `Str`. Inside a type
argument it counts: `List<Str>` and
`List<Str by noCase>` are two types, and B01 says
so.

A goal whose first argument has a name looks in
the givens of that name first. With none for the
interface, the default given answers. The goal of
an operator, a `for`, an index or a pattern drops
the name of its operand: a value carries no name.
In code that a derive adds the name stays, so a
field `x: Str by noCase` makes the derived givens
of its record use `noCase`. Where a set or a map
is built (`Set.empty`, `Set(xs)`, `[:]`), the goal
of its key's `Ord` keeps the name: the key is a
type argument, not a value. The set or map keeps
that `Ord`, and the runtime orders by it. A call
whose need fixes a type after `=>` gives that type
its name, even when an argument fixed it plain
first: `s.has("b")` on a `Set<Str by noCase>` asks
`Eq<Str by noCase>`.

Their rules:

- R25: a name after `by` that is not declared in
  the module, imported, or in core.
- R26: a name that gives nothing to its type: it
  has no given for the type. On a field, the
  record must also derive an interface the name
  gives. On the item of core's `Set` or the key of
  its `Map`, the name must give an `Ord`: the set
  or map keeps that `Ord` and the runtime orders
  by it. In a call, the name must answer one of the
  function's needs, unless it is part of another
  type of the call, as in `Set<T>`.
- R27: a named given whose interface requires
  another, where the name has no given of that one
  for the same type.
- R13 also reports two givens of one name that
  overlap.
- W07, a warning: an operator or a `for` on a
  local whose type names a given of that
  interface. It uses the default given.

```
alias Tag = Str by noCase
let a: Tag = "A"
a == b   // W07: the default `Eq`
```

A name is one word; `m.noCase` is not read. The
size of a given's head (R12) counts a name as one.

## Checks

`check-outcomes.sh` runs `sndl check` over the
corpus and compares each message with the kept
one, in `tests/outcomes/`. `--accept` writes them
again. The cases of the rules are in
`tests/cases.d/` and `tests/reject.d/`, and say
what they expect in a comment.

```
compiler/check/scripts/check-outcomes.sh \
  --group cases --group reject
```

`sndl test compiler/check` runs the tests of the
library. `tests/surface.sndl` has those of the
surface.

[com]: ../../docs/spec/02-comments.md
[lit]: ../../docs/spec/03-literals.md
[prim]: ../../docs/spec/04-primitive-types.md
[data]: ../../docs/spec/06-data-and-codata.md
[fmt]: ../../docs/spec/08-data-formats.md
[val]: ../../docs/spec/07-values-and-updates.md
[blk]: ../../docs/spec/09-blocks-and-control-flow.md
[pat]: ../../docs/spec/10-patterns.md
[fn]: ../../docs/spec/12-functions-and-exits.md
[rail]: ../../docs/spec/13-railway-style.md
[bug]: ../../docs/spec/14-bugs-and-assertions.md
[call]: ../../docs/spec/15-calling-functions.md
[fv]: ../../docs/spec/16-function-values.md
[eff]: ../../docs/spec/17-effects-and-providers.md
[hand]: ../../docs/spec/18-handlers-and-generators.md
[saved]: ../../docs/spec/19-saved-continuations.md
[giv]: ../../docs/spec/20-givens.md
[res]: ../../docs/spec/21-resources.md
[bor]: ../../docs/spec/22-state-and-borrowing.md
[obj]: ../../docs/spec/23-objects.md
[mem]: ../../docs/spec/24-memory-model.md
[conc]: ../../docs/spec/25-concurrency.md
[mod]: ../../docs/spec/28-modules-and-imports.md
[opq]: ../../docs/spec/29-opaque-types-and-views.md
[ct]: ../../docs/spec/30-compile-time.md
[ffi]: ../../docs/spec/31-ffi-and-unsafe.md
[api]: ../../docs/spec/32-api-evolution.md
[diag]: ../../docs/spec/33-diagnostics.md
[pkg]: ../../docs/toolchain/03-packages.md
[bld]: ../../docs/toolchain/06-builds-and-targets.md
[test]: ../../docs/toolchain/05-testing.md
[man]: ../../docs/toolchain/04-manifest.md
