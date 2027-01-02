# Function values and blocks

A function can be passed as a value: as a lambda, as a block in braces, or by name. This page covers how such values are written, which ones may be stored, and how their exits and effects are typed. The ways to call a function are described under Calling functions.

```
xs.map(x => x * 2)
pairs.map(((a, b)) => a + b)

xs.map(x =>
  let y = x * 2
  y + 1)

users.filter(.age >= 18)
```

`(a, b) => ...` takes two arguments. Where the call passes one tuple of as many parts, the same lambda takes the tuple apart, as in `xs.indexed.map((i, x) => i * x)`. The pattern may also stand in parentheses of its own, as `((i, x)) => ...`, which always takes one value. A type keeps the two apart: `(A, B) -> C` is a function of two arguments, and `((A, B)) -> C` is a function of one pair.

**A lambda takes its parameter types from the call.** The compiler reads the other arguments of a call first, and each lambda after them. So a lambda writes no types, wherever it stands among the arguments. The arguments still run in the order they are written.

A lambda that stands where no function type is expected writes the types of its parameters. A dot function and a key path need an expected type. A lambda takes as many parameters as the type expected of it.

```
let inc = (x: Int) => x + 1  // ok
let key = u => u.name        // error
```

**A lambda over several lines goes last.** A lambda whose body spans lines must be the last argument of the call. One that is not last is bound to a name first, and is a compile error where it stands.

```
let key = (u: User) =>
  let n = u.name.trim
  n.upper
users.sortBy(key, Descending)
```

**`return` in a lambda ends the lambda.** In a lambda written with `=>`, `return` gives the result of the lambda. The function around it goes on. A block in braces is different, as said below.

```
let ys = xs.map(x =>
  if x == 2 then return 100
  x)
```

**A constructor is a function.** The constructor of a record or of a case can be passed as a function value. It takes the fields in their order.

```
data Price = | InCents(Int)
let ps = prices.map(InCents)
```

An expression that starts with a dot is a function of one argument. `.age >= 18` means `u => u.age >= 18`. A bare path such as `.name` is also a key path. A position names an item of a tuple: `pairs.map(.1)`.

**Blocks in braces.** Braces after a call pass a suspended block as the last argument. When it is the only argument, the parentheses are omitted. It goes past a parameter with a default, where a function after that one is still to be given: `times { 5 }` for `fn times(n: Int = 2, body: {Int})`.

```
retry(3) { fetch(url) }
lazy { loadConfig() }

transaction { tx =>
  save(tx, order)
  audit(tx, order.id)
}
```

- A block can take parameters, written before `=>`.
- The function that receives the block decides whether and how often it runs: never, once, or many times.
- A block is second-class, like any function argument. `return` and `exit` inside it leave the enclosing function, so a function such as `retry` behaves like a built-in construct. An exit that the type of the block names goes to the function that received the block.
- `return` with no value gives `()`, so it is a compile error where the function it leaves gives another type.
- A block handed to a function of a library is no different. `return` inside the block of `time.measure` leaves the function around the call, and `measure` gives nothing back. Only a block that is kept refuses it, as said below.

```
fn firstEven(xs: List<Int>): Int
  needs Clock =
  let (n, took) = time.measure {
    for x in xs
      if x % 2 == 0 then return x
    -1
  }
  n
```

- A block or a lambda may read and change a `var` of the function around it, because it cannot be stored. State and borrowing has the rule, and the one for a function that is kept.
- The receiving function declares the parameter with a block type: `body: {T}`, or `body: {Tx -> T}` for a block with a parameter.

**Keeping a function.** A function argument is borrowed: it can be called and passed down, and not stored. `keep` in front of a function or block type marks a function that is kept. It can be the type of a parameter, a field or a result.

```
// ..R is the rest, described below
fn lazy<T, ..R>(body: keep {T ..R})
    : Lazy<T ..R>

alias Handler =
  keep Request -> Response
    | fail: DbError
    needs Db

data Route =
  (path: Str, handler: Handler)

fn twice(f: keep Int -> Int)
    : keep Int -> Int =
  x => f(f(x))
```

- A block that is kept may run when the function around it is over, or in another task as the block of `spawn` does. So a `return` that would leave that function, or a `break` or `continue` of a loop around the block, is a compile error in it.
- Nothing is written at the call. A lambda, a block or the name of a function, given where a `keep` type is expected, becomes a kept function: `Route("/", show)`.
- A kept function may be passed where a borrowed one is expected. The other way is refused, since it would store a borrowed function.
- A function type with no `keep` is not stored, so it fills no type variable and no type argument, and it is not the type of a result or of a field. This holds for an alias of one too.

