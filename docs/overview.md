# Sendurel: overview

Sendurel is an experimental programming language with its compiler, standard library and tool. This page says what it gives a programmer, which four mechanisms it is built on, and what the design costs.

## What you get

- **A signature that says everything.** A function returns, or leaves through a named, typed exit. There are no exceptions. A public function lists every exit and every effect it needs, so a caller sees how it can fail and what it touches. See Functions and exits.
- **Dependencies without wiring.** Code asks for a clock, a file system or a logger without receiving it as a parameter, and a scope provides it. A test puts another provider in its place with one line, and mocks are built in. See Effects and providers.
- **One mechanism where other languages have several.** Generators, async, dependency injection and search are all handlers, and a library can write a new one. See Handlers and generators.
- **Safety without a garbage collector.** Ordinary data is immutable and shared freely. A resource is closed on every way out of its scope. What two tasks may not share is a compile error, and no lifetime annotation is written. See Resources, and Concurrency.
- **Packages that do only what you allow.** A dependency may use an effect, such as files, only when the manifest of the program allows it. If an update starts to need another one, the build fails. See [Packages](toolchain/03-packages.md).
- **One tool and nothing else to install.** The compiler writes native code and links it itself, for seven targets from any of them. The same program tests, formats and fetches packages. See [Tooling](toolchain/02-tooling.md).

Sendurel leaves out exceptions, null, inheritance, implicit conversions, runtime reflection and syntax macros. Non-goals, below, has the reasons.

## Summary

Sendurel is a multi-paradigm language built on four mechanisms: data and codata, functions with several exits, effects with providers and handlers, and values that are used once when you ask for it.

The design started from Paul Downen's POPL 2027 paper [Above the Cut: Sequent Calculus as a High-Level Programming Language](https://pauldownen.com/publications/above-cut.pdf), which shows that a sequent-calculus core can sit under ordinary-looking source code.

**Goals**

- One construct per concept, so there is usually one obvious way to write something.
- No exceptions. Failures are typed, named exits that appear in signatures.
- Async, generators, dependency injection and search share one mechanism.
- Deterministic cleanup and data-race freedom without lifetime annotations.
- Concise source: effects and exits are inferred inside a module.
- **Memory safe in almost all cases.** Safe code does not read freed memory, index outside a buffer or race on data. The exceptions are `unsafe` and foreign code, which the compiler cannot check, and faults in the compiler and the runtime, which [what the compiler promises](toolchain/07-promises-and-trust.md) lists. A cycle of `Shared` values leaks, which is not unsafe.
- **Performance comparable to Go or to JIT-compiled C#** on ordinary programs, from native code with counts and no garbage collector. This is a goal. The compiler is well short of it today.
- **Modern code security features** in every program the compiler builds: a program that loads at a random address, imports bound at start and then read-only, no executable stack, a back end safe for a shadow stack, a keyed hash, secrets that are wiped, and a list of packages inside the program. [The trust page](toolchain/07-promises-and-trust.md) says what is built for each system and what is planned.

**Non-goals**

- Inheritance, null, implicit conversions, runtime reflection and syntax macros.
- Overloading on the number of arguments or on any argument but the first. A name can be defined once for each type of its first parameter, and no further.
- First-class undelimited continuations (`callcc`). A continuation that only leaves is a lambda with an exit, handled at the call. The lambda is borrowed, so it cannot outlive the call.

  ```
  // callcc(h), when k only leaves
  let r = h(v => exit k(v))
    on k(v) => v
  ```
- A type parameter that stands for a type constructor, as in `F<_>`. Effects cover what monads need it for, and `Seq<C => T>` walks any collection. So there is no `Functor` or `Traversable`.
- The CLR or JVM as the primary target. The compiler writes native code, and an interpreter runs compile-time code. Hosted runtimes lack the support that multi-exit calls and continuation capture need.

## The state of the project

Sendurel is an experiment. Every decision is open to change, and the syntax in every document may change with it.

