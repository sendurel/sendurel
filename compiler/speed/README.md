# speed

A package of tests that catches a slower compiler, and slower programs from it. It counts the instructions of five fixed jobs and compares them with the approved counts.

```
compiler/speed/scripts/check-speed.sh
```

It fails when a job takes more than 2 percent more instructions than its approved count, when a program it makes is more than 2 percent larger, or when a job holds more memory than its limit.

## The jobs

- **check**: check the fixed program, about 7,000 lines.
- **hello**: build a hello world with an empty cache, as a new user does.
- **build**: build the fixed program, with the runtime and core in the cache.
- **edit**: build it again after one line changed.
- **run**: run the program that **build** made. It parses its own sources and prints the tree, so the count shows what the compiler's output takes: text, lists, matches, records and the counting of references. Loops over numbers are not in it.

`data/program/` is the fixed program. It does not follow the compiler's source. `std/core` and the runtime are part of the jobs, so a larger core shows in the counts.

## Take new counts

```
compiler/speed/scripts/check-speed.sh \
  --accept
```

This is the whole update. It writes the counts of the run into `baselines/`, says how far each moved, and the files are committed with the change that moved them. Nothing else writes there.

- A run names each count that moved by a thousandth or more, also when it passes. After a gain, accept the new counts, or a later loss can hide in the room it left.
- Ten losses of 1 percent add up, since each run is compared with the same approved count.

The limits of memory are numbers in `tests/compiler.sndl`, changed by hand. Memory is not the same on every run.

## What it needs

- Valgrind, Python 3, and linux-x64. A count is approved for one target.
- A `sndl` tool to start from: `SNDL`, else `out/p9/fp/gen2`. The script builds the tool of the working tree with it, and then again with the result, so what is measured is the compiler compiled by itself.

The compiler's jobs run side by side. Load on the machine changes the time and not the counts: two runs of the same compiler differed by less than one instruction in 100,000.

It does not see time spent waiting for the disk or in the kernel, or cache misses.
