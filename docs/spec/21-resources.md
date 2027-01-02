# Resources

Mutation and resource ownership both require uniqueness. That one rule gives deterministic cleanup and rules out data races.

**Resources.** `use` makes a binding linear. It is closed on every way out of the scope: normal return, a named exit, a `bug`, or an aborted continuation. It binds a resource only: a value of a resource type, or one that holds a resource. `use n = 5` is a compile error.

```
import std/fs { Fs, Path }
import std/io { IoError }

fn copy(src: Path, dst: Path)
    | io: IoError needs Fs =
  use a = open(src)
  use b = create(dst)
  b.writer().write(a.reader().readAll())
```

A `File` of `std/fs` gives a `reader()` and a `writer()`, and those read and write.

- Cleanup code cannot take a named exit. It must run to completion.
- A `use` inside a multi-shot handler, such as a search block, is a compile error. So is a `defer`. The compiler knows from the effect: an operation that may be resumed more than once is marked `@multishot` in its declaration, and a block that may call it holds no cleanup. [Saved continuations](19-saved-continuations.md) has the rule for every value that is not plain.
- The body of a `for` runs while the generator waits, and a clause of a `handle` while its block waits. So neither may call such an operation when a `use` or `defer` of what waits is pending. `for x in gen()` with a `choose` in its body is refused when `gen` yields after a `use`.

**Cleanup in practice.** A type declared `resource` has a `.close()` observation with no parameters and no exits, and its values must be bound with `use`. Anything that can fail meaningfully is a separate operation, called before the scope ends. The `File` below is a small one of its own, for the example.

```
resource codata File =
  .write(b: Bytes) | io: IoError
  .flush()         | io: IoError
  .close()         // no exits

fn save(path: Path, data: Bytes)
    | io: IoError =
  use f = create(path)
  f.write(data)
  f.flush()   // may exit io
// f.close() runs on every path
```

Inside `.close()`, a failure is either handled on the spot or raised as a bug. Taking a named exit is a compile error.

```
fn fileOf(fd: I32): File =
  ...
  .close() =>
    let r = unsafe c_close(fd)
    if r < 0 then
      bug("close failed: {errno()}")

// rejected by the compiler:
  .close() =>
    flush()   // exit io in cleanup

// allowed: handle it locally
  .close() =>
    flush() orelse warn("flush lost")
    unsafe c_close(fd)
```

- Resources close in reverse order of their `use` bindings.
- A parameter, and a name that a pattern binds, may have no `use` yet when a `bug` or a cancel comes. What it holds is closed then, too.
- A value that is moved into a call, a tuple, a list, a map, a field or a `with` stays the caller's until the last part is there. When a later part leaves by an exit, a `bug`, a cancel or a jump, the value is closed. That holds for a value with no name too, as `open(a)` in `pair(open(a), open(b))`.
- Cleanup code may call an effect operation, for example to write a log line. The operation must be resumed exactly once. A handler that does not resume it, or resumes it twice, raises a `bug` in that cleanup.
- When a handler aborts a block by not resuming, it stays installed while the block's cleanups run. An operation of that effect in a cleanup reaches the same clause, and if the clause does not resume it once, it is a `bug`. So a `yield` in the `defer` of a generator that a `for` left by `break` is a `bug`. Handlers and generators has the example.
- Where a clause calls `resume` inside a lambda, "exactly once" is checked at run time.
- A bug raised during cleanup does not stop the remaining cleanups. They still run, and the task is then torn down and reported at the nearest `supervise`.
- A second bug during that teardown is attached to the first instead of aborting the process. The first is the one raised first in time, and it lists the others in `b.attached`, a `List<Bug>`.

**Cleanup that is not a resource** is written with `defer`. The block runs when the innermost block that holds the `defer` is left, by any way out.

```
fn export(path: Path) | io: IoError =
  status("exporting")
  defer { status("idle") }
  use f = create(path)
  f.writer().write(render())
```

- `defer` blocks and `use` cleanups run together, in reverse order of the lines that set them up. Here the file closes first and the status is reset after it.
- The block follows the rule for cleanup code: no named exit may leave it.
- A resource still belongs in `use`. `defer` is for the rest: a status line, a counter, a flag.
- What follows `defer` is a block in braces, a single expression, as `defer status("idle")`, or a block indented under the `defer` line.

```
defer
  status("idle")
  count -= 1
```

**The block of a `defer` or a `use`.** A `defer` and a `use` belong to the innermost block. In a loop body they run at the end of each round, also on `continue`.

```
for job in jobs
  status("running {job.name}")
  defer { status("idle") }
  if job.skip then continue
  run(job)
// "idle" is set at the end of each round
```

A `defer` block reads a `var` when it runs, not when the `defer` line is reached. The function may go on changing the `var`.

```
var step = "parse"
defer { info("stopped at {step}") }
let ast = parse(text)
step = "check"
check(ast)
// on an exit from check: "stopped at check"
```

Only its end leaves a `defer` block. A `return`, `break` or `continue` that would leave it is a compile error. `become` leaves the function, so it is refused there too.

