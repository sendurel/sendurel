# sndl.form

`sndl.form` holds the Sequent form of the proper
compiler: its tree in memory, its text (`.sndft`),
a reader of the text, its binary form (`.sndf`)
with a writer and a reader, a checker of the
form, and the lowering from Sequent core to the
form.

A kept compiler builds it when the proper
compiler is bootstrapped, so it uses only what
that one compiles. It depends on `sndl/source`,
and for the lowering on `sndl/check` and
`sndl/core`.

## The surface

```
import sndl/form

let r = form.readModule(text)
for m in r.messages
  printError(source.render(s, m))
for f in form.checkModule(r.module)
  printError(form.findingText(f))
print(form.moduleText(r.module))
```

- `readModule(text)` gives a `ReadOut`: the
  module and the messages. A message is a
  `source` message with its range in the text.
  A broken text gives messages, never a crash.
- The reader cuts the text into lines, then
  steps over the tokens of a line one at a time
  and keeps none (`rlex.sndl`, `rstate.sndl`).
  It goes over a unit twice: first it binds the
  names, reading only the lines that bind one,
  then it builds the lines and steps over the
  types it has read.
- `moduleText(m)` writes the text, with the
  position of each line. `moduleTextNoPos(m)`
  leaves the positions out.
- `moduleSndf(m)` gives the bytes of the binary
  form, and `readSndf(bytes)` the module, or the
  exit `bad` with the reason. "The binary form"
  below has the layout. `sndfFlatUnits(m)` names
  the units whose blocks are no tree, and why.
- `checkModule(m)` gives the findings, each a
  `Finding(rule, unit, at, text)`.
- `moduleEq(a, b)` tells whether two trees are
  equal; `renumber(m)` numbers a tree as the
  reader would.
- `lowerProgram(!db)` lowers a checked unit
  and every module it reaches: one `FModule`
  per source file, linked by `symKey`.
- `keepWhen(db, modules, testing)` leaves one
  declaration of each name under `@when`, for
  the system the unit was checked for: the
  version that holds, or the default. It gives
  a message for a condition it cannot work
  out. Every build and the interpreter
  run it after the lowering.
- A `comptime` block, wherever it stands, is a
  unit of kind `global` of its own at the top
  of its module, marked `@comptime`, with the
  symbol `comptime#<file>#<n>`, and is read
  where it stood (`lcomptime.sndl`). It sees
  nothing of the code around it. Its one exit,
  `$comptime`, takes an exit that leaves the
  block. `compiler/eval` runs it before the
  program and puts its value in its place, as
  the operation `const` with the text of the
  value.
- The check of a template literal is such a
  unit too. `compiler/core` writes it before the
  call of a function marked `@checked`, as a
  `comptime` block around the primitive
  `templateCheck` with the call of the check and
  the name of the template function. The unit
  is marked `@template:<name>` and gives
  nothing.

```
var db = check.checkUnit(path, StopAll)
let p = form.lowerProgram(!db)
for m in p.modules
  print(form.moduleText(m))
```

The tool `tools/main.sndl` runs them:

```
main print <file.sndft>
main check <file.sndft>...
main lower [--fn <name>] [--no-pos]
           [--all] [--check] <path>
```

```
main binary <file.sndft> <out.sndf>
main sndf [--all] [--damage <n>]
         [--times] <path>
```

`print` reads a file and writes it again; it
takes a binary form too, and an entry of the
build's cache of forms. `binary` writes a text
as a binary form. `sndf` lowers a unit and tries
the binary form on each module; it names each
unit whose blocks are no tree.
`check` prints the messages and findings and a
line of totals. `lower` checks a unit, lowers
it and prints the text of its own modules
(`--all`: of every module), the findings and a
line of totals; `--check` reads each text back
and compares it with the tree instead of
printing it. Each exits with 1 on a mistake.

`scripts/check-lower.sh` lowers every unit of
the corpus of `compiler/check` this way, and
compares the programs of `tests/lower/` with
their pinned texts.

## The binary form