- The language is described in [the reference](README.md#2-the-language), and what surrounds it in [the toolchain pages](README.md#3-the-toolchain).
- The compiler checks the static rules, runs compile-time code on its interpreter, and compiles itself as native code.
- The standard library is Sendurel source under `std/`.
- [The release notes](release-notes/0.1.md) say what the current version has and what it lacks.

Nothing has been measured at scale beyond a few ports, which run several times slower than C or more. Where this document says what the design aims to do, it is an aim.

## The core

Four mechanisms carry the whole language.

1. **Data and codata.** The only two ways to define a type. Data is defined by its constructors, codata by the observations it answers.
2. **Functions with several exits.** A function has a primary return and any number of named, typed alternate exits. Exits are second-class continuations: they can be invoked or passed down the stack, never stored.
3. **Effects with providers and handlers.** An operation asks the nearest enclosing provider. A provider may capture the caller's continuation as a delimited value, and resume it once or, as search does, several times.
4. **Values used once, when you ask for it.** Resources, captured continuations and mutable objects are unique. Ordinary data is immutable and freely shared.

Every higher-level feature is one of these, distinguished by what the provider does with the caller's continuation.

| Feature | Mechanism | Provider resumes the caller |
| --- | --- | --- |
| Errors | Exit | Never |
| Dependency injection | Effect | Immediately (a plain call) |
| Allocation, logging, tracing | Effect | Immediately |
| Ad-hoc polymorphism | Given, found by type | Immediately |
| Async, generators | Effect | Later, once |
| Search | Effect | Several times |

The paradigms are views of the same core. Functional code is data plus functions. Object-oriented code is codata plus self-reference, shown in the reference under Objects. Imperative code is local state under uniqueness. Logic code is the search effect.

## Design concepts

Each mechanism in a paragraph, with one small example. The reference has the rules.

**Data and codata.** A closed set of cases is data, and it is taken apart by pattern matching. An open set of implementations is codata, and it is built by answering each observation. An interface is a codata type and an object is a codata value. A function is codata with one observation, the call. Nothing in a codata value runs until it is observed, so infinite structures need no laziness feature.

```
data Shape =
  | Circle(r: Float)
  | Rect(w: Float, h: Float)

codata Stream<T> =
  .head: T
  .tail: Stream<T>

fn nats(n: Int): Stream<Int> =
  .head => n
  .tail => nats(n + 1)
```

See Data and codata, and Objects.

**Functions with several exits.** A function returns through its primary exit or through a named alternate exit. A failure is one such exit, so there is no exception mechanism. An exit that is not handled must appear in the caller's signature, and inside a module this is inferred. `orelse` handles every alternate exit with one value, and `on` handles one by name.

```
fn parse(s: Str): Int | bad: ParseError =
  if s.isEmpty then exit bad(Empty)
  ...

let a = parse(text)         // propagates
let b = parse(text) orelse 0  // default
let c = parse(text)
  on bad(e) => info(e); 0    // handle
```

Defects such as an index out of range are not exits a caller handles. They are bugs, caught only at a task boundary with `supervise`. See Functions and exits, Railway-oriented style, and Bugs and assertions.

**Effects with providers and handlers.** An effect is a codata interface that code calls without receiving it as a parameter. A provider is installed for a scope with `with`. The compiler infers which effects a function needs, and a public function lists them in `needs`.

```
effect Clock =
  .now(): Instant

fn isDue(due: Instant): Bool =
  due < now()

with Clock = fixed(noon)
assert isDue(morning)
```

A public function writes what it needs, and a test provides it. `mock` comes from `std/test`.

```
pub fn remind(i: Invoice)
    needs Clock, Mail =
  if i.due < now() then
    send(i.owner, "Invoice {i.id} is due")

test "an overdue invoice sends one mail" {
  let mail = mock<Mail>()
  mail.on(.send(any, any)).returns(())
  with Mail = mail.provider
  with Clock = fixed(date("2027-02-01"))

  remind(overdue)

  assert mail.count(.send(any, any)) == 1
}
```

A handler is a provider that sees the caller's continuation as `resume`. A clause that never calls it aborts the block. Calling it once gives generators and async, and calling it several times gives search.

```
fn toList<T>(body: {}): List<T> =
  handle body()
    .yield(x) => x :: resume()
    done      => []
```

See Effects and providers, Handlers and generators, and Search and logic.

**Values used once, when you ask for it.** Ordinary data is immutable and shared freely. A resource is linear: it is bound with `use` and closed on every way out of its scope. An object that captures a `var` is unique: it can be moved and lent, not copied. A borrow is second-class, so it is passed down and never stored, and no lifetime annotation is needed.

```
fn copy(src: Path, dst: Path) | io: IoError =
  use a = open(src)
  use b = create(dst)
  b.write(a.readAll())

fn counter(start: Int): Counter =
  var n = start
  .next() => n += 1; n
```

See Resources, State and borrowing, and Memory model.

**Tasks.** `par` runs its branches at the same time and waits for all of them. The first exit that a branch takes cancels the others, and it leaves `par` only after their cleanups have run. A task cannot outlive the block that started it. What two tasks may not share, such as a `var` or a unique value, is a compile error, so there is no data race to find later.

```
fn page(id: Id): Page | fail: Error =
  par
    u = fetchUser(id)
    o = fetchOrders(id)
  render(u, o)

let r = race
  fetch(mirrorA)
  fetch(mirrorB)
```

See Concurrency, and Cancellation.

**How they fit together.**

- An exit and a captured continuation are both continuations. An exit is second-class and cannot be stored. A captured continuation is a value, and it is unique.
- Uniqueness is what makes resuming safe. A `use` inside a multi-shot handler, such as a search block, is a compile error: a continuation may be resumed more than once only where no cleanup is pending.
- Immutable data is what makes resuming cheap. Resuming a search branch twice shares its values, and the next update in each branch copies.
- Cleanup runs on every way out: a return, a named exit, a bug, or an aborted continuation. Canceling a task aborts its continuation, so its `use` cleanups run.
- A kept function is an object with one observation, so the rules for objects and uniqueness apply to it unchanged.
- A given is found by type, an effect by scope. Both are listed in a `needs` clause.

## Philosophy

The principles below are collected from the documents. Each one is stated where its rules are.

**One construct per concept.** There is usually one obvious way to write something. There are three ways out of a function, each with one spelling. A dot call has one correct spelling, with or without parentheses, and the compiler enforces it. An operation either returns the changed collection or takes it in-out, never both. A new feature is tested against this rule.

**Every way out of a function is in its signature.** A public signature lists every exit and every effect, and an exit it does not list is a compile error. Two ways out are left outside on purpose: a bug and a cancellation. Neither can be handled with `on`, so code cannot swallow them by accident.

**Declared in public, inferred in private.** Effects and exits are inferred inside a module and declared at its public boundary. Private code stays short, and every public change is deliberate.

**No hidden dependency.** A module's public signature includes its effects, so a dependency that starts needing `Net` shows up as a signature change. The manifest of a program names the effects each dependency may use, and one that uses another does not build. A given cannot read the clock or the database. Compile-time code has no effects. A module must be imported before it is used, so adding a dependency cannot change the meaning of a file nobody touched.

**Value semantics by default.** Data is immutable. An update makes a new value, and the runtime performs it in place when the value has one owner. Values are never aliased, and objects have no identity to compare. Mutation and resources are the opt-in exceptions, and both require uniqueness.

**Nothing happens silently.** An in-out argument is marked `!` at the call, so a change to a variable is visible where it happens. A dot call that changes something keeps its parentheses. A value that is not used cannot be dropped silently. There are no implicit conversions, a range never counts down on its own, and a tail call is written and checked, so a later `defer` cannot quietly turn a loop into stack growth.

**What is ambient is an effect, what varies per call is an argument, and what is canonical for a type is a given.** A clock or a database is an effect, installed for a scope. A sort key is an argument. Equality and the natural order of numbers are givens, one per type in the whole program. A locale and a comparer are optional parameters whose defaults come from an effect and a given.

**A library can build what other languages build in.** Search, unification, generators, `retry`, `timeout`, `lazy` and `require` are ordinary code over the core mechanisms. A notation for a domain is ordinary, type-checked code, with no new syntax and no macros. Covered by libraries lists more.

**Irrelevance insensitivity.** Client code should not depend on a choice such as whether a value is stored or computed. A field and a pure function read the same way. The idea comes from Wybe, and it is a test for any new feature.

## What it costs

The weak points and open risks, as the documents record them.

**Unproven**

- Effect and exit inference is tried on the compiler and the libraries only. Whether it stays fast on a much larger codebase, and whether its messages stay readable there, is open.
- Reference counting under heavy parallelism needs atomic counts on shared values. Whether that holds up is open.
- How much the alternate-exit convention gains over a tagged result is unmeasured, especially on platforms with a shadow stack.

**Harder here than elsewhere**

- Graph-shaped mutable data. Move-only objects with second-class borrows may be too restrictive. Nodes that point at each other need `Shared` and `Weak`, and a cycle of `Shared` cells leaks unless one link is `Weak`. A pool of typed handles is only proposed.
- Classic user-interface toolkits. Retained-mode widget trees fit poorly, native toolkits are object-oriented and heavy to bind, and there is no widget inheritance.
- A stored handler cannot capture and change its owner, because a kept function cannot hold a borrow. Handlers emit messages instead.
- Types that store many functions. A `keep` type lists its effects and exits in full, and how long these get in practice is unknown.
- A type from a library that lacks a given must be wrapped in a type of your own, because there is one given per interface and type, declared next to the type or the interface.
- Hosted targets such as WASM, the CLR and the JVM need a fallback for multi-exit calls and continuation capture.

**Given up on purpose**

- Inheritance, null, implicit conversions, runtime reflection, syntax macros, overloading beyond the first parameter, and `callcc`.
- Implicit tail calls. A plain call in tail position promises nothing, and `become` must be written.
- Separate sender and receiver ends of a channel. The pair would say more in the types.
- Solver-backed refinement types, which would cost compile time and error clarity.

**Trades inside the design**

- Unification as a library will be slower than a dedicated engine.
- `Decimal` has no hardware support and is implemented in software.
- A view lets a match run library code, the same trade as `+` on a user type.
- Forwarding `self` to a wrapped object gives the behavior of inheritance and its risk: the wrapper changes when the inner object changes what it calls on itself, and the version check cannot see it. An object with state can then be observed in the middle of its own update.
- A wildcard import from another package covers only its prelude, and any addition to a prelude is a breaking change.
- A new required effect with no default is a breaking change at the public boundary and the composition root.
- When two `par` branches take different exits at once, the first wins and the other is dropped.

**Not designed yet**

- The marker in types that tells the compiler which frames hold cleanup, for the multi-shot rule.
- The cost and caching of compile-time code, which runs on every build.
- How far arithmetic on values in types goes.

Each reference page ends with what it leaves open.

## Where it comes from

The design draws on a calculus, a logic and a group of languages. [Background](background.md) explains the theory, and [related work](related-work.md) lists the languages.

- **The sequent calculus.** A producer is a value and a consumer is a continuation. A cut connects them, and running a program eliminates cuts. Downen's paper shows that such a core can sit under ordinary source code. Its language, Coo, has unified pattern and copattern matching.
- **Results and continuations are the same thing.** Returning a union is interchangeable with taking two continuations. This is the basis for named exits. Shivers and Fisher's multi-return function calls give several return points per call.
- **Call-by-push-value.** Levy's split between values and computations becomes the split between data and codata.
- **Linear logic.** Girard's logic treats assumptions as resources used exactly once. A one-shot continuation is a linear variable, and a `use` resource is a linear value whose only consumer is its cleanup.
- **Object calculi.** Abadi and Cardelli's objects are codata plus self-reference.
- **Compilers.** The papers on the sequent calculus as a compiler intermediate language, and on join points in GHC. Perceus, reference counting with in-place reuse.
- **Languages.** Koka, Effekt and OCaml 5 for effect handlers. Flix and Verse for logic in a functional language. Rust for ownership, Swift for typed errors, Zig for error return traces and explicit allocators, and Midori for the line between errors and bugs. Duo is the nearest relative in foundations, and Wybe the nearest in goals.

## What it sets out to do better

For each main inspiration, what the design keeps and what it aims to improve. These are aims. None has been tested at scale.

- **Coo (Downen).** Keep a sequent-calculus core under ordinary-looking source, with matching on data and copattern matching on codata. Coo lacks generics and delimited control, and its implementation is a reference interpreter. This design adds both, and compiles to native code.
- **Duo.** Keep data and codata, producers and consumers, as the foundation. Duo exposes the calculus as surface syntax, and this design hides it. It also aims to borrow Duo's algebraic subtyping to infer exit sets and effect sets.
- **Koka.** Keep effect handlers as the organizing idea, and reference counting with reuse. Koka puts an exception in the effect row, so one variable covers everything. Here exits and effects are written apart, and in-place reuse is a rule a program may depend on, with `@inplace` to check it at compile time.
- **Effekt.** Keep second-class function arguments, so effect-generic code needs no annotations, and an explicit step to make a function storable. Effekt's box names what the function closes over. A `keep` type here lists exits and effects, and a rest variable stands for the unknown part.
- **OCaml 5.** Keep one-shot handlers as the common case. Aim to make the continuation a unique value in the type system, and to allow multi-shot handlers only where no cleanup is pending.
- **Flix and Verse.** Keep logic programming and failure as control flow inside a functional language. Aim to provide them as a search effect and a library, with no change to the core. The cost is speed against a dedicated engine.
- **Rust.** Keep ownership, the affine variant of linear logic, and errors as values. Aim for deterministic cleanup and data-race freedom without lifetime annotations, by making borrows second-class. Keep an explicit, checked tail call: Rust reserves `become` for one, and the feature is still unstable there.
- **Swift.** Keep typed errors that are checked after the call. Swift passes only the error side through, with an ordinary type parameter. This design aims to allow several named exits per function, and a rest variable that can cover exits, effects or both.
- **Zig.** Keep error return traces and explicit allocation. The design builds the trace as an exit propagates, and makes an allocator a provider of an effect instead of an argument. Neither is built: an exit has no trace yet.
- **Midori.** Keep the line between recoverable errors and bugs. Midori tears down the whole process on a bug. Here a bug ends its task, and it is caught only at a task boundary, with `supervise`.
- **Wybe.** Keep interface integrity, the rule that public procedures declare and private ones infer, implicit state without globals, and in-out arguments. Wybe decides in-place updates by analysis, and its own benchmarks show both fast and copying outcomes. This design aims to make reuse a rule decided by an exact reference count at run time.
