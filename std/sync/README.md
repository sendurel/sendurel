# sync

Channels and helpers for tasks that work at the same time.

```
import std/sync { * }
```

`par`, `race`, `select`, `scope` and `supervise` are part of the language, and `spawn`, `timeout`, `shield` and `Shared` are in core. This package has what tasks pass to each other and wait on.

```
fn sizes(urls: List<Str>): List<Int>
    needs Async, Net =
  urls.parMap(u => fetch(u).size,
              limit: 4)

scope s
  let lines: Channel<Str> = channel(16)
  s.spawn {
    for line in file.lines
      lines.send(line) orelse break
    lines.close()
  }
  for line in lines
    index(line)
```

## Channels

```
pub fn channel<unique T>(
    capacity: NonNegInt = 0): Channel<T>
pub fn channel<resource T>(s: &Scope,
    capacity: NonNegInt = 0): Channel<T>

pub fn send<resource T>(c: Channel<T>, x: T)
    | closed
    needs Async
pub fn receive<resource T>(c: Channel<T>): T
    | closed
    needs Async
pub fn trySend<T>(c: Channel<T>, x: T)
    | full
    | closed
pub fn tryReceive<resource T>(
    c: Channel<T>): T
    | empty
    | closed
pub fn close<resource T>(c: Channel<T>)
pub fn size<resource T>(
    c: Channel<T>): Int
pub fn drain<unique T>(c: Channel<T>)
    needs Async, Yield<T>
```

- A `Channel<T>` carries values from the tasks that send to the tasks that receive, in the order they were sent.
- It is one value that any task may capture. There is no pair of a sender and a receiver.
- A value may be unique: `send` moves it, and one task receives it. A pinned one is refused.
- `s.channel<Conn>(8)` makes a channel that belongs to the scope `s`, and it may carry a resource. When the scope is over, it closes the channel and what is left in it, the last sent first. A left value of a type marked `@finish` is a `bug` then, when the scope ended normally.
- `send` takes a resource over: it is closed when the channel is closed, or when the task is canceled while it waits. On a closed channel, a value of a type marked `@finish` is a `bug` then.
- `capacity` is how many values it holds. `send` waits while it is full, and `receive` waits while it is empty. With the capacity 0, `send` waits until a task receives the value. A negative capacity is a `bug`.
- `close` ends the channel. What was sent before can still be received. A second `close` does nothing.
- `send` to a closed channel takes the exit `closed`. So does `receive` on one that is closed and empty.
- `tryReceive` does not wait. It takes `empty` when nothing is there, and `closed` when nothing ever will be.
- `trySend` does not wait. It takes `full` when there is no room, and `closed` when the channel is closed. In both cases nothing is sent. With the capacity 0 there is room only while a task waits to receive. It takes a plain value only.
- `trySend` and `tryReceive` need no `Async`, and no other task of the thread runs meanwhile. A loop that calls one until it succeeds holds the thread, unless it calls `giveWay()`.
- `size` says how many values the channel holds now: sent and not yet received. A sender that waits for room has not sent its value, so a channel of capacity 0 holds none. With other tasks at work, the number may be old by the time it is used.
- `drain` yields each value until the channel is closed and empty. `for x in ch` does the same for plain values.
- A `Channel` has no `Seq` given, since receiving needs `Async`: `map` and `toList` do not take one.
- `close` wakes the tasks that wait. A `send` that still waits takes `closed`, and its value is not sent.

```
let ch: Channel<Int> = channel(2)
ch.send(1)
ch.send(2)
ch.close()
ch.receive()      // 1
ch.tryReceive()   // 2
ch.receive()      // takes closed
```

```
// a server that is busy says so
jobs.trySend(job)
  on full => return tooBusy()
  on closed => return stopping()
```

## A channel as a reader and a writer

```
pub fn channelReader(c: Channel<Bytes>)
    : Reader
    needs Async
pub fn channelWriter(c: Channel<Bytes>)
    : Writer
    needs Async
```

A pipe is a channel of chunks with a writer at one end and a reader at the other. The task that writes closes the channel when it is done, and the reader ends there. A write after that takes `io` with `Closed`.

```
let c = channel<Bytes>(4)
par
  _ = produce(c)
  total = consume(c)
```

The capacity of the channel is how far the writer may run ahead.

## Work in the background and in parallel

```
pub fn background<T, ..R>(
    body: keep {T ..R}): T ..R
    needs Async

pub fn parMap<A, B, ..R>(
    xs: List<A>, f: keep A -> B ..R,
    limit: NonNegInt = 0): List<B> ..R
    needs Async
```

