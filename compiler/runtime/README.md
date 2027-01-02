# sndl.runtime

`sndl.runtime` is the runtime of the programs
the machine level builds (`compiler/machine`).
It is Sendurel source: the machine level lowers it
with the program, and a call of the runtime is
a call of one of its functions.

Each value is a word: a number, or the
address of an object. A function takes the
words of its arguments in the order core
declares them, then the givens and the
descriptors.

## Files

All are in `src/runtime/`.

| File | What it has |
| --- | --- |
| `abi_arm64.sndl` | the page size on ARM64 |
| `abi_x64.sndl` | the page size on x64 |
| `aes.sndl` | AES-GCM for std/crypto |
| `aes_arm64.sndl` | its blocks in assembly on ARM64 |
| `aes_x64.sndl` | the same on x64 |
| `answer.sndl` | one handler over a whole effect, for mocks |
| `arith.sndl` | number operators as functions |
| `array.sndl` | arrays and slices |
| `bytes.sndl` | bytes and the case of letters |
| `chan.sndl` | channels and `select` |
| `child.sndl` | a program that runs beside this one |
| `cont.sndl` | handler records and continuations |
| `copies.sndl` | the list that `run --copies` writes |
| `core.sndl` | entry, stacks, generators, handlers |
| `counts_arm64.sndl` | the routines of counts and blocks on ARM64, with no convention |
| `counts_x64.sndl` | those routines on x64 |
| `cpu.sndl` | the check of the processor, SHA, CRC |
| `cpu_arm64.sndl` | that check on ARM64 |
| `cpu_x64.sndl` | that check on x64 |
| `derived.sndl` | derived `Eq`, `Ord`, `Hash`, `Show` |
| `digits.sndl` | hex, base32, base64, Adler-32, by words |
| `entries.sndl` | the sorted list of a folder's entries |
| `facts.sndl` | facts of the machine for std/os |
| `find_arm64.sndl` | the search for a method of an object on ARM64, a routine with no convention |
| `find_x64.sndl` | the same on x64 |
| `foreign.sndl` | what calls from C and to C need |
| `format.sndl` | format specifiers |
| `gen.sndl` | collectors of generators, float "near" |
| `group.sndl` | groups of tasks: `par`, `race`, `scope` |
| `hash_arm64.sndl` | SHA and CRC in assembly on ARM64 |
| `hash_x64.sndl` | the same on x64 |
| `heap.sndl` | blocks of small objects |
| `host.sndl` | the system, but for files (not Windows) |
| `host_windows.sndl` | the same on Windows |
| `hostfs.sndl` | files and processes (not Windows) |
| `hostfs_windows.sndl` | the same on Windows |
| `image.sndl` | a value as bytes, as it lies in memory |
| `input.sndl` | standard input and the output writers |
| `interrupt.sndl` | Ctrl+C, the terminate signal, `quit` |
| `io.sndl` | console, `bug`, arguments, test lines |
| `kernels.sndl` | std/math's sums over `Float` lists |
| `kernels_arm64.sndl` | their loops in assembly on ARM64 |
| `kernels_x64.sndl` | the same on x64 |
| `list.sndl` | lists and ranges |
| `live.sndl` | objects left alive by a test |
| `lock.sndl` | locks between threads, made-once values |
| `map.sndl` | sets and maps |
| `mem.sndl` | objects, counts, cells, copies |
| `netwait.sndl` | the wait of std/net for a socket (not Windows) |
| `netwait_windows.sndl` | the same on Windows |
| `num.sndl` | `fixed` and `parseFloat` |
| `pow.sndl` | `x ** y` of floats |
| `procs_linux.sndl` | processors and machine facts on Linux |
| `routines_arm64.sndl` | small routines of exits, frames and continuations on ARM64, with no convention |
| `routines_x64.sndl` | the same on x64 |
| `sched.sndl` | the scheduler and the threads' pool |
| `scope.sndl` | handlers of a block given to an operation |
| `search.sndl` | the search for a byte and for a text |
| `seq.sndl` | `Seq`, `Eq`, `Ord`, `Show`, hashes |
| `signals.sndl` | signals read from a list |
| `tables.sndl` | the tables of numbers of the assembly |
| `testlimit.sndl` | the time limit of a test |
| `testsplit.sndl` | tests that several processes share |
| `text.sndl` | text and how values are shown |
| `thread.sndl` | threads, and probes used by tests |
| `timer.sndl` | timers and `sleep` |
| `turns.sndl` | the timer that ends a turn of 10 ms |
| `unicode.sndl` | tables of letters (generated) |
| `unix_linux.sndl` | what differs on Linux |
| `unix_macos.sndl` | what differs on macOS |
| `utf8.sndl` | `decode` and `decodeLossy` |
| `walk.sndl` | the walk of a bug and its trace |
| `win.sndl` | UTF-16, console, environment on Windows |

