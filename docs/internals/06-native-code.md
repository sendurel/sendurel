# From the sequent form to machine code

The proper compiler lowers the Sequent form to machine code for x86-64 and ARM64, and writes a program for Linux, Windows or macOS with no foreign tool. A value lives in a slot of its frame, or in a register. One that is needed after a call has a slot too, and is read again from it.

Four libraries hold it. Each has its `README.md`.

| Library | What it holds |
| --- | --- |
| `sndl.passes` | The pass `counts` with its rule, and the passes that make the form smaller and faster |
| `sndl.machine` | The form lowered to x64, and the tool |
| `sndl.x64` | The instructions and their bytes |
| `sndl.runtime` | What a built program calls, in Sendurel |

`sndl.elf` writes the object, and `sndl.link` links it. The rules of the form that this level relies on are decided on the page of the sequent form. The choices made at this level may still change.

## The path

```
modules of the form
  -> the passes, with counts
  -> machine.lowerProgram
  -> x64.assemble
  -> elf object
  -> link
```

- `form.lowerProgram` gives the modules of the program from its entry, with the modules of `compiler/runtime`.
- The passes make the form smaller and faster ([Passes over the sequent form](05-sequent-passes.md)). Of them `counts` places `hold`, `release` and `take`. The machine level lowers those and `only`.
- `lowerProgram` gives the functions and the data of the program, and the list of what is not built.
- One table of forms in `sndl.x64` drives the encoder and a small disassembler.
- The program links as a static PIE on musl. With `--target linux-x64-glibc` it links against the glibc of the system. Builds and targets has the linker.

## The tool

```
machine build -o out/app app.sndl
machine run app.sndl [args]
machine test std/csv
machine mach [--fn name] app.sndl
```

- `build` checks, lowers and writes a program.
- `test` builds the test blocks of each file into one program and runs it.
- `mach` prints the machine code of each function before registers are chosen.
- A build stops on what it reaches that is not built. With `SNDL_NOT_BUILT=run` each such place is a bug at run time instead.

## A value

A value is a word: a number, or the address of an object. A value of two words is a pair.

A place that holds one word, as an item of a list or an argument of a function value, holds a pair in a box. Code that takes a pair out of such a place, and only reads its fields or hands it on to another such place, keeps the box and makes no new one.

A list of records of 2, 3 or 4 plain numbers, as `List<(Int, Float)>`, may have them in line: the words of each item lie in the list, one item after another, with no box.

- The header of the list says which it is. Its case is 0 for one word an item, and 8, 9 or 10 for 2, 3 or 4 words in line. The type does not say it, so code that reads an item looks at the header.
- A list is in line from its first item on, when code that knows the type makes it or pushes into it. Code of a type variable makes boxes. It reads an item in line as a box that is made for it.
- A list that is joined to another takes the form of the first, unless the first is empty. A place in a list that is lent as one word turns the list into boxes.
- A set and a map have their items in boxes.

An array of such records is in line too, with the same cases in its header. Code that knows the type, and code of a type variable whose descriptor says it, makes it so. An array of a tuple or of a generic record that only code of a type variable made has boxes, so code that reads or stores an item looks at the header here as well.

An array has longer records in line as well: a record of one case with 5 to 16 numbers, the numbers of small records in it counted, and with no type parameter. The case of its header is the number of words and 6 more, from 11 to 22. A list holds such a record as an object, so each way from an array to a list makes one. So does a use of the item that needs an object, such as an argument of a call. Where the record is only looked at, changed and stored, the numbers go straight between the array and the registers, as with

```sndl
xs[i].count += 1
xs[i] = xs[j] with (hit: true)
```

An array stays as it was made, because its slices read the same words. An item that is lent as one word, as `!a[i]` to a generic function, goes into a box for the call, and its words go back when the call ends, also by a bug or an exit.

An `F32` in a word is its 32 bits, with zeros above them. Its arithmetic is that of single precision, with no step through a double.

A field of a record or of a case is one word too, but for a small record of 2, 3 or 4 plain numbers. Its words lie in the object of the larger one, with no box:

```
data V2 = (x: Float, y: Float)
data Body = (pos: V2, mass: Float)

header  pos.x  pos.y  mass
```

