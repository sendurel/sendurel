# Bugs and assertions

A bug is a defect in the program, such as an index out of range or a failed assertion, as opposed to an error that a caller handles. This page covers bugs, `supervise` and `assert`.

**Bugs are separate from errors.** Index out of range, failed assertions and similar defects leave by `bug`, a way out that every function has. It is not an exit: no `on` or `orelse` of a call takes it, only a task boundary does:

```
supervise
  on bug(b) =>
    error(b.message)
    restart
  serve(8080, routes)
```

`supervise` runs its block as a task and waits for it. The block borrows, like any block argument: it may read and change a `var` around it, and nothing can race because the caller waits. After a bug and a `restart`, such a `var` keeps what the failed attempt wrote. The clause receives a `Bug`, a plain value with a `message` and a `trace`.

```
let n = supervise
  on bug(b) =>
    error(b.message)
    0
  compute()
```

- `supervise` gives the value of its block. After a bug it gives the value of the clause.
- The cleanups of the failed task run first, and the clause runs after them.
- `restart` in the clause runs the block again from the start.
- The clause can also leave by `return` or by an exit of the function around it.

**What a `Bug` holds.**

- `b.message` is exactly the text given to `bug`. For a built-in bug it is a sentence for a person, and its wording may change.
- `b.kind` is a case that tells bugs apart: `Raised` for a call of `bug`, and one case for each built-in bug, such as `DivisionByZero`, `Overflow` and `IndexOutOfRange`. The core library page has the list.
- `b.attached` is a `List<Bug>`: the bugs raised while `b` was unwinding, such as one in a cleanup. A bug raised during another's teardown is attached to the one raised first in time. The list is flat: a third bug is attached to the first, not to the second. Resources describes the teardown.

```
let b = expectBug { xs[9] }
assert b.kind is IndexOutOfRange
```

`b.trace` is a list of `Site`, the record of core with `file`, `line`, `column` and `function`, the innermost call first. It has at most 16 calls. In a compiled program a small function may be a part of its caller, and then one `Site` stands for both. A `Site` has no `Show`, so a program that prints a trace writes out the fields. `supervise` needs `Async`, since it runs a task. `restart` takes no limit and no delay: a limit is written with a counter around `supervise`.

```
for s in b.trace
  print("{s.file}:{s.line} {s.function}")
```

The kinds are `Raised`, `DivisionByZero`, `Overflow`, `IndexOutOfRange`, `KeyMissing`, `AssertFailed`, `ExitInCleanup`, `Deadlock`, `NotImplemented`, `StackOverflow` and `NoProvider`. A program whose stack passes its cap takes a bug of the kind `StackOverflow`, which `supervise` can catch. The runtime keeps a reserve of stack so that the cleanup can run. `NoProvider` is the kind of an operation called with no handler and no provider around it. The compiler refuses that in `main` and in a test, so the kind is a guard.

**Which bug ends a chain is not fixed.** The compiler may run the steps of a chain of core's functions in turns, item by item, as in `xs.map(f).filter(p).sum`. When two items or two steps of one chain would each end in a bug, the program ends in one of them, and which one is not said. Nothing else changes: what the steps print, the exit they leave by and the variables they set are as if each step ran alone, one after the other.

```
// both steps hold a bug: it ends in a
// division by zero or an index out of
// range
[1, 0].map(x => 1 / x)
  .map(x => xs[x + 9])
```

**`notImplemented()` stands for code that is not written yet.** It is a core function that gives `Never`, as `bug` does, so it fits wherever a value is wanted. Reaching it is a `bug` whose `kind` is `NotImplemented`.

```
pub fn fixed(x: Float, digits: Int)
    : Str =
  notImplemented()

fn fold(op: Op): Value =
  match op
    Add(a, b) => a + b
    Shift(_)  => notImplemented("shifts")
```

- It is for a declaration whose body is not ready, as many functions of the library are. The signature is checked, and callers compile.
- There is no new syntax. A function still needs a body, so a forgotten one is still an error.
- Each use is a warning, which names the type that is expected there. So a program with a hole still builds and runs, and the hole is not forgotten.
- A test expects it with `expectBug`, and a tool can list every use by its name.
- It takes an optional text, which is added to the message.
- A `pub` function of a published package that still holds one is a warning.

**`debugPrint` shows a value while a fault is hunted.** It is a function of core. It writes the file and the line of the call, then the value in its literal form, to the error stream, and gives the value back.

```
fn step(s: State): State =
  debugPrint(s.count)
  let t = debugPrint(advance(s))
  t
// src/app.sndl:2: 3
// src/app.sndl:3: State(count: 4)
```

- **It needs no effect.** There is no `needs Console` above it. So it works deep in a chain of calls and in a public function, with no change to a signature. It writes past any provider of `Console`.
- **In a dependency it counts as `Console`.** A package that another one depends on, and that calls `debugPrint`, builds only when its line in the manifest has `allow = ["Console"]`. Your own package needs nothing for it.
- **A release build prints nothing.** Where the value is used, as in the second line above, the argument still runs and the value is given back.
- **On a line of its own it is left out of a release build, with its argument.** `debugPrint(s.count)` above does not run there. A line of its own is one whose value nothing takes: a line that is not the last of its block, or the last line of a block that gives no value.
- **A line of its own may only look.** Its argument changes no variable from before the line, needs no effect, takes no resource over, and no exit leaves it. Otherwise it is a compile error, in both modes, so the two builds do the same.
- **Two changes are not seen.** An argument that changes a `Shared` cell, as `debugPrint(s.update(x => x + 1))`, and one that calls a local function or a lambda from before the line which changes a variable it captured, are accepted. A release build leaves the change out with the line. The warning at each use is the reminder: such a call takes its value, as `let v = debugPrint(...)`.
- **Every use is a warning,** so none stays in finished code. The setting `warn.debugPrint = false` of the tool turns the warning off.

```
debugPrint(queue.pop())    // error: changes
debugPrint(now())          // error: Clock
debugPrint(parse(text))    // error: an exit
let x = debugPrint(queue.pop())   // fine
```

A bug in the argument of a line of its own, as an index past the end, ends a debug build and not a release build. This, what is printed, and the two changes that are not seen are the only things in which the two modes differ; Builds and targets has the modes.

**`assert` states what must hold.** It is a core function, usable anywhere and not only in tests. A failed assertion is a `bug`, and it reports the expression and its values. Assertions stay on in release builds. The values are written in the literal form of `Show`, so a failed `assert name == "Bob"` reports `name = "Ann"`: text in quotes.

```
fn share(total: Money, parts: Int): Money =
  assert parts > 0
  total / parts
```
