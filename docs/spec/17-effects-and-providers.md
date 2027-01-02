# Effects and providers

An effect is a codata interface that code can call without receiving it as a parameter. A provider is an ordinary codata value installed for a scope with `with`.

```
effect Clock =
  .now(): Instant

fn overdue(id: Id): Bool | fail: DbError =
  let due = query(id).due
  due < now()

with Clock = systemClock()
with Db    = postgres(conn)
overdue(42)

// test
with Clock = fixed(date("2026-01-01"))
with Db    = fakeDb(rows)
assert overdue(42)

fn fixed(t: Instant): Clock =
  .now() => t
```

The compiler infers that `overdue` needs `Clock` and `Db`. This is dependency injection with no container and no reflection, checked at compile time.

**Where a provider applies.** `with X = p` lasts from its line to the end of the enclosing block, as a `let` does. A second `with` for the same effect hides the first for the rest of the block.

A `with` line followed by an indented block covers only that block.

```
with Db = pool
report()

with Db = tx          // only the block
  save(order)
  audit(order.id)
report()              // pool again
```

**The block form gives a value.** A `with` line followed by an indented block installs the provider for that block, and gives the block's value.

```
let total =
  with Clock = fixed
    work()
```

The indented lines are always the block. A provider expression that needs more than one line goes in parentheses.

```
with Db = (db
    .readOnly)
  report()
```

**A function may give a block its provider, when the block's type names the effect.** A function that installs a provider and then runs a block it was handed gives that block its provider. This is how a builder hands its block new words. The type of the block names the effect, so the signature shows it.

A `with` or a `handle` around a call of a handed block, for an effect the block's type does not name, is a compile error. So a function never changes what a block means with nothing in its signature. A function that wants a provider for itself calls the block outside the `with`.

```
fn page(body: {() needs Html}) =
  with Html = collector()
    body()

page { text("hi") }

fn inTx(body: {}) =
  with Db = openTx()
    body()
// error: the type of body
// does not name Db
```

**A provider is passed like any argument.** A plain value is shared. A unique value moves, so its variable cannot be used after the `with` line.

```
let db = mock<Db>()
with Db = db.provider
approve(42)
assert db.count(.save(any)) == 1
```

- This works because a mock is a plain value: it keeps its log in a `Shared` cell.
- A fake that holds its state in a plain `var` is unique. It moves into the `with`, and the test can then look at it only through the effect.

**A provider that keeps state says so in its type.** The type is `unique Lines`, as the type of one that owns a resource is `resource Db`. `with` takes it over, and a use of its name after the `with` is a compile error. The rule holds through a parameter, a field and a result, since each of them writes the type.

```
fn counting(): unique Lines =
  var n = 0
  .add(line) => n += 1
  .count() => n

fn twice(p: unique Lines): Int =
  with Lines = p
  Lines.add("a")
  with Lines = p   // error: `p` has moved
  Lines.count()
```

- An object of an effect type that captures a `var` or a unique value, and whose type is the plain `Lines`, is a compile error that names the word.
- A provider with no state fits where `unique Lines` is expected. A `unique Lines` does not fit where `Lines` is expected.
- The word stands only where a type is written. `needs Lines` and `with Lines = p` name the effect alone.
- It is lent as any unique value is: a parameter `p: &unique Lines` takes it for the call, and `p.add("a")` calls an operation on it.
- A provider that owns a resource may keep state with no second word: `resource Db` moves into its `with` already.
- `unique` before a type variable that stands for an effect is allowed: `fn under<A>(a: unique A, ...)` takes either kind.
- A function generic in a provider, as `spy<E>(real: E)`, takes a plain one. A provider with state is installed with `with`, or keeps its state in a `Shared`.
- State and borrowing has the rules of a unique value.

**A provider may own a resource.** Its type is then `resource Db`, and the `with` closes it at the end of the lines it covers. Resources has the rules.

```
fn openDb(url: Str): resource Db =
  use c = connect(url)
  .find(id) => c.query(id)

with Db = openDb(url)
```

**Calling an operation.** An operation is called by its bare name. An effect is imported by name like a type, and importing it brings its operations, as importing a data type brings its cases. An operation is not imported alone.

```
import std/time { fixed }

fn isDue(due: Instant): Bool =
  due < now()

with Clock = fixed(noon)
assert isDue(morning)
```

