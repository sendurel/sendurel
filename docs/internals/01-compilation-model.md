# Compilation model

The intermediate representation is a polarized sequent calculus: producers, consumers, and cuts that connect them. Source constructs lower to it directly.

- A call is a cut between a function and a call stack holding the arguments and one continuation per exit.
- A pattern match is a consumer inspecting a value. A copattern match is a producer inspecting its consumer.
- When a constructor meets a match, or an exit meets its handler, the cut is eliminated at compile time and only a jump remains.

**Two levels.** The intermediate code has two levels: core is kept in memory, and the sequent form has three forms. Both are below.

**The names.**

| Name | What it is | Kept as |
| --- | --- | --- |
| Sequent source | what a person writes | a `.sndl` file |
| Sequent core | the source with the sugar removed | memory only |
| Sequent form | the level below | memory, text in a `.sndft` file, binary in a `.sndf` file |

"Core" and "the form" are the short names. "Intermediate code" means both levels together, and the pages do not write "IR".

- **Core** is the program with the sugar removed, still in direct style. Statement functions, compound assignment, chained comparisons, insertions, `let ... orelse` and object bodies are gone. `sndl.core` makes it from the checked tree. Core has its own page.
- **The sequent form** is the level below, the one this page describes: producers, consumers and cuts, with a continuation for each exit. `sndl.form` lowers core to it, `sndl.eval` runs it, and `sndl.machine` lowers it to machine code. The sequent form has its own page.

**What core carries,** because a run cannot work it out without types:

- A given is an explicit argument. A `needs Monoid<T>` on a function becomes a hidden parameter, so `neutral()` inside generic code can run on any interpreter of core.
- A move is marked. `use` closes a value only on the paths where it is still owned, and the mark says which those are.

The checker finds both, and core marks them.

**Core is printed, not stored.**

- Core is a tree in memory. It has no file format, no format version and no reader.
- The compiler can print it for a person to read. The print looks like Sendurel with the sugar removed.
- The few forms that source cannot write are in a marked spelling: a given passed as an argument, a move mark, a hidden name.
- The print is a dump for development. It is not promised to parse back.

The cost: a front end and the machine that runs core cannot be replaced separately through a file. The text of the sequent form is the place for that.

**Three forms of the sequent form.** The sequent form has one content and three forms.

| Form | Used for |
| --- | --- |
| In memory | What a machine runs and what the passes transform |
| Binary | What the build keeps in its cache, and what a published package may hold |
| Text | Reading, tests and debugging |

- The text form is specified first. The binary form is built for the cache of the build; a published package may hold it in a later version. "The binary form" below has its layout.
- The text is flat: one instruction per line, labels, and named values.
- A function's header lists its continuation parameters.
- A conditional jump has two targets and no fall-through. A `match` is a `switch`.
- A source position stands at the end of a line.

```
fn half(n: Int) done(Int) odd(Int):
  t1 = rem n, 2
  t2 = ne t1, 0
  br t2, L1, L2
L1:
  jump odd(n)
L2:
  t3 = div n, 2
  jump done(t3)
```

- A label is a continuation bound by `mu`.
- `t = op` is a value bound for the rest.
- `jump k(v)` is a cut: a value meets a continuation.

The example shows the look. The specification of the text is [a page of its own](04-sequent-text.md).

**Exits at a call.** A call passes a continuation for each exit, by name.

- The call lists a continuation for each exit handled at the call. `..` forwards the caller's other continuations.
- `on` and `else` are labels. An exit is a jump to the continuation it was passed. No context is searched.
- `..` stands only where the source has a rest variable `..R`. After the type check the names can become positions.
- The proper compiler passes exits by position, an entry for each exit the callee lists. An exit that `orelse` or `capture` takes has its own entry.

```
fn f(n: Int) done(Int) ..:
  call half(n) done L1, odd L2, ..
L1(b):
  ...
L2(v):
  jump L1(v)
```

This is a sketch of the look.

**Cleanup at a call.** Cleanup is substituted, as the rules under "Cleanup" below say for machine code. The sequent form does the same.