`std/text/scripts/unicode_tables.py` writes
`unicode.sndl`, and `NOTICE` has the license of
its data. A set or a map of up to 64 items is a
sorted list, a larger one a tree of such lists;
the head of `map.sndl` has the form.

A routine in assembly is a function of an
`extern` with an `asm(...)`, marked `@cpu` with
what it needs. `has(bit)` of `cpu.sndl` guards
it: the rule B110 of the checker leaves the
runtime out. `cpu.has` of core reads the same
word.

## Environment variables

A program reads these when it runs. "Set" means
any value. Each is also read under `SNDL_` in
place of `SNDL_`, and that name wins.

| Variable | Meaning |
| --- | --- |
| `SNDL_STACK_MB` | megabytes of stack per thread; wins over `maxStack` |
| `SNDL_PARK_MB` | megabytes that continuations may hold while they wait in place, 16 when not set |
| `SNDL_PARK` | `1`: each continuation is put away as soon as it waits, for tests |
| `SNDL_CPU` | `plain`: no routines by processor instructions |
| `SNDL_HASH_SEED` | a number that fixes the hash key |
| `SNDL_CGROUP` | folder read as the root of the Linux limit files, for tests |
| `SNDL_SCHED` | set: report the scheduler at the end |
| `SNDL_SHADOW` | `0`: no shadow stack on Linux x64 |
| `SNDL_REDO` | `1`: redo open calls; `0`: never |
| `SNDL_MALLOC` | set: every block from `malloc` |
| `SNDL_NOFREE` | set: keep every object, free none |
| `SNDL_POISON` | set: fill freed blocks, to catch late use |
| `SNDL_LIVE` | set: print how many objects were not freed |
| `SNDL_LIVE_BLOCKS` | set: name test blocks that left objects |
| `SNDL_TEST_MARK`, `SNDL_TEST_RESUME`, `SNDL_TEST_SPLIT` | what `sndl test` says to a runner (`testlimit.sndl`, `testsplit.sndl`) |

## Windows

- Text crosses to Windows as UTF-16: paths,
  the environment, and the console, which is
  written with `WriteConsoleW`. A file or a
  pipe takes the bytes as they are.
- The arguments of `main` are split from
  `GetCommandLineW` by the rules of the C
  runtime of Windows.
- An exit code keeps 32 bits.
- The mode of a file is its read-only
  attribute. A read-only file can be removed:
  the attribute is cleared first.
- A process is `CreateProcessW` with three
  pipes.

## The words of the machine

The functions that are not Sendurel are named
`sndl_...`. The machine level writes the entry,
`sndl_bug`, `sndl_try`, the landings of a bug
(`sndl_land_pad`, `sndl_land_catch`), the
switches of stacks of
generators and handlers, and `sndl_perform`. The
runtime declares those it calls in an
`extern "C"` block, as it does the functions
of the C library.

## Tasks

Tasks run on one thread until the program calls
`threadPool` or `background`. Then each thread
has a scheduler of its own.

The run is the root task, on the stack of the
process. Another task has segments of its own,
and its record is one of a handler, so the
switch to it is the one of a `resume`. The
loop of the scheduler runs on the stack of the
root while the root waits.

A cancel is the walk of a bug with a message
of its own: cleanups run, and only the
scheduler's catchers (`sndl_try_again`) take it.
The walk of a block that a handler leaves passes
the program's catchers in the same way.

## Continuations

`cont.sndl` has the `resume` of a clause that
resumes more than once or keeps it. A
continuation is an object. It waits in place, on
the stack where its block ran, until that stack is
needed; then it goes to a snapshot on the heap.
The head of the file says what a snapshot holds.

- A frame whose words are not known makes the copy
  a bug, never a wrong answer.
- A record of a handler or a generator has a
  count, and a prefix of 80 bytes.
