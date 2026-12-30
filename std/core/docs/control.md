# core.control

A time limit, a shield from cancellation, a value computed once, and `assert`.

## timeout

```
pub fn timeout<T, ..R>(limit: Duration,
                       body: {T ..R})
    : T ..R
    | late
    needs Async
```

- Runs the block. If the limit passes first, the block is canceled and the call takes the exit `late`.

```
let page = timeout(2.sec) { fetch(url) }
    orelse cached
```

## shield

```
pub fn shield<T, ..R>(body: {T ..R})
    : T ..R
```

- Runs the block with cancellation held back. A cancel that arrives meanwhile takes effect when the block ends.

Cancellation has the rules.

## lazy

```
pub fn lazy<T, ..R>(body: keep {T ..R})
    : Lazy<T ..R>
pub fn get<T, ..R>(l: &Lazy<T ..R>): T ..R
```

- `lazy { }` keeps a block and does not run it.
- The first `get` runs the block and keeps its result. Later calls give the same result.
- An exit of the block leaves `get`, and the block runs again at the next `get`.

```
let table = lazy { buildTable() }
table.get[i]
```

## assert

```
pub fn assert condition: Code<Bool>
```

- `assert` is a statement function: `assert x > 0`.
- A failed assertion is a `bug` of kind `AssertFailed`, in release builds too.
- The message shows the condition and the values in it.

Bugs and assertions has the rules.
