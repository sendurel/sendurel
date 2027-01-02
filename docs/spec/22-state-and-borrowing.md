# State and borrowing

Mutation, like resource ownership, requires uniqueness. This page covers local variables, what a function argument and a kept function may do with them, borrowing, slices and in-out arguments. Resources are described under Resources.

**Local state.** A `var` is local to its function.

```
fn sum(xs: List<Int>): Int =
  var total = 0
  for x in xs
    total += x
  total
```

**A function argument borrows.** A lambda or a block passed to a call may read and change a `var` of the function around it, and pass it on in-out.

```
var attempts = 0
let page = retry(3) {
  attempts += 1
  fetch(url)
}

var table: Map<Str, Int> = Map.empty
let ids = words.map(w => intern(!table, w))
```

- This is safe because a function argument can be called but not stored. It cannot outlive the variable.
- The body of a `for` and an `on` clause work the same way.
- The function that receives two such arguments may not run them in parallel. So a borrowed function parameter may not be used inside a branch of `par` or `race`, or a `spawn` block of the function that received it.

**A kept function owns.** When a function is stored, returned or handed to another task, a `var` it captures moves into it. The code around it can no longer use the variable, and the type of the kept function must be one that is marked unique.

```
var runs = 0
let v = lazy { runs += 1; 42 }
print(runs)
// error: `runs` moved into `v`
```

- A signature says which parameters are kept, with `keep` in front of the type. `lazy` is one. Function values and blocks describes it.
- The variable itself moves: the kept function holds it, and nothing outside does. A later assignment to the name makes a new variable, which the function does not see.
- A kept function that only assigns the variable captures it as well, and so does one that stands inside another kept function.
- A kept function may run more than once, so it gives away nothing that it captured. The same holds for a clause of an object. It may lend a captured value, and `close` may close one. A continuation may move on, since a second `resume` of it is a bug.
- The block of `spawn` runs in another task and is a plain `keep` function, so it captures no `var`. It is a compile error.
- A use of a local function is a use of what it reaches. So a kept block that calls one captures each `var` that the local function reads or changes, also through another local function. A local function that is stored, returned or given to a `keep` parameter captures them itself.

```
var n = 0
fn bump() = n += 1
s.spawn { bump() }   // error: it captures `n`
```

- A lambda in a list, a tuple or a map, or one that fills a type variable, as in `Some(() => 1)`, is stored, so it is kept.
- State that both sides need goes into a `Shared` cell. A count of calls inside a kept block, read from outside it, needs one even on one task: it is shared state, and `Shared` says so.
- Swift draws the same line between closures that escape and closures that do not.

A branch of `par` or `race` may read a `var` from outside the branch. It reads the value the `var` had when the `par` or `race` began. It may not change one, also not through `!` or a local function.

```
par
  a = n + 1   // reads `n`
  n += 1      // error: a branch changes `n`
```

The block of `supervise` and the block of `timeout` may change a `var` around them, because the caller waits for the block to end.

**Stateful objects.** An object that captures a `var` owns it. Its codata type is declared `unique`, and a value of a unique type can be moved, but not copied or shared between `par` branches. At most one branch of a `par` or a `race` may use a unique value from outside, as a lend, and the value is owned again after it.

It is the object that counts, and not the name it is reached by. An element of a list reaches the list, a function reaches what it uses, and the parameter of a lambda may be anything else that its call is given. So these are errors too:

```
let step = (n: Int) => c.next() + n
par
  a = step(1)
  b = c.next()   // error: `step` uses `c`

for x in cs
  par
    a = x.next()
    b = sum(cs)  // error: `x` is in `cs`
```

**The kind is read from the type.** A codata type and a `keep` type are plain unless they are marked unique. An effect is never marked: a provider is installed and not passed around as a value, so `Random` carries no mark. An object of a plain type may capture no `var` and nothing unique: that is a compile error that names the mark. So a signature says everything about a value's kind, and a value never changes kind with what it captured.

**A provider may keep state.** An object of an effect type is the one exception: it may capture a `var` or a unique value. It is a plain value all the same. Whoever holds it reaches the same state, as with a `Shared`, and it can be installed in more than one place. A clause may change or lend what the object captured, and may not give it away. Its clauses may not suspend: a clause of such an object may not need `Async`. So a clause runs whole, also when tasks reach the provider from several threads, where its calls take turns behind a lock as a `Shared` does.