- `background` runs its block on a thread of its own and waits for it without holding the caller's thread. It gives the block's value, and the block's exits reach the caller.
- The thread is none of a pool's. So the block may compute for long, or call a slow function of C, and the other tasks of the caller's thread go on. It is so under `greenThreads()` too.
- The block is a kept function, so it captures what a task may capture. The providers of the caller go with it.
- A cancel of the caller lands in the block at its next suspension point, and the caller goes on when the block has ended. A block that is inside a call of C reaches no point until the call comes back.
- A task that the block starts runs on the block's thread, or on the pool when a pool provides `Async`.
- The threads are kept for the next block, 255 at most. Past that, a block shares the thread with the fewest blocks.
- Under `deterministic` the block is a task of the caller's thread, so a test keeps its order and its virtual time.
- On the interpreter the block is a task of the caller's thread too. A block that loops with no suspension point until another task has done something does not end there.
- `parMap` calls `f` on every element, several at once, and gives the results in the order of the list.
- At most `limit` calls run at once. The default, 0, means no limit.
- A call that waits keeps a stack of its own, of 64 KB or more, and all stacks together have a limit, 1 GiB when the manifest sets none. So with no `limit` some 16,000 calls can wait at the same time; one more is the bug "the stack is full", and the others are canceled. Give a `limit` for a long list whose calls wait. A call that has not started yet needs no stack, so calls that never wait need no `limit`.
- When a call takes an exit, the others are canceled and the exit reaches the caller.

```
let thumb = background { shrink(photo) }
let pages = urls.parMap(fetch, limit: 4)
```

**A sum in parts.**

```
pub fn parSum<T>(xs: List<T>): T
    needs Async, Monoid<T>
```

`parSum` adds up a list, several blocks at once. The blocks have 4096 items whatever the number of threads, so one list gives one result on every machine, also with numbers whose addition rounds. There it may differ in the last digits from `xs.sum`, which adds from the left.

## A latch

```
pub fn latch(): Latch
pub fn set(l: Latch)
pub fn wait(l: Latch) needs Async
```

- A `Latch` says that something is ready, with no value and no exit.
- `set` marks it ready. A second `set` does nothing.
- `wait` waits until it is set, and goes on at once when it already is.
- Like a channel, it is one value that any task may capture.

```
scope s
  let ready = latch()
  s.spawn {
    warmUp()
    ready.set()
  }
  ready.wait()
  serve(8080, routes)
```

## A lock

```
pub fn lock(): Lock
pub fn hold<T, ..R>(l: Lock,
                    body: {T ..R}): T ..R
    needs Async
pub fn tryHold<T, ..R>(l: Lock,
                       body: {T ..R})
    : T ..R
    | busy
```

- `hold` runs its block while no other task holds the lock. The tasks that wait go in the order they came.
- `tryHold` does not wait. It runs its block when the lock is free, and takes `busy` when it is not. The block did not run then. A lock that other tasks wait for is not free.
- The lock is free again when the block ends, also by an exit, a `bug` or a cancel.
- A task that holds a lock and calls `hold` on it again waits for itself. Under the scheduler of a test that is a `bug`. `tryHold` takes `busy` there.
- A `Shared` is enough for a change that does not wait. A lock is for a block that waits while it holds: one request at a time on a connection.

```
// one lock for the connection, made where
// the connection is: let line = lock()
fn ask(line: Lock, c: Conn,
       q: Query): Reply
    needs Async, Net =
  line.hold {
    c.write(q)
    c.readReply()
  }
```

```
// one cleaning at a time, and none in a queue
fn tidy(cleaning: Lock) =
  cleaning.tryHold { removeOld() }
    on busy => info("somebody cleans")
```

## A lock for readers and writers

```
pub fn rwLock(): RwLock
pub fn holdRead<T, ..R>(l: RwLock,
    body: {T ..R}): T ..R
    needs Async
pub fn holdWrite<T, ..R>(l: RwLock,
    body: {T ..R}): T ..R
    needs Async
```

- Any number of readers hold an `RwLock` at once, or one writer.
- `holdRead` runs its block as a reader, and `holdWrite` runs it alone.
- Readers and writers get the lock in the order they came. So a writer that waits holds back the readers that come after it, and is not held up for ever.
- The lock is let go when the block ends, also by an exit, a `bug` or a cancel.
- A task that holds the lock and asks for it again can wait for itself.

```
// let routes = rwLock()
fn route(routes: RwLock, t: Shared<Table>,
         path: Str): Handler
    needs Async =
  routes.holdRead { t.value.find(path) }
```

## A barrier

