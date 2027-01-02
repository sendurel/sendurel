# Concurrency

There is no `async` keyword. Code is written in direct style, and the scheduler is a provider.

```
fn page(id: Id): Page | fail: Error =
  par
    u = fetchUser(id)
    o = fetchOrders(id)
  render(u, o)

let r = race
  fetch(mirrorA)
  fetch(mirrorB)
```

- `par` runs its branches concurrently and waits for all of them.
- The first exit taken cancels the sibling branches and propagates. An exit that a second branch takes meanwhile is dropped. `par` is structured: the exit leaves it only after every branch has ended and the cleanups of the canceled ones have run. A branch that should not cancel the others handles its own exit, for example with `orelse []`.
- `race` keeps the result of the first branch to end and aborts the rest. A branch ends by a value or by a named exit, and either one ends the race. `timeout` is a race of this kind.
- The branches of a `race` that give a value give one type, as the branches of an `if` and a `match` do. Branches of different types are wrapped in a data type of the program's own. A branch that ends by an exit gives no value, so `timeout` needs no second type.
- Like `par`, it is left only after the losing branches have ended and their cleanups have run, so a `shield` in a loser delays the result.
- A branch may give a resource. When another branch of the `par` leaves after it, or when the branch loses the `race`, the resource is closed.
- Canceling a task aborts its continuation, so its `use` cleanups run.

**Network requests.** A request suspends its task while it waits, and the worker runs other tasks meanwhile. The code reads like blocking code.

```
effect Net =
  .get(url: Uri): Response | net: NetError

fn fetchOne(u: Uri): Page | net: NetError =
  let r = retry(3) {
    timeout(2.sec) { get(u) }
      on late => exit net(TimedOut(u))
  }
  parsePage(r.body)
```

Fetching many URLs at once, eight at a time, keeping the failures:

```
data Outcome =
  | Loaded(Page)
  | Failed(Uri, NetError)

fn crawl(urls: List<Uri>): List<Outcome> =
  urls.parMap(loadOne, limit: 8)

fn loadOne(u: Uri): Outcome =
  Loaded(fetchOne(u))
    on net(e) => Failed(u, e)
```

- `get` is where the task suspends. No call site is marked, and `fetchOne` has the same shape whether the scheduler uses threads or green threads.
- `timeout` cancels the request by aborting its continuation, and the socket's `use` closes the connection.
- `retry` runs its block again when the block takes an exit, and propagates the last one after three attempts.
- Each branch handles its own `net` exit, so one failed URL does not cancel the rest. Without that `on`, the first failure would cancel the others and propagate.

The serving side uses the same pieces: one task per connection, all owned by a scope.

```
fn serve(port: Int, routes: Routes)
    | io: IoError =
  use l = listen(port)
  scope s
    loop
      s.spawn(l.accept()) { conn =>
        use c = conn
        respond(c, routes)
      }
```

When `serve` exits, the scope cancels the open connections and each one's cleanup runs before the listener closes.

**A task gets what it owns as an argument.** The block of `spawn` captures plain values only: no resource, no unique value, no `var` and no borrow. A value that stands before the block is handed over. It moves to the task, and the block gets it as its parameter.

```
s.spawn(conn) { c =>
  use own = c
  respond(own, routes)
}
s.spawn(conn, serveOne)
s.spawn((conn, log)) { ((c, l)) =>
  use a = c
  use b = l
  respond(a, b)
}
```

- The value may be a resource, a unique value, a plain one, or a tuple of them. A pinned value and a borrow are refused.
- The block owns the value. For a resource it binds it with `use`, gives it on, or closes it, as a function does with its parameter.
- The value always reaches the block, since a task that is canceled before it has run still runs to its first suspension point. So a `use` at the start of the block closes it.
- `s.start(conn) { c => ... }` and `background(conn) { c => ... }` have the same form.
- A generic function hands over a `T` that is marked `resource`, as in `fn serve<resource T>(x: T, f: keep T -> ())`. One marked `pinned` it cannot, since a pinned type may fill it.

Tests replace the network and the scheduler, with no change to the code under test:

```
with Net   = fakeNet(responses)
with Async = deterministic(seed: 1)
assert crawl(urls).count(.isFailed) == 2
```

**Work that runs for the life of the program** is a branch of a `race`. A service is a function that never ends, and the piece of work that does end stops the rest.

```
fn sweeper() needs Async, Log =
  defer info("sweeper: stopped")
  loop
    sleep(5.minutes)
    sweep()

fn main() =
  race
    serve(8080, routes)
    sweeper()
    reporter()
```

- When `serve` ends, the other branches are canceled together and their cleanups run.
- An interrupt from the keyboard cancels `main`, and with it every branch. Cancellation has the rule.
- A bug in a branch ends the `race` and leaves it. A service that should start again wraps its work in `supervise` with `restart`.