- Inside a `use` or a `defer`, each continuation that leaves is replaced by a pad: a label that runs the cleanup and jumps on. A jump never visits a context.
- The rest `..` is wrapped: any other exit runs the cleanup and is then forwarded.
- A bug and a cancellation are two hidden continuations, `bug` and `cancel`. Every call forwards them, and every `use` and `defer` pads them.
- A handler clause that does not resume jumps to the `cancel` of the captured call. So the cleanups of the captured part run.
- The pads of one `use` can share one body.
- A native back end may turn the pads of `bug` into unwind tables. The form does not know.

```
  call readAll(f) done P1, fail P2
P1(v):
  close f
  jump done(v)
P2(e):
  close f
  jump fail(e)
```

This is a sketch of the look. The pads of a `defer` share its block as a function they call.

**Where a handler clause answers.** A deep handler stays installed after a `resume`, so a clause that runs later answers to the place the last `resume` was called from.

- A clause takes its answer as a parameter: the continuation it gives its value to.
- `resume` is an ordinary call. It installs the handler again for the rest of the block, with the continuation of the `resume` call as the new answer.
- The form has no mutable binding for this. A `resume` that is stored and called later is right by construction.
- A machine attaches the captured part to the new prompt at each `resume`. For a `resume` that runs once it may use a link inside. The form does not show it.

```
Y(x, resume, h):
  call resume() done L1
L1(t):
  t2 = cons x, t
  jump h(t2)
```

This is a sketch of the look: `Y` is a clause for `yield`, and `h` is its answer. The proper compiler writes a clause as a unit that takes `resume` first and has its answer as its `done`.

**Variables are slots.**

- A `var` makes a slot. A read and a write are instructions: `slot`, `load` and `store`.
- Every other name is a value bound once.
- The order of a read is plain. In `out = out + f(x)` the `load` stands before the call.
- The pass `slots` turns a slot that no block or function captures into plain values, carried by labels with parameters. A captured slot stays a slot in its frame, and so does one whose value has a count, as a list.
- A slot made inside a captured part is copied with it. A slot outside is not. That is the per-branch rule of the language.

```
  out = slot 0
  ...
  t1 = load out
  call f(x) done L1
L1(t2):
  t3 = add t1, t2
  store out, t3
```

The word is "slot" and not "cell", because the library has a `Shared` cell. [Passes over the sequent form](05-sequent-passes.md) has the pass.

**Patterns are flat.**

- In the sequent form a `switch` tests one constructor of one value. The lowering builds the tree of tests. Core keeps deep patterns.
- A guard is a `br` whose false side jumps to the label for the remaining arms.
- `x is P` is a `switch` whose success label takes the names it binds.
- When no arm matches, a visible line raises the `bug`.

```
  switch t, Node L1, Leaf L9
L1(a, x, c):
  switch a, Leaf L2, Node L9
L2:
  ...
```

This is a sketch of the look, for the pattern `Node(Leaf, x, _)`. Arms that test a constructor of the same value share one `switch`. An arm that can still fail after its constructor fits, by a nested pattern or a guard, ends the `switch`. The lowering stays that simple. The pass `known` removes a test of a literal, or of a case built in the same function. It does not remember the answer of an earlier test on the path.

**An in-out argument passes the place.**

- The call lends the variable: its slot, or its slot and a field path. The function loads and stores through it.
- The exits of the function stay as they are. Nothing is written back.
- It is the same as a block that changes a `var` of the function around it.
- The language rules that go with it are under State and borrowing: a write is kept when a bug ends the call, and a lent variable cannot be used elsewhere in the same call.

```
  call pop(place todo) done L1, empty L2
L1(x):
  ...
```

This is a sketch of the look. The cost: native code passes a pointer and not a value in a register, and a store before a possible bug cannot be delayed.

**No native calls back.**

- A native takes values and gives a value or an exit. It never calls program code.
- Anything that calls program code is written in Sendurel, on top of such natives: `sortBy` through a given, `print` through `Show`.
- The form then sees every continuation. None of them is host code.
- This is the rule for intrinsics below: they are the contract between the front end and every back end.
- A native here is a function the runtime supplies. Foreign code is apart: C may call back into a function it was given, within the four limits of FFI and unsafe code.

In the interpreter a host function never calls the machine. One that needs program code, as `print` needs a `Show`, gives the machine the call and the host function that takes its value.

**The stack is a list of segments.**

