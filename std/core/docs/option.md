# core.option

`Option`, `Result`, and the functions that end a program on a mistake.

## Option

A value that may be missing.

```
pub data Option<pinned T> = | None | Some(T)

pub fn get<pinned T>(o: Option<T>): T | none
pub fn isSome<pinned T>(o: &Option<T>)
    : Bool
pub fn toOption<pinned T, ..R>(
    body: {T ..R | none})
    : Option<T> ..R
```

- `Option` marks its type variable `pinned`, so it may hold a unique or a pinned value: `Option<Counter>` exists and is unique, and `Option<Int>` stays plain. State and borrowing has the mark. The three functions mark theirs too: each only moves or lends the value.
- `get` gives the value, or takes the exit `none`.
- `toOption { }` runs a block. It gives `Some` of the result, and `None` when the block takes the exit `none`. Other exits pass on.
- These two are the bridges between an exit and an `Option`.
- A default is written `opt.get orelse x`. There is no `orElse`.

```
let port = config.port.get orelse 8080
let user = toOption { users.find(byId) }
```

`None` is declared first, so a missing value sorts first: `None < Some(0)`.

## Result

The plain type for an outcome that a program builds and keeps as a value. Both type variables are marked `pinned`, as those of `Option`.

```
pub data Result<pinned T, pinned E> =
  | Ok(T) | Err(E)
```

A function that can fail declares an exit and does not return a `Result`. `capture { }` turns the exits of a block into a value when one is needed. Railway-oriented style has it.

## Mistakes

```
pub fn bug(message: Str): Never
pub fn notImplemented(what: Str = "")
    : Never
```

- `bug` ends the task with a `Bug` whose kind is `Raised`.
- `notImplemented()` is the body of a function that is declared and not written yet. A call is a `bug` whose kind is `NotImplemented`.

```
fn area(s: Shape): Float =
  notImplemented()
```

## Bug

What the clause of `supervise` receives, and what `expectBug` of `std/test` gives.

```
pub data Bug =
  (kind: BugKind, message: Str,
   trace: List<Site>,
   attached: List<Bug>)

pub data BugKind =
  | Raised
  | DivisionByZero
  | Overflow
  | IndexOutOfRange
  | KeyMissing
  | AssertFailed
  | ExitInCleanup
  | Deadlock
  | NotImplemented
  | StackOverflow
  | NoProvider
```

- `message` is exactly the text given to `bug`.
- `trace` is for the calls that were open where the bug was raised, innermost first. `Site` is the record of [build](build.md). A bug that `supervise` or `expectBug` catches has an empty `trace` so far. A bug that ends the program prints the calls.
- `kind` tells a built-in bug apart, so a test need not compare wording.
- `KeyMissing` is `m[k]` on a map without the key.
- `StackOverflow` is a stack that passes its cap. The runtime keeps a reserve of stack, so the cleanup of the unwinding can run.
- `attached` holds the bugs raised while this one was unwinding.
- The list of kinds can grow.
