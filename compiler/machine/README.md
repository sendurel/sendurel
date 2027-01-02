# sndl.machine

`sndl.machine` is the machine level of the
proper compiler: it lowers the Sequent form to
x86-64 or ARM64 code for Linux, Windows and
macOS and writes a program.
It takes the modules that `form.lowerProgram`
gives, with the modules of `compiler/runtime`,
and gives the functions and data of a program;
`sndl/x64` or `sndl/arm64` encodes them,
`sndl/elf` writes the
object and `sndl/link` links it: a static PIE
on musl, or with glibc when `SNDL_LIBC` is
`glibc`. For Windows the same ELF object is
linked by `sndl/link` into a program that calls
`ucrtbase.dll` and `kernel32.dll`.

It depends on `sndl/source`, `sndl/syntax`,
`sndl/check`, `sndl/form`, `sndl/passes`,
`sndl/eval`, `sndl/x64`, `sndl/arm64`, `sndl/elf`,
`sndl/pe` and
`sndl/link`.

## The tool

```
machine build -o out/app app.sndl
machine run app.sndl [args]
machine test std/csv
machine mach [--fn name] app.sndl
machine form [--fn name] app.sndl
machine text [--fn name] app.sndl
machine build --target windows-x64 \
  -o out/app.exe app.sndl
machine test --target windows-x64 \
  --no-run std/csv
```

- `build` checks the program, lowers it and
  writes a program. What the program reaches
  that is not built is listed, and the build
  stops. With `SNDL_NOT_BUILT=run` it goes
  on, and a call of it is a bug at run time.
- `run` builds into `out/p6/run`, or the folder
  of `SNDL_RUN_OUT`, and runs it.
- `test` builds the test blocks of each file
  into one program and runs it. Each block
  writes the line of `sndl test`. A block
  the checker refuses is refused alone.
  The runtime is checked and lowered once, for
  all the files of a run. `SNDL_TEST_ENV` has
  variables for the tests alone, as
  `SNDL_POISON=1 SNDL_LIVE=1`: with `SNDL_POISON`
  the tool itself would keep up to 1 GB that it
  freed.
- `mach` prints the machine code of each
  function before registers are chosen,
  then a line on where its locations are.
- `form` prints the form of the program's own
  units after the passes, with the counts.
- `--no-passes` runs only the passes `counts`
  and `place`.
- With `SNDL_SPLIT=1`, `build` writes one
  object for each module.
- `--target windows-x64` checks the program
  and the runtime for Windows and links a
  program for Windows; `linux-x64` is the
  default. The others are `linux-arm64`,
  `windows-arm64` and `macos-arm64`. For
  Windows, `run` and `test` write `<out>.exe`
  and start it, which works where `.exe` files
  start, as in WSL. `test --no-run` only builds
  the runner.
- `text` prints each routine written by hand as
  the text of its code for the target's
  processor, which is how the text of a routine
  is first made. Under each it says whether the
  text reads back to the same bytes and, for
  ARM64, whether the reader of a text finds in it
  what the translation notes for the unwind
  tables.

`SNDL_RUNNER` names a program that runs the
one built, in `run` and `test`:
`qemu-aarch64` for `linux-arm64`.

`SNDL_RUNTIME` names another folder for the
runtime. `SNDL_REGS=frame` keeps every value
in the frame, with no registers chosen.

## The surface

```
import sndl/machine

let p = machine.lowerProgram(mods)
  on bad(m) => exit bad(m)
let o = machine.objectOf(p, true)
  on bad(m) => exit bad(m)
```

- `lowerProgram(modules)` lowers the program
  from its entry; `lowerTests(modules, paths,
  refused)` lowers the test blocks of the
  files given, with an entry that runs each
  under a catcher.
- A `Program` holds the functions, the data,
  the list of what is not built, the processor
  (`arch`), the system (`os`) and whether
  return addresses are signed (`sign`).
- `objectOf(p, regs)` gives the bytes of
  its object.

A build in parts has one object for each module:

- `prepare(modules)` links the modules and
  places the counts.
- `lowerModule(p, m, testing, seed)` lowers
  module `m`, and `lowerUnits` a range of its
  units.
- `partObjectOf` gives the object of a part.
- `lowerRest` gives the rest of the program:
  its entry and what the modules ask for.

## The code

- A function has a frame on `rbp`. Each word
  of a value, a slot or a temporary is a
  location: a register or a word of the
  frame (see "Registers"). A value of two
  words is a pair, and a record of three or
  four plain numbers is as many words (see
  "Records of numbers").