```
for x in xs
  defer { if stop then break }  // error
  step(x)
```



**Resource types.** A type declared `resource` is linear. Its values cannot be copied and cannot be dropped. Each one must be closed exactly once, and the compiler checks every path.

```
resource codata Subscription =
  .close()

saved.subscribe(h)         // error: dropped
// error: not owned
let s = saved.subscribe(h)
use s = saved.subscribe(h) // ok
```

A resource value must end up in exactly one of five places:

- A `use` binding, which closes it on every path out of the scope.
- The result of the function, which hands the duty to the caller.
- An argument to a parameter that takes ownership, written without `&`. The function, the lambda or the clause with that parameter owns the value then, and the same rule holds there. A task gets one so, as `s.spawn(conn) { c => ... }`.
- A field of another resource, whose `close` then closes it. An object of a resource type that captures a resource holds it the same way: the resource moves in, and the object's `close` closes it. An object of any other type, and a kept function, may not capture one.
- A `with` line, for a provider that owns a resource. It closes the provider at the end of the lines it covers.

To lend a resource is none of them. So one that an expression makes and that is only lent there, as `open(path).read()`, is an error: bind it with `use` first. What a `race`, a `handle` or a `with` of fields gives is such a value too. So is a pattern on it that takes nothing out, as `find(a) is Some(_)`. So is a pattern that leaves a case with a resource to nobody, as `way() is One(c)` where `Two` holds one too.

**A provider that owns a resource.** An object of an effect captures no resource. `resource Db`, for an effect `Db`, is the type of a provider that does. It is a resource like any other: not copied, not dropped, and closed once.

```
fn openDb(url: Str): resource Db =
  use c = connect(url)
  .find(id) => c.query(id)

fn report(url: Str): Int =
  with Db = openDb(url)
  find(1) + find(2)
// c is closed here, on every way out
```

- `resource` stands before the name of an effect, where the type is used. The effect does not change, and a provider of type `Db` still owns nothing.
- The object has no `close` clause. The compiler writes it: it closes what the object captured, the last captured first.
- `with Db = p` takes `p` over and closes it when its lines end: on a normal end, an exit, a `bug` and a cancel. `with` and `use` lines close together, in reverse order.
- A `with` that closes is a cleanup, so it is refused where a `use` is, as in a search block.
- A plain `Db` fits where a `resource Db` is expected, and closing it does nothing. The other way is an error: a function that takes a `Db` does not close it.
- An effect with an operation named `close` has no `resource` form.

Something may still hold a provider after its `with` has ended, such as a value read from the effect's name. A call on it is a bug:

```
fn leaked(url: Str): Db =
  with Db = openDb(url)
  Db

leaked(url).find(1)
// bug: `Db` is used after its provider
// was closed
```

A data type that holds a resource is a resource too, and says so. Without the word it is a compile error.

```
resource data Session =
  (conn: Connection, id: Int)
```

Closing a `resource data` closes each field that is a resource, the last field first.

A collection of resources is a resource too: a `List<Conn>`, a `Map<Str, Conn>`, an `Option<Conn>`. A function that owns one closes it, returns it or passes it on.

Closing a collection closes its items the last first, as `use` lines and the fields of a record close. A list closes from its end, a map from its last key, and an `Option` or a `Result` closes its one value. A bug in one item's `close` does not stop the others.

```
use conns = [open(a), open(b)]
// closed on every path: b, then a
```

`conns.taken` is the list as a value that a `for` takes over, so the body of the loop owns each item, the first one first. A `for` over the list itself only lends them. A `break`, a `return`, an exit, a bug and a cancel close the items that are left. A generator that yields resources and a channel of them are walked the same way. The pattern of such a loop gives each resource a name, and so does a clause of `handle` that is given one: `for _ in conns.taken` is a compile error, since nothing would close the item.

```
for c in conns.taken
  if full() then break
  s.spawn(c) { own => serve(own) }
```

A resource that a pattern takes out of a value is owned by its name: the block of the arm closes it, returns it or passes it on. In an arm for `None`, for another case with no fields or for `[]`, the value that was matched has nothing left to close. The same holds for a name or `_` where the arms above take every value with a resource, as `_` below `Some(x)`.

```
match conn
  Some(c) => c.close()
  None => ()
```

So `match x` takes what the pattern names, and `match &x` only reads. The same holds for `x is P` and `&x is P`. It is one rule for every value, also for a name of a `use`. To read a resource that the `use` closes later, match a borrow of it:

```
use conn = find(a)
match &conn
  Some(c) => print(c.id())
  None => ()
// conn is closed here
```

Without the `&`, an arm takes the resource out of the `use`, and it is an error to drop it. An arm that takes one part takes them all: it is an error to leave another resource.

A part that has no name in the pattern counts too, as `_` or a field behind `..`, and so does the field beside one that moves. Nothing would close it. Only the pattern of a `use` line closes what its `_` stands for.

```
resource data Two = (a: Conn, b: Conn)

match open2()
  Two(a, _) => serve(a)   // error

use t = open2()
serve(t.a)   // error: `t.b` is left
```

