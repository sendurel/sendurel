# sndl.eval

`sndl.eval` is the interpreter of the Sequent
form: it runs the modules that `form.lowerProgram`
gives, or a module read from a `.sndft` text. It is
what `sndl eval` runs a program on, and the
engine of compile-time code. `sndl run` and
`sndl test` build native code.

It depends on `sndl/source`, `sndl/syntax`,
`sndl/check`, `sndl/form` and `sndl/passes`.

## The surface

```
import sndl/eval

let p = eval.load(fp.modules)
var m = eval.machine(p)
let u = eval.entryUnit(p)
let o = eval.runUnit(!m, u, [])
print(eval.outcomeText(p, o))
```

- `load(modules)` links the modules by the key
  of each symbol: a `Prog`. A symbol with no unit
  is a builtin, answered by a host function.
- `machine(p)` makes a machine. Its fields
  `limit` (steps, 0 for none), `maxDepth`
  (frames), `system` (the console, the
  environment, the clock), `args`, `program`,
  `testing`, `debug`, `os` and `arch` may be set
  before a run. The last three are what `build`
  says to the program.
- `runUnit(!m, u, args)` runs unit `u` to its end
  and gives an `Outcome`: `ODone(v)`,
  `OBug(message, attached)`, `OExit(name, v)`,
  `OCancel` or `ONotBuilt(what)`.
- `runProgram(!db, program, args, limit)` lowers
  a checked unit, runs compile time and then
  `main`. It gives the exit code and the count
  of steps.
- `programForms(db, ready)` is its first half:
  it lowers the unit and runs compile time, and
  gives a `Compiled`. `ready` has modules that
  went through compile time before, as those of
  core, with the names `@when` gave: they are
  joined after the unit's own and no compile
  time runs in them. `readyOf(ct)` takes them
  out of a `Compiled`.
- `runForms(ct, program, args, limit)` is the
  second half: it links the modules and runs
  `main`.
- `findUnit(p, name)` finds a top unit by name;
  `entryUnit(p)` the unit marked `@entry`.
- `testBlocks(p, paths)` lists the test blocks
  of the files given, each with its mark
  (`skip`, `failing`) as the form has it;
  `notBuiltOf(p, u)` names
  what a unit reaches that is not built;
  `testLine` and `totalsLine` write the lines of
  `sndl test`.
- `outcomeText(p, o)` writes an outcome.

## The machine

A frame is an object on the heap: the values,
slots and labels of its unit. A continuation is
a value: a label of a frame with the context it
restores, an exit that goes on to another, the
end of a run. Giving a value to one is a jump.
The machine is one loop over a frame and a line,
so a deep recursion of the program does not use
the host's stack.

- A call or a turn of a loop is a step. Past
  `limit` steps a run ends in the bug `the limit
  of steps is passed`. Past `maxDepth` frames it
  ends in `the stack is full`.
- A value has the meaning of the language: a
  whole number of any class is the bits of an
  Int, and the class on a line says its width;
  floats round to `F32` where the class says so;
  a map and a set keep their keys in order.
  Nothing is counted or freed: `hold` and
  `release` do nothing, `only` gives true.
- A handler captures the part of the run between
  it and the operation. One `resume` moves the
  part; a later one runs on a copy of the part as
  it was captured (mode `multi`). A clause that
  does not resume drops the part, and its
  cleanups run.
- A clause that keeps `resume` (returns it, or a
  value that holds it) leaves the part waiting.
  `k.resume(v)` runs it under a new handler that
  handles no operation: the handler does not
  travel with it, and the answer, the bug and
  the exits of the part are those of the call.
  `k.copy()` of a `@multishot` operation gives a
  second continuation; each resume runs on its
  own copy of the part. One that is dropped is
  canceled under such a new handler too, at
  the last use of the value that holds it, as in
  native code: `kept.sndl` looks before a line
  while continuations wait. It passes by those of
  a `@multishot` operation, which have no
  cleanup.