- Calls follow one convention: the words in
  `rdi`, `rsi`, `rdx`, `rcx`, `r8`, `r9`,
  then the stack. The result comes in `rax`,
  `rcx`, `rsi` and `rdi`, as many as it has
  words; the exit's number in `rdx`, 0 for
  the normal end and 1 for cancel.
- A unit inside a function `f` is the code
  `f$k`; the default of parameter k is `f#k`.
- A closure, an object or a given is called
  through its table, one word per argument
  after the object; a pair comes boxed. A
  table is its size, then pairs of a member's
  number and its code.
- A given of the program with no needs,
  known at a dot call (`a + b` on a record
  with its `Add`), is not called through its
  table: its clause has a second code,
  `D:` and its name, with the convention of
  a function, the given's object first. A
  pair goes in two words and comes back in
  `rax` and `rcx`, with no box.
- `become` leaves the frame and jumps to the
  function, so it takes no stack
  (`tail.sndl`; see "Tail calls").
- A slice of a list from its start, of a
  list that the slice alone holds, keeps its
  items where they are (`rtListSliceOwn`):
  core's `popLast` takes no copy.
- A slice of an array is an object of four
  words. One that is only lent, as in
  `sum(&a[1..])`, is a slot of the frame with
  no count (`slices.sndl`). The unit counts
  the array instead. A slice that something
  may keep is on the heap: one in a closure,
  a value or a `var`, or lent to a call that
  gives back a borrow. A clause of an
  operation gets a copy on the heap
  (`rtArrKeep`).
- Data is reached relative to `rip`. A
  program is PIE, linked with relro and now,
  with a stack that is not executable.
- No return address is ever changed. A jump
  past frames (a bug to its catcher, an exit
  out of a clause) takes the return addresses
  it passes off the shadow stack, when the
  program has one.

## Tail calls

`become f(a)` writes the arguments in the
registers and in the function's own words on
the stack, leaves the frame, and jumps. The
code of a function as a value moves the
arguments down one register and jumps too.

A jump is not enough in three cases:

- the frame holds what the callee only reads:
  a closure it calls, a given made here, the
  box of a pair, the cell of a captured `var`;
- the callee takes more words on the stack
  than the function was given;
- one gives a pair in two words, or a record
  of numbers in its words, the other boxed.

The call then goes through the routine
`sndl_tail`. It has one frame, which keeps the
objects lent to the callee, and calls it. A
later `become` of the chain finds by its
return address that `sndl_tail` called it, and
returns there with -2 for the exit's number.
`sndl_tail` takes the new objects, drops the
ones before, and calls again. So a chain has
at most one such frame, and each `ret` still
goes back to its own `call`.

A call that lends a record of words to code that
takes one word (`linout.sndl` of `sndl.form`) has
the value to put back after it. It is an ordinary
call, and its frame stays.

The words between a `become` and `sndl_tail` are
in the block of the thread, at
`threadTailAt`. They are written and read
with no call of the program between, so one
set is enough for one thread.

## Records of numbers

A `data` type of one case with three or four
fields, each a plain number, and no type
parameter has the class `CWide` of `sndl.form`
(`wide.sndl`). `data V3 = (x: Float, y: Float,
z: Float)` is three words.

- To make one, to read a field, to replace one
  and to copy one moves words, with no object
  and no count. A direct call passes the words
  and gives them back.
- A place of one word holds the record's
  object: an item, a part of a pair, the value
  of an exit, a value of a type variable, an
  argument of a function value or of a given
  that is not known. It is the object that a
  record of five fields is.
- A field of an object has the words in the
  object itself (`fields.sndl`), and so has a
  field that is a record of two numbers. So the
  word where a field begins is `fieldAt`, not
  its number.
- A `var` that a closure captures has a cell of
  four words, the case 1 of the kind `kCell`.
- A module value keeps words 0 and 1 before its
  lock, and words 2 and 3 after it.
- An in-out parameter is the address of the
  words where the callee knows the type by its
  class. Other code takes the address of one
  word that holds the object. So the form puts a
  variable's words in a tuple for the call and
  back after it (`linout.sndl`), as for a pair.
  A field with its words in an object goes the
  same way. An item, or a field that is one word,
  is lent as the object it is held as. A function
  called through a value makes that object its own
  at the start, and works on its words.

## Registers

`frame.sndl` runs four steps over the items of
each function.

1. **Rare calls last** (`stubs.sndl`): a call
   that raises a bug, and the one for an item
   that the code in place does not find, stand
   after the function. A jump to a jump goes to
   its end.
2. **The scan** (`regs.sndl`) gives registers.
3. **Places** (`frame.sndl`): each location is
   written as its register or its word of the
   frame.
4. **Moves tidied** (`tidy.sndl`): a read of a
   copy reads the original, an operation works
   in the register of its result, and what
   nothing reads goes.