- `Clock.now()` is the full form.
- The line `with Clock = ...` uses the name `Clock`. `Clock` is in core, so it needs no import. A file that installs a provider for an effect of another module imports the effect.
- An alias of an effect stands for it: after `alias IntGet = Get<Int>`, `with IntGet = p` installs a provider of `Get<Int>`.
- An effect may have only a rest of effects, as `effect Sim<..E>`. `with Sim = sim()` takes the rest from the provider, and `with Sim<Int needs Log> = p` writes it after the type arguments.
- A package does not export a function that only repeats an operation. `now` is the operation, and there is no second `now` beside it.
- Name an operation so that it reads well bare, as `now()`, `yield(x)` and `env("DB")` do, since an operation is called by its bare name.

**A provider for a type variable.** A function generic in an effect `A` installs one with `with A = a`. It needs `Effect<A>`, which says that `A` is an effect, and the block it calls names `A` in its type.

```
fn under<A, T>(a: A, body: {T needs A}): T
    needs Effect<A> =
  with A = a
  body()

under<Clock, Bool>(fixed(noon)) {
  isDue(morning)
}
```

- The provider is in force for the rest of the scope, for every use of the effect that `A` stands for, as with an effect written by name.
- A block that needs `A`, called where nothing installs `A`, is a compile error.
- A function that installs no provider writes `needs A`. A call of it then needs the effect that it gives `A`.
- An object keeps the provider of its place for `A` too: a clause that calls a function that needs `A` runs it under the `with A = a` around the object.

**Bare names that meet.** An operation is found as a function is, by its name and the type of its first argument.

- `Console.write` takes a `Str` and `Log.write` an `Entry`, so the two do not clash.
- A call with no arguments finds only what can be called with none. `entries()` does not find the `entries` of `Map`.
- When two still clash, the bare call is a compile error. It is written with its effect, as `Journal.entries()`.
- Core does not lose to an import. An imported operation does not hide one of core, and where both fit, the bare call is a compile error.

```
effect Journal =
  .entries(): List<Entry>
effect Audit =
  .entries(): List<Entry>

write("ready")      // Console.write
write(entry)        // Log.write
entries()           // error: two fit
Journal.entries()   // the full form
```

**After an import of the prefix only.** A plain `import std/os` brings in the prefix `os`. An operation is then written `os.args()`, and the same rules hold as for a bare call: where the operations of two effects of the module fit, it is a compile error, and the call is written with its effect.

```
import std/os

let a = os.args()
let b = os.Env.args()  // the full form
```

**A provider that needs another effect** gets it from where the object is made, not from where its operation is called.

```
fn database(): Invoices =
  .load(id) => one(sql"...")  // needs Db

with Db = postgres(conn)
with Invoices = database()   // uses that Db
report(42)
```

- A clause of an object runs in the scope where the object is made. Here `database()` is called on the `with` line, so it uses the `Db` above. Code inside `report` cannot swap it.
- So `database` needs `Db`, and every function that makes the object needs it too. This holds for any object, installed or not.
- A provider can therefore not call itself by accident.
- A function that the object keeps, given as `keep {T needs ..E}`, runs in that scope too.
- A block given to an operation runs in the scope of the call, where it is written. The clause that runs it changes nothing for it.

```
effect Span =
  .span<..E>(f: {Str needs ..E}): Str
      needs ..E

fn spans(): Span needs Log =
  .span(f) =>
    log("in")  // the Log around spans()
    f()

span { read(id) }
// asks the Invoices around this line
```

**The name of an effect, as a value, is the provider in scope.** A provider can then wrap the one around it.

```
fn field(key: Str, v: Str,
    body: {T needs Log}): T =
  let outer = Log
  with Log = tagged(outer, key, v)
  body()
```

`outer` is the provider in scope at the line that reads it. Reading it counts as using the effect, so the function needs `Log`. A call of an operation on a provider kept in a value needs nothing: the value answers it.

