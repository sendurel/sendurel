# Blocks and control flow

Most constructs are expressions, and a loop is a statement. Built-in constructs take an indented block. A block in braces is a value: suspended code handed to a function.

**Blocks and bindings**

```
fn area(w: Int, h: Int): Int =
  let a = w * h
  info("area {a}")
  a

walk(l); yield(x); walk(r)
```

- Indentation delimits a block. Its last expression is its value.
- A semicolon separates statements written on one line.
- `let` binds a value, `var` a local that can change, and `use` a resource.
- A `let` whose pattern might not match needs an `orelse` that leaves the block.

```
let (x, y) = point
let Num(n) = token orelse return bad()
```

The `orelse` of a `let` runs when the binding cannot be made, for either reason: the expression took an exit, or the pattern did not match. An `on` clause before it handles one exit apart from the rest.

```
let Num(n) = next(tokens)
  on end => return done()
  orelse return bad("not a number")
```

Without the `on`, one `orelse` would also answer an exit that was not expected. Name the exits that matter.

An `orelse` on a line of its own below the `let` belongs to the `let`, also when the value stands on the line of the `=`. It is the same as on one line.

Every `on` and `orelse` line belongs to the call. The body of an `on` clause runs outside the call, so an exit it takes is not caught by an `orelse` below it.

When an `on` clause gives a value, that value is matched against the pattern like any other. If it does not match, the `orelse` runs.

```
let Num(n) = next(tokens)
  on end => Num(0)   // matches
  orelse return bad("not a number")
```

A block whose last line is a binding gives unit.

**Local functions.** `fn` inside a block declares a function of that block. The block sees it from its line on. The functions of one block see each other in any order, as the functions of a module do, so two of them may call each other.

```
fn isEven(n: Int): Bool =
  fn ev(k: Int): Bool =
    if k == 0 then true
    else od(k - 1)
  fn od(k: Int): Bool =
    if k == 0 then false
    else ev(k - 1)
  ev(n)
```

A local function sees the values bound above its line. A call that could reach a local function before its line has run is a compile error.

A call of a local function may name its arguments and leave out those with a default, as a call of any function. A default sees the values the function sees.

A local function may have type variables. Each use gives them their types, as a use of a function of a module does.

```
fn labels(): List<Str> =
  fn tag<T>(x: T): Str needs Show<T> =
    "<{x}>"
  [1, 2].map(tag) + [tag("end")]
```

- It writes the givens that it needs for them, as `needs Show<T>` here. They are not worked out from its body. Its effects and exits are, as for every local function.
- A type variable with the name of one of the function around it is another variable, and hides that one.

**A value is never dropped silently.** A call that gives a value other than unit cannot stand alone as a statement. This catches `xs.push(x)` written where `xs .= push(x)` was meant. Any other value is not dropped either: a comparison alone on a line is a compile error, and so is a value on the last line of a block that gives none, as a loop body. A value that really is not wanted is dropped on purpose:

```
let _ = queue.pop()
```

After `let _ =` no value is used. So a clause of `on` or `orelse` that handles an exit of the call may be a statement. This is the form for a call made only for its exit:

```
var said = ""
let _ = parse(text) on bad(e) =>
  said = e.message
```

A binding with a name uses the value, and each of its clauses gives one.

A function whose result is often not wanted is marked `@discardable`. A call to it may stand alone. It may also be the last line of a block that must give no value: the value is dropped.

```
@discardable
pub fn expectBug<T>(body: {T}): Bug

expectBug { big + 1 }          // fine
let b = expectBug { big + 1 }  // also fine

codata Counter =
  @discardable
  .next(): Int
```

- The mark goes on a function or on an operation of an interface.
- It is for a function that is called for what it does, and whose result is extra. The strict rule stays the default.
- The exception does not show at the call. Use the mark sparingly.

**Conditions**

```
let size = if n > 100 then Big else Small

if n < 0 then
  info("negative")
else if n == 0 then
  info("zero")
else
  info("positive")
```

An `if` with no `else` has the unit type.

`else` belongs to `if` and to nothing else. The exits of a call are handled with `orelse`, so the two never meet:

```
// the other branch of the if
if a then c = g(c) else return

// the exits of g
if a then c = g(c) orelse return
```

**Match**

```
match shape
  Circle(r) if r > 10 => "big circle"
  Circle(_)           => "circle"
  Rect(w, h)          => "rect {w} by {h}"
```

A `match` must cover every case. A missing case is a compile error that names it. The patterns are described under Patterns.

**Loops**

```
for x in xs
  print(x)

for (key, value) in settings
  apply(key, value)

for i in 0..n
  step(i)

while nextJob(queue) is Some(job)
  run(job)

loop
  let job = queue.pop() orelse break
  run(job)
```

- `for` works on anything that yields: a collection, a range, or a function that calls `yield`.
- `loop` repeats its body until a `break`, a `return` or an `exit` leaves it. It has no condition, and the compiler knows that control never falls out of its end.
- `break` leaves the innermost loop, and `continue` starts its next round. Both are expressions that do not return, like `return` and `exit`, so they can follow `orelse`: `let op = ops.get(tok) orelse break`. A lambda or a block in the body of a loop may leave the loop too. With no loop around them, or with one only around the local function or the object they stand in, they are a compile error.
- A loop is a statement. To build a collection, use `map` and `filter`, or collect what a block yields, as shown below.