The scan:

- The life of a location is a list of pieces,
  worked out with the flow of the labels and
  jumps. Each piece ends at the last read
  before the next write or call.
- The location used most, for the length of
  its life, chooses first. It takes a register
  that is free over all its pieces, if it can
  the one of a location it is copied from or
  to. One with no register is a word of the
  frame.
- The registers given are `rbx` and `r12` to
  `r14`, which the lowering never names, and
  `rsi`, `rdi` and `r8` to `r10` where it holds
  nothing in them. C keeps some of them, so
  `main` and the routine that `atexit` calls
  save those.
- No register survives a call, but those of
  the counts and the check of a loop keep
  them (`effects.sndl`). A location live
  after a call has a word of the frame too,
  its home: each write goes to both, and the
  register is read again after the call where
  it is needed. So a switch of stacks saves
  only `rsp`, and a bug that lands at its
  catcher restores nothing.
- These stay in the frame: a location whose
  address is taken, and one that an
  instruction needs in memory.
- At the end the emitter joins what is left
  (`peep.sndl`): a copy through a scratch
  register, and a jump to the next item.
  Nothing is joined over a label, a call or a
  mark, so the tables of sites stay right.
- A function that calls nothing and has a
  frame of at most 256 bytes does not check
  the stack.
- A float of one word is of the class
  `xmm` when each instruction that names it
  can take an `xmm` register: it gets one of
  `xmm8` to `xmm15`, which the lowering never
  names, or a word of the frame. The
  arithmetic of two floats reads and writes
  their locations directly (`movq`, `addsd`
  and the like), and a copy of a float goes
  through `xmm0`. A move of two `xmm`
  registers is `movapd`. A float used in
  another way is a general word.
- A vector of 16 bytes is one location of the
  class `xmm` in the same way (`MFn.vecs`,
  `LocIds.vec`), moved with `movdqa` and
  `movdqu`. In the frame its two words stand one
  after the other at a multiple of 16 bytes. A
  read of one word of a vector that is in a
  register goes through `xmm7`. An instruction
  that writes a part of it keeps it in the
  frame.

## Vectors

The operations of core on a `Simd` or a `Mask`
are code over the lanes.
`vectors.sndl` turns a call of one into an
operation of the machine, where the form says
the type of the lanes and their number and the
vector has 16 bytes:

```
$s3 = simd "wrapAdd U32" a, b
```

`vecops.sndl` writes the instructions of SSE2
for it, which every x86-64 processor has. The
vectors come into `xmm0` and the registers after
it, and the result is in `xmm0`, or in `rax`
when it is no vector.

- The givens and descriptors made only for the
  call go.
- A vector of lanes known at the build, such as
  `splat(7)` or a literal, is read-only data.
- `load`, `loadLe` and `store` compare the place
  with the size once, and move 16 bytes. Lanes
  outside the items call `rtLanesBad`, which
  raises core's bug and does not return.
- At a call, and in an object, a vector is two
  words.

On ARM64 the recipes are the same, and
`armvec.sndl` writes each of their instructions in
NEON, which every ARM64 processor has: `paddd` is
`add v0.4s, v0.4s, v1.4s`. Where SSE2 is short of an
instruction that NEON has, the recipe of ARM64 takes
the one of SSE4, such as `pcmpgtq` or `pmulld`. It
stands for the instruction of NEON only: no code for
x86-64 has it. `v31` is free for a translation.

These stay code over the lanes: vectors of 32
and 64 bytes, `floor` to `truncate`,
`countOnes`, `minLane`, `maxLane`, `pick`,
`lookup16`, `mulAdd`, `loadBe`, `loadPadded`,
`loadStep`, `storePart`, a `store` to a list, a
mask made from bits or a count, `v with [i: x]`,
a lane by a number that is a value, a shift of
bytes by one, saturating operations on lanes of
4 and 8 bytes, and conversions other than `I32`
to `F32` and back. So do all with
`--no-passes`.

## Functions in assembly

A function of an `extern` whose body is an
`asm(...)` is a unit whose marks hold its text and
its tables (`ctasm.sndl` of `sndl/eval`).
`asmfn.sndl` has the assembler of the target read
the text, and puts the landing pad before it. No
register is chosen in it and no pass changes it.

- `asmFaults` gives what is wrong with the texts of
  a program: what the convention asks, the stack,
  the calls and jumps, and the features of the
  processor.
- `asmways.sndl` follows each way through the jumps.
  It knows which register or place on the stack has
  what a kept register held at the start. Where two
  ways meet, it keeps what both know.
- A call loads the arguments as for a function of
  C, by the convention after `extern`.