```
fn counting(): Lines =
  var n = 0
  .add(line) => n += 1
  .count() => n

with Lines = counting()
```

Such an object may not run a block whose effects are open either, because the block may wait. A block that may only exit is allowed. A provider that needs the first keeps its state in a `Shared`.

```
effect Tx =
  .atomic<T, ..R>(f: {T ..R}): T ..R
  .tried<T, ..X>(f: {T | ..X}): T | ..X

fn counting(): Tx =
  var n = 0
  .atomic(f) =>   // error: f may wait
    n += 1
    f()
  .tried(f) =>    // fine
    n += 1
    f()
```

Two providers that call each other from two threads may each wait for the other. That is a bug in one of the threads.

A data type takes its kind from its fields. A type with no fields, as one the compiler supplies, is plain unless its declaration is marked: `@builtin pub unique data Lazy<T ..R>`.

```
unique codata Counter = ...

// a kept function that captures a var
fn ticker(): unique keep () -> Int =
  var n = 0
  () => n += 1; n

// a variable that takes a unique type
fn push<unique T>(xs: !List<T>, x: T)
```

```
unique codata Counter =
  @discardable
  .next(): Int

fn counter(start: Int): Counter =
  var n = start
  .next() =>
    n += 1
    n
```

**What a move is.** Binding a unique value to another name, passing it to a parameter that takes it over, storing it or returning it moves it. Using the old name afterwards is a compile error.

```
let c = counter(0)
let d = c          // moved
c.next()           // error: c was moved
```

**A move is followed in the order the body runs.**

- Where two paths meet, as after an `if` or a `match`, a binding is moved if either path moved it.
- A move inside a loop, of a binding from outside the loop, is an error: the second round would find it moved. A `var` that is owned again at the end of every round is the exception.
- A `var` that was moved from may be assigned again, and is then owned. So `s = step(s)` is accepted.
- A borrowed lambda or block may lend a unique value of the function around it. It may not move one out, since it may run more than once. A local function and a clause of `handle` follow the same rule.

```
let c = counter(0)
if fast then
  consume(c)         // moved here
c.next()
// error: c may have been moved
```

**Holding a unique value makes the holder unique.** A record or a list with a unique value inside cannot be copied either. A part comes out by a move, or is lent with `&`.

- A `Route` with a plain `Handler` type is plain for every value, and `routes.find(...)` may copy one out. A handler that counts its calls keeps the count in a `Shared` cell.
- A `Route` whose handler type is marked unique is unique, and so is the table that holds it.

**A type variable stands for a plain type, unless its declaration marks it.** `fn pair<T>(x: T): (T, T)` may copy a `T`, since no unique type can fill it. A marked variable may be filled with a unique type, and the body then only moves and lends its values. The core collections mark theirs, so a list of counters exists, and so do `Option` and `Result`: `Option<Counter>` is unique, and `Option<Int>` stays plain. A variable marked `unique` is never a resource. Two more marks take one, and each takes what the one above it takes:

| Mark | What may fill `T` | What the body does with a `T` |
| --- | --- | --- |
| none | A plain type | Copies it |
| `unique T` | A unique type too | Moves and lends it |
| `resource T` | A resource too | Passes it on, also to another task |
| `pinned T` | A pinned type too, so any | Passes it on, in its own task |

- The body of a function with `<resource T>` or `<pinned T>` treats a `T` as a resource. It binds none with `let` or `var`, and moves each one it owns: into the result, a call that takes it, or a value it builds.
- Since the `T` may be a value that must be finished, a `use` of one does not end it at a normal end: it is passed on there too.
- `spawn`, `channel` and `send` say `resource T`, so a function with the same mark may call them with its `T`.
- The core collections, `Option` and `Result` say `pinned T`. So `List<Window>` and `Option<File>` exist, and each is a resource when its item is one, as Resources says of a type that holds one.

```
fn swap<pinned T>(p: (T, T)): (T, T) =
  match p
    (a, b) => (b, a)

fn serve<resource T>(x: T,
    f: keep T -> ()) needs Async =
  scope s
    s.spawn(x) { y => f(y) }

fn forget<resource T>(x: T) = ()
// error: x may be a resource, dropped
```