A provider that restricts the one around it, as a read-only `Fs`, writes out every clause and does not forward with `..inner`. [Objects](23-objects.md#reuse-without-inheritance) says why.

An operation may declare a given in a `needs` of its own, which the caller supplies from the types of its arguments. The operation `choose` of `Search` does: it takes any `Seq`.

```
effect Search =
  .choose<C, T>(options: C): T
      needs Seq<C => T>
  .fail(): Never
```

The `needs` of an operation holds givens only. An effect there is a compile error, and so is a type variable that stands for one: a provider that needs another effect gets it where the object is made. An operation that takes a block of any effects has a rest, `.run<..E>(f: {Int needs ..E}): Int needs ..E`.

**Declaring what a function needs.** Inside a module the compiler infers the effects. A public function states them in a `needs` clause at the end of its signature.

```
pub fn overdue(id: Id): Bool
    | fail: DbError
    needs Clock, Db

pub fn describe<T>(xs: List<T>): Str
    needs Show<T>
```

- The clause lists effects and givens alike. An effect is supplied by scope, with `with`. A given is supplied by type and cannot be installed with `with`.
- A public function with no `needs` clause has no effects, and the compiler checks that.
- A private function with no effect in its `needs` clause has its effects inferred, even when the clause lists givens. One that writes an effect writes all of them.

```
fn tag<T>(x: T): Str
    needs Show<T> =
  "{x} at {now()}"  // Clock inferred
```
- A need that is written and never used is allowed on a public function and a warning on a private one, as an exit is.
- An effect with a type argument is one effect in a scope: the nearest handler takes a `yield` of any type, and a type that does not fit is a compile error there. A function that would need both `Yield<Int>` and `Yield<Str>` is refused.
- The effects of a function passed as an argument are not listed. They pass through, as described under generic code below.
- A change to the clause is a change to the public signature.

**Generic code needs no effect annotations.** Function parameters are second-class: they can be called but not stored. Whatever `f` needs or exits through therefore belongs to the caller.

```
fn map<A, B>(xs: List<A>, f: A -> B)
    : List<B> =
  match xs
    []      => []
    x :: xs => f(x) :: map(xs, f)

let ns = map(lines, parse)  // exit: bad
```

A function that is stored has a `keep` type, which lists its effects and exits in full. Function values and blocks describes it.

**The composition root is checked.** `main` must provide every effect that has no default provider, and handle every exit below it, or the build fails. `main` itself has only its primary exit. Its shapes, and the providers an app is given, are described under Packages.

```
fn main() =
  let url = env("DB") orelse "local"
  use pool   = Postgres.pool(url)
  with Db    = pool
  with Log   = consoleLog()
  with Async = threadPool(8)
  serve(8080, routes)
```

`consoleLog()` of `std/log` is the provider for `Log` that writes to the console. `Console` is the core effect.

**An operation's argument can have a default.** The rule is the one of a function, in Calling functions: the default runs at the call, once for each call that leaves the argument out.

```
effect Process =
  .run(program: Str, ..args: Str,
       input: Bytes = b""): Output
      | io: IoError

let out = run("ls", "-l")
```

- A provider and a handler clause always get every argument. They never see whether the caller wrote it.
- The default is part of the effect's signature. A clause states none.
- A default may name an earlier parameter of the operation.
- A provider or a handler gets every argument, filled in. It cannot tell a default from a written value.

**An effect can have a default provider.** The module of an effect may declare the provider that is used when nobody installs one.

```
// in core, beside the effect
effect Trace = ...

given Trace = noTrace
```

- An effect has at most one default. It is declared in the effect's module.
- A default that differs by target is declared in the target files of that module, one in each. Builds and targets shows the form.
- `main` gets every default. A `with` replaces one for its block.
- An effect with no default must still be installed, or the build fails at `main` or at the test that needs it.
- `Clock` has a default, the system clock, as `Random` has its system-seeded generator. A test replaces it with `with Clock = fixed(t)`.
- A function that starts to need a new effect that has a default breaks no caller. API evolution relies on this.

A test replaces the default of `Random`, which is seeded by the system:

```
with Random = seeded(1)
  play()
```

**`given` has two uses.** `given Trace = noTrace` and `given Show<Int>` are different things.

- A given for an interface is found by type, in the whole program. `with` cannot replace it. Givens describes it.
- An effect with a default provider is still a need. A public function that uses `Clock` writes `needs Clock`, so a signature shows that it reads the clock.
- A default provider is a provider like any other. Scope decides which one a call sees, and `with` replaces it.
- What the two share is one meaning: a value the compiler supplies when the program names none.

**The entry point is generated.** `main` is not where a program starts. The compiler generates the entry point from the build parameters and that code calls `main`.

- The build parameters are the kind of app, debug or release, whether it is a test run, the operating system and the architecture.
- The entry point installs the default providers that fit those parameters. So a default may differ by them: `Console` for a console app and not for a service, `Trace` on in a debug build and off in a release build.
- The same parameters are in the lowered form as the value `build`, so code can test them.

```
// what the entry point of a console app,
// built for debug, amounts to
with Console = terminal()
with Trace   = ToConsole
main()
```

The example shows the idea, not the names of the providers.

An app replaces a default for the whole program by `with` in `main`, and in no other way. A library cannot replace one.

**One handler over a whole effect.** `answering(f)` makes a provider of an effect from one function over the calls. Each operation called on it makes a call as data, gives it to `f`, and answers with what `f` gives back. A library writes mocks, spies and a proxy that logs on it, for an effect it does not know.

```
fn logged<E>(inner: E): E
    needs Effect<E>, Log =
  answering { c =>
    info("call {c.text}")
    c.send(inner)
  }

with Db = logged(realDb())
report(42)
```

Core declares it, in `core.handler`:

```
@builtin
pub fn answering<E, ..N>(
    f: keep Call<E> -> Answer<E> needs ..N)
    : E needs Effect<E>, ..N
pub fn reply<E, T, ..X>(op: Op<E, T ..X>,
    value: T): Answer<E>
pub fn replyExit<E, T, ..X>(
    op: Op<E, T ..X>,
    e: Captured<Never ..X>): Answer<E>
pub fn send<E>(c: Call<E>, to: E): Answer<E>
    needs Effect<E>
pub fn pass<E>(c: Call<E>): Answer<E>
    needs E, Effect<E>
pub fn isOf<E, T, ..X>(c: Call<E>,
    op: Op<E, T ..X>): Bool
pub fn text<E>(c: Call<E>): Str
    needs Effect<E>
```

- `Call<E>` is a call of an operation of `E`, as data. `.find(42)` is one wherever a `Call` is expected, also after an operator.
- `Op<E, T ..X>` is an operation as a value: `Db.find`, the operation's full name with no arguments, where an `Op` is expected or as the first argument of a call. `T` is its result and `X` its exits.
- `reply(op, v)` is the answer "give `v`", and `replyExit(op, e)` the answer "take the exit `e`". The value and the exit are checked against the operation when the program is compiled. `reply(Db.find, "x")` is a compile error when `find` gives a `Doc`.
- `send(c, p)` hands a call to another provider and gives its answer, value or exit.
- `c.pass()` makes the call again where it stands, and gives its answer. In the function given to `answering` the call goes to what is around the place where the provider was made. In a clause of a `handle` it goes to what is around the `handle`.
- `c.isOf(op)` tells whether a call is of that operation. `c.text` writes it in the data form, as `.find(42)`.

```
let ok = reply(Db.find, draft)
let no = replyExit(Db.find,
    capture { exit missing })
```

**The answer is checked when it is taken.** An answer for another operation than the one called is a `bug` at the call: "the answer is for .save, and the call was .find". It is the one check that waits for the program to run.

**`Effect<E>` is a given the compiler writes for each effect.** A function generic in an effect needs it, as one generic in a type needs `Show<T>`. Nothing about the effect is looked up while the program runs. `mock<Int>()` is a compile error: `Int` is no effect.

**A call matches by its data form.** A `match` on a `Call<E>` has a case for each operation, written in the data form. It covers every operation, or ends in `_`.

```
match c
  .find(id) => "find {id}"
  .save(_)  => "save"
```

- A call compares with `==`, hashes and shows when its arguments do.
- In generic code, where `E` is a type variable, a `Call<E>` is passed, stored, compared by `isOf`, written by `text` and forwarded by `send`. Two of them are compared with `==` in a function that writes `needs Eq<Call<E>>`, and the same holds for `Hash` and `Show`.
- `Call<..R>` is a call of one of the effects of a rest. It is passed, stored, written by `text` and made again by `pass`, with the given `Effect<..R>`. Handlers and generators has the clause that makes one.

**What the function may do.**

- It answers with `reply` or `replyExit`, or forwards with `send` or `pass`.
- It has no exits of its own. An exit of the call is taken through `replyExit`. A `bug` in it is a bug at the call.
- It may need effects. They are needed where the provider is made: `logged` above needs `Log`.
- It keeps state in a `Shared` cell, as a mock keeps its log.
- The provider resumes the caller exactly once, when `f` gives its answer. A handler that may leave the block without resuming writes the clause `call(c: Call<E>)` in a `handle`, described under Handlers and generators. One that resumes many times writes a clause for each operation.

**An operation with type variables of its own has no `Op`.** `.choose<T>(options: List<T>): T` is instantiated afresh at each call, and no type travels at run time. So no stored answer can be checked against a call. Its calls are still `Call<E>` values: they are recorded, counted and forwarded by `send`.

**A block argument is kept in the call.** `send` hands the real block on. The text of a stored call writes it as `{...}`.

**`debugPrint` needs nothing.** It is a function of core for hunting a fault. It writes a value in its literal form to the error stream, with the file and the line of the call, and gives nothing. It needs no `Console`, so it works deep in a chain of calls and in a public function, with no change to a type. Every use is a warning, so none stays in finished code.

```
debugPrint(state)
```

Handlers, which decide what an operation does with the caller's continuation, are described under Handlers and generators.