- `cpu.has(F)` of core is a bit of the word
  `sndl_cpu`, read in place. Where the word is
  empty the runtime asks the processor.
- A function of an `extern "none"` is a routine of
  the runtime with no convention. Its symbol is its
  plain name, so the code written here calls it as
  it calls a routine of `rt.sndl`. A name in braces
  that is no table is a symbol: a function of the
  runtime when it starts with `rt`, as in
  `call {rtNoMethod}`, and else the name itself.
  Of such a text only the
  instructions and their features are checked.
- Where compile time has not run, as for the
  runtime in this library's own tool, the text is
  read from the unit when it is a literal.
- The text of such a routine names the numbers of
  the compiler: `[r15 + {threadCount+8}]` is the
  second of the words of counts in the thread's
  block (`numbered` of `asmfn.sndl` has the names).
- For Windows on x86-64 a call of C in a text goes
  to its thunk, as in a routine of `rt.sndl`, and
  on ARM64 to the name the DLL has.
- A text of x86-64 has its unwind data read from
  its instructions, as a routine of `rt.sndl` has
  (`routineStretches` of `winunwind.sndl`).
- A text of ARM64 has too (`armheld.sndl`): from
  `pacibsp`, the pairs pushed and read back, `sp`
  moved by a number and `x29` set from `sp`, it
  finds at each instruction where the return
  address and `x29` are. It gives what the
  translation of a routine notes for the same
  code. A label has what the jumps to it have.
  Where `sp` is set from another register, or two
  ways to a place hold different things, the text
  is not read: a function then has no unwind
  data, and a routine of the runtime is refused.
  The same holds for what Windows has no code for,
  as a return address more than 504 bytes above
  `sp` or a frame that is no multiple of 16.
  The registers x19 to x28 that a text stores are
  not in the data: code of C that is unwound
  through it does not get them back.
- The routines with no mark for the walk of a bug
  and no switch of stacks are such texts: those of
  counts and of blocks (`counts_x64.sndl` and
  `counts_arm64.sndl` of the runtime), `sndl_find`,
  and small routines of exits, frames and
  continuations (`routines_x64.sndl`,
  `routines_arm64.sndl`). The text for ARM64 is
  the translation of the routine as
  `machine text` prints it.

## Blocks of assembly

An `asm(...)` in a function is a call of the symbol
of blocks (`isAsmBlock` of `sndl/form`): the text,
what the checker read of the operands, and the
values that go in. `asmblock.sndl` gives each
operand a register, writes the registers into the
text and has the assembler of the target read it.

- The code is the bytes in place, as one
  instruction of the machine level: a `Call` of a
  symbol that begins with `$asm:` and holds the
  bytes (`rawInsn`). To the scan it is a call that
  reads its registers, so no register holds a
  value over a block. `emitFor` writes the bytes.
- Before it each value is loaded into its
  register, and the address of a table. After it
  each output goes into a word of the frame, and
  the value of the call is one word, a pair, or a
  tuple.
- `blockFaults`, which `asmFaults` calls, gives
  what is wrong with the blocks of a program: the
  registers of the operands, the stack, the
  registers that the running code needs, the
  calls and jumps, and the features.
- An operand that asks for any register gets none
  that an instruction uses with no word for it,
  as `rdx` of `mul` (`x64Unnamed`). On ARM64 a
  place in memory that moves its base, as
  `[x1], 16`, changes that register.
- The option `wipe` adds instructions that put 0
  into what the block changed or got.

## Windows

The code is the same as for Linux, and inside
the program the convention is the same
(`win64.sndl`).

- A function of C is called through a thunk,
  `sndl_w_<name>`, which passes the words by the
  convention of Microsoft x64: `rcx`, `rdx`,
  `r8`, `r9`, then the stack above 32 bytes of
  shadow space, aligned to 16 at the call. A
  float stays in its vector register, which
  is its position in both conventions; the
  float of `snprintf`, a variadic function,
  goes on the stack.
- The runtime declares a function of Windows
  with a small first letter, which Sendurel keeps
  for values: `getStdHandle` calls
  `GetStdHandle`. `__errno_location` is
  `_errno`.
- No code of Windows calls the program's.
  `atexit` keeps its function in the program,
  and `exit` calls it, then `ExitProcess`.
- The entry, `sndl_winmain`, makes the
  arguments of C from the command line in
  UTF-8, calls `main` and never returns.
- Each switch of segments of the stack also
  writes the segment's bounds into the
  thread's block: the base, the limit and the
  reserve, as a switch of fibers does. The
  functions of the DLLs probe the stack
  against them.
- It switches the shadow stack too, when the
  processor and Windows give the program one.
  Each segment has its own. Windows makes one
  only with a fiber, so the runtime makes a
  fiber for each and enters it once.