**A value tied to its thread is pinned.** Some handles of a system work only on the thread that made them, as a window of a GUI toolkit. Their type is marked `@pinned`, an annotation of core. A pinned type is unique, and a value that holds a pinned one is pinned too.

```
@pinned
pub resource opaque data Window =
  (ptr: Ptr<NativeWindow>)
```

- A pinned value does not leave its task. It is not captured by `spawn`, not moved or lent into a branch of `par` or `race`, not sent on a channel, and not stored in a `Shared`. Each is a compile error that names the pinned type.
- A kept function captures no pinned value, also not one marked `unique`: its type does not say that it stays in its task. An object holds one when its type is marked `@pinned`.
- A type variable takes a pinned type when it is marked `pinned`, and its body keeps the value in its task.
- Concurrency says which thread such a task runs on.

**Library values that are meant to be shared are plain.** A `Channel`, the `deterministic` scheduler, a `Mock` and the in-memory providers of the library are plain handles to a shared cell inside. They can be copied and given to several tasks.

- Every plain value may cross to any thread. Plain code cannot break this, since a plain value is immutable or holds a `Shared`. A plain type built with `unsafe` keeps what changes behind a lock or atomic steps: that is a duty of the `unsafe` code, not checked by the compiler.
- Two holders of such a value affect each other. The type does not show that, so the page of each type says it.
- A `Lazy` is unique, whatever its block captured: it changes what it remembers. It has a lock, so any number of branches may read one.

**A value is lent once in one call.** `f(&c, &c)` is a compile error, and so is a lambda of the same call that uses `c`. The value must be owned at the call, and is owned again after it. Here too it is the object that counts: the elements of two loops over one list may be one object, so a call is not given both. Nor is a function lent an object that it uses itself.

```
for x in cs
  for y in cs
    both(x, y)   // error: may be one
```

**A call is given places.** A place is a variable with the fields and indexes after it: `s`, `s.order`, `s.rows[i].x`. Two places are apart when they are in two variables, or when their ways part at a field before any index. `s.order` and `s.act` are apart. `s.rows[i]` and `s.rows[j]` are not, since `i` may be `j`, and nor are two fields behind them. A place and a part of it are not apart.

- What a call holds, lent or in-out, is used by nothing else of the same call: no other argument, no lambda or block given to it, and not the function that is called, when that is a local one.
- Places that are apart do not meet. A lambda, a block or a local function of the call may read and change the fields that the call does not hold.
- A use of the whole variable is a use of every place in it: `total(s)`, `s == t`, `match s`.

```
// the call changes `s.order`,
// the lambda reads `s.act`
upBy(!s.order, v,
  (x, y) => s.act[x] > s.act[y])

// a count beside a list that changes
each(!s.items, x => s.seen += 1)

// lent one object, uses another
drain(&s.a, 3, x => x + s.b.next())

upBy(!s.order, v,
  (x, y) => s.order.size > x)
// error: the same field

each(!s.order, x => print(total(s)))
// error: the whole record
```

**`&` on a plain value** is allowed. It only passes the value.

**What lends without `&`.**

- An argument is lent when its parameter is a borrow, with `&` or without: for `fn peek(c: &Counter)`, `peek(c)` and `peek(&c)` are the same call. Any other parameter takes the argument over. An in-out parameter needs its `!` at the call.
- A dot call passes its receiver as the first parameter takes it. An operation of a codata type and a `&` parameter lend it, `c.next()`; a `!` parameter takes it in-out; any other parameter takes it over, so `c.consume()` moves `c`. A dot call that lends on a field path lends that place: `self.inner.next()` lends `self.inner`.
- An operator lends its operands: `a == b` leaves `a` and `b` as they are. A `+` of two collections whose items are not plain takes its operands, since the one it gives holds their items: `xs + [w]` moves `xs`.
- `match c` and `c is P` lend `c`, unless a pattern binds a part that is not plain. Then the parts are taken out, and `c` is moved. `match &c` and `&c is P` take nothing out: each part is a name for a borrow, and `c` gets no new value while the name is still used. This is the same for a variable, a parameter and a name of a `use`. Where `c` is a borrow already, only `match &c` binds such a part. `let (d, n) = &c` does the same, and `c` may be a place such as `xs[0]`.
- `for c in cs` lends `cs`, and the body gets each element as a borrow. So do `map`, `flatMap`, `any`, `all`, `count` and `fold`: `cs.map(c => c.next())` leaves `cs` owned. A type whose items are taken out one by one has a given of `Each` in place of `Seq`. There the `for` takes the value over, and the body owns each item. `cs.taken` is such a type for a list.
- An index lends its collection and its key: `xs[i]` leaves `xs` owned. The item stays where it is, so one that is not plain is lent too.

