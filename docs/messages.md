# Confusing messages, explained

Some messages of the checker are right and still hard to follow, because the rule behind them is new to most readers. This page takes them one by one. Each entry has the message, the reason for it, a program that gets it, and the repair.

A message ends in its code, as `[U01]`, and the entry has the code as its heading.

| Code | In short |
| --- | --- |
| [U01](#u01) | Used after it moved |
| [U02](#u02) | A borrow is moved, stored or returned |
| [U03](#u03) | Moved inside a loop |
| [U04](#u04) | Moved inside a lambda |
| [U05](#u05) | A borrow is captured by something that is kept |
| [U06](#u06) | The type must be marked `unique` |
| [U08](#u08) | A resource bound with `let` |
| [U09](#u09) | An exit drops a resource |
| [U10](#u10) | One value given twice to one call |
| [U11](#u11) | A type variable takes a plain type |
| [U16](#u16) | A clause keeps `resume`, and the block is borrowed |
| [U18](#u18) | A branch of `par` changes a variable |
| [U20](#u20) | An `@inplace` variable would be copied |
| [U22](#u22) | A function gives back a borrow of its own value |
| [X01](#x01) | An exit the signature does not list |
| [X03](#x03) | One exit name with two types |
| [X04](#x04) | One clause for two types |
| [X05](#x05) | `orelse` with nothing to handle |
| [X06](#x06) | `on` for an exit that cannot happen |
| [X07](#x07) | An exit reaches `main` |
| [X09](#x09) | An exit leaves cleanup code |
| [X11](#x11) | A kept function does more than its type says |
| [X16](#x16) | An exit with no type carries a value |
| [W06](#w06) | One `orelse` for two calls |
| [X02](#x02) | An effect the signature does not list |
| [X08](#x08) | No provider |
| [X10](#x10) | A clause does more than its operation says |
| [X12](#x12) | A provider the block does not know of |
| [X13](#x13) | Two types of one effect |
| [X18](#x18) | A provider with state waits |
| [X21](#x21) | A handler in another task |
| [R41](#r41) | An operation with an in-out parameter |
| [B01](#b01) | An `Int` where a `Float` is expected |
| [B05](#b05) | No given is known |

## Reading a message

- **The position is where the rule breaks,** which may be some lines after the cause. For a value that moved, the message also names the line of the move.
- **A line under a message that starts with two spaces belongs to it.** For an exit or an effect, these lines name the calls that lead to it, from the outside in. For a mistake that has two places, the line has the other one, as `first declared here  app.sndl:1:6`.
- **"Did you mean" is a guess.** The message names something that is known and written almost the same. Check that it is what you want.
- **One mistake can give two messages.** A clause that names the wrong exit gives one for the clause and one for the exit that still leaves. Repair one, and check again.

For example, a misspelt `print` gets this one:

> no function `pritn` is known here: did you mean `print`? [B03]

A line number in a message below counts from the first line of the program above it.

## Unique values and borrows

A plain value, as an `Int` or a `List<Int>`, can be used any number of times. A *unique* value has one owner. An object that changes its own state is one, and so are an array and a file.

There are two ways to give a unique value to a function:

- `take(c)` moves it. The function owns it now, and the caller cannot use it again.
- `peek(&c)` lends it for the call. The caller still has it afterwards.

The parameter's type says which: `Counter` takes the value over, `&Counter` borrows it. Most messages here come from a move where a loan was meant.

The examples use these declarations:

```
unique codata Counter =
  @discardable
  .next(): Int

fn counter(start: Int): Counter =
  var n = start
  .next() =>
    n += 1
    n

fn take(c: Counter): Int = c.next()
fn peek(c: &Counter): Int = c.next()
fn both(a: &Counter, b: &Counter): Int =
  a.next() + b.next()
```

[State and borrowing](spec/22-state-and-borrowing.md) has the rules.

### U01

> `c` is used after it moved into the call of `take` (line 3) [U01]

The message names the line where the value was given away.

```
fn main() =
  let c = counter(0)
  let n = take(c)
  print("{n} {c.next()}")
```

`take` owns `c` from line 3 on. Lend the value where the function only needs to use it:

```
fn main() =
  let c = counter(0)
  let n = peek(&c)
  print("{n} {c.next()}")
```

**A `var` moves too.** A function that is kept takes the variables it changes with it. Here `twice` keeps its block:

```
fn main() =
  var runs = 0
  let n = twice { runs += 1; runs }
  print("{n} {runs}")
```

> `runs` moved into the kept block of `twice`, and is used after (line 3) [U01]

State that both sides need goes into a `Shared`:

```
fn main() =
  let runs = Shared(0)
  let n = twice {
    runs.update(k => k + 1)
    runs.value
  }
  print("{n} {runs.value}")
```

Here `twice` is declared as `fn twice(f: unique keep {Int}): Int`. The word `keep` in the parameter's type is what makes the block a kept one. A block for a parameter without `keep` may change a `var` of the function around it.

### U02

> `c` is a borrow, and a borrow cannot be moved, stored or returned: it moves into the call of `take` here [U02]

A borrow can be lent on to another call, and nothing else. The element of a `for` over a list of unique values is a borrow, though nothing on the line says so.

```
fn sum(cs: &List<Counter>): Int =
  var t = 0
  for c in cs
    t += take(c)
  t

fn main() = print("{sum(&[counter(0)])}")
```

Lend it on:

```
fn sum(cs: &List<Counter>): Int =
  var t = 0
  for c in cs
    t += peek(&c)
  t

fn main() = print("{sum(&[counter(0)])}")
```

If the function must own the value, it takes `cs: List<Counter>` and removes the items, as with `pop`.

A borrow may have a name, as `let d = &c`, and the name is lent on in the same way. It is not moved, stored or returned either.

An index lends its item, since the list, the array or the map keeps it. So an item that is not plain does not go into a call that takes it over:

```
fn use(c: Counter): Int = c.next()

fn first(cs: List<Counter>): Int =
  use(cs[0])

fn main() = print(first([counter(0)]))
```

Lend it, or name it in its place. The name is one for a borrow:

```
fn first(cs: List<Counter>): Int =
  let c = cs[0]
  c.next()

fn main() = print(first([counter(0)]))
```

To have the item itself, take it out with `pop`, or put another in its place: `let c = exchange(!cs[0], counter(9))`.

A pattern on a borrow takes no part out of it either. `match &o` gives the parts as borrows:

```
fn id(o: &Option<Conn>): Int =
  match &o
    Some(c) => c.id()
    None => 0
```

### U03

> `c` is moved inside a loop, and the next round would find it moved: move it after the loop, or make it a `var` that gets a new value [U03]

The first round gives the value away, so the second has none.

```
fn main() =
  let c = counter(0)
  for _ in 0..3
    print("{take(c)}")
```

Make the value inside the loop, or lend it with `peek(&c)`:

```
fn main() =
  for _ in 0..3
    let c = counter(0)
    print("{take(c)}")
```

### U04

> `c` moves into the call of `take` inside a borrowed block, which may run more than once: it may only lend a value of the function around it [U04]

This is U03 for a lambda. `map` runs its lambda once for each item, so the lambda may lend `c` and not give it away.

```
fn main() =
  let c = counter(0)
  let xs = [1, 2].map(n => n + take(c))
  print("{xs}")
```

Lend it:

```
fn main() =
  let c = counter(0)
  let xs = [1, 2].map(n => n + peek(&c))
  print("{xs}")
```

U04 also refuses a move in the guard of an arm, as `Some(c) if take(c) > 3 => 1`. When the guard is false, the arms below still match the value.

### U05

> `c` is a borrow, and a borrow cannot be captured by a kept function, here a kept function [U05]

A borrow ends with the call. A function that is returned or stored lives longer, so it cannot hold one.

```
fn later(c: &Counter)
    : unique keep () -> Int =
  () => c.next()

fn main() =
  let f = later(&counter(0))
  print("{f()}")
```

Take the value over, so the function that is returned owns it:

```
fn later(c: Counter)
    : unique keep () -> Int =
  () => c.next()

fn main() =
  let f = later(counter(0))
  print("{f()}")
```

An in-out parameter, as `xs: !List<Int>`, is a borrow as well, and gets the same message.

### U06

> a kept function captures the `var` `n`, so its type `keep () -> Int` must be marked `unique` [U06]

A function that changes a variable of its own is not the same after each call. So it has one owner, and its type says that.

```
fn ticker(): keep () -> Int =
  var n = 0
  () =>
    n += 1
    n

fn main() = print("{ticker()()}")
```

Add the word:

```
fn ticker(): unique keep () -> Int =
  var n = 0
  () =>
    n += 1
    n
```

For an object the word goes to the declaration of its type, `unique codata Ticks`. The message then begins with "the object captures".

If the type is not yours, as the parameter of a library, keep the state in a `Shared`. A function that captures a `Shared` is plain.

### U08

> a resource value bound with `let` is not owned by any of the places a resource may go: bind it with `use`, return it, or pass it to a parameter that takes it over [U08]

A resource must be closed, and `let` promises nothing about that.

```
fn main() =
  let d = door()
  d.enter(1) orelse print("shut")
```

`use` closes it at the end of the block:

```
fn main() =
  use d = door()
  d.enter(1) orelse print("shut")
```

The examples of U08 and U09 use a small resource:

```
resource codata Door =
  .enter(n: Int) | shut
  .close()

fn door(): Door =
  .enter(n) => if n > 1 then exit shut
  .close() => print("closed")
```

### U09

> the exit `shut` of `enter` may leave here and drop the resource `d`: bind it with `use`, which closes it on every way out, or move it on before [U09]

The function closes the resource on its last line. An exit on the way skips that line.

```
fn visit(d: Door, n: Int) | shut =
  d.enter(n)
  d.close()
```

`use d = d` takes the parameter into a `use`, which closes it on every way out:

```
fn visit(d: Door, n: Int) | shut =
  use d = d
  d.enter(n)
```

Or leave the closing to the caller, and borrow:

```
fn visit(d: &Door, n: Int) | shut =
  d.enter(n)

fn main() =
  use d = door()
  visit(&d, 2) orelse print("shut")
```

U09 also says "is dropped at the end of" when no line closes the resource at all. It says "nothing closes" where a part of a value is taken, and another part that is a resource stays behind, as in `Two(a, _) => a.close()`.

A resource with no name has nothing that closes it, unless it moves on at once. To call it, or to lend it, give it a name with `use`:

```
door().enter(1)      // error
use d = door()
d.enter(1)           // ok
```

A pattern on a value takes its resources out, also when the value has a name of a `use`. An arm that only reads gives:

> the pattern takes the resource `c` out of `conn`, and it is dropped at the end of its block: match `&conn` to only read it, or close it, return it or pass it on [U09]

```
use conn = find(a)
match conn
  Some(c) => print(c.id())   // error
  None => ()
```

Write `match &conn`. The `use` then closes the value at the end of its block.

### U10

> this function uses `xs`, which is passed in-out to `grow` in the same call: it may not use it meanwhile [U10]

A call that changes a value must be the only one to use it while it runs. Here the lambda reads `xs` while `grow` changes it.

```
fn main() =
  var xs = [1, 2, 3]
  grow(!xs, n => n + xs.size)
  print("{xs}")

fn grow(xs: !List<Int>, f: Int -> Int) =
  xs = xs.map(f)
```

Read what you need before the call:

```
fn main() =
  var xs = [1, 2, 3]
  let size = xs.size
  grow(!xs, n => n + size)
  print("{xs}")
```

**A record and a part of it** count as one value:

```
fn main() =
  var s = State([1, 2], 0)
  addAll(!s, &s.items)
  print("{s.sum}")

data State = (items: List<Int>, sum: Int)

fn addAll(s: !State, xs: &List<Int>) =
  for x in xs
    s.sum += x
```

> `s` is passed in-out to `addAll`, and may not be lent to it as well [U10]

Two different fields do not overlap. Pass only the field that changes:

```
fn main() =
  var s = State([1, 2], 0)
  addAll(!s.sum, &s.items)
  print("{s.sum}")

data State = (items: List<Int>, sum: Int)

fn addAll(sum: !Int, xs: &List<Int>) =
  for x in xs
    sum += x
```

**Two loops over one list** may reach the same item, so this is refused too:

```
fn main() =
  let cs = [counter(0), counter(10)]
  for x in cs
    for y in cs
      print("{both(&x, &y)}")
```

> `x` and `y` may be one value, since both reach `cs`, and this call of `both` is given both: a value is lent once in one call [U10]

### U11

> `same` takes a plain type for `T`, and `Counter` is unique: a type variable stands for a plain type unless it is marked `unique` [U11]

A function over `T` may copy a `T`, unless it says that it does not. The type of the argument is fine. It is the function that has to change.

```
fn main() =
  let c = same(counter(0))
  print("{c.next()}")

fn same<T>(x: T): T = x
```

Mark the variable. The body is then checked not to copy:

```
fn main() =
  let c = same(counter(0))
  print("{c.next()}")

fn same<unique T>(x: T): T = x
```

### U16

> `body` is a borrow, and a clause keeps `resume`, so the block can go on after `body` is gone: let the block own what it uses, as one that a function takes as a `unique keep` parameter does [U16]

A clause that uses `resume` as a value, and does not call it, stores the rest of the block. That rest can run after the function has returned. The block came in as a borrow, which ends when the function returns.

```
fn begin(body: {() needs Give}): Step =
  handle body()
    .give(x) => More(x, resume)
    done => End
```

Take the block over:

```
fn begin(
    body: unique keep {() needs Give})
    : Step =
  handle body()
    .give(x) => More(x, resume)
    done => End
```

The examples of U16 use these types:

```
effect Give =
  .give(x: Int)

data Step =
  | More(x: Int, k: Resume<(), () needs Give>)
  | End
```

**A variable of the function** would be gone in the same way:

```
fn begin(): Step =
  var n = 7
  handle give(n)
    .give(x) => More(x, resume)
    done => End
```

> `n` is a `var` of the function around, and a clause keeps `resume`, so the block can go on after `n` is gone: let the block own what it uses, as one that a function takes as a `unique keep` parameter does [U16]

Make it a `var` of the block itself. Or keep it in a `Shared`, or in a `let` when it does not change:

```
fn begin(): Step =
  let n = Shared(7)
  handle give(n.value)
    .give(x) => More(x, resume)
    done => End
```

[Saved continuations](spec/19-saved-continuations.md) has the rules.

### U18

> `n` is from outside a branch of `par`, and the branch changes it: branches run at the same time, so a branch only reads what is outside. Let the branch give a value, as `a = f()`, and change `n` after it, or keep the state in a `Shared` [U18]

The branches of a `par` run at the same time, so two of them may not change one variable.

```
fn main() =
  var n = 0
  par
    n += work(1)
    n += work(2)
  print("{n}")

fn work(x: Int): Int = x * 10
```

Let each branch give a value, and put them together afterwards:

```
fn main() =
  par
    a = work(1)
    b = work(2)
  print("{a + b}")

fn work(x: Int): Int = x * 10
```

### U20

> `xs` is marked `@inplace`, and is used after its value went into `before` (line 3): two would hold the value, so a change would copy it [U20]

`@inplace` asks the checker to refuse any line that would copy the value. A second name is such a line, when the first one changes while the second is still used.

```
fn main() =
  @inplace var xs = [1, 2]
  let before = xs
  xs = xs + [3]
  print("{before} {xs}")
```

Take what you need, and not the whole value:

```
fn main() =
  @inplace var xs = [1, 2]
  let before = xs.size
  xs = xs + [3]
  print("{before} {xs}")
```

If a copy is what you want, leave `@inplace` out. [Fast code with much state](fast-state.md) says where a copy matters.

### U22

> `fresh` gives back a borrow, and `c` belongs to this function, so it is gone when the caller gets it: give back a borrow of what a parameter lends, or the value itself [U22]

The result `&Counter` says that the caller gets a look at an object that lives somewhere else. `c` lives in the function, and ends with it.

```
unique codata Counter =
  .next(): Int

unique data Pair =
  (left: Counter, right: Counter)

fn counter(): Counter =
  var n = 0
  .next() =>
    n += 1
    n

fn fresh(p: &Pair): &Counter =
  let c = counter()
  c

fn main() =
  let p = Pair(counter(), counter())
  print("{fresh(&p).next()}")
```

Give the value itself, with the result `Counter`:

```
unique codata Counter =
  .next(): Int

fn counter(): Counter =
  var n = 0
  .next() =>
    n += 1
    n

fn fresh(): Counter =
  let c = counter()
  c

fn main() =
  print("{fresh().next()}")
```

A part of a parameter that is lent may be given back as a borrow: `fn leftOf(p: &Pair): &Counter = p.left`.

## Exits

An exit that a function does not handle leaves through its caller. Inside a module that is worked out. A public function, a kept function and `main` have a type that says it all, and most messages here say that the type and the body differ.

[Functions and exits](spec/12-functions-and-exits.md) has the rules.

### X01

> the exit `bad` of `parseInt` leaves `port`, whose public signature lists only `low` [X01]

`parseInt` can fail with `bad`. The function does not handle it and does not list it.

```
pub fn port(s: Str): Int | low =
  let n = parseInt(s)
  if n < 1024 then exit low
  n
```

Under the message stands where the exit comes from:

```
port calls parseInt
parseInt is declared with `| bad: ParseError`
```

Either the caller should know, and the signature lists it:

```
pub fn port(s: Str): Int
    | low
    | bad: ParseError =
  let n = parseInt(s)
  if n < 1024 then exit low
  n
```

Or it is handled here. This one turns it into an exit that is listed:

```
pub fn port(s: Str): Int | low =
  let n = parseInt(s)
    on bad(_) => exit low
  if n < 1024 then exit low
  n
```

**A private function** gets the same code only when it lists some exits and not all:

> `port` writes the exit `low` and no `| ..`, so it has no exit `bad` for `parseInt` [X01]

List none, and they are worked out. Or end the list with `| ..`, which means "and what else the body takes": `fn port(s: Str): Int | low | .. =`.

### X03

> `bad` has two types in load: `ParseError` of `parseInt` at app.sndl:2:11 and `Str` of `read` at app.sndl:3:7 [X03]

An exit is known by its name. Two calls that both leave by `bad`, with values of different types, cannot share it.

```
fn load(): Int =
  let a = parseInt("7")
  a + read()

fn main() = print("{load() orelse 0}")

fn read(): Int | bad: Str = exit bad("no")
```

Handle one of them, and give it the type of the other:

```
fn load(): Int | bad: Str =
  let a = parseInt("7")
    on bad(_) => exit bad("no number")
  a + read()
```

### X04

> `bad` is a `Str` from `read` and a `ParseError` from `parseInt` in one expression, so a clause that binds the value cannot handle both [X04]

As X03, for one `on` clause. The clause covers the whole expression, and two calls in it leave by `bad`. The name `e` would have two types.

```
fn main() =
  let n = parseInt(read())
    on bad(e) => 0
  print("{n}")

fn read(): Str | bad: Str = exit bad("no")
```

Put the calls on lines of their own:

```
fn main() =
  let s = read()
    on bad(e) => e
  let n = parseInt(s)
    on bad(e) => 0
  print("{n}")
```

A clause that does not use the value, `on bad(_) => 0`, may cover both.

### X05

> nothing to handle: the expression before `orelse` can take no exit, so it handles nothing: it is an `Option`, a value; `.get` takes the exit `none` [X05]

`orelse` handles an exit. An `Option` is a value, and reading it takes no exit.

```
fn main() =
  let boss: Option<Str> = None
  let name = boss orelse "nobody"
  print(name)
```

`.get` turns `None` into the exit `none`, and `orelse` handles that:

```
fn main() =
  let boss: Option<Str> = None
  let name = boss.get orelse "nobody"
  print(name)
```

The first form also gets a B01, "expected `Option<Str>`, found `Str`". It goes away with the same repair.

### X06

> `on empty`: the on clause names an exit the expression cannot take [X06]

The expression has no exit of that name. Most often the name is another one: `none` is "nothing at this place", and `empty` is "no item to give".

```
fn main() =
  let n = first([3])
    on empty => 0
  print("{n}")

fn first(xs: List<Int>): Int | none =
  xs.at(0)
```

This mistake gives a second message, X07, since the real exit is still not handled. It names the exit you want:

> main may not leave through `none` [X07]

```
fn main() =
  let n = first([3])
    on none => 0
  print("{n}")
```

**The exit of a function that is passed in** must stand in its type, or the body cannot handle it:

```
fn orZero(f: Str -> Int, s: Str): Int =
  f(s)
    on bad(_) => 0
```

> `on bad`: the on clause names an exit the expression cannot take; a function it was passed leaves through no exit its type does not name: name it in the type [X06]

```
fn orZero(
    f: Str -> Int | bad: ParseError,
    s: Str): Int =
  f(s)
    on bad(_) => 0
```

Without the exit in its type, whatever `f` leaves by goes past this function to its caller.

### X07

> main may not leave through `bad` [X07]

Nothing stands above `main` to handle an exit, so each one is handled before.

```
fn main() =
  let n = parseInt("x")
  print("{n}")
```

```
fn main() =
  let n = parseInt("x")
    on bad(e) =>
      print("not a number")
      return
  print("{n}")
```

The call that takes the exit may be deep in the program. The lines under the message name the way to it.

### X09

> the exit `full` can leave a `defer` block from `flush`: cleanup code has no exits [X09]

A `defer` runs while the function is already leaving, perhaps by another exit. It cannot leave a second time.

```
fn main() =
  let r = capture { save() }
  print("done")

fn save() | full =
  defer flush()
  print("saving")

fn flush() | full = exit full
```

When the caller has to know of a failure, the call belongs in the body:

```
fn main() =
  let r = capture { save() }
  print("done")

fn save() | full =
  print("saving")
  flush()

fn flush() | full = exit full
```

When it does not, handle it in place: `defer { flush() orelse print("lost") }`.

### X11

> the exit `bad` of `parseInt` can leave the function given for `run` of `Reader`, whose type does not name it [X11]

A function in a field, a list or a task is called later, by code that sees only its type. So the type must list every exit and effect. A lambda that is passed to a call, as in `map`, needs none of this.

```
data Reader =
  (name: Str, run: keep Str -> Int)

fn main() =
  let r = Reader("int", s => parseInt(s))
  print("{(r.run)("7")}")
```

Write the exit into the type. The caller then handles it:

```
data Reader =
  (name: Str,
   run: keep Str -> Int
     | bad: ParseError)

fn main() =
  let r = Reader("int", s => parseInt(s))
  print("{(r.run)("7") orelse 0}")
```

**In a list with no type** there is no place that says it:

```
fn main() =
  let fs = [(s: Str) => parseInt(s)]
  print("{fs.size}")
```

> the lambda can leave through `bad` of `parseInt`, and the list, the map or the tuple it stands in does not say it: write its type [X11]

Write the type of the list:

```
fn main() =
  let fs: List<keep Str -> Int
      | bad: ParseError> =
    [s => parseInt(s)]
  print("{fs.size}")
```

**A spawned block** has no caller that could take the exit. It handles each one itself:

> the exit `bad` of `parseInt` can leave a spawned block: a spawned block handles its own exits [X11]

### X16

> `total` declares `bad` with no type, so it carries no value, and a `ParseError` from a function passed at the call leaves by it: write `| bad: ParseError` [X16]

`| bad` declares an exit with no value. It is not short for "`bad`, with whatever type it has".

```
fn total(xs: List<Str>): Int | bad =
  xs.fold(0, (a, x) => a + parseInt(x))
```

Write the type:

```
fn total(xs: List<Str>): Int
    | bad: ParseError =
  xs.fold(0, (a, x) => a + parseInt(x))
```

### W06

> warning: this `orelse` takes `missing` of `find` and `bad` of `parseInt`: exits of different names from more than one call of the chain; handle each call apart [W06]

This is a warning, and the program builds. `orelse` covers the whole expression before it. The author may have thought of a bad number, and an item that is missing becomes 0 too.

```
fn main() =
  let n = parseInt(find(3)) orelse 0
  print("{n}")

fn find(id: Int): Str | missing =
  if id > 2 then exit missing else "7"
```

Handle each call on its own:

```
fn main() =
  let s = find(3)
    on missing => "0"
  let n = parseInt(s) orelse 0
  print("{n}")
```

## Effects and providers

An operation such as `now()` or `print(..)` belongs to an effect, and a *provider* answers it. `with` installs one for the lines below it. Some effects have a default provider, as `Clock` and `Console` do.

[Effects and providers](spec/17-effects-and-providers.md) has the rules. The examples use this effect:

```
effect Session =
  .user(): Str

fn fixed(name: Str): Session =
  .user() => name
```

### X02

> `isDue` needs `Clock`, and its public signature has no `needs` [X02]

As X01, for effects. That `Clock` has a default changes nothing here: a public signature says that the function reads the clock.

```
pub fn isDue(due: Instant): Bool =
  due < now()
```

```
pub fn isDue(due: Instant): Bool
    needs Clock =
  due < now()
```

### X08

> `main` provides no `Session`, which `greet` needs, and it has no default provider [X08]

Somewhere below `main` an operation is called, and no `with` on the way answers it.

```
fn main() = greet()

fn greet() = print("hello, {user()}")
```

The lines under the message lead to the operation:

```
main calls greet
greet calls user
user is an operation of `Session`
```

Install a provider above the call:

```
fn main() =
  with Session = fixed("Ann")
  greet()

fn fixed(name: Str): Session =
  .user() => name
```

In a test the message begins with "the test provides no", and the repair is the same.

### X10

> a clause of a given calls `now`, an operation of `Clock`, which the operation `show` does not declare [X10]

Who calls `show` sees only the interface, which lists no effect. So a given for it can use none. The same holds for an exit.

```
fn main() = print("{Stamp("a")}")

data Stamp = (name: Str)

given Show<Stamp> =
  .show(s) => "{s.name} {now()}"
```

Do the work before, and keep the result as data:

```
fn main() =
  print("{Stamp("a", now())}")

data Stamp = (name: Str, at: Instant)

given Show<Stamp> =
  .show(s) => "{s.name} {s.at}"
```

### X12

> the type of `body` does not name `Session`, so a `with` for it cannot cover a call of `body`: name the effect in the type, or call it outside [X12]

A function may not change what a block of its caller means, unless its signature says so.

```
fn as(name: Str, body: {}) =
  with Session = fixed(name)
    body()

fn main() = as("Ann") { print(user()) }
```

Name the effect in the block's type. The caller's block may then use it:

```
fn as(name: Str,
      body: {() needs Session}) =
  with Session = fixed(name)
    body()

fn main() = as("Ann") { print(user()) }
```

The first form also gets an X08 at `main`: the block asks for a `Session`, and nothing gives it one.

### X13

> gen would need `Yield<Int>` and `Yield<Str>`: an effect with a type argument is one effect in a scope [X13]

A `yield` goes to the nearest handler of `Yield`, whatever its type. So a function can yield one type only.

```
fn gen() =
  yield(1)
  yield("one")
```

Make one type of the two:

```
data Item = | Num(n: Int) | Word(s: Str)

fn gen() =
  yield(Num(1))
  yield(Word("one"))
```

### X18

> the clause `add` needs `Async` of `giveWay`, and its object captures the `var` `n`: a provider that keeps state may not wait in a clause. Keep the state in a `Shared`, or hand the work to a task over a channel [X18]

A provider that keeps a `var` runs each clause whole, with no other call in between. A clause that waits would let one in.

```
fn counting(): Lines =
  var n = 0
  .add(line) =>
    giveWay()
    n += 1
  .count() => n
```

A `Shared` is locked only while it changes, so the clause may wait before or after:

```
fn counting(): Lines =
  let n = Shared(0)
  .add(line) =>
    giveWay()
    n.update(k => k + 1)
  .count() => n.value
```

Between the wait and the change other calls may run. Read the value inside `update`, and not before the wait.

### X20

> `c` is not plain and is used after this, and `ask` of `Ask` is marked `@multishot`: the rest of the block may run more than once, and both runs would use the one value. Use it only before this, or make it after [X20]

A handler may resume a `@multishot` operation more than once, as `choose` of std/search does. What the block holds there and uses afterwards has to be plain.

```
effect Ask =
  @multishot .ask(): Int

fn two(): Int needs Ask =
  let c = counter(0)
  let n = ask()
  n + c.next()
```

Make the object after the operation:

```
fn two(): Int needs Ask =
  let n = ask()
  let c = counter(0)
  n + c.next()
```

An array has the same message, and so has a generator given to `pull`. A resource has it too when nothing uses it afterwards, since it must still be closed. X20 also refuses a `use` and a `defer` that are pending there.

### X21

> the handler of `Yield` is outside this task: an operation in a branch of `par` does not reach it [X21]

A handler can only answer code of its own task, and each branch of `par` is a task.

```
fn main() =
  let xs = toList {
    par
      a = yield(1)
      b = yield(2)
  }
  print("{xs}")
```

Let the branches work, and yield after them:

```
fn main() =
  let xs = toList {
    par
      a = work(1)
      b = work(2)
    yield(a)
    yield(b)
  }
```

A provider that `with` installs does reach the branches.

## Others

### R41

> `from` is an in-out parameter, and the operation `take` may not have one: a clause gets the value, and what it writes does not reach the caller. Give the new value back as the result [R41]

`!` works for a function, which gets the variable itself. A provider gets a value. The same holds for an observation of a `codata` type, and the message then says "observation".

```
effect Pool =
  .take(from: !List<Int>): Int
```

Give the new value back beside the result:

```
effect Pool =
  .take(from: List<Int>): (Int, List<Int>)
```

### B01

> expected `Float`, found `Int` [B01]

The message is short, and the surprise is where the `Int` comes from. The type on the left does not change how the right side is worked out: `xs.size` is an `Int`, so `/` divides whole numbers.

```
fn main() =
  let xs = [1, 2, 3]
  let half: Float = xs.size / 2
  print("{half}")
```

Turn the number into a `Float` first:

```
fn main() =
  let xs = [1, 2, 3]
  let half: Float = xs.size.toFloat / 2.0
  print("{half}")
```

### B05

> no given `Eq<Point>` is known [B05]

`==`, `<` and the like are functions of an interface, and a type of yours has none of them until you say so.

```
fn main() =
  let a = Point(1, 2)
  print("{a == Point(1, 2)}")

data Point = (x: Int, y: Int)
```

`derives` writes the given:

```
data Point = (x: Int, y: Int)
  derives Eq
```

`Eq` is for `==`, and `Ord` for `<` and for the keys of a `Map` or a `Set`. [Givens](spec/20-givens.md) has more.
