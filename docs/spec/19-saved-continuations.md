# Saved continuations

A clause of a handler can put its continuation away as a value. Other code resumes it later, in the same running program.

Handlers and generators has `resume` used inside its clause. This page has `resume` kept.

It is what these need:

- a scheduler written in a library: async, green threads, actors, the deterministic scheduler of tests;
- pulling from a generator one value at a time, so that two generators are walked in step;
- a callback of a GUI or a C library, in direct style;
- a script of a game or a simulation that waits for a frame;
- search in another order than depth-first;
- two continuations that pass control to each other, as a stream that jumps into its producer each time its tail is observed.

**Keeping.** In a clause, `resume` used as a value moves the continuation out. It is a unique value. After the move the clause cannot call it.

```
@builtin
pub unique opaque data
    Resume<unique A, T ..R>

pub fn resume<unique A, T, ..R>(
    k: Resume<A, T ..R>, answer: A)
    : T ..R
pub fn copy<unique A, T, ..R>(
    k: &Resume<A, T ..R>)
    : Resume<A, T ..R>
```

- `resume` and `copy` are functions of core. A call finds them through the type: `k.resume(v)`, `k.copy()`.

- `A` is what the operation answers. It may be a unique value, such as another continuation.
- `T` is what the handled block gives at its end.
- `..R` is what the rest of the block can still do: its exits and its needs. A written type spells them as the end of a signature does, each exit with its bar and then the needs: `Resume<Int, Int | odd: Int needs Ask>`. Two dots stand before a rest variable only, and a variable comes first: `Resume<Int, Int ..R needs Ask>`. `sndl fmt` rewrites the older `Int ..Ask`.
- It is used exactly once. `k.resume(v)` uses it up. Dropping it aborts the block, and the cleanups of its `use` and `defer` run, as when a clause never resumes.
- A clause keeps `resume` where it moves it: it stores it, returns it, or passes it to a parameter of type `Resume`. Passing it where a function is expected lends it, and the clause still owns it. It is the rule of every unique value.
- The handled block holds no borrow of something outside the `handle`, since the block can outlive it. Where a clause keeps `resume`, the block may not use a borrow, a `var`, or an owned value of outside that it lends. So a function that keeps the rest of a block takes it as a `unique keep` parameter, and what the block uses moves into it.
- Where a clause keeps `resume`, the block holds no pinned value across an operation of that clause. The kept rest may be resumed in another task, and so on another thread, where a pinned value must not go. It is a compile error that names the pinned type. A pinned value made and dropped between two operations is fine.
- A name bound at the top of the function may be used after all, when no continuation can leave the function: its signature names no `Resume` it could be in.
- An exit, a bug or a cancellation of the rest of the block belongs to the call `k.resume(v)`.

**The handler does not travel with it.** The value holds the rest of the block, up to the handler, and not the handler. The code that resumes it installs a handler, as for any block that needs the effect, and `..R` names the effect among the needs. Providers and handlers installed inside the block travel with it. Those outside are the ones around the call that resumes.

So `resume(v)` in a clause brings its handler along, and `k.resume(v)` does not. This holds for a copy inside the clause too: `resume.copy().resume(v)` needs a handler of its own around it.

It is the same where a kept continuation is dropped: an operation in a cleanup of its block goes to the handlers around the code that drops it. With none there, and no default provider of the effect, it is a `bug`.

A list, a map, a tuple or a record that holds several of them drops the last one first, as a collection of resources closes.

```
fn part(): Int needs Ask, Log =
  defer { log("ends") }
  ask() + 1

// `forget` keeps the rest of `part()` at
// `ask`, and ends without resuming it
handle forget()
  .log(s) => ...   // takes "ends"
```

A clause that ends without giving `resume` away has not kept it. Its block is left as when a clause never resumes, so the handler of that clause stays while the cleanups run.

```
data Step<T> =
  | More(value: T,
         rest: Resume<(),
                      () needs Yield<T>>)
  | End

fn begin<T>(
    body: unique keep {() needs Yield<T>})
    : Step<T> =
  handle body()
    .yield(x) => More(x, resume)
    done      => End

fn next<T>(
    k: Resume<(), () needs Yield<T>>)
    : Step<T> =
  handle k.resume(())
    .yield(x) => More(x, resume)
    done      => End
```

`begin` and `next` step a generator one value at a time. Core's `pull` is written this way.

**A copy is written.** `k.copy()` gives a second continuation, and each is used once. So a library can keep a list of open branches, for breadth-first and best-first search.