- The type that the field is declared with decides, so every code that reads the object knows it. A field of a type variable is one word, whatever it holds.
- A tuple, a closure and a pair have boxes. So have a case of more than 20 fields, a record of `std/fs` and of `std/os`, which the runtime makes or reads, and a call of an effect as data.
- To copy the larger object copies these words, with no count to change. Generic code gets a box that is made for it. A descriptor of a derived given says the word where each field begins.
- A field that is lent with `!` as one word, to generic code or a function value, goes into a tuple for the call and back after it, as a variable of two words does.

- A vector of 16 bytes is two words as well. It stays in one vector register where the scan has one to give.
- An object starts with a header word. The count is in the high half, the kind and the case below it.
- A count of 2^31 or more sticks, so it never wraps.
- A list, a text, a set or a map with one holder is changed in place.
- An object that threads share is marked: its count n is kept as -n, and changes in one atomic step. What a marked object holds is marked too, so a value is marked with all its parts when it crosses to another thread, or is stored in a cell that threads share.
- A marked object with a count of -1 has one holder as well, and that holder may change it in place. The look at the count is a load that acquires, and a holder that lets go of its count releases. So what the other holder read is over when the count says -1. Nobody can become a second holder meanwhile, since only a holder gives a count to another.
- A list of objects keeps its mark while its one holder changes it, and what is put into it is marked. So no change looks at the other items. An address of an item that is lent to a call (`f(!xs[i])`) takes the mark off the list, and the next crossing reads the counts of all items.
- A value that is read with no count is safe beside that: what it was read from is held by a count for that time, or is state that only the holder of its lock changes.
- An object of at most 1,024 bytes is a block of the runtime's own region, by its size. A larger one comes from `malloc`.
- Generic code has one copy. A function takes the words of its arguments in the order core declares them, then the givens, then the descriptors of its type variables.
- A function marked `@specialize` has a copy for each set of types besides, with no descriptor, and with a hidden given only where the caller was passed one itself. A copy is a module of its own in the program, so it has its own object, named by the function and the types.
- A descriptor says whether the values of its type are counted objects. A record of one field is held as that field, so the descriptor of `Box<T>` follows the one of `T`. How a value of a type is held is decided in one place, `classAt` of `compiler/form`: a step that meets the type of an item, a field or a place asks it, because the class of a generic declaration does not say it.

## Who holds a value

The caller of a function gives it each argument with a count, or lends it: the caller keeps its count until the call is over, and the function counts nothing.

- A parameter `&T` is lent. So is a parameter of a plain type that the function only reads, which the compiler works out over the whole program.
- A function only reads a parameter when it stores it nowhere, gives it back to nobody, and passes it only to functions that read it too. Nothing taken out of it may be changed in place, and after its last use the function calls nothing.
- A function called as a value owns what its type says. A stub in front of it drops the arguments that the function only read.
- A part of a lent value, as `b.xs`, has no count of its own while it is only read.
- A value read out of a variable, a list or an object has no count while it is only looked at, when what holds it lives longer and nothing changes it in between. This holds over the ways of an `if` or a `match`, and for the item of a `for`.
- A store into an array that lives on, `a[i] = v`, reads the array and counts nothing.
- A slice that is only lent, as in `sum(&a[1..])`, is four words in the frame, with no object on the heap and no count. One that something may keep, as a lambda does, is an object.

## A `match` over numbers

A `switch` tries its arms in order. When many arms test whole numbers or characters, the machine level finds the arm in another way.

- Up to 8 numbers are compared one after another. So are up to 16 that are not near each other.
- Numbers near each other are a row of jumps, one for each number from the least to the most. The code subtracts the least number, compares once, and jumps into the row. A number with no arm has a jump too, to what comes after these arms. There are at most four jumps for each number that has an arm.
- Other numbers are cut in two at a wide gap, with one compare, until a part is few numbers or a row.

```
  cmp rax, 12
  jae .L26
  jmp.row
  jmp.ent .L14
  jmp.ent .L15
```

A row is code: each entry is a jump, of 5 bytes on x64 and of 4 on ARM64. So the linker has nothing to fill in, and a pass over the items sees where each entry goes. `jmp.row` is a few instructions, which make the address of an entry from the number and jump there.

## A frame and a call

A function has a frame on `rbp`. Values, slots and temporaries are words of the frame.

```
rdi rsi rdx rcx r8 r9
        the first six words
stack   the rest
rax     the value
rcx     a second word
rdx     the number of the exit
```