- At load, a line that moves, compares or adds
  numbers, reads a field, an item or a size, jumps
  or calls becomes a compact form with its
  operands and names resolved (`fast.sndl`). A
  load, the work and the store after it are often
  one. A line that its compact form cannot run,
  as one that ends in a bug, runs from the form.
- A value read for the last time is moved, so a
  list with one holder changes in place. For
  `o.items .= push(x)` the field is empty while
  the list changes, where nothing can read it
  (`inplace.sndl`).
- A map and a set keep their keys in parts of at
  most 64 (`rows.sndl`): a key put in or taken
  out copies its part, not the whole.
- A `resume` that is all a new handler's block
  does, as in `next` of a `pull`, moves the part
  under that handler itself. So a generator walked
  this way does not grow. A walk for a kept
  continuation passes by values whose type can
  hold none, as a list of records of numbers.
- A provider (`with`) and a handler stand in the
  context of a frame; an operation finds the
  innermost one of its effect, else the effect's
  default given, else the host.

## Tasks

A task is a continuation that waits in the
machine's scheduler. `par`, `race`, `select`,
`scope`, `supervise`, `timeout`, `shield`, `spawn`,
`parMap`, the channels of `std/sync`, `sleep`
and `giveWay` are host functions of the
scheduler.

- A program with no provider of `Async` runs
  with the default scheduler: its tasks run in
  the order they became ready.
- `with deterministic(seed)` sets a scheduler
  of the program. Seed 0 is that order; another
  seed picks among the ready tasks at each point
  where a task waits.
- A spawned task starts when its owner waits.
- A `select` stands in the queue of each of its
  channels and on its timers, with the number of
  the arm. The first that can go through makes
  the other entries void.
- Time is virtual: when every task waits on a
  timer, the clock jumps to the next one. The
  virtual time of `deterministic` starts at its
  `start`, and `sched.clock` reads it.
- When every task waits and no timer is set,
  the run ends in the bug `every task waits and
  no timer is set`, naming what each waits on.
- A cancel lands at the next point where the
  task waits, outside a `shield`. Code between
  two points runs to its end.

`scripts/programs/tasks.sndl` tests these
rules.

## Compile time

```
let fp = form.lowerProgram(!db)
let ct = eval.compileTime(db, fp.modules,
  testing)
for msg in ct.messages
  printError(eval.messageText(msg))
let p = eval.load(ct.modules)
```

`compileTime` is the pass between the lowering
and the run. The checker needs no value of a
`comptime` block, only its type, so the blocks
run after checking, on the form.

- `@when`: of the declarations of one name, the
  one whose condition holds for the build is
  kept, or else the one with no condition. The
  interpreter and the blocks keep that one where
  there is one. The build is for the
  system the unit was checked for, a console app,
  debug or release as `debug` says, and a test
  run when `testing`. The others lose their
  symbol, and each module names the one kept.
  None or two kept is a message.
- A `comptime` block is a unit of its own,
  marked `@comptime` (the form's
  `lcomptime.sndl`). So is a module value that
  calls `embed`, `embedDir` or `embedHash`.
  So is a constant of a refinement, `Port(80)`,
  marked `@check` too, whose message says that
  the value does not fit.
  So is the check of a template's fixed parts,
  marked `@template:<name>` too with the name of
  the template function: its message says that
  the function refuses the template, with the
  text of the exit or the bug.
  Each runs once, on a machine with no system:
  a call of the console, the clock, a file of
  the host or the system's random numbers is a
  message that names it.
- A run that reads the value of another
  `comptime` unit not made yet stops; that unit
  runs first, and the reader runs again from
  its start. So a value is made in the order of
  use. A block that comes back to itself is a
  message that shows the chain:

```
this comptime block needs its own
value: `a` (t.sndl:5) reads `b`
(t.sndl:6), which reads `a`
(t.sndl:5)
```

- Each block has its own count of steps: a
  million, or `@limit(steps: n)` on the declaration
  around it. Its value has at most 16,777,216
  parts, each counted once for each place that
  holds it, or `@limit(parts: n)`. A bug, an
  exit, a limit, or a value that is no constant
  is a message at the block.