- The cleanups of a dropped continuation find the
  handlers around the drop. When its clause ended
  and nothing else held it (`rtContLeft`), they
  find the handle itself.
- A block that a bug or an exit leaves is given
  back after the walk, which may still run on its
  stack (`rtWalks`).
- `SNDL_POISON=1` also unmaps each stack that is
  given back. `SNDL_REDO=1` does the open calls
  again as for a shadow stack, and `SNDL_REDO=0`
  never does.
- `compiler/machine/scripts/check-redo.sh` runs
  the search programs so, and with `windows` on
  Windows.

## Counts

The functions of the runtime count by hand
(`sndl_inc_c`, `sndl_dec_c`). They lend their
parameters, but those the machine level lists
as kept. A value a generator yields has a
count, which the loop takes. `rtEachChar`,
`rtEachByte` and `rtEachOffset` walk a list
made for them, dropped when the walk ends or
the loop leaves it. `rtEachRange` steps its
range with no list.

An object whose last count is dropped is freed
with all it alone holds: its words first to
last, each with all under it, then the object.
`rtFree` recurses 64 objects deep, and frees
what is deeper by a loop (`freeChain`), which
keeps the way back up in the objects being
freed. So a chain of any length takes little
stack and no memory.

`rtListPush`, `rtConcatOwn`, `rtMapWithOwn`
and the functions of a set or a map whose name
ends in `Keep` keep what they change. They
change it in place when it has no other
holder.

With `SNDL_LIVE` set, the end of the entry
drops the module values made
(`sndl_drop_globals`) and prints
`live objects: N` on stderr: the objects
not freed.

`rtLasting` gives an object, and all it holds, a
count that sticks. No thread writes the count
again, and the object is never freed. The
compiler uses it for what its threads read.

With `SNDL_POISON` set, the bytes of a freed
block are filled with 0x5A, so a use of a
freed object shows as a wrong value or a
crash. With `SNDL_LIVE_BLOCKS` set, each test
block that ended prints `live N: <name>` on
stderr when it left N objects live. What the
program keeps to its end counts for the block
that uses it first: a module value, and the
scheduler's own objects. `live objects: N` does
not count those.

## Blocks

A block of at most 1,024 bytes comes from a
region of addresses of the runtime's own, a
larger one from `malloc`. The region is 64 GB
of addresses, or less when the system refuses,
and memory is used 1 MB at a time. It is cut
into pages of 64 KB, each for one size of
block, a multiple of 16 bytes. The size of
each page is a byte of a table in front of the
pages, so nothing stands between the blocks.

`sndl_alloc` and `sndl_free` take a block from the
list of free ones of its size and put it back.
The heads of the lists are away from the
blocks, and the link in a free block is
encoded with a random key.

A page is never given back to the system or
used for another size. With `SNDL_MALLOC` set
every block comes from `malloc`, for a tool
such as valgrind.

## Stacks

The stack is a chain of segments. The first
is the process stack. `rtStackGrow` gives the
next: the one kept from before when it is
large enough, else a new one, with a guard
page: by `mmap` on Linux and macOS,
`VirtualAlloc` on Windows. All segments together hold at most
1 GiB, or `maxStack` of the manifest, or
`SNDL_STACK_MB`; past it is the bug
"the stack is full". A generator, or a
handler that may wait, has a chain of its
own, given back at its end. Up to 32 segments
of the least size are kept for the next chain
(`freeSegments`).

A kept continuation waits on the segment of its
block. When those that wait hold more than 16 MB,
or `SNDL_PARK_MB`, the older half is put away
(`putAway` of `cont.sndl`): the bytes of each stack
go to the heap, and the pages go back to the system,
which keeps their addresses. A use of the
continuation brings them back. The segments that
were put away do not count towards the bound. Not
on Windows.

Below a segment's limit is a margin for the
routines and for C: 16 KB on Linux and macOS,
64 KB on Windows. A new segment is at least
64 KB on Linux and macOS, and 128 KB on
Windows. On Windows a
segment's record also keeps the bounds the
thread's block gives when the segment is in
use.

On Windows, where the program has a shadow
stack, each segment has one of its own, of
half its size. `rtShadowNew` takes one that
no segment uses, or makes a fiber for it.
None is given back to Windows before the end
of the program.

## Tests

The runtime is tested through the programs of
the machine level: see `compiler/machine`.