```
pub fn barrier(parties: PositiveInt)
    : Barrier
pub fn wait(b: Barrier) needs Async
```

- `wait` waits until as many tasks wait as the barrier was made for. The last to come does not wait, and lets all of them go.
- A barrier can be used again, round after round.
- A task that is canceled while it waits no longer counts.
- Fewer than one is a `bug`.

```
// let ready = barrier(4)
fn worker(ready: Barrier) needs Async =
  load()
  ready.wait()    // all four have loaded
  work()
```

## A condition

```
pub fn condition(lock: Lock): Condition
pub fn wait(c: Condition) needs Async
pub fn notify(c: Condition)
pub fn notifyAll(c: Condition)
```

- A `Condition` is for waiting, under a lock, until something holds, as "the queue is not empty".
- `wait` lets the lock go, waits for a `notify`, and takes the lock again. It is called inside `hold` of that lock. A call while nobody holds the lock is a `bug`.
- `notify` wakes the task that has waited longest, and `notifyAll` every one. With none waiting they do nothing.
- Call `wait` in a loop that tests what is waited for, since another task may run between the `notify` and the return.
- A cancel of a waiting task takes the lock again before it goes on. A `notify` that was meant for it goes to the next.

```
fn take(jobs: Shared<List<Job>>, line: Lock,
        filled: Condition): Job
    needs Async =
  line.hold {
    while jobs.value.isEmpty
      filled.wait()
    let job = jobs.value[0]
    jobs.update(xs => xs.drop(1))
    job
  }
```

## A semaphore

```
pub fn semaphore(permits: PositiveInt)
    : Semaphore
pub fn acquire(s: Semaphore) needs Async
pub fn release(s: Semaphore)
pub fn tryAcquire(s: Semaphore) | busy
pub fn hold<T, ..R>(s: Semaphore,
                    body: {T ..R}): T ..R
    needs Async
pub fn tryHold<T, ..R>(s: Semaphore,
                       body: {T ..R})
    : T ..R
    | busy
```

- A `Semaphore` has a number of permits. At most that many tasks hold one at a time.
- `acquire` takes a permit and waits while none is free. `release` gives one back.
- `tryAcquire` takes a permit when one is free now, and keeps it until `release`. It does not wait, and takes `busy` when none is free.
- `hold` runs its block with a permit, and gives it back when the block ends, also by an exit, a `bug` or a cancel.
- `tryHold` does the same without waiting. It takes `busy` when no permit is free, and the block did not run then.
- Fewer than one permit is a `bug`. So is a `release` with no permit taken.
- A semaphore with one permit works as a lock does. `parMap` with a `limit` covers a list; a semaphore is for work that starts in several places.

```
// made once, where the tasks start:
// let slots = semaphore(4)
fn fetchOne(slots: Semaphore,
            u: Str): Bytes
    needs Async, Net =
  slots.hold { fetch(u) }
```

## Atomic values

```
pub fn atomic(v: Int): Atomic<Int>
pub fn atomic(v: Bool): Atomic<Bool>

pub fn get<T>(a: Atomic<T>): T
pub fn set<T>(a: Atomic<T>, v: T)
pub fn swap<T>(a: Atomic<T>, v: T): T
pub fn add(a: Atomic<Int>, d: Int): Int
pub fn compareAndSet<T>(a: Atomic<T>,
    expected: T, v: T): Bool
    needs Eq<T>
```

- An `Atomic<Int>` or an `Atomic<Bool>` is one value that any task may capture. Each function is one step: no step of another task falls between its read and its write.
- `swap` writes a value and gives the one before. `add` adds and gives the number before; the sum wraps around.
- `compareAndSet` writes only when the value is the expected one, and says whether it wrote.
- A `Shared` holds any value and changes it with a function. An atomic value is for a counter or a flag.

```
// let served = atomic(0)
// let stopping = atomic(false)
fn serveOne(r: Request,
            served: Atomic<Int>,
            stopping: Atomic<Bool>) =
  if stopping.get() then return
  served.add(1)
  answer(r)
```

## Giving way

```
pub fn giveWay() needs Async
```

`giveWay()` gives the other tasks a turn. Under the scheduler of a test the task goes to the back of the ready queue. On a real scheduler it is a hint.

## Limits

- An `RwLock` has no form that does not wait.
- A `tryHold` whose block takes an exit `busy` of its own does not tell the two apart. Give the exit of the block another name.
- An `Atomic` holds an `Int` or a `Bool`. Any other value goes in a `Shared`.

## Prelude

`import std/sync { * }` brings these names:

```
channel  background
```
