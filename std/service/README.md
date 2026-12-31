# service

Work that runs for the life of a program: services with a name, that stop in order, start again after a bug and have a limit on their stop.

```
import std/service { * }
```

A service is a block that runs beside the main work. `use` holds it, and the end of the scope stops it.

```
fn main() =
  scope s
    with Db = openDb(url)
    use a = s.service("sweep") {
      every(5.minutes) { sweep() }
    }
    use b = s.service("mail",
        onBug: restartAfter(1.sec, most: 5)) {
      mailer()
    }
    serve(8080, routes)
// serve ends, or Ctrl+C:
// mail stops, then sweep, then Db closes
```

It rests on `start` of core, which gives a task as a resource. The page Concurrency of the reference has it. A program with one task to stop and no need of a name, a log or a limit uses `start` alone.

## Services

```
pub fn service<..E>(s: &Scope, name: Str,
    body: keep {() needs ..E},
    onBug: OnBug = stopAll(),
    stop: Duration = 30.sec,
    at: Site = callSite()): Service
    needs Async, Log, ..E

pub resource codata Service =
  .name(): Str
  .wait() needs Async
  .close() needs Async, Log
```

- `service` starts the block as a task of the scope. The block may capture what `spawn` may capture: no resource and no borrow. What services share is a provider, a channel or a `Shared`.
- `close` stops the service: its task is canceled, and its cleanups run. `use` lines close in reverse order, so the service started last stops first.
- The services stop in this order when the block of the scope ends, by an exit or a bug too, and when Ctrl+C or a terminate signal cancels the main task.
- What a service does before it is ready goes before its `service` line. So services start in the order of the lines.
- `wait` waits until the service has ended by itself. A service whose block ends is over, and the others go on.

## A bug in a service

```
pub opaque data OnBug
pub fn stopAll(): OnBug
pub fn restartAfter(pause: Duration,
                    most: Int): OnBug
```

- `stopAll()` is what happens when nothing is said. The bug ends the scope: the other services stop in order, and the bug goes on. When nothing takes it, the program ends with it and code 101.
- `restartAfter(1.sec, most: 5)` runs the block again after a second. The next pause is twice as long, and so on, up to a minute. A first pause above a minute stays as it is.
- `most` is how often the block starts again. The next bug does what `stopAll()` does. Below 0 is a `bug`.
- A run that lasts an hour or more gives the service its restarts back: at the next bug the count and the pause start again. So a service that runs for months does not end because of a few rare bugs. The hour is that of one run, and the pauses are not part of it.
- The cleanups of the failed run are done before the pause. A stop may land in the pause.

## The time of a stop

```
use b = s.service("mail", stop: 5.sec) {
  mailer()
}
```

- `stop` limits how long the cleanups may take, 30 seconds unless it is given.
- The time is one for the services of the program: what one used, the next no longer has. It counts from the first stop, only while services stop. It starts again when a service starts.
- When the time is up, the program ends at once, with code 1. A message on the error stream names the service that has not stopped and those that still run. No cleanup that is left runs.

```
service: mail has not stopped in 5s, so the
program ends; still running: sweep
```

- The message is one line.
- The limit is of services only. The cleanups of the main task have none.
- The limit is seen by the thread that closes the service. A cleanup that computes in a loop, or a call of C that does not come back, on that same thread holds it up, except where a round of a loop gives way (Concurrency). The second Ctrl+C ends such a program.

## A timer that repeats

```
pub fn every<..R>(step: Duration,
                  body: {() ..R}): () ..R
    needs Async
```

- `every(20.ms) { poll() }` runs its block each 20 milliseconds, the first time after 20 milliseconds.
- The rounds keep to the steps from the start. The time the block takes does not move them.
- A step that comes while the block runs is left out. The next round is at the first step after it.
- It ends with its task. A `return` or an `exit` in the block leaves the function around it, as in every block in braces.
- A step of 0 or less is a `bug`.

```
fn drain(q: Queue) needs Async =
  every(1.sec) {
    if q.isEmpty then return
    q.takeOne()
  }
```

## The log

A service writes to `Log`, whose default provider writes lines on the error stream. Each entry has the field `service` and the place of the call of `service`.

| Message | Level | When |
| --- | --- | --- |
| `service started` | Info | At the call |
| `service stopped` | Info | `close` has stopped it; the field `took` is how long that took |
| `service ended` | Info | Its block ended by itself |
| `service starts again` | Warn | After a bug, with the fields `bug`, `after`, which is the pause, and `trace` where the bug has one |
| `service failed` | Error | A bug ended it |

`with Log = noLog()` around the scope keeps it silent.

## Tests

Under `deterministic` the pauses, the steps and the limit are in virtual time, so a test of them takes no real time. A service that is over its limit ends the test program too.

## Prelude

The names that `import std/service { * }` brings.

```
service, every, restartAfter
```
