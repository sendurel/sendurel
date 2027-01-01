# Cancellation

Canceling a task aborts its continuation at the point where it is suspended. There is one mechanism, and `race`, `timeout`, a failed `par` branch, a service stop and a client disconnect all use it.

**An interrupt from the keyboard cancels the main task.** It is the same abort as any other, and the program does nothing for it.

```
fn main() =
  use db = connect(url)
  serve(8080, routes)
// Ctrl+C: serve is aborted,
// db closes, the program ends
```

- Cleanups run, and child tasks are canceled first, as for any canceled task.
- A `shield` block finishes before the cancellation lands.
- The program then ends with exit code 130.
- A second interrupt ends the program at once. The cleanups that are left do not run.
- A terminate signal works the same way, with exit code 143.
- A program that must do something else opens a list of signals: `use s = signals([Interrupt])` of `std/os`. While it is open, Ctrl+C cancels nothing, and `s.next()` gives it.

**A client disconnect** is a race between the handler and the connection.

The examples with `serve`, a connection and a request show how a network library uses cancellation. That library is planned, not in version 0.1. [The roadmap](../roadmap.md) says when.

```
fn handleConn(c: Conn, routes: Routes) =
  for req in c.requests()
    race
      respond(c, req, routes)
      c.closed()
```

If the client goes away, `c.closed()` completes first and the handler's task is aborted. On HTTP/2 the same happens per stream.

**The handler is not involved.** No cancellation token is passed through the code.

```
fn report(req: Request): Response =
  let rows = query(bigSql)
  let pdf  = render(rows)
  ok(pdf)
```

The abort unwinds from wherever the task is suspended:

- `use` cleanups run, so an open transaction rolls back.
- Child tasks in `par` or a scope are canceled too.
- A task made by `start` is canceled when its `use` closes it, so these stop one after the other (Concurrency).
- An outgoing request in flight has its socket closed, so the upstream service sees the cancellation as well.

**Rules**

- Cancellation lands only at suspension points: I/O, sleeps, channel operations, and a round of a loop where the scheduler takes it as one. Code between two suspension points is never interrupted. No round is a point inside a clause of a provider that keeps state, or inside the function given to `update`. So `timeout` ends a loop that only computes, where the scheduler has turns (Concurrency).
- The points are a fixed list, and a point counts whether or not it has to wait. A `send` that finds a receiver waiting is still a point, and so is `giveWay()` and waiting for a task. So where a cancellation can land does not depend on the run.
- A task that is canceled before it has run still starts. It runs to its first suspension point, and the cancellation lands there, so its cleanups run like any other. The losing branch of a `race` that had not started yet is the usual case.
- Cancellation cannot be caught. Like `bug`, it is not handled with `on`, so code cannot swallow it by accident. Only cleanups run, and the parent sees the task as canceled.
- Cleanup that suspends, such as a rollback sent over the network, is shielded automatically with a time limit.

**`shield`** protects work that must finish. Cancellation is held until the block ends.

```
fn pay(order: Order) | fail: PayError =
  use tx = begin()
  reserve(tx, order)
  shield {
    charge(order)
    tx.commit()
  }
```

**Policy per endpoint.** Canceling on disconnect is the default and suits reads. A payment or another write often has to finish regardless, which is a route option or a `shield` around the critical part.

**Deadlines.** `timeout(2.sec) { ... }` is the same abort. A `Deadline` provider can pass the remaining time to outgoing calls, so downstream services stop work nobody is waiting for.