With `p as x`, the name `x` and the names in `p` hold one value. It moves by one of them: `x`, or each part. On one way it may be `x`, and on another the parts. A `match` on `x` gives the parts new names, and its arms then move these. The other names of the value are not used after such a `match`, nor after an `is` that takes a part.

The guard of an arm only reads. When it is false, the arms below still match the value, so a guard that moves one is a compile error.

```
match conn
  Some(c) if serve(c) > 0 => 1   // error
  Some(c) if c.id() > 0 => serve(c)
  Some(c) => serve(c)
  None => 0
```

A `resource data` has no `close` of its own. A resource that needs its own cleanup, as one over a pointer of C, is a `resource codata` with a `.close()`.

`use` closes the value only on the paths where it is still owned, so a function can open, prepare and return a resource safely.

The value may move inside a block too: in a branch of `par` or `race`, and in the block of `supervise` or `scope`. The `use` then has nothing left to close.

```
use conn = open(a)
par
  n = serve(conn)   // moves, and is closed there
  m = count()
```

**A resource inside a tuple.** `use` takes a tuple pattern. Each part that is a resource is a `use` binding of its own.

```
use (p, f) = createTemp("obj", ".o")
f.writer().write(code)
// f is closed on every path
```

```
fn openLog(dir: Path): File | io: IoError =
  use f = create(dir / "app.log")
  // on exit io, f is closed
  f.writer().write(header)
  f   // returned: the caller owns it
```

**A `close` that needs an effect.** The end of a `use` counts as a call of `close`. So a function that closes a value needs what the `close` of its type needs.

```
// src/shop/entry.sndl
resource codata Entry =
  .id(): Int
  .close() needs Ledger

pub fn read(e: Entry): Int needs Ledger =
  use own = e
  own.id()

// gives it on, and never closes it
pub fn make(n: Int): Entry = entry(n)
```

- The same holds for a `with` that owns its provider, and for a `race`, which closes the values of the branches that lose.
- A list, an `Option`, a tuple or a `resource data` needs what the values in it need.
- A call of a function with a type variable marked `resource` or `pinned` needs it where the function takes the value over and does not give it back, as `send` and `spawn` do. A `for` that takes a value over needs it too, since a loop that is left early closes what is left. `s.channel<Entry>(n)` needs it too, since the scope closes what is left in the channel.
- As for a call, a private function with no written effect has the need worked out, and a public one names it (X02).
- The provider is the one around the `use`, and not one that a later `with` installs.

**A value that must be finished.** For a file, `close` is the right end on every path. For a transaction it means to roll back, so a forgotten `commit` would lose the work in silence. A resource type marked `@finish`, an annotation of core, has one more rule: a value of it may not be still owned where its block ends normally.

```
@finish
pub resource codata Tx =
  .insert(u: User) | db: DbError
  .close()   // rolls back

pub fn commit(tx: Tx) | db: DbError
pub fn rollback(tx: Tx)

fn save(db: &Db, u: User)
    | db: DbError =
  use tx = db.begin()
  tx.insert(u)
// error: `tx` is not finished: a `Tx` is
// finished by `commit` or `rollback`
```

- **It is bound with `use`,** as any resource. A normal end is the end of the block, and a `return`, a `break` or a `continue` that leaves it. Each path is checked.
- **A function that takes the value over finishes it,** as `tx.commit()`. So does a `return` of the value, a task or a channel that gets it, and a value that holds it. An observation and a `&Tx` only lend it.
- **On a named exit, a bug and a cancel** the `use` closes the value. So `tx.insert(u)`, which may take an exit, needs no word of its own.
- **`close` by name is for the module of the type.** A function of that module ends the value with it. Any other module has to say which way it means, and the message names the public functions of the type's module that take the value.
- A `resource data` with such a value in a field is marked `@finish` too, and so is the type of an object that captures one. A collection of them must be finished as well, as a `for` over `txs.taken` that commits each does.
- A type variable marked `resource` or `pinned` may stand for such a value. So the body of the function passes each `T` on, on every normal way.
- Only a resource type takes the mark.

There are three kinds of value:

| Kind | Can be copied | Can be dropped | Examples |
| --- | --- | --- | --- |
| Plain data | Yes | Yes | `User`, `List<Int>` |
| Unique | No, moved only | Yes | An object that captured a `var` |
| Resource | No, moved only | No, must be closed | `File`, `Subscription` |

A type marked `@finish`, as a transaction, is a resource whose `close` is not enough at a normal end.

- A type with a resource field must itself be declared `resource`.
- Calling an observation on a `use` binding borrows the resource.
- `close` can be called early. It consumes the value, and any later use is a compile error.
- Many resources are held by an owning collection that is itself a resource: `use subs = Subscriptions()`, then `subs.add(saved.subscribe(h))`. A core collection holds resources too, since its type variable is marked `pinned`; State and borrowing has the rule.

Local state, borrowing and in-out arguments rest on the same rule. They are described under State and borrowing.