- Each function has entries in `.pdata` and
  `.xdata` (`winunwind.sndl`), so Windows, a
  debugger and a profiler can walk the stack.
  They have no handler. A walk ends at the
  start of a generator's stack.
- The stack of the process is 8 MB, all of it
  committed, since the code does not probe
  the pages of a large frame.

## ARM64

The lowering and the routines are the same for
both processors. `arm64.sndl` turns the items
of a function, with the locations placed, into
instructions of ARM64.

- Each register of the machine level has one
  of ARM64 (`armReg`). The first six words are
  in `x0` to `x5`, as C has them, so a call of
  C moves only the result, from `x0`.
- The scan also gives registers that x86-64
  does not have (`regs.sndl`).
- `x15` to `x17` and `v31` are scratch in this
  step. No code names `x18`.
- The machine level counts the return address
  as a word of the stack. The step keeps the
  depth of the stack, so a word of the frame
  has the same place as on x86-64, and `sp`
  stays at a multiple of 16.
- Flags are set only where an instruction
  after reads them.
- For macOS, `sndl/link` links the ELF object
  as it is, in its own linker for Mach-O.
- For Linux and Windows a function signs `x30`
  before it stores it, and checks it after it
  is loaded back: where the depth leaves 1 and
  comes back to it (`signRet`, `checkRet`).

## Effects and bugs

- A clause of a handler takes the arguments of
  its operation with their counts. A clause of a
  provider is only lent them, so `sndl_perform`
  drops them after it. The runtime's own
  providers drop theirs themselves.
- An operation goes to the nearest handler on
  a chain of records: a generator, a handler
  that resumes at once, a handler that may
  wait, or a provider of `with`.
- A generator and a handler that waits run
  their block on segments of their own.