**A part of a unique value.**

- Reading a plain field copies the field. The value stays owned.
- Moving a part that is not plain moves the whole binding, and the other parts are dropped.
- Core's `swap(!a, !b)` and `exchange(!a, new)` change a part and leave the whole where it is. `exchange` gives the value the place had.
- A pattern that binds the parts takes them all at once: `let Route(path, h) = r`.
- An element leaves a collection by an operation that removes it, as `pop` does. An index does not take it out: `take(cs[0])` is an error where `take` takes the value over, and so is a part, `cs[1..]`, that is not lent. `let c = cs[0]` names the element, and `exchange(!cs[0], new)` gives it and puts another in its place. The result of a call is nobody else's, so `counters()[0]` may be moved.
- A collection lends one element to a block with `read`, the name `Shared` uses. The block gets the element as a borrow, as the block of `Shared.read` gets the contents, and the element stays where it is. A missing index or key is the exit `none`.

```
fn bump(cs: &List<Counter>): Int =
  cs.read(2) { c => c.next() }
    orelse 0
```

**Borrowing.** A unique value can be lent for the duration of a call.

```
fn drain(c: &Counter, n: Int)
    : List<Int> =
  (1..=n).map(_ => c.next())

let c  = counter(0)
let xs = drain(&c, 3)  // lend
let y  = c.next()      // still mine
```

An empty list may be lent in place, as `total(&[])`. Its type comes from the parameter, `&List<T>` or `&[T]`.

A borrow is second-class. It can be lent on to another call, bound with `let`, and given back by a function that was lent what it is made from. It is not moved to another name or to a parameter that takes it over, stored, returned as the value itself, or given as the value of an exit. A kept function, an object and a spawned block cannot capture it. That removes the need for lifetime annotations.

```
fn grab(c: &Counter): Counter =
  c   // error: a borrow
      // is not the value
```

**A borrow may have a name.** `let c = &place` gives the place a second name. The place is a variable, or a field or an item of one. An index lends its item, so `let c = cs[0]` names a borrow with no `&`, for a list, an array, a map and a type with its own `Index`. A plain item is copied.

```
let c = &s.child
c.next()
c.next()
```

- The name is a borrow like any other. It is lent on, and it is not moved, stored or captured by a kept function.
- The name holds its place until it is used for the last time. Till then the place gets no new value, does not move and is not passed in-out, by its own name or as a part of what holds it. Nor does a part of the place.
- The places apart from it stay free: `s.n += 1`.
- A call is not given the place and the name together, as it is not given one value twice.
- After the last use the place is free again. A use far below can turn an earlier line into an error, so the message names both lines. The other arms of an `if` or a `match` are not on the way, nor is what follows a `return`. A use in a loop counts for the next round, and one in a lambda for its next run. A `defer` uses it when its block is left, and a `for` at each round uses the generator, the slice or the borrow that it walks.
- A borrow of a resource may have a name too: `let d = &house.door`. The name owns nothing, so nothing is closed by it.
- Only `let` names a borrow or a slice. A `var` does not: `var p = &a[1..]` is a compile error.

```
let c = &s.child
s.child = counter(0)
// error: `c` is used below
c.next()
s.child = counter(0)   // fine: `c` is done
```

**A function may give back a borrow** of what it is lent. Its result has the type `&T`, or is a slice.

```
unique data Pair =
  (left: Counter, right: Counter)

fn leftOf(p: &Pair): &Counter = p.left

var p = Pair(counter(0), counter(5))
let c = leftOf(&p)
c.next()
p.left = counter(9)   // fine: `c` is done
```