- The exit's number is 0 for the normal end and 1 for cancel. The caller branches on it after the call, so every `ret` returns to its own `call`.
- A call that has no way to take an exit looks at the number too, when the callee is a value or passes on a rest. An exit there is the bug "an exit no one takes", with its name. The checker refuses such a program, so this is a fault of the compiler, told in place of a wrong value.
- A unit inside a function `f` is the code `f$k`. The default of parameter `k` is `f#k`.
- A closure, an object or a given is called through its table: one word per argument after the object, with a pair boxed. A table is its size, then pairs of a member's number and its code.
- Data is reached relative to `rip`.

## ARM64

The lowering and the runtime's routines write one machine level, in the operations of x86-64. For an ARM64 target a last step turns each function into instructions of ARM64.

- The scan has more registers to give than on x86-64.
- The words of the arguments are `x0` to `x5`, as in C. The value comes in `x8` and `x3`, and the exit's number in `x2`.
- `x15`, `x16` and `x17` are scratch. `x18` belongs to the system, and no code names it.
- `x29` and the return address stand at the bottom of a frame, so a bug walks the frames as on x86-64.
- On Linux and Windows a function that stores its return address signs it first (`pacibsp`), and checks it after it is loaded back (`autibsp`). The signature is made with a key of the process and the address of the frame. A bug's walk takes the signature off before it looks an address up. A processor without pointer authentication skips both instructions. `signReturns = false` in the manifest of the program leaves them out ([The manifest](../toolchain/04-manifest.md), "[build] and [build.TARGET]").
- Data is reached by its page and the offset in it.

## Effects and bugs

- An operation goes to the nearest handler on a chain of records: a generator, a handler that resumes at once, a handler that may wait, or a provider of `with`.
- An operation gives its clause one word for each argument, a pair in a box. Up to four go in registers. Of more than four, the fourth word is an object that holds the words after the third, and the clause reads them at its entry. An operation takes 18 arguments at most.
- A generator, and a handler that may wait, run their block on segments of their own.
- So does a task. It gets its first segment when it runs for the first time, not when it is started.
- A bug walks the pads of `defer` and `use` down to the nearest catcher. With none, the program ends with code 101.
- A derived given has a descriptor of its type, and the runtime compares, hashes and shows by it.

## Resuming more than once

A clause of a `@multishot` operation may resume its block several times, and a clause may keep `resume`. The block then waits as a continuation.

- The first `resume` runs the block where it stands. For a later one the live bytes of its stack are copied to the heap at the operation, and put back at the same addresses. No pointer into the stack changes.
- The copy also has the records of the handlers and generators inside the block, the variables that closures share, and a count of each object that a frame holds. So a branch that changes a list first copies it.
- The table of each call names every word of the frame that holds a count.
- Two branches of one block take turns at its addresses. The one that leaves is copied out first.
- `k.resume(v)` as the last thing the block of a handler does takes the place of that block. A chain of them does not grow the stack.
- A program with no such clause pays nothing at run time.

A processor with a shadow stack keeps the return addresses a second time. There the runtime does the open calls of a block again, each by a real `call`, when it puts the block back. `SNDL_REDO=1` asks for the same without a shadow stack, to test it.

## The stack

The stack is a chain of segments. The first is the process stack.

- A function with a frame checks the stack on entry. Short of room, it calls itself again on the next segment, through `sndl_grow`, and comes back to the segment before when it returns.
- A segment is at least 64 KB, mapped with a guard page below it. Some are kept for the next generator.
- All segments together hold at most 1 GiB, or what `maxStack` in the manifest of the program says. The variable `SNDL_STACK_MB`, in megabytes, wins over both when the program runs. Past the bound is the bug "the stack is full".
- A kept continuation waits on the segment of its block, and holds a page of it or more. When those that wait hold more than 16 MB together, the older half is put away: the bytes of each stack go to the heap, the pages go back to the system, and the addresses stay the block's, so it never moves. A use of the continuation brings them back. What was put away does not count towards the bound. Only a block that is alone on one segment is put away, and none on Windows. `SNDL_PARK_MB` sets the amount for a run, and `SNDL_PARK=1` puts each away at once, for tests.
- **A function of C runs on the system stack of its thread:** the process stack for the first thread, and for another the stack the system gave it. C checks no stack, and a segment may be small. A call from a segment copies its stack arguments over, switches to the system stack where it was left, and switches back after. A call that is already there is a plain call. The runtime's own calls into the C library stay on the segment, which keeps room for them.
- **A function that C calls back** starts on that stack. Its entry finds the thread's block by a key of the C library, since C may have used the thread's register.

