# Handlers and generators

A provider can be written as a handler, which sees the caller's continuation. Generators are the first example. Providers in general are described under Effects and providers.

**Generators** are an effect whose provider resumes the caller later.

```
effect Yield<pinned T> =
  .yield(x: T)

fn walk<T>(t: Tree<T>) =
  match t
    Leaf          => ()
    Node(l, x, r) =>
      walk(l); yield(x); walk(r)

for x in walk(tree)
  print(x)
```

A generator that also gives a value may stand under `for` only when its function is `@discardable`: the value is then dropped. Otherwise the `for` is a compile error. When the value is a collection that `for` could walk, the `for` is always a compile error, since it could mean either: `let xs = both()` sends the yields out, and `for x in xs` walks the collection.

A generator is control flow, not a value. Calling `walk(tree)` runs it, and each `yield` goes to the handler around the call. `for` supplies that handler for its `in` expression, and so do `toList`, `toMap` and `toSet` for their block. A lazy sequence that is a value, one that can be stored or passed where a `Seq` is wanted, is codata such as `Stream`.

A generator gives each value away. A unique value moves to the body of the `for`, which owns it.

```
fn frames(n: Int)
    needs Yield<Array<Int>> =
  for i in 0..n
    yield(Array<Int>(4, fill: i))

for frame in frames(3)
  total += frame[0]
```

A generator lends what it yields when its effect says so, `Yield<&T>`. The body of the `for`, or the clause of the handler, then gets a borrow, and the value stays where it is.

```
fn each(b: &Bag)
    needs Yield<&Counter> =
  for c in b.items
    yield(c)

for c in each(&b)
  print(c.next())
```

A borrow is not kept, so `toList { each(&b) }` is an error. `&` on a plain type passes the value, so a generator of `Yield<&Int>` counts as one of `Yield<Int>`.

An exit of the generator leaves at the `for` line, as an exit of a call in that place does. A `capture`, `on` or `orelse` around the `for` handles it.

```
for x in walk(tree)        // streams
  if x > 10 then break

toList { walk(tree) }.sum  // collects first
```

**Writing a handler** is the only place a continuation is visible, as `resume`.

```
fn toList<T>(body: {() needs Yield<T>})
    : List<T> =
  handle body()
    .yield(x) => x :: resume()
    done      => []
```

Reading `toList` line by line:

- `body: {() needs Yield<T>}` is a suspended block that returns nothing and calls `yield`. The caller writes `toList { walk(tree) }`. The public `toList` of core also writes `..R`, so the block may have other exits and needs.
- `handle body()` runs the block with the clauses below installed as its provider. Each operation has one clause. The value of the whole `handle` expression is whatever the clauses produce, here a `List<T>`.
- `.yield(x) =>` runs each time the block calls `yield(v)`, with `x` bound to `v`. The block is paused at that call.
- A clause of a generic effect takes the types that its block uses. The clauses around a block that needs `Yield<Str>` get a `Str` in `x`.
- `resume()` continues the paused block from its `yield` call. Its argument is what `yield` returns inside the block, which is nothing here. Its result is the handler's answer for the rest of the block.
- `done =>` runs when the block finishes. With nothing left, the answer is the empty list. Written `done(v)`, it binds the block's return value.

So `x :: resume()` means: this element, followed by the list of everything yielded after it. The handler stays installed while the block is resumed, which is why the next `yield` reaches the same clause.

```
toList { yield(1); yield(2) }

// first yield:   1 :: resume()
// second yield:  1 :: (2 :: resume())
// block ends:    1 :: (2 :: [])
// result:        [1, 2]
```

The general form:

```
handle <block>
  .<operation>(<params>) => <answer>
  done(<value>)          => <answer>
  on <exit>(<params>)    => <answer>
```

An `on` clause beside `done` handles an exit of the handled block.

- It handles the exits of the block only. An exit that leaves an operation clause passes it by, and goes to whatever is around the `handle`.
- `done` is the clause for the block's normal end, and an `on` clause is the same for a named exit.
- An exit of the block with no `on` clause passes on, as before.
- After a `resume`, the answer of an `on` clause is what that `resume` gives, as the answer of `done` is. So a clause that built `1 :: resume()` still puts its 1 in front of the answer.
- A way out of the block taken after a `resume` leaves through the clause that called `resume`, as a way out of a call passes through its caller. An exit of the block is an exit of the `resume` call, so an `on` or `orelse` there may handle it. A `return` or a `break` passes on: the rest of the clause does not run, and its cleanups do.

```
handle ev(b)
  .yield(y) =>
    yield(y)     // its err passes by
    resume()
  done => ()
  on err(e) => recover(e)  // of ev only
```

An operation clause may call `resume(value)` to continue the block, passing the operation's return value.

- A clause that never calls `resume` aborts the continuation and runs its cleanups.
- The handler stays installed while those cleanups run, because it covers the block and its cleanups. An operation in such a cleanup reaches the same clause. If the clause resumes it once, the cleanup goes on. If not, it is a `bug`, by the rule for cleanup code under Resources. A continuation that a clause gave away and that is dropped later has another rule, in Saved continuations.
- A clause runs in the handler's place, outside the handled block. A `bug` in a clause leaves by the handler, and an `expectBug` inside the block does not catch it. An operation of a provider runs at the call, so its `bug` appears there.
- A clause that calls `resume` more than once makes the handler multi-shot. The operation is then marked `@multishot`, as said under Resources. For another operation, a second `resume` on one way through the clause is a compile error, and so is one in a loop.
- A clause may be left out. The operation then goes to the next handler around, so the block still needs the effect: `main` or a test with no such handler is a compile error.
- When two effects have an operation of one name, a clause answers the one that the block uses.
- One clause answers an operation of a generic effect at one type. A block that performs `put` at `Str` and at `Int` is a compile error.