- A copy is allowed only for the continuation of an operation that is marked `@multishot`. No cleanup is pending in a block under such an operation, since `use` and `defer` are refused there.
- Inside the clause, where the operation is known, a copy of the `resume` of an operation that is not `@multishot` is a compile error. A kept continuation does not say its operation, so a copy of one elsewhere is checked when it runs, and is a `bug`.
- `@multishot` stands on an operation of an effect, and nowhere else. On a function, a type or an operation of an interface it is a compile error.
- A copy takes the whole captured part.
- A copy has its own local variables: a `var` of the captured part is copied with it, so each copy runs on its own values. What a `Shared` cell holds is shared by the copies, and so is what only a stored function holds.
- Two copies never run at the same moment. A thread that resumes one while another thread runs a copy of it waits until that one stops at an operation or ends.

```
fn tally(): Int needs Ask =
  var total = 0
  total += ask()
  total += ask()
  total

fn count(seen: Shared<Int>): Int
    needs Ask =
  seen.update(n => n + ask())
  seen.update(n => n + ask())
  seen.value
```

Let `k` be `tally` stopped at its first `ask`, and `c` its copy. Answering 1 and 2 to `k`, and 10 and 20 to `c`, gives 3 and 30, in any order: each has its own `total`. `count` with one cell for both gives 3 and 30 too, since a line reads `n` before it asks. With `let a = ask()` on a line before `seen.update(n => n + a)`, the two share the sum, and the last to end gives 33.

- `k.copy()` borrows `k` and gives an owned continuation. So an object that holds a `Resume` can hand out a fresh copy at each observation and keep its own. `copy` is the one operation that takes a unique value by borrow and gives an owned one.

**Nothing that is not plain is held across a `@multishot` operation,** when it is used afterwards or must be closed. The rest of the block may run more than once, and there is one value: a second run would use it again. It is a compile error at the operation.

```
fn two(): Int needs Ask =
  let c = counter(0)
  let n = ask()   // error
  n + c.next()
```

A call of a local function, or of a lambda with a name, counts as a use of all that its body names: `g()` is refused there when `g` performs the operation and uses `c`, before or after it.

- It is one rule for a unique object, an array, a generator given to `pull`, another continuation, a function whose type is marked `unique`, and a value whose type is a variable marked `unique`. A list or data with one in it is not plain either.
- A value that nothing uses afterwards is fine: `c.next()` may stand before the `ask()`. In a loop the next round counts as afterwards, and so do the arms below a guard that performs the operation. Another arm of the `if` or `match` does not count.
- A borrow with a name counts for the value that it is made from. A call that is lent the value, as `peek(&c)` or `c.next()`, holds it until the call ends.
- A resource must be closed, so it is held until then, used or not. A pending `use` or `defer` is the same error.
- A value with no name counts while the expression or the `for` holds it, as in `two(Array<Int>(2), ask())`. Take the answer on a line before.

Make the value after the operation, or keep what it knows in plain values: each run has a `List` and a `var` for itself.

**A jump between two continuations runs in constant space.** A clause takes the continuation of one side, and ends with `become` of a call that resumes the other.

```
effect Turn =
  .transfer(to: Side, n: Int): Msg

fn run(body:
    unique keep () -> Int needs Turn)
    : Int =
  handle body()
    .transfer(to, n) =>
      become run(() =>
        to.resume(Msg(n, resume)))
```

- `become` in a clause ends the clause, the `handle` and the function around it. The new call of `run` takes their place, so one handler is installed at any time.
- A block of a `handle` that is one call of a function value, as `body()`, is replaced by what it calls. When that ends with `to.resume(v)`, the block of `to` goes on as the block of the handle, and no frame waits for it.
- At that call the handle gives up the function that is its block, when the call reads nothing of it. So a block may take a function from a list and its clause may put the new continuation into the same list: the list and the continuation do not hold each other, and both are freed.
- Ten million jumps take the memory that a thousand take.
- Without `become` the program gives the same answer. Each jump then leaves a call of `run` and its handler behind.
- Blocks and control flow has the rule of `become` in a clause.

**A kept continuation costs what its block uses.** While it waits it holds the frames of its block, from the operation up to the handler, and what they hold.

- A block that is a few calls deep takes under a kilobyte. A scheduler may keep hundreds of thousands, and the memory of the machine is the limit.
- `maxStack` of the manifest does not count those that wait. It is for the stacks that run.
- On Windows each one keeps 128 KB of address space for now, and 8,192 can wait at one time.

A kept continuation lives in its process. It has no stored form, and it cannot be resumed in another process.