- The value becomes a line `const` of the
  form, with the text of the value
  (`ctconst.sndl`): a function is its unit and
  what it captures, and a cell, a continuation,
  a provider of the system or a `Shared` value
  is no constant. A `lazy` value is one: its
  block runs in the program, at the first `get`,
  unless the `comptime` block ran it.
- `compileTime(db, mods, testing, native: true)`
  gives the text native code holds
  (`ctnative.sndl`): the names of the code, the
  layout of each case, the size of each float.
  sndl.build and the machine tool use it. A
  value native code can't hold as data is a
  message at the block.
- A run that read `build`, or a value whose run
  did, marks its unit `@build`: the value holds
  for this build.
- `embed`, `embedDir` and `embedHash` read from
  the package root: the nearest folder with a
  `package.toml`, or the file's own folder for a
  file the checker reads alone.

`runInclude` (`ctinclude.sndl`) runs the block of an
`include`, which the checker gives as a unit of its
own. It is the `maker` of `check.loadUnit` for a
caller with no cache. `Compiled` has the value of the
block in `included`, and in `embeds` the files that
the blocks of a run read.

### Known calls of a derive

```
var db = eval.checkKnown(target,
  check.StopAll, testing)
```

`checkKnown` (`ctknown.sndl`) checks a unit
with the known calls of its derives worked out
on the machine. The checker gives each call a
derive needs as known, as `snake("userId")`, as
a question: a `comptime` value of the derive's
module. The unit is lowered, compile time runs,
each question runs on a machine with no system
under its own limit, and the unit is checked
again with the answers. An answer can lead to
a new question, so this goes on, for eight
rounds at most. An answer is a number, a text,
a truth value, `()` or a list of them. A
question that fails is a message at the
`derives` line.

With `core`, the surface of the core library,
the unit is checked with core read from it.
`checkKnownOf` checks a unit that
`check.loadUnit` loaded, with any module read by
its surface. When a derive has a question, every
module is read from its files, since the question
runs on the whole program. When a rule asks for a
body that was cut, that module is.

## The part a run reaches

`shaken` (`shake.sndl`) gives a program with the
code of the units that a run of its `main` can
reach, for a caller that keeps the program for its
next start. A unit reaches what its lines name and
the units inside it. The machine finds some givens
by a key it makes while the program runs, so `Eq`,
`Hash` and `Add` of every type stay, and so do all
givens of a type once one of them is reached. A
unit that goes keeps its number.

## Host functions

The builtins of core and of the packages the
suite reaches are answered by the interpreter, by
the key of the symbol without its module
(`std/core:I64.toU8`, `std/core:Seq<List<T> =>
T>.size`). A builtin with no host function is the
bug `not built: builtin <key>` when it is called.

A host function gives a value, a bug or an exit.
To call code of the program, as `print` calls a
`Show` of the program or `expectBug` runs its
block, it gives the call and the host function
that takes its value; the machine makes the call
and goes on there. The host never calls itself
for the program, so the program's depth stays on
the heap.

The functions of core whose body is only
`notImplemented()` (`print`, `upper`, `decode`,
`toList`, ...) are answered by the host.

Some values are the host's:

- A key path `.a.b` is the list of its steps.
  Calling it on a value gets the field; `+`
  joins two paths; `get` and `set` read and
  write through it.
- The handler over a whole effect of core is
  the host's: `.op(args)` is a call as data,
  `Db.op` an operation as a value, and a
  provider made by `answering(f)` makes the
  call of each operation, runs `f` and takes
  its answer. An answer for another operation
  is the bug `the answer is for .x, and the
  call was .y`. `send` calls the operation on
  another provider. The mocks of std/test are
  Sendurel code on top of it.

`hash` is SipHash 1-3 under a key of two words,
as native code computes it, so both give the same
number under the same key. The key is drawn at
the machine's first run: the number in
`SNDL_HASH_SEED` and zero, or two words of the
system's random source. A part whose type has a
`Hash` the program wrote is hashed by it.