- What is given back is made from a parameter that the function is lent, with `&` or `!`, or from a slice. A borrow of a local, of a parameter that the function owns, or of a value made in the body is an error, since it is gone when the caller gets it.
- The call holds every argument that it is lent, until the last use of the result. The signature does not say which one the result comes from, so a call with two lent arguments holds both.
- The result may be used at once, `leftOf(&p).next()`, or get a name with `let`. The value it is made from then has a name too: `let c = leftOf(&makePair())` is an error.
- A call is not given the result together with what it is made from.
- `orelse` may stand between two such borrows, or between one and a `return`.
- Only a function declared at the top of a module does this. A lambda, a local function and an operation of a codata type do not, but for the given of `Index`, which may lend an item.
- `&T` of a plain type is the value itself, so `at(&[5, 6], 1)` of a `fn at<unique T>(xs: &List<T>, i: Int): &T` is an `Int`.

```
fn fresh(p: &Pair): &Counter =
  let c = counter(1)
  c   // error: `c` ends here
```

A borrow fills no type variable: `List<&Counter>` is an error. There are two exceptions, which store nothing: the item of a generator that lends, `Yield<&Counter>`, and the item of an `Index`. A tuple holds no borrow either, but for the two slices of core's `split`, and a data type holds a slice only. An alias does not hide a borrow: a name for `&Counter` or for a function type without `keep` counts as the type itself.

**Slices.** A slice is a borrowed view of part of an array: a pointer and a length, with no copy. It follows the borrowing rules, so it cannot be stored or outlive the call. There are two kinds. `&[T]` reads. `![T]` reads and stores.

```
fn checksum(bytes: &[U8]): U32 = ...
fn sort(xs: ![Int]) = ...

let header = &buf[0..16]
let body   = &buf[16..]
checksum(body)
sort(!nums[..n])

let (left, right) = nums.split(at: mid)
par
  sort(!left)
  sort(!right)
```

- `&a[lo..hi]` is a slice that reads, and `!a[lo..hi]` one that stores. The items of a `![T]` are changed in place, and its size is fixed.
- The call says which. An argument for a `![T]` repeats the mark, as an in-out argument does: `sort(!buf[..n])`. So a change to a buffer shows where it happens. A call with no mark there is a compile error.
- A whole array follows: `&a` fits a `&[T]`, and `!a` a `![T]`.
- `![T]` is always the slice. A list that is passed in-out is written `!List<T>`.
- A store through a `&[T]` is a compile error, and so is a `!` before one. A `![T]` passes where a `&[T]` is expected, and never the other way.
- A slice lends on. `&w[a..b]` reads a part of `w`, and `!w[a..b]` passes a part of a `![T]` on.
- A name holds either kind: `let key = &s.keys[..]` reads, and `let win = !s.window[..]` stores, as in `win[0] = key[0]`.
- In a dot call the receiver goes to a `![T]` with no mark, as it does to an in-out parameter: `buf.fill(0)` and `buf[2..4].fill(1)`.

```
fn clear(xs: &[U8]) =
  xs[0] = 0
// error: `xs` only reads

sort(nums[..n])
// error: the call repeats the mark
```

**A list lends as a slice that reads.** A function over a `&[T]` then has one body for a list and an array.

```
fn dot(a: &[Float], b: &[Float]): Float =
  ...

let xs = [1.0, 2.0, 3.0]
let m = Array<Float>(2, fill: 2.0)

dot(&xs, &xs)        // two lists
dot(&xs[1..], &m)    // a list, an array
```

- `&xs` of a `List<T>` fits a `&[T]`, and `&xs[a..b]` is a `&[T]` of that part. Nothing is copied.
- `&xs[a..b]` is a slice and `xs[a..b]` is a list, a value of its own. So `&xs[a..b]` does not pass where a `&List<T>` is expected: drop the `&` there. `toList` copies a slice into a list.
- `&xs` where a list or a type variable is expected stays the list. It is a slice only where a slice is expected.
- A function of the list, or of an interface that a list has, is found first: `xs.size` is the size of the list. One over a `&[T]` is called for a list only when no other has the name.
- A part with a name holds the list as it holds an array: `let part = &xs[1..]`, and till the last use of `part` the list gets no new value and no item is stored into it.
- A list holds a word for each item, and an array holds small numbers packed. So a list of `I8`, `U8`, `I16`, `U16`, `I32`, `U32`, `F32`, `Bool` or `Char` does not lend as a slice. Nor does a list of a number type of C that is as small on any system, such as `CInt` and `CLong`, or of data marked `@layout(C)`. `let a: Array<T> = [..xs]` copies its items into an array.
- **In generic code a `List<T>` lends, whatever `T` stands for.** A slice knows how its items are held, so reads and stores through it are right for a small number too. Only the address of such items is not there for C: when a generic function lends its list of small numbers to a function that takes `s.ptr`, that is a `bug`, and its message says to copy the items into an array.