```
let a: List<Int -> Int> = []       // error
let b: List<keep Int -> Int> = []  // ok
```

- A `keep` type lists its exits and effects in full, as a signature does. They do not pass through to the function that receives it, because the call happens later and somewhere else. Whoever calls the kept function needs them there.
- A kept function owns what it captures. A captured `var` moves into it and makes it unique, and it cannot capture a borrow. State and borrowing has the rule.
- A function does nothing beyond the type of the place it is given to. It may do less. This holds for a lambda, a function given by its name, a value that holds a function, and a function type inside another type, such as the `keep Int -> Str` of a `List<keep Int -> Str>`.

```
fn hello(n: Int): Str needs Log = ...

let f: keep Int -> Str = hello  // error
let g: keep Int -> Str needs Log = hello
```

- A list, a map or a tuple of functions that have needs or exits has its type written. The type that would be worked out names none of them.
- So has a `let` whose value is an `if` or a `match` that gives such a function, and a lambda that gives one. A `let` that only names another function needs no type: a call of `g` after `let g = f` is a call of `f`. That holds when `f` is one function with one type: an overloaded or a generic `f` needs the type written.

```
let a = [(n: Int) => hello(n)]  // error
let b: List<keep Int -> Str needs Log> =
  [hello]
```

- A local `let f = (x: Int) => x + 1` is not keeping. It still borrows, as long as it is only called or passed down.
- The types get long, so give a handler type a name with `alias`, as `Handler` above.
- A field that holds a function is called with a dot: `route.handler(req)` reads the field `handler` and calls what it holds. No function may have the name of a field of its first parameter's type, so this has one reading.

A kept function is an object with one observation. `keep A -> B` is short for a codata type with a single clause, which is why the rules for objects apply to it. It has two limits of its own: a kept function captures no resource and no pinned value. [Resources](21-resources.md) and [State and borrowing](22-state-and-borrowing.md) have them.

**Lazy values.** `lazy` turns a suspended block into a value that is computed on first use and remembered.

```
let config = lazy { parse(read(path)) }

config.get()   // computed here
config.get()   // remembered
```

A plain `{ }` block runs every time it is forced, and `lazy` runs it once. If the block takes an exit, the exit reaches the caller of `.get()` and nothing is remembered. The type carries what the block can do: here it is `Lazy<Config | bad: ParseError needs Fs>`, and `.get()` needs `Fs` where it is called. `config.get()` keeps its parentheses: a dot call drops them only when it needs no effect and changes nothing, and this one may need `Fs` and changes what is remembered. The rest of a signature, below, describes the rest variable behind this.

**The rest of a signature.** A function that keeps another often does not know its exits and effects in advance. A rest variable, written `..R`, stands for them. It is declared in the angle brackets with the type variables.

```
fn lazy<T, ..R>(body: keep {T ..R})
    : Lazy<T ..R>

let config = lazy { parse(read(path)) }
// Lazy<Config | bad: ParseError
//      needs Fs>

let c = config.get() orelse defaults
// needs Fs here, where it runs
```

Its position says which part it stands for:

```
keep {T ..R}         // exits and effects
keep {T | ..X}       // exits only
keep {T needs ..E}   // effects only
```

- The same variable can be used again: in another `keep` type, in a type argument such as `Lazy<T ..R>`, or at the end of the function's own signature.
- More can be listed beside it, as in `keep A -> B ..R needs Log`.
- A rest may stand inside another type, as in `fs: List<keep Int -> Int ..R>`. What any function in the list does fills it. A function that calls one of them writes the rest after its result, also when it is private.
- A rest stands for what all the arguments that name it bring together. With `rows: List<Row<..E>>` and `rest: Option<keep (Int -> Str needs ..E)>`, a call whose list needs nothing and whose `rest` needs `Db` fills `E` with `Db`. A function that the call gives back, of the type `keep (Int -> Str needs ..E)`, then needs `Db` where it is called.
- An alias may declare a rest, and a use writes what stands there: with `alias Handler<..X> = keep Str -> Bool | ..X`, the type `Handler<| refuse: Str>` is `keep Str -> Bool | refuse: Str`. A use that writes nothing has nothing there.
- The rest follows the value, and the exits follow the rest: `{T ..R | none}`. A block with no value and a rest writes `()` for the value: `{() ..R}`.
- The needs of a block type stand inside its braces, last: `{T | none needs Log}`, `{() needs Html}`. A `needs` after the closing brace is refused, since after a result type it would belong to the function.
- With `needs ..E` the function passed in must have no exits left. `spawn` is declared this way, so a spawned block handles its own exits.
- A private function writes none of this for a borrowed function argument. Its exits and effects pass through, and the compiler works them out. They belong to the caller and do not count against the exits the function writes: one that writes `| bad: SendurelError` with no `| ..` may still call a function it was passed.
- A public function writes the rest of a borrowed function argument too. A parameter with no `..R` takes only what its type names.
- A block that takes an exit may not be given to a parameter whose type names neither that exit nor a rest `..R`. In a private function the rest is followed through the body instead, unless the parameter is called under a `handle` that keeps `resume`: what the block does then belongs to the kept continuation, so the parameter and the `Resume` type spell it.
- A local function lets the effects of a borrowed function argument through in the same way. It does not let its exits through: the parameter's type names them.