- A captured part is one segment. Its only tie to what lies below is its base.
- `resume` sets the base: the new installation of the handler, with the continuation of the `resume` call as its answer.
- The first `resume` moves the segment and copies nothing. A later one copies the whole segment, and each copy has its own base.
- So a `resume` that is stored and called later is right, and so is one that is entered again.
- The base is the one thing that changes. It belongs to one copy of the part, not to the prompt.

A machine may not share the frames and copy only the slots: a frame holds continuations, such as where its function returns, and they point at the frames below. A copy that shares frames returns into the old installation.

The interpreter does this: the first `resume` moves the part, and a later one runs on a copy of it as it was captured. Native code resumes a part at most once.

**Leaving a handled block.** A `return`, a `break` or a jump to a join outside can leave a handled block while a clause still waits in its `resume`.

```
let r = handle run {
    let a = ask()
    return a + 1
  }
  .ask() =>
    defer { yield("clause") }
    resume(4)
```

- The jump leaves through the `cancel` of the `resume` call. The pads of the clause run, so its `defer` runs. At the prompt the jump goes on to its target.
- It is not a cancellation, and nothing can catch it. It only takes the same path.
- An exit of the block goes to the exits of the `resume` call, so an `else` or an `on` around `resume` takes it. A `return` is not an exit of that call, and an `else` there does not see it.
- In the form, `handle` pads every continuation that leaves its body, as `use` does. The pad leaves the installation first.

**The way out is a pad.** Everything that must happen on the way out of a region is a pad, and nothing is found by walking a context.

- A clause that ends without `resume` gets a visible line that drops the captured part. The line aborts it through the `cancel` of the captured call.
- Leaving the body of a `for` over a generator by `break`, `return` or an exit gets a pad that drops the generator.
- A task scope pads its ways out with "cancel the children and wait". `shield` is a pad too.

Whether `resume` was called is known from uniqueness.

**The normal end is `done`.** The continuation a function returns to is named `done` in the sequent form, not `ret`. It is the word the language already has: the clause `done` of a handler, and the case `Done` of a captured value.

```
fn half(n: Int) done(Int) odd neg ..:
```

A call line says `done` too: `call half(n) done j10, odd j9, ..`.

**What follows from these.**

- A continuation is a frame and its context. The context holds only providers, handlers and scopes, and a jump walks nothing.
- Each `resume` runs on its own copy of the captured part. The first `resume` may move the part. A later one copies it whole: frames, scopes and slots.
- A captured part is the frames from the operation to the prompt. It is one segment of the stack.
- A temporary is a value bound once in its frame.
- `if` and `while` are a `br`.

**The binary form.** The binary form in a published package is planned, not in version 0.1, and not in the first version that publishes packages; [the roadmap](../roadmap.md) says when. The build's cache uses the form already, as "The file of the build" below says. A published package holds the form of each module in `sndf/`, in three files: the surface, the bodies, and the positions with the doc comments.

```
sndf/billing/tax.sndf       surface
sndf/billing/tax.code.sndf  bodies
sndf/billing/tax.pos.sndf   positions, docs
```

- Each file has a directory of sections, with offsets and lengths. A section that is searched is a table of fixed rows. So a reader takes a signature without a body, and one body without the others.
- A body is the tree of the form, parent first, with blocks nested where they are used. Values, labels and slots are numbers.
- A body is published as lowered and checked, before any pass. It holds no counts and no code of another module. The consumer's build runs every pass.
- A body states types at labels, at lambda parameters and at calls. The rest follows from signatures and the rules of primitives.
- A consumer checks the shape of what it reads, and runs the form's checker on every body it loads. A stated type is checked, never trusted.
- An exit at a call is named. The machine level turns names into positions.
- A file carries a hash of each signature, of each body, of the module's surface and of the module. Positions and docs are outside every hash. The hash function is BLAKE3.
- For each declaration it imports, a file records the hash of the signature it was checked against. A body that uses a changed one is checked again.
- One file serves every target. Code under `@when` and `@file:when` is kept with its condition. A `comptime` block whose run read the build stays a block and runs in the consumer's build. Compile time has the rule.
- Private declarations keep their names. The names of locals are in an optional section.
- Test blocks are not published. A `law` is, as part of its interface.
- The text form prints every section. A binary file read as text and written back gives the same bytes.
- A structural node has a kind byte. A primitive operation is the byte `prim` and its number in the table of primitives. Every `@builtin` function is a primitive; its row says its arity and its exits.
- A value is named by its distance back among the values in scope: 0 is the one bound last, and a block pops what it bound. A covariable is named the same way among the covariables in scope.
- The 32 nearest values, the integers from -1 to 14, and a jump to one of the 16 nearest labels each take one byte. A `join` states how many values its label takes, so a jump writes no count.
- A block and a unit have their length in bytes in front. A `Str` literal is its number in the string table. The `@builtin` functions are numbered from `80` in one list kept with the format, and a number never moves.
- A reader looks each byte up in a table. The grouping of bytes is a help for people, not a rule.
- Before 1.0 a compiler reads only its own version of the format.