**`start` gives a task as a resource.** It is `spawn` that gives the task back, as a `Task`. Closing it cancels the task and waits for its end, so `use` lines stop their tasks in the reverse order.

```
fn main() =
  scope s
    with Db = openDb(url)
    use sweep = s.start { sweeper() }
    use mail  = s.start { mailer() }
    serve(8080, routes)
// serve ends, or Ctrl+C:
// mail stops, then sweep, then Db closes
```

- What a service does before it is ready is plain code before its `start`. So services start in the order of the lines.
- The `use` closes the task before the scope waits for its tasks. So a scope whose tasks never end by themselves ends when its block does.
- A cancel of the task around the scope, and an exit or a bug that leaves the block, stop the started tasks in the same order: each is canceled when its `use` closes it. The tasks of `spawn` are canceled at once.
- A bug in a started task ends the scope, as one in a spawned task does. The others stop in order, and the bug leaves the scope.
- `t.wait()` waits until a task has ended by itself. It is a suspension point.
- `t.stop(within: 5.sec)` cancels the task and waits for its end for at most that time. It gives whether the task has ended.
- `t.close()` can be called early, as for every resource. Neither `close` nor `stop` is a suspension point: a cancel that comes meanwhile lands at the next one.
- A `Task` that is handed out of the block of its scope is not closed there, and the scope waits for the task to end.
- The block is a kept function that captures what `spawn` may capture: no resource and no borrow. A value of its own is handed over, as `s.start(conn) { c => ... }`. What several services use is a provider that owns the resource, as `Db` above, a channel or a `Shared`. An exit may not leave the block.

The package `std/service` has services with a name, a timer that repeats, restarts, and a limit on the time their cleanups take.

**Tasks and channels** are scoped. A task cannot outlive the `scope` that spawned it. A `scope` that ends normally waits for its tasks first.

```
import std/sync { channel }

scope s
  let ch = channel<Job>(16)
  s.spawn {
    for j in jobs
      ch.send(j) orelse break
    ch.close()
  }
  for i in 1..=4
    s.spawn {
      for j in ch.drain()
        work(j)
    }
```

**A channel is one value.** It is plain: a handle that can be copied, so both branches of a `par` may hold it. `channel<T>(n)` gives a `Channel<T>` with room for `n` items. Any task may capture it, send to it and receive from it.

- `ch.send(x)` waits while the channel is full. `ch.receive()` waits while it is empty.
- Items are received in the order they were sent.
- The capacity is 0 unless one is given. Such a channel is a hand-over: `send` waits until a receiver takes the item.
- `ch.close()` ends the channel. Items already sent can still be received.
- `for x in ch.drain()` receives until the channel is closed and empty. `drain` is a generator.
- Sending to a closed channel takes the exit `closed`. So does `receive` on a channel that is closed and empty.
- **An item may be unique.** `send` moves it, so the sender cannot use it after, and `receive` gives it to one task. The channel stays plain, whatever it carries. A pinned item is refused, since it would leave its task.
- `ch.trySend(x)` does not wait, and takes a plain item only: a unique one would be lost when it is not sent. A `select` with `sleep(0.sec)` as its last arm does the same and keeps the item.
- There is no separate sender and receiver. The pair would say more in the types, and costs more to write.
- A spawned block must handle its own exits. An exit that could leave it is a compile error.
- A bug in a spawned task ends its scope. The other tasks are canceled, and the bug is raised in the body of the scope where it stands or waits, so it leaves the scope.

```
let ch = channel<Counter>(4)
scope s
  s.spawn { ch.send(counter()) orelse () }
  let c = ch.receive() orelse return
  c.next()
```

**A channel of resources is made by a scope.** Somebody has to close what nobody received. So `channel<Conn>(16)` is refused, and `s.channel<Conn>(16)` gives a channel that belongs to the scope `s`.

```
scope s
  let ch = s.channel<Conn>(16)
  for i in 1..=4
    s.spawn {
      loop
        use c = ch.receive() orelse break
        respond(c)
    }
  loop
    ch.send(l.accept()) orelse break
```

- It is a plain `Channel<Conn>`, used as any other. Its item may be of any type that is not pinned.
- When the scope is over, by any way, it closes the channel, and then each value that is still in it, the last sent first. A handle that is kept longer finds the channel closed.
- `receive` gives a resource, so its result is bound with `use` or passed on.
- `send` takes the resource over. When the channel is closed, or the task is canceled while it waits, the resource is closed in the sender's task.
- In a `select`, a resource to send is a name. It is moved only in the arm that wins.
- A value that must be finished, as [Resources](21-resources.md) describes, is closed too when it is left. Where the scope ended normally, that is a `bug`: nobody chose for the value. After an exit, a bug or a cancel there is no further bug.
- Such a value sent to a closed channel is closed in the sender's task, and then that is a `bug` too, also in an arm of `select`. An `orelse` does not answer it. A cancel while the task waits only closes the value.
- A function that is generic in the type of the item raises neither bug.

