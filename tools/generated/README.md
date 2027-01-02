# Generated programs

This tool writes random valid Sendurel programs. It
runs each one three ways and reports every
difference and crash:

- on the interpreter, `compiler/eval`;
- as a native program, with freed memory
  overwritten and live objects counted;
- on a model of the reference in Python.

It is not part of the normal test suite.

## Run it

```
just generated
just generated --seed 5000 --count 1000
just generated --quick --count 1000
just generated --shrink 5129
```

`just generated` calls `run.py`, which needs
Python 3 only. Build the two programs it tests
first, and again after a change of the compiler:

```
tools/generated/build.sh
SNDL=path/to/sndl tools/generated/build.sh
```

With no `SNDL`, it takes `out/p9/sndl`. To test
another checkout, set `TREE` to its folder, and
`SNDL` and `EVAL` to its two built programs.

- One number, the seed, gives one program. The
  same seed, `--size` and `--off` always give the
  same program, until the generator changes.
- `--quick` leaves the native programs out. It
  is about four times as fast.
- `--show SEED` prints the program.
- `--shrink SEED` makes a failing program
  smaller while it still fails in the same way.
  It writes `out/gen/found/SEED.sndl` after each
  round, so it can be stopped at any time.

## Large maps

One program in five has a map or a set of 65 to
about 3,600 entries, the form that core keeps as a
tree. It grows in a loop, falls to a few entries,
and at times grows again. Older versions are kept
in a variable, a list, a function or a task, and
are read after the map changed. Some keys are of a
type whose `Ord` ends in a bug, in the middle of a
put, a remove or a read. The bug is caught, and
the map is used further.

```
just generated --maps
just generated --off bigmaps
```

- `--maps` puts one in every program.
- `--off bigmaps` leaves the shape out, and
  `--off mapbug` only the keys with a bug.
- The last line of a run counts the programs in
  which the model saw a map pass 64 entries, come
  back to 32, change while it was shared, or end
  in a bug of its `Ord`.

## Ranges

`ranges.py` tries ranges of ten integer types,
mostly near the ends of the type, with steps and
`.reverse`. Each range is used in about 23 ways,
such as a loop, `toList`, `has` and `take`. Both
sides are compared with Python's whole numbers.

```
python3 tools/generated/ranges.py --count 400
```

It leaves out a step of 2^63 or more, which a
range refuses.

## Quoted code

`quoted.py` gives random lambdas over two numbers
to functions that take a `Code<F>`. Each prints
the source, the tree as `std/code` shows it, and
what the compiled function gives. A lambda names a
`let` and a `var` of the function around it. The
functions read the code in three orders, and one
passes it on while it holds the function. Both
sides are compared with a model in the script.

```
python3 tools/generated/quoted.py --count 400
```

## Vectors

`vectors.py` tries the operations of vectors and
masks on every lane type and size. A case is a
chain of about 12 operations, whose values start
near the ends of the type. An operation stands in
the function, in one of its own or in a loop. Both
sides are compared with a model of the lanes in
Python, bit by bit. A NaN counts as a NaN, whatever
its bits.

```
python3 tools/generated/vectors.py --count 480
```

`--only sum,pick` keeps to some operations, and
`--steps 30` makes longer chains. `--bytes 16`
starts from vectors of 16 bytes only. With
`--target linux-arm64-musl --wrap qemu-aarch64` the
native side is ARM64 under qemu.

## Kinds of values in lists, arrays and maps

`held.py` tries 14 types, alone and in 11 forms: in
a tuple, a record of one field, a generic record, an
`Option`, a case. Each of these kinds of values goes
through 38 operations of lists, arrays and maps, such
as a store, `with`, `swapAt` and a sort. Each
operation stands in code for the type and in generic
code.

```
python3 tools/generated/held.py
python3 tools/generated/held.py --kinds F32x8
python3 tools/generated/held.py --twice --every 9
```

`--twice` puts one form in another, which makes about
1,500 kinds, and `--every 9` takes one in nine.
`--only swapAt,sortBy` keeps to some operations.

## Tasks on several threads

`threads.py` puts `threadPool(4)` in the place of
`deterministic()`. It runs each program that has
tasks six times, 40 rounds each. It reports a
crash, a run with no end and an object left
alive. The order of the tasks is free, so it
only counts the programs whose lines change.

```
python3 tools/generated/threads.py --count 400
```

## Values over a wait

`waits.py` writes functions with many locals of
every kind, which wait in loops, branches,
function values and in-out calls. A wait gives
way to other tasks, or performs an operation
whose clause resumes once or twice, at once or
from a kept continuation. A value that is lost or
wrong after a wait changes the number that the
unit prints. The same unit in Python says what is
right, and four threads must give what one gives.

```
python3 tools/generated/waits.py --count 600
```

- `--seconds N` starts no new program after that
  time, and `--keep DIR` keeps those that fail.
- `--show N` prints one unit.
- `--target linux-arm64` runs them under qemu.
- With `MACHINE` set to the machine tool, that
  builds them in place of `sndl`.

- `--apart` also finishes two copies of a block on
  two threads.

It leaves out an operation inside a block of
`expectBug`, which cannot be copied yet. A leak is
reported for a batch, by its first unit.

## Values given back

`giveback.py` writes small functions and methods
that take or make a value, put it in shared
collections and give it back. They are short, so
a wrong register shows as a wrong result. One in
three reads an item out of a collection instead, in
a clause of a given, an operation or a function. One
program holds 25 of them, and 400 take about a
minute.