**The file of the build.** The build keeps the form of each module in its cache as a binary form with the profile `local`. It is one file for a module, not three.

- It has the header and the directory of a published file, and eight sections: strings, names, types, declarations, code, the table of units, positions, and the names of locals.
- Its hash covers every byte after the header, so a damaged file is refused. A reader also refuses a file of another version.
- A body is the tree, parent first, with values, slots and labels named by their distance back. A kind byte is the one of the byte table where the table has the word.
- The form in memory is a list of blocks with numbered values. The writer makes the tree from it. A block that a jump names, or that several branches use, gets a label of the file alone. A short list beside the tree keeps the numbers of the form.
- A unit stands beside the unit that makes it, not inside it. A jump writes the count of its values, and a `join` writes no types: the unit has a table of the types of its values.
- A unit whose blocks are no tree is written block after block, behind a byte that says so. A unit with a block that nothing reaches is one.
- It keeps test blocks, the count words and the spelling of a literal. So reading it gives the form in memory as it was written, number for number.
- `compiler/form/README.md`, "The binary form", has the layout byte by byte.

**The surface of a module** is what another module can read of it: every declaration with its types, effects and exits, and no body of a function. It is written as source. Each file of the module is kept with the body of every top-level function replaced by `= ()` and with no comment, and each token that stays is on its line and at its column, so a message about a declaration names the place in the file.

```
// std/core/src/core/option.sndl
pub fn isSome<T>(o: Option<T>): Bool = ()
```

A surface has one hash, over the files in order with their paths, less blank lines and blanks at the end of a line. A change inside a body, a comment or a blank line leaves the hash as it was. A change to a signature, a type, a given or a constant changes it. The declarations that are not `pub` are in it too.

Two kinds of body stay in a surface, because the check of another module reads them: that of a function marked `@specialize`, and that of a private function which such a body or the default of a parameter calls.

The checker reads each module of a dependency from its surface in place of its files, once the module is known to be free of errors. A module read so has few bodies to check and none to lower. The key of what the cache keeps of a module holds the module's own text and the surfaces of the modules it reads, so an edit inside a body checks and lowers that module alone. A rule that needs a body that was cut says so, and the unit is then checked again with that module read from its files. The rules on what a dependency reaches (X17 and X22) read facts that the cache keeps from the module's own check. A module of the unit itself is read so too, once its check gave no message; the module with `main` is always read from its files, and so is every module of a run of tests.

**Three kinds of continuation**

| Kind | Can be stored | Invoked | Used for |
| --- | --- | --- | --- |
| Exit | No | At most once | Returns, errors, `break`, `continue` |
| Captured (`resume`) | Yes, as a unique value | Exactly once, or aborted | Async, generators |
| Multi-shot `resume` | Yes | Any number of times | Search |

In the logic, these are restrictions on the structural rules for conclusions: second-class exits, linear captured continuations, and unrestricted multi-shot ones.

**The entry point.** `main` is an ordinary function. The compiler generates the code that starts the program, from the build parameters: the kind of app, debug or release, a test run, the operating system and the architecture. That code installs the default providers for the build and calls `main`. The parameters are also a value in the lowered form, `build`. Effects and providers has the rule.

**Exit calling convention**