A binary form holds one module: every number,
name and position of the tree. `readSndf` of
`moduleSndf(m)` is equal to `m`.

```
let b = form.moduleSndf(m)
let back = form.readSndf(b)
  on bad(why) => return refuse(why)
```

The file is a header, a directory, then the
sections. A number of a fixed size has its low
byte first.

```
bytes  the header
4      00 73 6e 64
2      version, major: 0
2      version, minor: 2
4      features: 0
4      profile: 1, a file of the build
32     hash: 16 bytes, then zeros
4      number of sections
```

```
bytes  an entry of the directory
4      kind of section
4      flags: 1 is required
8      offset in the file
8      length
```

- The hash is of every byte after the header.
  It is the hash of `compiler/build`, of 128
  bits. It finds damage, not an attacker.
- A section starts at a multiple of 8 bytes.
- A reader refuses a version that is not its
  own, a feature it lacks, a required section of
  a kind it does not know, and a file with a
  section missing.
- The reader also takes `00 73 6E 64` as the
  first four bytes. Nothing writes that.

| Kind | Section | Holds |
| --- | --- | --- |
| 1 | strings | Every name and text, once |
| 2 | names | The module, and the table of names |
| 3 | types | Every type, once |
| 4 | declarations | The type declarations |
| 5 | code | The units |
| 6 | units | Where each unit starts in the code |
| 7 | positions | The position of each unit and line |
| 8 | locals | The names of values, slots, labels |

Inside a section a number is LEB128: 7 bits a
byte, low bits first. A signed number is
zigzag-coded first. They are the varints of
`std/encoding.binary`, and a number of more
than 64 bits is refused. A number that may be
-1 is written one higher. A list has its count
in front.

- **Strings:** the count and the end of each
  string, in 4 bytes each, then the bytes.
  String 0 is the empty one.
- **Types:** a row for each. A row names only
  rows before it.

```
0  ()        1  _
2  named: entry, count, types, arrow
3  variable: name
4  tuple: count, types
5  function: count, types, result,
   count, (name, type)..., rest
6  &T        7  !T
```

- **A class** is one byte. A pair is `14` and
  its two classes. A number of a size the table
  lacks is `15`, a byte (`0` unsigned, `1`
  signed, `2` a float) and its bytes. A record
  of three or four numbers is `16`, how many,
  and each class.

```
1 i8   2 i16  3 i32  4 i64
5 u8   6 u16  7 u32  8 u64
9 f32  10 f64 11 ptr 12 word
13 unit       14 pair       16 numbers
```

- **A unit** is its number, its parent, its
  kind, its entry, its name, its modifiers, its
  parameters, its result, its exits, whether
  `..` stands after them, its captures, the
  types of its values and slots,
  the kinds of its labels, the count of its
  blocks, then its blocks as a tree.
- **Positions** are apart, in the order of the
  code: one for each declaration, each unit and
  each line. `0` is no position. Else the line
  against the one before, signed, plus one,
  then the column.

### The tree of a unit

The blocks of a unit are written as a tree,
parent first. A block is its lines, and the
last line jumps.

- **A block that one branch uses stands in the
  branch:** `58`, its length in bytes, its
  lines. Another target is `59`, a label and
  its values.
- **The body of a loop follows its `loop` or
  `for` line:** the values it takes, then its
  lines.
- **The block of a `join` comes after the last
  line of the block that binds it,** and under
  that, what that last line holds. Of two
  labels the one bound last comes first. Each
  is the values it takes, then its lines.
- **A value is named by its distance back:** 0
  is the value bound last, among those in
  scope. A slot is named the same way among the
  slots.
- **A label of a block is named by twice its
  distance back** among the labels in scope.
  `done`, an exit and a captured label are
  twice their number in the unit, and one.
- **A scope ends with its block.** A block in
  a branch sees what was bound before the
  branch. The block of a label sees what was
  bound before the first line of the binding
  block that names the label, and the values
  it takes. For a pad of a `use` that is after
  the `use`, so the pad sees the resource. A
  label that no line of the block names sees
  what was bound before its `join`.