So a `yield` in the `defer` of a generator that a `for` left by `break` is a `bug`.

```
fn numbers() =
  defer { yield(0) }
  yield(1); yield(2)

for x in numbers()
  break   // the defer yields: a bug
```

**A clause that only passes its operation on is the same as no clause.** It calls the same operation with its own parameters, in their order, and resumes once with the answer. The compiler leaves such a clause out, so a call does not go through it, however many handlers of this kind stand around the block.

```
handle body()
  .ask(k) => resume(Ask.ask(k))
  .tell(t) =>
    Ask.tell(t)
    resume()
  .size() =>
    let n = Ask.size()
    resume(n)
```

- These three shapes are found, and no other. A clause that changes an argument or the answer, or does anything more, is a clause like any other.
- A handler whose clauses are all left out, and that has no `done` and no `on`, is its block.
- A `for` whose body only yields each value on is the same case. The compiler runs the generator in its place, and each `yield` goes straight to the handler around. So a generator that calls itself at each level of a tree yields in constant time.

```
fn walk(t: Tree) needs Yield<Int> =
  match t
    Leaf => ()
    Node(l, x, r) =>
      for y in walk(l)
        yield(y)        // as `walk(l)`
      yield(x)
      for y in walk(r)
        yield(y)
```

- An operation with an exit is the exception. An exit that leaves a clause goes on from the handler, and with no clause it would come to the call in the block. So the clause stays, each call goes through it, and the compiler gives a warning.

```
effect Db =
  .find(id: Int): Doc | missing

handle body()
  // a warning: this level stays
  .find(id) => resume(Db.find(id))
```

**The clause for a whole effect.** `call(c: Call<E>) =>` is the clause for each operation of the effect `E` that has no clause of its own in the `handle`. It has no dot. `c` is the call as data, as `answering` gets it.

```
effect Db =
  .find(id: Int): Doc | missing
  .save(d: Doc): Int

fn counted<T>(body: {T needs Db})
    : (T, Int) needs Db =
  var n = 0
  handle body()
    call(c: Call<Db>) =>
      n += 1
      resume(c.pass())
    done(v) => (v, n)
```

- `resume` takes an `Answer<E>`: `reply(op, v)`, `replyExit(op, e)`, or what `c.pass()` or `c.send(p)` gives. An exit in the answer is taken at the call in the block. An answer for another operation is a `bug` at the call.
- `c.pass()` makes the call again around the `handle`, and gives its answer. So the function needs `E`, as it would for a clause that calls the operation.
- The clause resumes at most once, or leaves the block by not resuming. A second `resume` is a compile error.
- An operation with a clause of its own goes to that clause. The clause `call` does not see it.
- The calls of another effect pass by.

```
handle body()
  .save(d) => resume(0)   // its own
  call(c: Call<Db>) =>    // `find`
    match c
      .find(1) =>
        resume(reply(Db.find, draft))
      _ => resume(c.pass())
```

- An operation that takes or gives a unique value cannot travel in a `Call`. When the clause would answer one, it is a compile error, and the operation gets a clause of its own.
- A `handle` has one clause `call`. Its effect is written by name, or is a rest, as below.

**The clause for a rest of effects.** `call(c: Call<..R>) =>` is the clause for each operation of each effect that the rest `..R` stands for. The function does not know these effects. It can show a call and pass it on.

```
fn traced<T, ..R>(body: {T needs ..R})
    : T needs ..R, Effect<..R>, Log =
  handle body()
    call(c: Call<..R>) =>
      info(c.text)
      resume(c.pass())
```

- The function writes `needs Effect<..R>`. It is a given, which the compiler makes at each call of the function, from the effects that the block given there needs.
- `c.text` gives the call in its data form. `c.pass()` makes the call again around the `handle` and gives an `Answer<..R>`, so the function needs `..R`.
- `resume` takes an `Answer<..R>`, which only `c.pass()` gives. `reply` and `replyExit` answer for one effect that is named.
- An answer is for a call of its own effect under the given `Effect<..R>` that it was made with. Given to a call of another effect, or to a call under another given, it is a `bug`. For another operation of the same effect it is a `bug` too, as for one effect.
- A call of a rest is not taken apart: `match` with the data form of a call, `c.isOf(op)` and `c.send(p)` are for a `Call` of one effect.
- An effect with a default provider is in the rest when the block uses it.
- A named effect may stand beside the rest: `call(c: Call<..R, Clock>)` also takes the calls of `Clock`.
- A clause for one operation beside the clause for a rest is a compile error.
- A function over a call of a rest writes the rest too, and the given where it reads the call.

```
fn shown<..R>(c: Call<..R>): Str
    needs Effect<..R> =
  "<{c.text}>"
```

- A type variable stands for one effect. A call of a rest given for the `E` of `f<E>(c: Call<E>)` is a compile error.
- An effect with an operation that takes or gives a unique value cannot fill the rest. It is a compile error at the call that fills it.
- The call and the continuation can be kept, as `(Call<..R>, Resume<Answer<..R>, T needs ..R>)`. A kept continuation runs without the `handle` it left, as every one does. A new `handle` around `k.resume(c.pass())` takes the calls that follow.

**`resume` is a borrowed function** inside its clause. A lambda that borrows may call it, any number of times.

```
.choose(xs) =>
  xs.flatMap(x => resume(x))
```

- A kept function may not capture `resume`. `resume` used as a value moves the continuation out of its clause, as a unique value that is used once. Saved continuations has the rules.
- A clause with `resume` inside a lambda is treated as resuming many times, so the handler is multi-shot.
- For an operation called in cleanup, "resumed exactly once" is then checked at run time.