## The scheduler's report

`SNDL_SCHED=1` makes a program write three lines on standard error when it ends:

```
sched: threads 5, tasks 8, taken over 1,
  background 2
sched: longest turn 1830.937 ms, task 0
sched: longest ready wait 1830.925 ms, task 1
```

The first line is one line in the output.

- **threads** ran tasks: the main thread, those of `threadPool` and those of `background`.
- **tasks** were made, **taken over** by another thread of the pool before their first turn, and **background** blocks got a thread.
- **The longest turn** is the longest time a task ran between two suspension points. **The longest ready wait** is the longest time a task could run and did not.
- A long turn beside a long wait says that one task held up another. `background` around the work of the long turn is the way out. With the turns of 10 ms below, a long turn is one with no round of a loop that could give way.
- Task 0 is the main task. On one thread the numbers start again at 1 when no task is left.
- The report comes at the normal end, after a bug, and after an interrupt or `quit`.
- With the variable not set, the cost is the test of one word where a task is made, becomes ready or gets its turn.

## The turns of 10 ms

Each round of a `loop`, a `while` and a `for` over a range or a generator compares one word of the process with 0. An interrupt sets the word, and so does a timer of the runtime, when a task has run for 10 ms while another task, a timer or a descriptor of its thread waits. The round then calls the scheduler, which gives way.

Under `threadPool` a started task stays on its thread, so a thread that started a new task at each end of a turn would soon have them all, and a free thread would find none to take over. When a turn of a task is over for the first time while new tasks wait on the thread, the thread leaves them to others for 50 ms, and for 50 ms more for each ready task whose last turn was cut too. It runs its started tasks meanwhile. With none of these it starts a new one at once. When the time is over it starts one, and hands one to each busy thread that has no more started tasks, so long tasks gather on no thread.

- The timer is a thread of its own. It starts at the first need, looks every 5 ms, and sleeps while no thread has a second thing to do. So a turn lasts 10 to 15 ms, and a program that runs one task has no such thread.
- A cancel that waits lands at such a round too, and what the loop held is given back, also what was in registers.
- The calls in a clause of a provider that keeps state, and the call of the function of an `update`, are marked in the tables of the walk of a bug. The scheduler reads the frames up to the start of the task, and gives way only when none is marked.
- A round in the block of a `handle` whose clauses keep `resume` or resume more than once does not give way, since the copies of a continuation share one stack. A cancel lands there.
- A loop that spends nearly all its time in such marked code is seldom seen outside it, so it gives way late or never.
- Linux on x64 has the turns. The other targets have the check for an interrupt only.

## Messages between two threads

A task that gets a message from another thread is made ready on its own thread.

- Each channel has a lock of its own, which is taken only when the channel is shared between threads. Messages over different channels don't wait for each other.
- A `select` takes the locks of all its channels, in the order of their addresses, and gives them back together. So its arms are all seen at one moment, and two of them can't block each other.
- A task that waits has one word that says so. Whoever makes it ready, a message, a timer, a cancel or the end of another task, changes this word in one atomic step. One of them wins, and the others leave the task alone. The task takes its places out of the other channels before it goes on.
- Each thread has a post box for the tasks that others make ready. To put one in takes no lock. The thread empties it in one step.
- Only a thread that sleeps is woken. One that is awake looks at its post box before it sleeps.
- The call of the system that wakes a thread comes after all locks are given back, so no other thread waits for it.
- A thread that was woken by another looks for its next task for about 30 microseconds before it sleeps again. When none came, it sleeps at once the next time. So two tasks of two threads that ask and answer in turn don't sleep at each message, and a thread with nothing to do uses no processor.

One lock of all threads is left. It guards what happens once in the life of a task: its start, its end, its group, its cancel, and the move of a new task to another thread. A thread never holds it together with the lock of a channel.

Tasks that only pass messages and do little else are still fastest on one thread.

## The runtime

The runtime is Sendurel source, lowered with the program. A call of the runtime is a call of one of its functions.