- The primary exit is a plain `ret`, so the CPU's return predictor is always right on the common path.
- An alternate exit overwrites the return slot and still executes `ret`. That costs one misprediction and keeps the predictor's stack balanced.
- On platforms with shadow stacks (Intel CET, Arm GCS) that is not permitted. There the function returns normally with a flag in a register, and the caller branches after the call.
- Within a function, or after inlining, exits are direct jumps.
- Generated code is safe for a shadow stack on every platform: every `ret` returns to its own `call`, and no return address is changed. A jump past frames, as a caught bug, moves the shadow stack with it, and a stack segment has a shadow stack of its own.
- On ARM64, for Linux and Windows, a return address on the stack is signed, and checked before the return.

**The linked program** is position independent in every build, so the system loads it at a random address. Imported names are bound at start and are read-only after it, and the stack holds no code. A program for Linux has a build id, a hash of its own bytes in the note `.note.gnu.build-id`.

**The packages of a program are listed inside it.** Every built program holds the names and versions of its packages, from the lockfile, in one small section. A scanner reads it to say which programs hold a package with a known fault.

**Cleanup**

- A frame with a pending `use` cannot forward its caller's exit continuation unchanged. The compiler substitutes a landing pad that runs the cleanup and then forwards.
- A frame with no pending cleanup forwards the continuation directly, so a failure deep in a call chain lands at its handler without visiting the frames in between.
- Multi-shot capture is allowed only across a stack segment with no pending cleanup and no unique values.
- Each `resume` of a multi-shot continuation runs on its own copy of the captured segment, as it was at the capture. Variables in the segment are per branch, and variables outside it are not copied. An implementation may move the segment on the first `resume` and copy only on a later one, since most continuations are resumed once.

**Continuation capture**

- A provider that resumes immediately compiles to a plain call, and to a direct call when the provider is statically known.
- A provider that resumes later needs the caller's stack segment. On native targets each task gets a small growable stack and capture is a stack switch. Where the host cannot switch stacks, functions that may suspend are compiled to state machines; effect inference identifies them.
- Each round of a `loop`, a `while` and a `for` over a range or a generator has a check: a compare of one word with 0. An interrupt and the end of a turn set the word.

**Intrinsics**

An intrinsic is a function with no body that the compiler implements, and a primitive operation of the sequent form. It is declared with `@builtin`, the one mark for what the compiler supplies; Compile time has the mark. Outside core and the runtime, `@builtin` needs the `builtin` grant, which a distribution approves for its core library. The keyword `intrinsic` is gone, and the grant is named after the mark.

```
// core/int.sndl
@builtin
fn addChecked(a: Int, b: Int): Int
@builtin
fn addWrapping(a: Int, b: Int): Int

given Add<Int, Int => Int> =
  .add(a, b) => addChecked(a, b)
```

`a + b` on integers goes through the same given as any other type. The given is resolved statically and inlined, and what remains is one machine instruction and the overflow check. The type checker treats integers like any other type.

- In the intermediate code, each intrinsic is a primitive operation with a typing rule. The list of them is the contract between the front end and every back end.
- The interpreter implements each one as a host function. It is also the compile-time evaluator, so constant folding and `comptime` use the same implementations.
- The native back end lowers each one to instructions.

| Group | Examples |
| --- | --- |
| Arithmetic and bits | Checked, wrapping and saturating forms; comparisons; shifts; bit counts and rotations; the product of two words with both halves; sums with a carry |
| Memory | Copy, move, size and alignment of a type |
| Atomics | Load, store, compare-and-swap; the base of `Shared` and the scheduler |
| Runtime | Reference counting, with a test for unshared storage; continuation capture, abort and freeze |
| Compile time | `shape<T>`, `callSite()`, `embed` |
| Hints | Unreachable, likely, prefetch |

**A vector is its words.** A `Simd<T, N>` and a `Mask<T, N>` are 2, 4 or 8 words of 64 bits, with lane 0 in the low bits of the first. The compiler supplies six functions, which make a vector of its words and give them back, `simdOf2` to `simdIn8`. Every operation is code of `core.simd` over the words, and so is its meaning for every back end.

- The back end knows most operations on 16 bytes by their names, and writes them as instructions in place of that code: of SSE2 on x86-64, and of NEON on ARM64.
- 16 bytes are two words at a call, as a small record is, and one vector register inside a function. 32 bytes are four. 64 bytes are an object of 8 words.
- Where the lane or the size is a type variable, the vector is an object, whatever its size.