**Position, steps and direction** are library functions. They add no syntax.

```
for (i, x) in xs.indexed
  print("{i}: {x}")

for i in (0..n).by(2)       // 0, 2, 4, ...
  step(i)

for i in (0..n).reverse     // n-1 down to 0
  step(i)
```

- `indexed` pairs each item with its position, counted from zero.
- `by` takes a positive step. Zero or a negative step is a `bug`, and a compile error when the step is a constant, as for a [parameter with a condition](06-data-and-codata.md).
- `reverse` gives the same values in the opposite order. There is no `by(-1)`.
- The two combine, and the order matters. Each one works on the values the one before it produced.
- A range whose end is below its start is empty. It never counts down on its own, which avoids a loop that silently runs the wrong way.

```
(0..10).reverse.by(2)   // 9, 7, 5, 3, 1
(0..10).by(2).reverse   // 8, 6, 4, 2, 0
(1..=n).reverse.by(2)   // n, n-2, n-4, ...
```

**Collecting.** `toList`, `toMap` and `toSet` gather what a block yields. A pipeline can end in `.toMap` or `.toSet` as well. This is how comprehensions are written.

```
let evens = toList {
  for x in xs
    if x % 2 == 0 then yield(x * x)
}

let squares = toMap {
  for x in xs
    yield((x, x * x))
}

let seen = toSet { walk(tree) }

let byId = users.map(u => (u.id, u)).toMap
```

- `toMap` takes yielded pairs of a key and a value.
- Nested loops and conditions inside the block cover everything a comprehension can express.

**Local exits** replace labeled breaks. Any block can take a named exit, and an `on` after the block handles it. The exit can carry a value.

```
for row in grid
  for cell in row
    if cell == target then exit found(cell)
on found(c) => mark(c)
```

`return` and `exit` leave the function, as described under Functions and exits.

**A tail call is written with `become`.** `become f(x)` replaces the current call with the call to `f`, so the stack does not grow.

```
fn run(s: State): Value | stuck: Str =
  if s is Ret(v, []) then v
  else become run(step(s))
```

- It is a compile error when something must still happen after the call: a `use` or a `defer` that is pending, a `with` installed in this function, or an `on` or `orelse` on the call.
- The exits of the function called must be exits of the current function, and the result types must agree.
- `become` stands only in the body of a named function, a local one included. In a block or a lambda it is a compile error, because the function that called the block may still have work pending. Write `return f(x)` there.

```
retry(3) { become run(s) }  // error
```

- A clause of a `handle` in the body of a named function may end with `become`. The clause, the `handle` and the function end, and the call takes their place. The block that the `handle` ran is left, and its cleanups run first, unless the clause gave `resume` away.

```
fn serve(job: Job): Int =
  handle work(job)
    .next(j) => become serve(j)
    .park(j) => become later(j, resume)
```

- It is a compile error in a clause that calls `resume`: the block may still come back to this handler. Give `resume` to the call, or write `return`.

```
.next(j) =>
  let v = resume(())
  become serve(v)          // error
```

- An in-out parameter of the current function may be lent on: `become f(!x)`. A `var` of the current function may not, because it ends with the call that `become` replaces.
- A `for` around it is left first. A generator the loop reads ends, with its `defer` blocks, before the call. The arguments are read where `become` stands, so before those blocks run. An in-out parameter that is lent on shows the callee what they wrote.
- A borrow follows the same rule. `become f(&c)` is a compile error when `c` is a local or a `var` of the current function, because `c` ends with the frame. A borrow the function was given may be passed on. A local is every name the body binds: by a pattern, a `var` or a `use`, anywhere in the body, also inside a lambda. A local that shadows a parameter is a local.
- A plain call in tail position stays an ordinary call. The compiler may turn it into a jump, and promises nothing.
- In a trace, the frame that used `become` is replaced by the one it called.
- Use `loop` for a loop inside one function, and `become` for a state machine spread over several functions.

Every call is not a tail call by default for two reasons. A `defer` added later would silently turn a loop into stack growth, and here it is an error at that line. And traces keep their frames everywhere else.

**Built in or library**

| Kind | Constructs | Block form |
| --- | --- | --- |
| Built in | `if`, `match`, `for`, `while`, `loop`, `handle`, `par`, `race`, `select`, `either`, `scope`, `supervise` | Indented |
| Built in | `comptime` | Braces |
| Built in | `defer` | Either |
| Library functions | `retry`, `timeout`, `shield`, `background`, `lazy`, `capture`, `span`, `step`, `measure` | Braces |

In `par` and `race`, each line of the block is a branch. In `par`, a line of the form `name = expression` binds the branch's result once all branches finish. In `select`, each line is an arm, `operation => body`. Concurrency has it.

The library functions are ordinary code. Anyone can write another one, as Domain-specific languages shows.