```
fn down(n: I64) done(I64):
  i: I64 = slot n
  join j1
  loop c2
  join j3
  $s1: I64 = load i
  $s2: Bool = eq.i64 $s1, 0
  br $s2, L4, L5
j1(drop): ...
j3(drop): ...
L4:
  jump j1
L5:
  jump j3
```

```
slot  value 0 back      ; i, of n
join                    ; j1
loop                    ; c2
  join                  ; j3
  bind  load slot 0     ; $s1
  bind  eq value 0, 0   ; $s2
  br    value 0
    block  jump label 2 ; L4, to j1
    block  jump label 0 ; L5, to j3
  label j3: ...
label j1: ...
```

The form in memory numbers its values, slots,
labels and blocks. The tree binds them in its
own order. So a unit has a short list in front
of its tree: each number bound that is not one
more than the last of its kind, as a count of
those that are, then the difference.

- **A label of the file alone.** A block that a
  jump names, or that two branches use, has no
  `join` in the form. The tree binds it with
  `18`, before the first line that all its
  uses are under.
- **A unit that is no tree** is written block
  after block, with numbers and no distances. A
  byte in front of the blocks says which: `0` a
  tree, `1` not. A unit with a block that
  nothing reaches is one, and so is a unit
  nested more than 2,000 blocks deep.

### The bytes of a line

What a line binds is
written last, after what it reads.

```
01 t = v        15 let x = v
02 drop v       16 slot
03 store        17 write
05 fun          06 join
07 loop         08 for
09 use          0A defer
0B close        0C cleanup
0D abort        0E with
10 supervise    11 taskscope
12 hold         13 release
14 put          FF 01 not built
```

```
20 jump         21 jump done
E0-EF  jump to a label 0 to 15 back
24 fail         25 call
26 br           27 switch
28 become
```

A value is an atom, or one of:

```
30 f(a)         31 r.m(a)
32 r.f          33 prim, its number
34 take         35 only
```

```
A0-BF  value 0 to 31 back
40     a value further back
41     an entry of the table of names
43 none  44 ()  45 true  46 false
80-8F  an Int from -1 to 14
48     another Int, plainly written
49 Float  4A Str  4B Char: its text
4C     an Int in another spelling
4E     place: slot, count, steps
50     a nested unit, by its number
FF 02  a literal of another kind
```

```
60 _            61 x
63 a literal    65 a case and its parts
```

After `33` comes the number of the primitive,
from `sndfPrims()`. Arithmetic takes a class and
its atoms, a compare a class and two atoms, an
operation of the form a text and its atoms.
`load`, `make`, `update`, `conv`, `wrap`, `read`
and `takefield` have parts of their own. `127`
is a word the table lacks, written by its name.

## The tree

A module, `FModule`, holds its path, its
package and module names, a table of names
(`syms`), the type declarations (`decls`) and
the units. A unit's number is its index in
`units`; `parent` is the unit around it, -1 at
the top.

```
FModule(path, pkg, module,
  syms, decls, units)
```

A name of the table, `Sym`, has a kind, a
package, a module, a name, and `on`: the type
that tells two entries of one name apart. An
atom names an entry by its index.

A unit, `FUnit`, has a kind: `UFn`, `ULam`,
`UMu`, `UObj`, `UClause`, `UTest`, `UGlobal`
or `UGiven`. Its values, slots and labels are
numbers into three tables, `vals`, `slots` and
`labels`, which keep their names and types.
A frame is three arrays indexed by them.

- Labels 0 to 3 are `done`, `bug`, `cancel` and
  `..` (`labelDone` to `labelRest`). Exit `i`
  is `exitLabel(i)`. Then come the captured
  labels, then one label per block.
- Block 0 is the entry.
- A nested unit lists what it holds of its
  parent in `captures`: a value, a slot or a
  label, as `Capture(kind, outer, inner)`. A
  captured `var` is a captured slot.

A block, `FBlock`, has its label, its
parameters and its lines. Its last line jumps
(`isJump`). The body of `loop` and `for` is the
next block, whose parameters are the carried
values; for `for` the element comes first.

