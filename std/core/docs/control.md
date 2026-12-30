# core.control

A time limit, a shield from cancellation, a value computed once, `assert`, and the two functions that change the value of a place.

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

## swap and exchange

```
pub fn swap<unique T>(a: !T, b: !T)
pub fn exchange<unique T>(a: !T, new: T): T
```

- `swap` gives each of two places the value of the other.
- `exchange` puts a new value into a place and gives the value it had.
- A place is a variable, or a field or an item of one.
- A value that is not plain moves. Nothing is copied.
- Two items of one collection at equal indexes are a `bug` when the items are not plain. `swapAt` of [list](list.md) and [array](array.md) does nothing there.

```
var a = [1]
var b = [2, 3]
swap(!a, !b)             // a is [2, 3]

var name = "old"
let was = exchange(!name, "new")
// was is "old", name is "new"
```

A unique value has one owner, so a part of it cannot be moved out and put back in two steps. `swap` and `exchange` do it in one.

```
swap(!game.white, !game.black)
let old = exchange(!s.buffer, Array<U8>(64))
```

`exchange` of a `Shared` is in [task](task.md).