```
fn largest<T>(xs: List<T>): T
    needs Ord<T> =
  largestOf(&xs[1..], xs[0])

fn largestOf<T>(s: &[T], x: T): T
    needs Ord<T> =
  var most = x
  for y in s
    if y > most then most = y
  most
```

- `Bytes` does not pass where a slice is expected: `b.toArray` copies the bytes into an array.

**A list lends as a slice that stores**, from a place: a `var` or an in-out parameter, followed by any fields and indexes. The stores change the list of that place.

```
fn scale(xs: ![Float], by: Float) =
  for i in 0..xs.size
    xs[i] *= by

var xs = [1.0, 2.0, 3.0]
let old = xs
scale(!xs, 2.0)       // [2.0, 4.0, 6.0]
scale(!xs[1..], 0.5)  // [2.0, 2.0, 3.0]
// `old` is still [1.0, 2.0, 3.0]
```

- A list is a value, so no other name of it sees the stores. The slice is made of a list that has one holder: a list that is shared is copied once, when the slice is made. Every store through the slice is then in place.
- `!xs` and `!xs[a..b]` of a list that is in no such place, as one of a `let`, is a compile error: the stores would be lost.
- `![T]` is the slice and `!List<T>` the variable. The size of the list does not change through a slice.
- While a slice that stores into a list has a name that is still used, the list is not used at all, by its name or by a function that reads it: `let old = xs` would give a value that changes with the next store. This is a compile error. Read the items through the slice, or use the list after the last use of the slice. A clause of a `handle` does not use the list either, when a slice in the block stores into it.
- A call that is given such a slice is not given the list a second time, nor a value that holds the list. Two parts whose bounds keep them apart do go into one call, as `add(!xs[..k], &xs[k..])`. An item or a size may be read for another argument: `scale(!xs, xs[0])`.
- No `@multishot` operation runs while such a slice is held and used afterwards: both runs would change one list.

**A list pattern fits a slice,** and the rest is a slice of the same kind. Nothing is copied.

```
fn sum(xs: &[Int]): Int =
  match xs
    []        => 0
    x :: rest => x + sum(rest)
```

- The rest holds what the slice is made from, as a slice with a name does. `[first, ..middle, last]` gives `middle` so too.
- A slice only lends its items, so a pattern takes out no item that is unique.

**Slices side by side.**

- Any number of `&[T]` of plain items view one array at a time. They may overlap, go into one call, and each into a branch of a `par`.
- A `![T]` has its part alone. An array is changed through it, so it counts as the array it views: a `![T]` and another slice of the same array, or its array, are not used in two branches, and not given to one call.
- Two parts of one array do go into one call when their bounds show that they are apart, as they are written. The end of one part and the start of the other are the same number, the same `let` name or parameter, or that name with numbers added. Nothing is worked out, so `!a[i..j]` beside `!a[m..n]` is refused also where `j <= m` holds. `split` gives two parts with names.
- The halves of one `split` are both `![T]`, and they do not overlap, where a pattern binds them: `let (left, right) = ...`. Each may go to its own branch.
- A slice of items that are not plain lends objects, and an object is changed through a lend. So a `&[T]` of such items counts as a `![T]` for what may stand beside it.
- One slice is not lent twice in one call, unless both parameters are `&[T]` of plain items. `copyFrom` of core takes two slices that overlap.
- A slice is a borrow like any other: no kept function, object or task captures it, and it fills no type variable, as in `[&buf[0..2]]`. The functions of core over a `Seq` do take one, such as `map` and `sum`.
- A slice with a name holds its array until the name is used for the last time, as every borrow with a name does. Till then the array gets no new value, does not move and is not passed in-out, by its own name or as a part of what holds it: the slice would view an array that the place no longer has. No item is stored into the array either, and no `![T]` is made of it: a store goes through a slice that stores. The other fields stay free. After the last use the place is free again.