**`select` waits for one of several channel operations** and does exactly one of them. The others never happen.

```
loop
  select
    j = urgent.receive()
      orelse break => run(j)
    j = normal.receive()
      orelse break => run(j)
    sleep(1.minutes) => break
```

- `sleep` is of `std/time`, and `channel` of `std/sync`: a file imports what it uses, as `import std/time { sleep }`. `timeout` is of core.
- Each line is an arm: an operation, `=>` and a body. An arm may go on on the lines below it, indented. The body is an expression, or a block below the arrow.
- The operation is a `receive` or a `send` on a channel, `sleep`, or `wait` of a latch. Any other is a compile error. For other work there is `race`, or a task that sends its result on a channel.
- `name = operation` binds what the operation gives. The name may be a pattern that cannot fail. An item that is not wanted is dropped with `_ = ch.receive() => ...`.
- When several operations can go through, the first one written does. So `sleep(0.sec)` as the last arm means that the `select` does not wait.
- An operation on a closed channel can go through at once, and takes the exit `closed`. `orelse` before the arrow answers it.
- `if` just before the arrow is a guard, as in a `match`. An arm whose guard is false is left out, and its operands are not evaluated. When an arm has both, `orelse` comes first. When every arm is left out, it is a `bug`.
- No lambda is read before the arrow, as in a guard of `match`. A `return` before the arrow or before `if` gives no value.
- The guards and the operands are evaluated once, from the top, when the `select` starts. The guard of an arm comes before its operands, and does not see the name the arm binds. An exit that an operand takes goes to the `orelse` of its arm, and that arm is then the one that runs. `sleep(d)` counts from there, so in a loop it starts again each round.
- The body runs in the task that wrote the `select`. It may change a `var`, use a borrow or a pinned value, and leave by `return`, `break`, `continue` or `exit`.
- The arms give one type, as those of a `match`. The exits are those of the operations that no `orelse` answers and those of the bodies.
- An item to send stays with the sender when another arm wins. A unique item is moved only in the arm that wins.
- A `select` is one suspension point, whether it waits or not. A cancellation that is pending lands before any operation is done. One that comes after the operation waits for the next point, so no item is lost.

A relay that takes and gives, whichever can go:

```
var held: List<Job> = []
loop
  select
    j = input.receive()
      orelse break => held .= push(j)
    output.send(held[0])
      orelse break
      if not held.isEmpty
      => held = held.drop(1)
```

`race` is for work whose losers may be thrown away, as two requests for one page. A `race` of two receives can lose an item: both branches may take one, and only one wins. Use `select` there.

`for` walks a channel through `Each<C => T ..R>`, a small interface of core for what can be walked once. It has `each` and no `size`. A given writes the exits and needs of its `each` in `R`, as `Index` does, so a channel's given needs `Async`, and so does the `for` that walks it. The body owns each item, so a channel of resources is walked the same way, and an item that the loop leaves behind stays in the channel.

**A task with a pinned value stays on its thread.** The root task, which runs `main`, stays on the main thread of the process, so a GUI that needs that thread works from `main`. Any other task is fixed to its thread from the moment it makes a pinned value until it ends. The scheduler moves no fixed task. State and borrowing has pinned values.

**The scheduler is a runtime choice.**

```
with Async = greenThreads()
with Async = threadPool()
with Async = threadPool(8)
with Async = deterministic(seed: 42)
```

`greenThreads()` is the default provider of `Async`, so a `main` that runs tasks installs nothing. It runs the tasks on the thread of the program, first in, first out.

- A task gives way only at a suspension point. A round of a loop may be one: the scheduler may let another task run there, so a program does not count on a loop that runs whole. It need not do so. `greenThreads()` and `threadPool` do it once the task has run for 10 ms and another task of its thread is ready. Native programs for Linux on x64 have these turns; elsewhere a round gives way only for an interrupt, and a loop that only computes holds up the other tasks of its thread.
- No round gives way under `deterministic`, so a test keeps its order. None does in a clause of a provider that keeps state, in the function given to `update`, or in the block of a `lazy` value. Nor does one in the block of a `handle` whose clauses keep `resume` or resume more than once.
- A recursion with no loop and a long call of C hold up the other tasks of their thread; `background` is the way out.
- A read of the console, of standard input or of a pipe is a suspension point, and so is the wait for a program started with `run`: the other tasks go on meanwhile. A read of a file on a disk does not wait.

`threadPool(n)` runs the tasks on `n` threads of the system, the main thread among them. A new task waits on the thread that made it. A thread with nothing to run takes over a task that waits for its first turn on a busy thread, so the work spreads over the threads. Once a task has started, it stays on its thread.