```
python3 tools/generated/giveback.py
```

- `--target linux-arm64 --wrap qemu-aarch64` runs
  them as ARM64 programs.
- `--show SEED` prints the program of one.

## Loops over a lent variable

`lentloops.py` writes generators that have a part
of a variable in-out, and `for` loops over them
whose body gives that variable other values. A
model in Python says what is right.

- The generator gets the part itself, or through a
  function value or generic code.
- It may get a part of a second variable.
- The loop may be over a local function, which may
  change the variable by its name.
- The index of an item may be a number that the
  body changes.
- A value may wait in a `yield` before it is
  stored.

```
python3 tools/generated/lentloops.py --eval
```

- `--eval` runs the interpreter as well.
- `--target`, `--wrap` and `--show` are as for
  `giveback.py`.

## Objects and providers

`objects.py` writes objects that are made under one
provider and called under another. Its model says that
a clause runs where its object was made, that a block
an operation is handed runs where the call is, and that
a `yield` in a clause goes to the `for` or the provider
of `Yield` around the place where the object was made.

```sh
python3 tools/generated/objects.py --count 400
python3 tools/generated/objects.py --shapes y
python3 tools/generated/objects.py --show 85
```

`--shapes` names what a program may have beside plain
clauses. Without it a program may have all four, and
`--shapes ''` leaves them all out.

- `b`: a block handed to an operation.
- `k`: an object that keeps a function.
- `y`: a clause that yields.
- `h`: an object made where a `handle` or a `for`
  answers an effect, and called under another provider.

Try one shape at a time first, since a program with a
fault in one of them hides the others. `--seed`,
`--jobs`, `--eval`, `--target` and `--wrap` are as for
`lentloops.py`, and `--show` prints a seed's program
with what the model says. It leaves out programs that
get too long, so it runs fewer than `--count`.

## Arrays of longer records

`longrecs.py` writes functions that read, change and
store records of eight numbers, and fields of them, in
arrays, slices, lists, variables and values. Some lines
need an object for the record, and an index may be out
of range.

```sh
python3 tools/generated/longrecs.py --count 400
```

It has the options of `objects.py`, but for `--shapes`.

## Local functions

`localfns.py` writes functions inside functions, loops,
lambdas, blocks of `supervise` and clauses of objects.
Their parameters have defaults, and calls name their
arguments in any order. Its model says that the
arguments run in the order they are written, and then
the defaults that are needed.

```sh
python3 tools/generated/localfns.py --count 400
```

It has the options of `objects.py`, but for `--shapes`.

## Resources and patterns

`patterns.py` writes functions that open resources,
bind them with `use`, match them, move them in `par`,
`race`, `supervise`, `scope` and loops, and leave in
all ways. Each resource counts its opening and its
close, and both are compared after each run.

```sh
SNDL=out/gen/sndl python3 tools/generated/patterns.py
python3 tools/generated/patterns.py --change
```

With `--change`, each function gets a small random
change. The checker may refuse it then. What it takes
still closes each resource once.

## What it reports

One line for each program that is not right:

- `refused`: the checker gives a message. The
  generator writes programs it holds to be
  valid, so it is a fault of one of the two.
- `no build`: only the native build stops.
- `interpreter crash` and `native crash`: a
  signal, a freed object in use, or no end
  within the time.
- `differ`: the two sides print different
  lines, or end differently.
- `both against the model`: the two sides agree
  and the model does not. Both share the checker
  and the lowering, so they can be wrong
  together. The reference decides.
- `leak`: objects are alive at the end.

A checker message that asks for a type to be
written is a limit and no fault. The last line
counts those as `limit`. The command ends with
code 1 when it reported a line, and with 0 when
it did not, so it can be a regular check.

## Known faults

The table `KNOWN` in `run.py` names the faults
that are known. The generator leaves out what
shows them, or the runner does not report them.
`--off` lists the names that are left out, and
`--off none` leaves out nothing. When a fault is
fixed, take its name out of the table. An empty
table leaves out nothing.

## The files

- `gen.py` writes a program as a tree. It goes
  by types: it is asked for an expression of a
  type, in a context that says which names,
  exits and effects may be used.
- `ir.py` has the tree and its text, and the
  small functions that each program may call.
- `bigmaps.py` writes the shape of large maps.
- `model.py` runs the tree by the reference.
- `run.py` builds many programs as one, runs
  them and compares.
- `ranges.py` tries ranges of integers.
- `quoted.py` compares the tree and the value of
  quoted code.
- `vectors.py` tries operations on vectors.
- `held.py` stores kinds of values in lists, arrays
  and maps.
- `longrecs.py` runs code over arrays of records that
  they have in line.
- `threads.py` runs tasks on several threads.
- `waits.py` holds many values over a wait.
- `giveback.py` runs functions that give a value
  back.
- `lentloops.py` runs loops whose body changes what
  the generator has in-out.
- `objects.py` runs objects made under one provider
  and called under another.
- `localfns.py` runs local functions with defaults and
  named arguments.
- `patterns.py` runs functions that match and move
  resources.
- `shrink.py` makes a failing program smaller.

A new construct needs three parts: a way to
write it in `gen.py`, its text in `ir.py`, and an
`e_` function in `model.py`.

## Not covered

What `run.py` does not write:

- `select`, `scope` and seeded schedulers. The
  model has no channels, so a program with one
  is only compared between the two sides.
- Saved continuations, which `waits.py` has, and
  `pull` and key paths.
- Compile-time code, foreign functions, arrays,
  text by characters, and most of the library.
