# sndl.passes

`sndl.passes` holds the passes over the Sequent
form that come after the lowering: `counts`,
which places the counts of objects, with the
rule that checks them, and the passes that
make the form smaller and faster.

A kept compiler builds it when the proper
compiler is bootstrapped, so it uses only what
that one compiles. It depends on `sndl/form` and
`sndl/check`.

## The surface

```
import sndl/passes

let pol = passes.plainPolicy(m)
let m2 = passes.countsModule(m, u => pol)
for f in passes.checkModuleCounts(m2,
    u => pol)
  printError(form.findingText(f))
```

- `countsModule(m, polOf)` gives the module
  with `hold`, `release` and `take` lines in
  its units.
- `captureDescs(m)` gives the module with each
  nested unit capturing the descriptors of the
  type variables its values use, from the unit
  around it. Run it before `countsModule`, so a
  lambda or a clause in a generic function
  counts those values.
- `checkModuleCounts(m, polOf)` checks them: a
  value released twice, a leak, a use after
  the last count.
- A `Policy` gives what the level below knows:
  which arguments a call keeps, which results
  are fresh, which items of a `for` are owned,
  which words are objects. `plainPolicy` knows
  only the form; the machine level gives its
  own (`machine.machinePolicy`).

## The passes

Each pass takes a module and gives a module.
`passModule` runs them once, in this order:

```
chains
arms
loops
append
consts
counts, with parts and place
slots, inline, known, forward
inline, known, forward
early
```

No pass runs again until nothing changes.
`passModule(m, polOf, false)` runs only
`counts` with `place`; the machine's flag
`--no-passes` asks for that.

- `arms`: a `switch` whose last arm goes on to
  ask the same value again takes the arms of
  that one. So the derived givens, which ask for
  one case after the other, make one `switch`.
- `chains`: calls of core's walks, as
  `xs.map(f).filter(p).sum`, become one `for`
  with the lambdas in its body. `stepOf` knows
  the walks by their names, and `lastRun` cuts
  a chain where two steps may not run in turns.
  `quiet.sndl` says what a step does besides
  giving a value: it reads the function of the
  step, and through a `World` the functions of
  the program that this one calls. The pass
  takes the modules of a program at once
  (`chainsProgram`), before they are linked,
  and gives the cuts as `ChainNote`s. A lambda
  put in place leaves the module. The new `for`
  stands in the block of the last step, the
  lines after that step in the block where the
  loop ends. The label of the body is the label
  of the next round, as in a `for` of the
  source.
- `loops`: a `for` over a range of whole
  numbers written in it, `a..b` or `a..=b`
  with `.by(s)`, `.reverse`, `.reverse.by(s)`
  or `.by(s).reverse`, becomes a `loop` that
  counts. No range is made. The direction and
  a range with no value are decided before
  the loop, and no round adds past the end of
  the type: a round stops when less than a
  step is left. A step that is not written as
  a number above zero is tested before the
  loop. The label of the body stays the label
  of the next round, so a `continue` needs no
  change. Any other range stays a range: one
  in a `let`, one of a type variable, a `by`
  of a range that has a step. It runs before
  `counts`, which then places no count for
  the range. Between the range and the `for`
  may stand lines that cannot stop.
  When the ends and the steps are written as
  numbers and the walk has at most 8 rounds,
  the body is written once for each round
  instead, with no test and no jump back, if
  the rounds have at most 128 lines together
  (`unrollRounds`, `unrollLines`). The number
  of the round stands where the body reads
  it, and arithmetic on it with another
  number is worked out. A body stays a loop
  when it holds a loop, a function, a handler
  or a cleanup.
- `append`: `xs.push(x)` and `xs + [x]` become
  one line `push xs, x`, and `+` of two lists
  or of two values of `Bytes` a line `lcat`.
  No list of one item is made, no given is
  called, and `counts` sees that the line
  keeps `xs`, which then grows in place.
  `xs.take(n)` and `xs.drop(n)` become a line
  `slice`, so they cut in place too.
  The joins that begin with a read of a
  variable go down to the line that uses
  them, so `out = out + a + f(x)` grows `out`
  in place after the call.
- `consts`: a list, a tuple, a map, a set or
  a case of data whose parts are constants
  becomes one line `const`, which the machine
  writes as data of the object. A map or a
  set is put in key order; its keys are whole
  numbers or texts, and its `Ord` is none or
  one of core for them. A case is of a data
  type of the same module with no type
  variables. It runs before `counts`, so a table
  of thousands of rows is one line for `counts`.
- `parts`: the last reads of the fields of a
  record stand together, before a line changes
  one of the fields. `Q(q.items + [x], q.n + 1)`
  then gives `q` up before the list grows, and
  the list has one holder. Only the reads move:
  what can stop stays where it was. It runs
  inside `counts`.