Each value has a type, `FType`, and a class,
`FClass`: a whole number of 1, 2, 4 or 8 bytes,
signed or not, a float of 4 or 8, a counted
pointer, a pair of two words, a word, or unit.
A record type of one case with three or four
fields, each a plain number, and no type
parameter has the class `CWide`: its words, with
no object and no count. `wideRecords` in
`types.sndl` turns that off for every place.
`typeClass(syms, t)` gives the class where the
type alone decides it.

The helpers of `build.sndl` make a tree:
`newModule`, `addSym`, `newUnit`, `reserveUnit`,
`putUnit`, `addVal`, `addSlot`, `addParam`,
`addSlotParam`, `addBlock`, `addBlockParam`,
`emit`, `captureVal`, `captureSlot`, and
literals as `intLit`.

`walk.sndl` gives the atoms, labels and values
a line uses or binds: `lineAtoms`, `lineLabels`,
`lineVals`.

## The text

A file starts with its version and its module,
then the table of names, the declarations and
the units.

```
sndl sequent text 2
module "src/half.sndl" "app" "half"

sym @Int data "Int" in "std/core" "core"
sym @half fn "half"

fn half(n: Int) done(Int) odd(Int):  @1:1
  $s4: Int = rem.i64 n, 2  @2:8
  ...
```

- A binding line has the value's type, and its
  class in `[..]` only where the type does not
  give it.
- An operation has its class after a dot:
  `add.i64`, `read.u8`, `conv.i32`.
- A label takes several values:
  `j2(x: Int, drop):`.
- A nested unit has its number, and what it
  holds: `lam #1 (x: Int) r(()) holds sum:`.
- A position ends the line: `  @2:8`.
- A name that is a word of the text, or not of
  the form of a name, is in backquotes.

Some constructs lower to an operation of a word
the interpreter answers:

- `task` for `par`, `race`, `scope` and
  `supervise`: each branch is a nested unit, and
  the exits of the branches are the line's.
- `arm` for the operation of an arm of `select`,
  and `task "select"` for the wait. The bodies
  are blocks of the function, under a switch on
  the number of the arm.
- `callform` for a call as data, `.op(args)`,
  and for an operation as a value, `Db.op`.
- `keypath` for a key path, `.a.b`, with its
  steps as text.

The count words:

```
hold $s1
release $s1
$s1: List<Int> = take xs
put xs, $s5
$s3: List<Int> = takefield p.kids
$s2: Bool = only $s1
```

## The checker

Each finding names its rule.

- `shape`: the units, blocks and labels are in
  their places, and each block ends with one
  jump.
- `bound`: each label names a block or a label
  of the unit.
- `kind`: a jump gives a label as many values
  as it takes.
- `exit`: the exits of a call match the callee,
  and `..` stands only where the unit has a
  rest.
- `name`: each value is bound once and named in
  its table.
- `class`: the values of a jump and the operands
  of an operation have the classes they take.
- `order`: on every path a value is bound
  before its use, and a slot is made before it
  is read.
- `count`: `take` and `put` name a slot or a
  place, `hold` and `release` a value with a
  count or a module value, and `only` gives a
  Bool.

The call of a function of the same module passes
as many exits as the function lists.

That each value is released or handed on once
on every path is not checked here: that is the
pass `counts`.

## The tests

`tests/` has test blocks for the tree, the
reader and each rule. `tests/cases/` has a file
for each kind of line, with its source as a
comment at the top.

```
sndl test compiler/form
sndl build -o out/p3/form \
  compiler/form/tools/main.sndl
compiler/form/scripts/check-text.sh
```

The script reads and writes each case, compares
the bytes, and runs the checker on it.

```
compiler/form/scripts/check-sndf.sh --damage 8
```

`check-sndf.sh` tries the binary form on every
unit of the corpus of `compiler/check`: the
bytes of each module must read back to an equal
tree, and its text read back must give the same
bytes. With `--damage` each module is damaged,
with its hash made right again, and read: the
reader must refuse it or read it.