- A clause that resumes more than once, or keeps
  its `resume`, gets a continuation
  (`rtContNew` of the runtime's `cont.sndl`).
  `sndl_k_deep` is `resume(v)`, `sndl_k_kept` is
  `k.resume(v)`, and `sndl_k_last` is the same as
  the last thing a function does. The spec of
  the `handle` says which operations are
  `@multishot` (`many`).
- For it the record of each call also names all
  words that own a count (`SiteInfo.own`,
  `held.sndl`): objects, records, a chain of
  handlers to put back, and a word whose
  descriptor says what it is. `None` means not
  known, and a copy of that frame is a bug.
- `sndl_k_redo` does the open calls of a stack
  again, for a shadow stack.
- A clause that may leave by an exit makes its
  handler one that waits: the exit goes on from
  the `handle`, and the block is left. The
  clauses that wait in a `resume` are left
  first, by a walk of the frames down to the
  one that the `handle` called (`rtExitWalk`),
  as a bug does it: their cleanups run, the
  innermost first, and what they hold is
  dropped. A bug of such a cleanup takes the
  place of the exit.
- A bug of a clause that waits is caught where
  the clause was called (`sndl_co_after`): the
  block is left, its cleanups run, and the bug
  goes on from the `handle`.
- A bug unwinds by tables of frames
  (`object.sndl`, `pads.sndl`, `held.sndl`,
  and the runtime's `walk.sndl`). A call
  pushes nothing for it.
- Each call has a site, by its return
  address: the line of the call, and a
  record of the frame's size, its pad or
  catcher, and the words of the frame that
  hold counted values there. A word of a type
  variable is listed with its descriptor,
  which says whether it is an object.
- A `handle` is a pad of its own: a bug that
  leaves it gives back the stack of its block,
  its record, the object of `resume` and its
  clauses, and goes on.
- A program built whole has one table for its
  `.text`. One built in parts (`lowerModule`)
  has a table for each function, in the
  function's object; the object of the
  program lists those of the functions it
  reaches, in `sndl_tables`, and the walk sorts
  them by address the first time.
- The walk goes up the frames by `rbp`, finds
  each return address by a binary search,
  drops the counted words, and lands at the
  first pad of `defer` or `use`, or at a
  catcher. It crosses the segments of the
  stack at the sites of `sndl_grow`, and the
  stacks of generators and handlers at their
  switches.
- A call that closes a resource or runs a
  `defer` has a site of its own kind. When a
  clause ends without resuming, the walk looks
  for one on the block's stack
  (`rtInCleanup`): the operation then gets the
  bug that a cleanup's operation was not
  resumed (`sndl_gen_raise`). Else the block is
  left. An operation made in a cleanup of a
  block that is being left goes to the same
  clause (`sndl_co_abort`).
- The walk of a block that is left has a
  message of its own, so a catcher inside the
  block does not take it.
- With no catcher, the program prints the
  message, then a line for each call, the
  innermost first, and ends with code 101:

```
bug: division by zero
  at src/a.sndl:8:34 in divide
  at src/a.sndl:11:32 in ratio
  at src/a.sndl:15:9 in main
```

- The functions of the runtime are left out
  of the trace. Past 16 calls it ends with
  `and N more calls`.
- A function with a frame checks the stack
  on entry, unless it calls nothing and its
  frame is small. Short of room, it calls itself
  again on the next segment, through
  `sndl_grow`, which copies the arguments on
  the stack and comes back to the segment
  before. Every `ret` returns to its own
  call. All segments together hold at most
  1 GiB, or `maxStack` of the manifest, or
  `SNDL_STACK_MB`; past it is the bug "the stack is full".

## Closing resources

`close` of a resource codata calls its own
`close`. A resource data, and a collection, a
tuple or a result that holds a resource, goes
to the closer of its type (`closers.sndl`): a
function `CL:<type>`, made once for a program.

- A closer closes the last field or item
  first, and calls the closer of a field or
  item that holds resources itself.
- It takes one word. A value of two words
  goes as a box: words 1 and 2 of an object,
  or of the caller's stack.
- Each close is a call whose bug lands in the
  closer. The rest then close as in the walk
  of a bug, and the first bug goes on, with
  the later ones attached and the trace it had
  where it was raised.

## A bug and a waiting generator

A `for` over a generator is a region with a
pad, as a `use` is.

- A bug in the body lands at the pad. The
  generator waits, so its cleanups run by a
  walk of its stack (`sndl_co_abort`). The bugs
  they raise are attached to the first.
- A bug of the generator itself lands there
  too. Its record says that it was running,
  so nothing is left to clean up.
- The pad gives back the stack and the record.
- After a `break`, or a clause that does not
  resume, a bug of a cleanup goes on from the
  loop or the handler.

## Derived givens

A given of `derives` has a table whose code
loads a descriptor of the type and goes to the
runtime. The descriptor names each case, its
fields, and the given of each field: one made
already, a need of the given, the given itself,
or one made from its needs when it is used. A
type of core that derives Eq, Ord, Hash or Show
gets the same table. An interface with a
`derive` of its own, as `Codec`, gets its given
at compile time, as any other given. A derived
given of another interface than these has a
member for each of the interface's that is the
bug "not built".

## Calls as data

`answering`, `reply`, `send` and a call as data,
which `mock` and `spy` of `std/test` are written
on (`calldata.sndl`). Before the modules are
linked, a module is added for each effect whose
calls a program holds as data:

- `Call$E` is a data type with a case for each
  operation. `.load(7)` makes a case, and an
  `Op` is the number of one.
- An answer holds the number of its operation,
  the value, and the number of the exit.
- The given `Effect<E>` has the members
  `answering`, `send` and `text`, which the
  runtime calls (`answer.sndl`), and `number`,
  the mark of the effect. `with A = a` for a type
  variable asks it where to install `a`.
- `Eq`, `Hash` and `Show` of a call are derived.

An effect with a type parameter has one such
module for each type it is used at. The values
of a generic operation have no count, so an
answer to one is taken once.

## Counts

Every object has a count. The pass `counts` of
`sndl/passes` places the counts on the form,
with the machine's own policy
(`machinePolicy`), and the machine lowers
`hold`, `release`, `take`, `takefield` and
`only`. An object is freed when its count
drops to zero. A count of 2^31 or
more sticks. `takefield r.f` sets the field to 0
when the frame holds the record's words or
its object has one holder, and reads and
holds it otherwise; a word of 0 is dropped
and copied as nothing.

- `countProgram` runs the passes on every
  module, then `inline`, `known` and `forward`
  with the functions of the other files of the
  same package, and links the program again
  when inlined lines brought new entries.
- After them, two passes of the machine leave
  out what the counts showed to be idle:
  `reads.sndl` the counts around a value that is
  read out of a variable, a list or an object that
  lives on, and is only looked at, and
  `unmade.sndl` the givens of core made only to
  call a function that reads nothing of them.
  For x86-64 `vectors.sndl` runs before these two
  (see "Vectors").
- A `for` over a value of a type variable is a
  generator of `each` of its given of `Seq`.
  When the runtime supplies the given, the loop
  asks it for its items (`rtSeqWalk`) and walks
  the list, with no generator.
- An index of a list or of `Bytes`, and the
  size of a list, a set, a map or `Bytes`, are
  read in place (`quickCall`). An index out of
  range calls the function of the runtime. A push
  to a list with one holder and room for one item
  more is written in place too (`quickPush`).
- `boxes.sndl` runs before the counts. A pair, or a
  record of a few numbers, that comes in a box and
  is handed on as one word is held as its box. So a
  function that reads items of a list and passes
  them on makes no box.
- `items.sndl` is for records of numbers that a list
  has in line, with no box. It reads, pushes and
  stores the words of such an item in place, after a
  look at the header of the list. A record is kept in
  its box only for a use that needs one.
- `flats.sndl` takes the objects away from longer
  records of numbers, which an array has in line: for
  an item that is read, changed and stored, the
  element of a `for`, and a variable of such a record.
- `cases.sndl` makes `==` one compare of two words,
  where the type derives its `Eq` and has no case
  with fields, or a case with none is written out.
  It runs before the counts.
- `compare.sndl` writes the compare of two pairs of
  numbers in place.
- A given made from givens and types that are fixed
  data is fixed data itself, one object for the
  whole program (`fixedGiven`).
- A pair that a unit gives back as one word (a
  lambda's result, a word of a type variable)
  is boxed with the counts the pair has.
- The records outside the objects are freed
  too: a provider of `with` at the end of its
  region, a handler's record after its block. A
  bug's walk drops the counted words of each
  frame it passes: values, and the slots of a
  `var` that no function captures. A unit whose
  counts the walk cannot work out drops only
  its cells on a bug. Where a bug lands, the
  providers of the `with` lines it passed are
  given back (`sndl_unprovide_bug`). A cell of a
  captured `var` holds its value; the frame and
  each closure that captures it hold the cell.
  The frame keeps its own count of the cell in
  a temporary, 0 while it has none, which the
  walk reads.
- The value an exit carries goes with its
  count. With the exit's number in `rdx`, `rcx`
  is `exitCounted` when the one word in `rax`
  is an object whose count the taker gets. The
  taker may not know the type of the value. So
  each value of one word with no known type has
  a temporary beside it (`exitObj`) with the
  object it holds a count of, or 0, and `hold`
  and `release` read that. A clause of a
  `handle` learns which arguments are objects
  from word 480 of the runtime's words, a mask
  that the operation writes.

## Constants

The value of a `comptime` block comes as the
text of the operation `const`, written for
native code (`compiler/eval/src/eval/ctnative.sndl`
has the letters). `consts.sndl` makes it data of
the module: objects with a count of 0, which
nothing changes or frees. A function in it is
an object that names its code and holds the
words it captured, so `passes.captureDescs` runs
before compile time does.

## Tests in several processes

The object of a runner has a table of its free
blocks: those that reach nothing outside, by the
symbols that their code names, and the code of
these (`blocks.sndl`). The runner then leaves some
of them to other processes of itself, as
`testsplit.sndl` of the runtime says. A block that
is not built is not free.

## Lines and frames for a debugger

- An object has a section `.sndl_debug`
  (`debug.sndl`). It is not
  loaded and has no relocations. The linker
  makes the sections of DWARF from it, with the
  final addresses.
- It lists the files. For each function it has
  the symbol, the name a debugger shows, the
  file, the size, the rows of its lines and
  the rules of its frame.
- The name is the module, from the folders of
  the file after `src/`, and the name of a
  bug's trace: `billing.invoice.total`. A unit
  inside a function has its number, `total$3`.
- A row is the distance from the row before,
  the line and the column. The positions are
  those of the sites. An instruction with none
  has the line before it, and so has the return
  of a function. The row of the first
  instruction after the prologue is always
  there.
- The rules of the frame are instructions of
  DWARF's call frame, from the stretches of
  `winunwind.sndl`: where the caller's frame
  is after each `push`, each change of `rsp`
  and the move to `rbp`, and again after each
  way out in the middle of the code.
- `sndl_gen_entry` has a rule that reads the
  stack that waits out of the block's record,
  so a debugger goes on from a generator's
  stack to the code that waits for it.
- A function of the runtime has no rows, so a
  step goes over it.
- For ARM64 the rules come from what undoes
  the frame at each item (`ArmHeld`): where
  the caller's frame is from `sp` or `x29`,
  where `x29` and `x30` are kept, and where
  the return address is signed.

## What is not built

- There is no `.eh_frame`.
- An operation takes at most 18 arguments.
- As data, a call of a generic operation with
  an argument of the bare type `T` is not built,
  nor is a call of `Cell<T>` in a function
  generic in `T`.

A thing not built stops the build; with
`SNDL_NOT_BUILT=run` it is the bug "not built:
..." where it runs, and a test block counts it
as not built.
`docs/known-gaps.md` lists where a
compiled program does otherwise than expected.

## Checks

Run from the root:

```
compiler/machine/scripts/check-native.sh
compiler/machine/scripts/check-run.sh
compiler/machine/scripts/fixed-point.sh
compiler/machine/scripts/check-growth.sh
compiler/machine/scripts/check-slices.sh
compiler/machine/scripts/check-windows.sh
compiler/machine/scripts/check-interrupt.py
compiler/machine/scripts/check-memory.sh
```

- `check-native.sh` builds and runs the cases
  of `tests/native.d/`. A file `<case>.out` is
  the output a case expects, `<case>.err` its
  error output, and `<case>.in` its standard
  input. It
  lists the cases that end with live objects
  other than
  their `// live: N`; with `LIVE=strict` they
  fail. With `POISON=1` each case runs with
  `SNDL_POISON=1`, and the compiler without.
- `check-windows.sh` builds every case and the
  tool for Windows and checks each program
  against its object (`verify-pe.py`), its unwind
  tables (`verify-unwind.py`, and
  `verify-unwind-arm.py` for ARM64) and its
  imports. In WSL, `--run` runs the cases,
  `--suite` the suite against its outcomes on
  Linux, and `--self` has the tool for Windows
  build itself, to the bytes the Linux tool
  builds. With `--split`, the cases have one
  object for each module.
- `check-unwind.sh` has Windows walk the
  stacks of the running programs through their
  tables, in WSL. `check-unwind-arm.sh` builds
  its tool for ARM64 where no compiler for
  Windows on ARM64 is, with clang and lld.
- `check-signed.sh` looks for `x30` stored with
  no signature in a program for ARM64, then runs
  one with a library that writes over a return
  address: the program must stop there. For
  Windows `sign-probe-win.c` does the second
  from outside. Its first lines say how it is
  built.
- `check-interrupt.py` sends the programs of
  `tests/interrupt/` Ctrl+C and the terminate
  signal.
- `check-memory.sh` runs a program that fills its
  memory, `tests/memory/full.sndl`, under many
  caps, and wants the bug and its trace.
- `check-hangs.py` runs one command many times,
  many at once, and shows what a run that hangs
  waits for.
- `check-threads.py` runs each program that uses
  threads 300 times on a loaded machine, with
  musl and with glibc, and prints hangs, crashes,
  wrong output and live objects with the command
  that repeats each. Then it runs each once under
  helgrind, a race checker, over a copy of the
  runtime whose atomic steps say what they order
  (`race-marks.c`).
- With `TARGET=linux-arm64` and
  `RUNNER=qemu-aarch64`, `check-native.sh` runs
  the cases for ARM64. With
  `TARGET=macos-arm64` the runner is the
  program made from `macho-run.c`, which loads
  a program for macOS on Linux. It answers the
  functions of `libSystem` by those of Linux,
  so it is no proof for a Mac.
- `check-run.sh` compares each test block's
  outcome with the kept one, in
  `tests/outcomes/native.txt` at the root, and
  with the interpreter's. Freed memory is filled while
  they run. A file that ends with more live
  objects than `tests/live-objects.txt` says
  fails the check; `--keep-live` writes that
  file again.
  One run of the tool takes `BATCH` files (8),
  since a process gets slower with each file: the
  memory it frees scatters. `JOBS` runs go side by
  side, by default as many as the processors but
  one and the free memory allow.
- `fixed-point.sh` builds the tool with
  itself twice; the two builds must be the
  same bytes.
- `tests/` holds the rules that need no
  build: `machine.sndl`, the scan of registers
  in `regs.sndl`, the tables of sites in
  `tables.sndl`, and `arm64.sndl`,
  `armunwind.sndl`, `winunwind.sndl` and
  `cabi.sndl`.
- `check-cabi.sh` checks the calling
  conventions of C against the C compiler of
  each target, with `c-probe.c` and with
  random structs by value from
  `struct-probe.py`.
- `check-redo.sh` runs search, kept
  continuations and `pull` where the open calls
  of a block are done again.
- `check-shadow.sh` says whether Linux gives a
  program a shadow stack, and runs the cases
  with and without one. `shadow-run.c` runs one
  program with a shadow stack kept in software,
  on a machine that has none.
- `check-processors.py` checks the number of
  threads of `threadPool()` under limits.
- `send-ctrl.c` sends Ctrl+C to a Windows
  program for `check-interrupt.py`, and
  `start-env.c` starts one with empty variables
  for `check-windows.sh`.
- `check-growth.sh` builds the programs of
  `tests/growth/` and runs each at two
  sizes, n and 4n. Each is a change in place
  that once copied; its time must grow in a
  straight line: a ratio of at most 6.
- `check-slices.sh` does the same reads and
  stores on an array and on a slice of it: the
  slice may take three times as long at most.
