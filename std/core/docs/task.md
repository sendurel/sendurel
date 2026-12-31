# core.task

What tasks share: `spawn` and `start`, `Shared` and `Weak`, `greenThreads` and `threadPool`, the schedulers of programs, and `deterministic`, the scheduler of tests, with its `clock`.

`par`, `race`, `select`, `scope` and `supervise` are part of the language. Concurrency has them. Channels, `background` and `parMap` are in the `sync` package.

## spawn

```
pub fn spawn<..E>(s: &Scope,
                  body: keep {() needs ..E})
    needs Async, ..E
```

- Starts the block as a task of the scope. The scope does not end before its tasks do.

```
scope s
  for url in urls
    s.spawn { fetch(url) }
```

## start

```
pub fn start<..E>(s: &Scope,
                  body: keep {() needs ..E})
    : Task needs Async, ..E

pub resource codata Task =
  .wait() needs Async
  .stop(within: Duration): Bool
    needs Async
  .close() needs Async
```

- `start` is `spawn` that gives the task back, as a resource.
- `close` cancels the task and waits for its end, with its cleanups done. So `use` lines stop their tasks in reverse order.
- `wait` waits until the task has ended by itself.
- `stop` cancels the task and waits at most `within`. It gives whether the task has ended. A `close` after it waits on.
- A cancel or a bug that ends the scope leaves a started task to its `close`.

```
scope s
  use log = s.start { flushLoop() }
  serve(8080, routes)
// serve has ended: flushLoop is stopped
```

## Shared

A cell that several tasks may read and change.

```
pub fn read<T, U, ..R>(c: Shared<T>,
    f: T -> U ..R): U ..R
pub fn update<T, ..R>(c: Shared<T>,
    f: T -> T ..R): () ..R
pub fn exchange<T>(c: Shared<T>, x: T): T
pub fn value<T>(c: Shared<T>): T
pub fn same<T>(a: Shared<T>, b: Shared<T>)
    : Bool
```

- `Shared(x)` builds a cell.
- `read` calls `f` with the value. `update` stores `f` of the value. No other task sees a half-made change.
- `exchange` stores `x` and gives the value before, in one step.
- `value` gives a copy of the value.
- `same` is true when the two are one cell.

```
let hits = Shared(0)
hits.update(n => n + 1)
let before = hits.exchange(0)  // 1
```

## Weak

```
pub fn weak<T>(x: Shared<T>)
    : Weak<Shared<T>>
pub fn get<T>(w: Weak<T>): T | none
```

- A `Weak` does not keep its shared value alive. Only a `Shared` value has weak references, because only it has identity.
- `get` takes the exit `none` when the value is gone.

## greenThreads

```
pub fn greenThreads(): Async

given Async = greenThreads()
```

- The scheduler of programs, and the default provider of `Async`: a `main` that runs tasks writes nothing for it.
- It runs every task on the thread of the program, first in, first out. A task gives way where it waits, and at a round of a loop once it has run for 10 ms (Concurrency has where).
- `sleep` and `timeout` wait on the clock of the system. A `sleep` never ends early; it may end late. `sleep` is in `std/time`.
- A read of the console, of standard input or of a pipe waits without holding up the other tasks, and so does the wait for a program started with `run`. A read of a file on a disk does not give way.
- When every task waits and no timer is set, the program ends with a `bug` that names what waits.

## threadPool

```
pub fn threadPool(
    threads: PositiveInt =
      poolProcessors())
    : Async
```

- Runs the tasks on that many threads of the system, the main thread among them.
- With no number it takes as many as the program may use processors, at least 1 and at most 255. `parallelism` of `Host` in `std/os` gives the count to a program. A number below 1 is a `bug`.
- Two tasks may run at the same time, so they share only what may be shared: values that do not change, channels, `Shared` and the types of `std/sync`. The checker refuses the rest.
- Concurrency has the rules, and which tasks move to another thread.

```
import std/sync { parMap }

fn main() =
  with Async = threadPool()
  let xs = [1, 2, 3].parMap(n => n * n)
  print(xs)
```

## deterministic

```
pub fn deterministic(seed: Int = 0,
    start: Instant = fromUnixMs(0)): Async
```

- The scheduler of tests, a provider of `Async`. Concurrency has its rules.
- The seed picks among the ready tasks. With 0 they run first in, first out.
- Its virtual time starts at `start`.

```
with Async = deterministic(seed: 1)
```

## clock

```
pub fn clock(s: Async): Clock
```

- The clock of a scheduler. Under `deterministic` it reads the virtual time, so `now()` agrees with the timers. On a real scheduler it is the system clock.
- `elapsed()` counts from the call that made it.

```
import std/time { sleep }

let sched = deterministic(seed: 1)
with Async = sched
with Clock = sched.clock
let start = now()
sleep(5.sec)
assert now() == start + 5.sec
```