- A task that its maker turns to at once runs beside the maker, on the same thread. A pair of tasks that only pass items to each other pays for no second thread.
- A task whose maker goes on working is taken over by another thread a moment later. Tasks of two threads run at the same time, so they share only what may be shared: values that do not change, channels, `Shared` and the types of `std/sync`. When every thread waits and no timer is set, the program ends with a `bug`, as it does on one thread.
- A task that uses up its 10 ms shows that the work is long. So the first time it does, its thread starts no new task for at least 50 ms while it has a started one to run. Until then a new task is there for a thread that becomes free. No new task waits for good: each long one causes one such wait at most. When the thread then starts one, every busy thread of the pool with no more started tasks gets one too.

**`background { }` gives one piece of work a thread of its own,** whichever scheduler is in force. The caller waits for the block as for a task, and the other tasks of its thread go on.

```
import std/sync { background }

let thumb = background { shrink(photo) }
```

- It is for a long computation with no suspension point, for a slow call of C, and for a library of C that wants all its calls on one thread.
- The block is a kept function: it captures what `spawn` may capture, and a value is handed over as `background(conn) { c => ... }`. Its value, its exits and a bug come back to the caller.
- A cancel of the caller lands at the block's next suspension point. The caller goes on when the block has ended.
- A value tied to its thread that the block makes stays in the block. Work for it comes over a channel.

`threadPool()` with no number runs as many threads as the program may use processors, at least 1 and at most 255.

- It starts from the processors of the machine.
- A restriction on the process lowers it, as `taskset` on Linux or `start /affinity` on Windows sets one.
- On Linux the limit of a container lowers it. A limit with a fraction counts as the next whole number: 1.5 processors give 2 threads.
- The number is read once, at the call. A limit that changes later does not change the pool.

`threadPool(n)` runs exactly `n` threads, whatever the machine has.

The deterministic scheduler replays the same interleaving for a given seed, which makes concurrency tests reproducible. The seed picks among the tasks that are ready, so different seeds give different orders and can find a bug that depends on the order. With no seed, `deterministic()` runs ready tasks first in, first out.

A seeded scheduler may switch tasks at every suspension point: a channel operation, a sleep, `giveWay()` and waiting for a task, whether or not the operation has to wait. With no seed a task goes on when it need not wait. Cancellation lists the points. So a test with a seed asserts only what holds for every order among the ready tasks.

**The scheduler owns time.** `sleep` and `timeout` wait on timers that belong to the scheduler. A real scheduler uses the system's clock that only goes forward, the one `elapsed` reads. A `sleep` never ends before its time; it may end later. `deterministic` keeps a virtual time: when every task is waiting, it jumps to the next timer.

- When every task waits and no timer is pending, `deterministic` raises a `bug` in the root task. Its message names the waiting tasks. `greenThreads()` and `threadPool()` raise it too.
- `giveWay()` lets other tasks run. Under `deterministic` the task goes to the back of the ready queue, so every other ready task runs before it goes on. On a real scheduler it is only a hint.

```
import std/time { sleep }

test "a slow call is cut off" {
  let sched = deterministic(seed: 1)
  with Async = sched
  with Clock = sched.clock

  let r = capture {
    timeout(2.sec) { sleep(5.sec) }
  }

  assert r is Late
}
// takes no real time
```

- `sched.clock` is a `Clock` that reads the scheduler's time, so `now()` agrees with the timers. It is `clock(s: Async): Clock` of core. On a real scheduler it is the system clock.
- The virtual time starts at the `start` of `deterministic`, 1 January 1970 by default: `deterministic(seed: 1, start: date("2026-01-01"))`.
- A test never waits in real time, and its timing is the same on every run.
- `sleep` and `timeout` need `Async` and not `Clock`, because the timers are the scheduler's.

**Safety.** Immutable data is shared freely. A unique value is used by one branch at most, whatever name it is reached by. A borrow cannot be captured by a spawned task. A provider that keeps state has clauses that do not suspend, and its calls take turns. A module value, a default provider and a `lazy` are made once, whichever task asks first. Together these make data races compile errors.

**Context flows automatically.** Providers are scoped, so a tracing span or request ID installed with `with` is visible inside `par` branches and spawned tasks with no thread-local workaround.

**A handler stays in its task.** A handler is not a provider in this respect. It captures the rest of a block, and a captured part is one piece of one task's stack. So an operation in a task that was started inside a handled block does not reach that handler. A task whose operation has no handler it can reach is a compile error: the block of the task needs the effect, and nothing around it in the task supplies it. Branches hand their values over through their results or a channel.

```
let xs = toList {
  par
    a = yield(1)  // no handler for Yield
    b = yield(2)  // in this task
}
```

This is a compile error where the task starts. When the task starts inside a function, as in `parMap`, it is one at the call that has the handler around it.