- `place`: a store into a slot or a path of
  it becomes `take` and `put`, so a list or a
  record with one holder is changed where it
  is: `b.items .= push(x)` too, where the old
  value is read down the same path. The slot
  keeps its value while the new one is worked
  out. The take stands at the first line from
  which nothing can stop before the store
  (`steady.sndl`): no call, no arithmetic with
  a check, no index out of range. So a bug, an
  exit or a clause that does not resume leaves
  the variable as it was, and other code that
  reads it meanwhile finds its value. A slice
  of a list, and a key put into or taken out of
  a map or a set, can stop themselves: the line
  `probe` before them checks the bounds or
  compares the key while the slot is full, and
  the change after it cannot stop. It also makes
  a module value the change reads. Where no
  such line exists, as at `x .= f(1)` with a
  function of the program, the old value is
  copied. A path goes through fields, items of
  a list and values of a map. A value of a map
  is changed in place only when its key was
  read, since a new key has no place yet. An
  index worked out twice, as in
  `s[top - 1] = put(s[top - 1], x)`, is one
  place when nothing between changes its parts.
  A variable that a lambda takes is the frame's
  own until the line that makes the lambda. A
  store of a whole new value lets the old one
  go at the store, for the same reason. A read
  of a field of a record the frame holds,
  whose value goes back into the record by
  an update of the same field, becomes
  `takefield`: `p with (kids: p.kids.push(k))`
  pushes onto the only holder. It runs
  inside `counts`.
- `slots`: a slot of the frame whose value has
  no count, and that nothing captures or
  lends, becomes values on labels.
- `inline`: a function of the same package
  of at most 12 lines, counts left out, takes
  the place of its call; a join that one jump
  reaches takes the place of the jump. A
  function marked `@inline` has no limit of
  lines, and one marked `@noinline` is never
  inlined. A function of another file of the
  package is reached when the machine runs
  the passes over the whole program
  (`firstRound`, `packageLenders`,
  `optimizeRest`): its lines take the place
  of the call, and the entries they name are
  added to the module. `passModule` alone
  reaches the same file only.
- `known`: a test whose value is known decides
  it: a `br` on a Bool written out, a `switch`
  on a literal or on a case built in the unit. A
  compare of two whole numbers written out is
  its answer.
- `forward`: a label that only passes its
  values on is the label it passes them to.
- `early`: an in-out variable gives up its old
  value sooner, where `inline` showed that
  nothing between can stop. `xs .= more(1)` with
  a small `more` that pushes then changes the
  list in place. The two lines `take` and
  `release` move up over the lines `steady.sndl`
  allows, and from a join to each jump there. The
  same for a field of an in-out record. A store of
  one item of a list can stop by its index alone:
  a `probe "item"` looks at the index first, and
  the two lines stand behind it.

Each pass keeps the place of each line. After
one, `tidy` takes out what no way reaches and
renumbers. The checker of the form and the
rule of the counts read the result.

## The rules of counts

- A value has a count when its class is an
  object, or a word whose type variable has a
  descriptor in the unit. A pair has one when
  either word does; in a tuple of two, a word
  of a type variable counts by its
  descriptor.
- A parameter is owned, but for givens,
  descriptors, `self`, the parameters of a
  clause and of a default, every parameter of
  the runtime, and those the machine finds to
  be only read (`FUnit.lentAt`, filled in by
  `lends.sndl` of `sndl/machine`): those are
  lent.
- A part of a lent parameter or of a capture
  that the unit only reads has no count of its
  own: a field, a part that a `switch` binds,
  an item of a list or a set in a `for`
  (`borrows.sndl`). A parameter of a block has
  none when each jump to it passes such a part.
- A value dies after the line of its last use.
  A use that keeps it takes its count; the
  last such use takes the value's own.
- `fun` lines that follow each other are made
  together; their counts come after the last.
  A function made by `fun` holds what it
  captures with counts, but not itself.

## Commands

```
main counts [--fn f] [--no-pos] [--passes]
  [--each] [--all] [--quiet] <path>
main stats <path>
```

`counts` prints the form with its counts, then
what the rule finds and what the checker of
the form finds; the exit code is 1 when either
finds something. `--passes` runs every pass,
`--each` does that and checks the module after
each pass too, so a finding names the first
pass that leaves it,
`--all` takes every module the program uses,
and `--quiet` prints only the findings.
`stats` counts what the lowering left
unbuilt.

## Checks

```
sndl test compiler/passes
compiler/passes/scripts/check-counts.sh
compiler/passes/scripts/check-passes.sh
compiler/passes/scripts/check-loops.sh
compiler/passes/scripts/check-chains.sh
compiler/passes/scripts/check-left.sh
```

`check-loops.sh` runs a program of loops at the
ends of the number types with the passes,
without them and on the interpreter, and
compares what the three print.
`check-chains.sh` does the same with a program
of random chains, whose steps print, leave by
an exit, end in a bug or read a variable. Its
two arguments are the number of chains and the
seed.
`check-left.sh` counts the lines that the
passes leave of the programs under
`tests/left/`, as each `// left:` line says
them.
`check-passes.sh` runs every pass over the
programs of `tests/` and the native cases of
`compiler/machine/tests/native.d/`, and checks
the module after each pass and the result. The programs
under `tests/tables/` are tables of thousands
of entries, made by `scripts/gen_tables.py`;
the machine must build each in seconds, and
each prints its `.out`.