```
fn park<..R>(body:
    unique keep () -> Int ..R needs Ask)
    : Resume<Int, Int ..R needs Ask> =
  handle body()
    .ask() => resume
    done(_) => bug("no ask")
// without ..R, park { risky() } is
// an error: risky can leave by odd
```

- A public function that calls such a parameter writes `..R` after its result too, or it is a compile error. One that ends the exits, as `retry` does with `orelse`, writes `needs ..R` there, since the effects still reach its caller.
- At a call, `R` is what the argument does beyond what the parameter's type names. What the type names is the callee's: it handles it, or its own signature shows it. With `..R` after the result, the rest leaves through the call.
- The callee cannot see inside the rest. `orelse` on a call of the parameter handles the rest too. An `on` clause for an exit the parameter's type does not name is a compile error: name it in the type.

```
pub fn toOption<T, ..R>(
    body: {T ..R | none})
    : Option<T> ..R

toOption { find(id) }
// find: | none | fail: DbError
// none: toOption handles it
// fail is R: it leaves the call
```

```
fn firstOr<T>(d: T, body: {T}): T =
  body()
    on none => d    // error
// {T} names no none
```

```
pub fn each<T, ..R>(xs: List<T>,
    f: T -> () ..R): () ..R

pub fn retry<T, ..R>(times: Int,
    body: {T ..R}): T needs ..R
```

```
fn spawn<..E>(s: &Scope,
              body: keep {() needs ..E})
    needs Async, ..E

fn traced<A, B, ..R>(f: keep A -> B ..R)
    : (keep A -> B ..R needs Log)
```

**The order of calls is part of a function's promise.** A lambda may change a `var`, so the order shows. `map`, `filter`, `count` and `flatMap` call their function once for each element, front to back. `all` and `any` stop at the first element that decides. In a chain, only [which bug ends it](14-bugs-and-assertions.md) may differ.

**A pack of types** stands for the whole list of a function's parameter types. With it a wrapper covers a function of any number of arguments.

```
fn traced<T, ..P, ..R>(
    f: keep (..P) -> T ..R)
    : (keep (..P) -> T ..R needs Log) =
  (..args) =>
    info("call")
    f(..args)
```

- A pack is declared like a rest variable, with any name. Its use tells them apart: a variable that stands in a parameter list, `(..P)`, is a pack, as a variable after `needs` is effects only.
- A variable has one kind. One used both as a pack and as a rest is a compile error.
- At a call, the pack holds the types of the parameters of the function that is given. A lambda given there writes its parameters' types: `traced((a: Int) => a + 1)`.
- A pack is only passed on. Its value can be spread into a call, and nothing else: it cannot be walked, counted or taken apart.
- So `zip` stays at two lists.

**A trailing `|` or `needs` belongs to the nearest function type.** In `fn f(): keep A -> B | bad`, `bad` is an exit of the function that is returned, not of `f`. The same holds for `needs` and for a rest variable `..R`. By convention a function type that has exits or effects is wrapped whole in parentheses when it is a result, as above, so nobody has to remember the rule. Parentheses around the arrow alone give the exit to the outer function: `fn f(): (keep A -> B) | bad`.

`..` also writes a range, the rest of a pattern, a rest parameter with its spread, and delegation with `..inner`. The places do not overlap: outside index brackets a range always has a value on both sides, so `..flags` in a call is a spread; a rest variable and a pack appear only in a type. A range is never a type argument, so `Lazy<T ..R>` has one reading.

**A kept function may not capture a resource.** The owner holds the resource with `use` and lends it. A borrowed function may use one, as a lend.