The bytes of a `Secret` are wiped when the run
ends, before they are freed. A secret's bytes
are not wiped when the secret goes out of scope,
and a copy the program made of them is not
wiped.

## What is not built

A program that reaches one of these ends in a
bug whose text starts with `not built:`. A test
block that reaches one is `not built`, and not
a failure.

- Processes: `start` and `signals`. `run` takes
  no other `dir`, `env`, `limits` or `priority`.
- `Host`: its limits on Linux and Windows, and
  on Windows and macOS the facts the system
  gives only by a call, as the memory of the
  machine and the groups of the user.
- Files: `makeHardLink`, `owner`, `setOwner`, `modify`,
  `setModified`, `writeAt`, `setSize`, and `lock`,
  `tryLock` and `unlock` of a file.
- Memory: the address of an array, and a read or
  a write through a pointer.
- `std/terminal` on the real screen.
- A second `resume` of a handler whose operation
  is not `@multishot`.
- An operation whose handler is not in reach.
- A range with no end that is walked through its
  given, in a generic function.

A call of a function of C is a bug too, which
says that only native code calls it.

## The tool

```
main run [--steps] <target> [args]...
main test [--steps] [--values <n>]
          [--seed <n>] <target>...
main sndft <file.sndft> [--fn <name>] [--steps]
         [args]...
main derived <target>
```

- `run` checks the target (a message stops it),
  lowers it, runs compile time (a message stops
  it) and runs `main`. The exit code is
  `main`'s; a bug is 101.
- `test` runs each test block and writes the
  lines `sndl test` writes: `pass`, `fail`,
  `not built`, `skip`, `xfail`, a line
  of totals, and for a package `== <file>` and
  `all:`. A message of compile time inside a
  test block refuses that block, as one of the
  checker does; one outside stops the file.
  `--values` says how many values a law or a
  property takes, and `--seed` picks others.
- `sndft` reads a module of the form and runs a
  unit of it: the one named, else the first
  function.
- `derived` prints the code compile time adds
  to the target before it is checked: each
  derived given, and each declaration that
  reads `package`.
- `--steps` writes the count of steps on stderr.
- `SNDL_EVAL_LIMIT=<n>` in the environment ends
  each run past `n` steps.
- `SNDL_EVAL_SURFACE=1` makes `test` read the
  core library from its surface, for every
  target but core itself. A target that needed
  the files of core is named on stderr.

Build it from the root:

```
sndl build -o out/p3/eval \
  compiler/eval/tools/main.sndl
```

## Checks

- `tests/eval.sndl`: the run lines of the cases
  and the rules of the machine. Run
  `sndl test compiler/eval`.
- `tests/cases/*.sndft`: modules of the form with
  lines `// run: <fn> [args] => <text>`.
  `scripts/check-cases.sh` runs them with the
  tool.
- `scripts/comptime/*.sndl`: what compile time
  says inside `test`, with lines
  `// error: <text>` the tool must write.
  `scripts/check-comptime.sh` runs them. The
  programs that compile time refuses stand in
  `tests/reject/`.
- `tests/check-suite.sh --eval`, at the root, runs
  every test block of `std/*` and `tests/` with
  the tool, and compares the outcomes with the
  kept ones in `tests/outcomes/interpreter.txt`.
- `scripts/check-laws.sh` runs `test` on the
  package `tests/laws.d/`, whose givens keep and
  break laws, and compares the outcome of each
  block. `SNDL=<tool>` runs it as native code.
- `scripts/check-programs.sh` runs the test
  blocks of `scripts/programs/`, and some
  programs of the native tests, whose output and
  exit code must be the same here.
- `scripts/check-hash.sh` runs the native cases
  of the keyed hash with the tool and compares
  them with the output of native code.
- `scripts/check-secret.sh` runs the programs
  under `scripts/secret/` with a hook on `free`
  and checks that a secret's bytes are wiped.