```
copyFrom(!a[0..4], &a[8..12])
add(!a[..k], &a[k..])    // `k` is a `let`
add(!a[0..4], &a[2..6])
// error: the bounds do not keep them apart
```

```
var s = S(Array<Float>(3, fill: 0.5), 0)
let act = !s.act[0..]
s.n = 4            // another field
act[1] = 2.0       // an item, by the slice
s.act = grown(act)
// error: `act` is used below
print(act[0])
s.act = other      // fine: `act` is done
```

**A data type that holds a slice is a view.** It is a borrow itself, of what its slices are made from, as a type that holds a unique value is unique. So a column of a matrix is a type of a library.

```
data Matrix<T> =
  (items: List<T>, rows: Int, cols: Int)

data Column<T> =
  (items: &[T], first: Int, step: Int,
   size: Int)

fn col<T>(m: &Matrix<T>, j: Int)
    : Column<T> =
  Column(&m.items, j, m.cols, m.rows)

given<T> Index<Column<T>, Int => T> =
  .index(c, i) => c.items[c.first + i * c.step]

let c = m.col(1)   // `m` is lent
print(c[0] + c[2])
```

- The type is written with no mark: a `Column<T>` is what `&Column<T>` would be. A message shows it with the `&`.
- A view is made, gets a name with `let`, is passed on and is given back by the rules of a borrow. What it is made from is lent until its last use: under a `&[T]` it gets no store, and under a `![T]` the view has it alone.
- A view is in no list and no other data type but a view. It fills no type variable, no kept function or task captures it, and a `var` does not name it. `given` of an interface may have it as its type, as `Index` above.
- A view whose slices only read plain items may be passed twice in one call, as `dot(c, c)`.
- `with` makes no new view of one, and nothing is derived for it. Its parts go into the constructor again.
- A view that is to be kept holds the list or the array itself, and not a slice.

**In-out arguments.** A parameter marked `!` is passed in and handed back. The call site repeats the mark, so a change to a variable is always visible where it happens.

```
fn pop<T>(xs: !List<T>): T | empty =
  match xs
    []        => exit empty
    x :: rest =>
      xs = rest
      x

var todo = [1, 2, 3]
let x = pop(!todo)
// x is 1, todo is [2, 3]
```

`pop(!todo)` lends the variable `todo` to the call. Inside the function the parameter is that variable, so a write to it is a write to `todo`. The function cannot keep the parameter: no kept function, spawned task or object may capture it. So nothing refers to `todo` when the call is over. The idea comes from Wybe.

**When to use it.** A function that only changes its argument returns the new value, and the caller writes `x .= f(a)`. A function that also hands something back, as `pop` does, takes the argument in-out. Each operation therefore has one form, and no name is needed twice.