- It stands on the C library, and calls it through `extern "C"` declarations.
- The routines that must be machine code are named `sndl_...`. The machine level writes those that hold marks for the walk of a bug or switch stacks: the entry, `sndl_bug`, `sndl_try`, the switches of stacks, and `sndl_perform`.
- The other routines in machine code are functions in assembly of the runtime itself: the routines of counts and of blocks, `sndl_find`, small routines of exits and continuations, the hashes, the checksums, AES-GCM and the loops of `std/math` over floats. Their texts are in the `_x64` and `_arm64` files of `compiler/runtime`.
- No runtime function calls program code.

## The marks of the program

- The program is position independent, linked with relro and immediate binding, with a stack that is not executable.
- No return address is ever changed.
- On ARM64, for Linux and Windows, a return address on the stack is signed. A changed one stops the program at the return.
- A jump past frames takes the return addresses it passes off the shadow stack. When a block is left, the runtime walks its stack from the stack of the handle. Before the walk lands on the block's stack, it takes its own return addresses off the shadow stack of the handle.
- A Windows program for x64 is marked as one that works with shadow stacks. Where the processor and Windows have them, each segment of the stack has a shadow stack of its own, and a switch of segments switches it.
- A program for Linux x64 asks the kernel for a shadow stack at its start. `SNDL_SHADOW=0` leaves it off. Where the kernel and the processor give one, each segment has its own, as on Windows. Where they do not, the program runs without. No mark in the file is needed, and none is written.
- `shadowStack = false` in the manifest of the program leaves out the request on Linux and the mark on Windows ([The manifest](../toolchain/04-manifest.md), "[build] and [build.TARGET]").
- A Windows program has unwind information for every function, on x64 and on arm64, so a debugger can walk its stack. On arm64 it says where a return address is signed.

## Lines and frames for a debugger

A program for Linux or Windows has the sections of DWARF 4 that a debugger and a profiler read: `.debug_info`, `.debug_abbrev`, `.debug_line`, `.debug_ranges`, `.debug_aranges` and `.debug_frame`. [Builds and targets](../toolchain/06-builds-and-targets.md), "A debugger", says what a debugger shows with them.

- **The compiler writes no DWARF.** An object has one section `.sndl_debug`, which is not loaded and has no relocations. It lists the files, and for each function its symbol, its name for a debugger, its file, its size, the line and column at each distance from its start, and the rules of its frame.
- **The linker writes the sections,** after it has placed the code and left out what nothing reaches. Every address is final, so the sections have no relocations, and a function that was left out has no lines. There is one unit for each file of each object.
- **The lines are those of a bug's trace.** The first row after the prologue is always written: a breakpoint on a function stops there. The return of a function keeps the line before it.
- **The rules of a frame** come from what the unwind information of Windows is made from. On x64 that is the stretches of a function: after each `push`, each change of `rsp` and the move to `rbp`, and again at each way out. On ARM64 it is what undoes the frame at each instruction, and the rules say where a return address is signed. They are in `.debug_frame`, which is not loaded, and not in `.eh_frame`.
- **The first frame on the stack of a generator, a task or a waiting block** is `sndl_gen_entry`. Its rule reads the stack that waits out of the record of the block, so the walk goes on there. Its frame has the mark of one that a signal made, since a debugger takes the caller of no other frame from a stack that is not further out.
- **In a Windows program** the sections stand after `.reloc`, each at the next page of the addresses, with no gap, and are marked as not loaded. A name of more than eight letters is in the table of strings. An address is counted from the base the program asks for. The unwind information of `.pdata` stays beside them.
- **In a program for macOS** the sections are in a segment `__DWARF` between the data and `__LINKEDIT`, named `__debug_info` and so on. The segment has bytes in the file, no size in memory and no rights, and its sections are marked as a debugger's, so the system loads none of it. The signature covers it as any other byte of the file. It is not tested on a Mac.
- **The same input gives the same bytes.** The sections hold no time and no path of the machine.

## Not built

- A way for lldb on Windows to find the callers past `sndl_gen_entry`. It walks by `.pdata`, whose codes cannot name a caller on another stack.
- Unwind tables that the program itself reads. A bug walks records on the stack for its trace.
- An operation of more than 18 arguments. The build stops and says so.
- An operation with type variables of its own, taken as data by a handler over a whole effect.
- A copy of a continuation while a function of the runtime that calls program code waits inside the block. It is a bug that says so.