- The argument must be a place: a `var` or an in-out parameter, followed by any fields and indexes, such as `!order.lines` or `!f.buf[i].arg[0]`. It rebuilds the root the way `with` does.
- `!` stands only there. Before a condition, a value or an argument that is not in-out it is a compile error. The word for "not" is `not`, as in `if not ok then`.
- Only a function has in-out parameters. An observation of a codata type and an operation of an effect or an interface may not declare one, and a clause may not mark a parameter with `!`. They give the new value back as the result.
- The indexes of the place are evaluated once, before the call. One that is out of range is a `bug` there.
- An index into a type of a library goes through its givens: the item is read by `Index` before the call and stored by `IndexStore` after it, also when the call ends in an exit or a `bug`. So `bump(!m[i, j])` works for a matrix. A part of such an item, as in `bump(!g[i].x)`, is read and stored the same way. A type with no given of `IndexStore` is refused there.
- Inside the function the parameter behaves like a `var`.
- The mark is part of a function type. A `(!Int) -> ()` takes `x => x += 2`, or a function that is declared with `x: !Int`, and an `(Int) -> ()` takes neither of them.
- A write is visible at once. Writes made before a named exit, a bug or a cancellation are kept, also after a `restart`.
- Under a `resume` that runs many times, the variable keeps every write, as any `var` outside the captured part does.
- A `var` that holds plain data or a unique value can be passed this way: it moves in and comes back. A resource cannot. `!` replaces a value, and `&` lends one. What is lent may change: an object through its operations, and an array through a store into an item. Only a slice says which, and `&[T]` is the one borrow that only reads.
- When the variable is the only holder, the value is updated in place, with no copy. A function of the program that takes the value of an in-out parameter and gives a new one, as in `x .= f(a)` with `x: !T`, is the exception: it can end in a bug, so it works on a copy of what it changes. Only a small function needs no copy, when all it does is push a value it is given or store one item of a list: the index is looked at first. In a loop, declare it as `fn f(x: !T, a: A)` and call `f(!x, a)`, which changes the value in place.
- The operands of an expression are evaluated left to right, and a lend ends with its call. So `s.find(a) == s.find(b)` is fine: the first call is over before the second lends `s` again.
- In an assignment the right side runs first, and its lends end. Then the left side is written into the variable as the call left it. So in `p.thead = lex(!p)` both changes hold: what `lex` wrote to `p`, and the new `thead`.
- A compound assignment follows the same rule. In `p.pos += lex(!p)` the call runs first, and `+=` then reads `p.pos` as the call left it.
- An index of the place runs after the right side, and once. In `xs[next(!i)] += read()`, `read` runs first, then `next` a single time.
- Another argument of the same call may read the variable, as in `f(!x, g(x))`. All arguments are worked out before the call starts, so `g` gets the value from before the change.
- A place cannot be passed in-out twice in one call, lent to another parameter, or used by a lambda or a block of the same call. Nor can a list together with one of its items: `swap(!s.a, !s.a)` is a compile error.
- Two items of one collection may both be passed, as in `swap(!xs[i], !xs[j])`. The indexes are compared before the call. When they are equal and the item is not plain, the call is a `bug`: both parameters would own one item. A plain item may be passed twice: both parameters are then one place, and each sees what the other stores. An item may not be passed beside a part of itself, as in `f(!m[i], !m[j][0])`: with equal indexes that is a `bug` too, plain or not. An index that is no literal and no name of a `let` runs before the other arguments then.
- The call compares whole numbers, text, a `Bool` and a `Char`. Two items that are not plain, or an item and a part of it, are a compile error in one call under keys of another type. So they are in a `Map` whose keys have a named given, as `Map<Str by noCase, Counter>`, and in a collection that is not core's: two keys that differ may find one item there.
- Two different fields of one record are two places. A call may change one and be lent the other, as in `up(!s.order, &s.act[0..])`, also where a name stands for the slice: `let act = &s.act[0..]` and then `up(!s.order, act)`. A lambda of the call may use the other fields too. Two items of one list, and two slices of one array, do not count so.
- The function that is called may not use the place by its own name, as a local function could: it would have two names for one variable. It may use the other fields. A number, a `Bool` or a `Char` may be used there.
- A clause of a `handle` around the call may read the variable while it runs. It sees it as the last finished change left it.
- The body of a `for` may use a variable of which its generator has a part in-out, and so may a clause of a `handle` around such a call. When the part is an item of a list or an entry of a map, the list keeps its number of items and the map its keys while the generator waits. A body that adds or removes one is a `bug` when the generator goes on, or when the loop is left. Change the list after the loop, or lend the generator the whole list.

```
for x in walk(!xs[1])
  xs[0] = x        // fine
  xs .= push(x)    // bug
```

- A change that does not finish leaves the variable as it was. In `a .= push(100 / i)`, a bug in the division leaves `a` with the items it had. So does a clause that does not resume.

```
merge(!table, w => intern(!table, w))
// error: `table` is lent to `merge`
```

A lambda may still lend a variable to a call of its own, when the variable is not lent to the call that takes the lambda:

```
let ids = words.map(w => intern(!table, w))
```

**In a dot call** the receiver is passed in-out when the function's first parameter is marked `!`. No `!` is written at the call.

```
var todo = [1, 2, 3]
let x = todo.pop()     // todo changes
let y = pop(!todo)     // the same call
```

- Such a call always keeps its parentheses, even with no other argument, because it changes something.
- The receiver must be a place that can be changed: a `var` or an in-out parameter, followed by any fields and indexes.
- With other arguments the call looks like any dot call, as it does on a stateful object such as `counter.next()`. The plain form with `!` stays available where the change should stand out.
