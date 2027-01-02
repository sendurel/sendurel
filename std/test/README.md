# test

What a test needs beyond `assert`: a mistake that is expected, a dependency replaced by a mock, a console that records, generated values, steps, cases and fixtures.

```
import std/test { * }
```

`test "name" { }` is part of the language, and `assert` is in core. Testing has the rules: where a test lives, what fails it, and how the runner works.

```
// src/billing/approve.test.sndl
import std/test { * }

test "approve saves once" {
  let db = mock<Db>()
  db.on(.find(42)).returns(draft)
  db.on(.save(any)).returns(())

  with Db = db.provider
  approve(42)

  assert db.count(.save(any)) == 1
}
```

## A mistake that is expected

```
@discardable
pub fn expectBug<unique T, ..R>(body: {T ..R})
    : Bug ..R
```

- `expectBug` runs the block as a task of its own. It gives the `Bug` when the block ends in one.
- When the block ends without a `bug`, that is a `bug` of the test.
- The block may end in a value, which is thrown away.
- It is `@discardable`: a test that only needs the bug to happen writes it on its own line.

```
test "overflow is a bug" {
  let big: I32 = 2_147_483_647
  let b = expectBug { big + 1 }
  assert b.kind is Overflow
}
```

An exit that is expected needs nothing from here. `orelse` or `capture { }` of the language does it.

```
assert (parseInt("x") orelse -1) == -1
assert capture { parseInt("x") } is Bad(_)
```

## Generated values

```
pub effect Draws =
  .draw(n: Int): Int
  .size(): Int

pub codata Arbitrary<unique T> =
  .arbitrary(): T needs Draws

pub fn forAll<..R>(
    body: {() ..R needs Draws},
    values: Int = 100,
    seed: Int = 0): () ..R
```

- `arbitrary<T>()` makes a value of a type. It has a given for `Bool`, `Char`, `Str`, `Bytes`, `Int` and the sized integers, `Float`, `F32`, `Duration`, `Instant`, `()`, `Decimal`, `Range<Int>`, `Array<T>`, tuples of two to six parts, `Option`, `Result`, `List`, `Set` and `Map`. A record or a type with cases takes one with `derives Arbitrary`. The floats are whole numbers, quarters and tenths, with a NaN, an infinity or a large number now and then; sums of tenths round.
- `arbitraryWhere<T>(rule)` gives a value that the rule takes, as `arbitraryWhere<Int>(n => n > 0)`. When the rule takes none of 50 values, the case is given up and is not counted.
- `sndl test` runs a test that calls `arbitrary` under `forAll`, with the numbers of `--values` and `--seed`. A test that calls `forAll` itself is left as it is.
- `draw(n)` gives a whole number from 0 to `n - 1`. `size()` says how large a value should be: it grows from 1 to 30 over the values of a run.
- `noValue()` gives up a value that does not fit, and the runner makes another.
- `drawCase`, `among` and `holds` are what a derived given and the test of a law call.

```
test "sorting keeps the items" {
  let xs = arbitrary<List<Int>>()
  assert xs.sort.size == xs.size
}
```

When a value fails, the runner looks for a smaller one. It keeps the numbers that were drawn, leaves some out or makes them smaller, and runs the block on them again, at most 2,000 times. The bug it ends in is the one of the smallest case it finds:

```
value 13 of 100, seed 0: false for
  a = 7, b = 7
```

## Mocks

A mock stands in for a provider of an effect. It answers the calls it has a stub for, and records every call. It is written in Sendurel on the handler over a whole effect of core (`answering`).

```
pub fn mock<E>(): Mock<E>
    needs Effect<E>
pub fn spy<E>(real: E): Mock<E>
    needs Effect<E>
pub fn provider<E>(m: Mock<E>): E
    needs Effect<E>

pub fn on<E, T, ..X>(m: Mock<E>,
    p: Pattern<E, T ..X>): Stub<E, T ..X>
@discardable
pub fn returns<E, T, ..X>(
    s: Stub<E, T ..X>, value: T)
    : Stub<E, T ..X>
@discardable
pub fn exits<E, T, ..X>(
    s: Stub<E, T ..X>,
    answer: Captured<Never ..X>)
    : Stub<E, T ..X>

pub fn calls<E>(m: Mock<E>): List<Call<E>>
pub fn count<E>(m: Mock<E>,
    pattern: Match<E>): Int
pub fn order<E>(m: Mock<E>,
    ..patterns: Match<E>): Bool
```

- `mock<E>()` needs `Effect<E>`, which the compiler gives for every effect. So `mock<Int>()` is a compile error.
- A mock is installed with its provider: `with Db = db.provider`. A `Mock<Db>` is no `Db`.

Every operation of an effect has a data form: `.find(42)` is the call of `find` with `42`, as a value. A stub and a pattern are written with it.

**Stubs.**

- `m.on(pattern)` adds a stub for the calls that match. The pattern names the operation, so the stub knows its result and its exits.
- `returns(value)` and `exits(name)` each add the next answer. Calls take the answers in order, and the last one repeats. One `returns` alone means that value for every call.
- The value of `returns` has the operation's result type. `db.on(.find(42)).returns("x")` is a compile error when `find` gives a `Doc`.
- The argument of `exits` is read as an exit, as after `exit`: `exits(missing)`, `exits(fail(e))`. It must be an exit of the operation.
- When several stubs match a call, the one added last answers. So a general stub comes first and a special one after it.
- A call that no stub matches is recorded, and is then a `bug`: "the mock has no stub for .load(7)". So is a stub with no answer.
- An operation with type variables of its own, as `choose`, has no stub: `on(.choose(any))` is a compile error. A mock ends in a `bug` at such a call, and a spy forwards it.

```
db.on(.find(any)).returns(draft)
db.on(.find(99)).exits(missing)
// find(99) misses, every other finds

db.on(.next())
  .returns(1)
  .returns(2)
// 1, then 2 for every later call
```

**The log.**

- `m.calls` is every call, in order.
- `m.count(pattern)` counts the calls that match.
- `m.order(a, b)` is true when calls match the patterns in this order, with any calls between them.
- All three are used with `assert`.

```
assert db.calls == [.find(42), .save(d)]
assert db.order(.find(any), .save(any))
```

**Patterns.**

```
pub data Pattern<E, T ..X> = (
    op: Op<E, T ..X>,
    fits: Match<E>)
pub data Match<E> = (
    test: keep Call<E> -> Bool)

pub let any: ArgMatch
pub fn where<T>(test: keep T -> Bool)
    : ArgMatch
```

- Where a `Pattern` or a `Match` is expected, the compiler writes one from the data form.
- An argument of a pattern is a value, which must be equal by `==`, or `any`, or `where(test)`. The test has no effects, since the mock keeps it.

```
db.count(.save(where(.total > 0)))
```

**A spy.** `spy(real)` records every call. A call that a stub answers gets the stub's answer, and every other call goes to the real provider. So a test can fake one failing call of a real provider.

A `Mock` is a plain value. Its provider can be installed with `with`, and the mock still read afterwards.

Only an effect and a codata value can be replaced. A call of a plain function is fixed when the program is compiled.

## Record and replay

A tape keeps the calls that a real provider answered, with their answers. A replay answers the same calls again and calls nothing.

```
pub fn tape<E>(): Tape<E>
    needs Effect<E>
pub fn recorded<E>(real: E,
                   into: Tape<E>): E
    needs Effect<E>
pub fn replayed<E>(t: Tape<E>): E
    needs Effect<E>
pub fn taped<E>(t: Tape<E>): List<Str>
```

```
// tests/game.sndl
import std/test { recorded, replayed, tape }

effect Dice =
  .roll(sides: Int): Int

fn game(): Int needs Dice =
  roll(6) + roll(20)

test "the game runs the same again" {
  let t = tape<Dice>()
  let first =
    with Dice =
      recorded(realDice(), into: t)
    game()
  let again =
    with Dice = replayed(t)
    game()
  assert again == first
}
```

- `recorded(real, into: t)` is a provider. It hands each call to `real`, and writes the call and its answer to the end of the tape. An answer that is an exit is written too. A call that ends in a `bug` writes nothing.
- `replayed(t)` is a provider that answers from the tape. Each call must be the next one of the tape. Another call is a `bug`: "the tape has .roll(20) here, not .roll(8)". So is a call after the last one: "the tape has no call left for .roll(6)".
- Two calls are compared by their text, as `c.text` writes it. Two arguments that show alike pass as the same.
- Each provider made by `replayed` starts at the first call of the tape, so one tape replays many times.
- `t.taped` gives the text of each call on the tape, in order.
- A tape is of one effect and lives in memory. Two effects take two tapes, and the order between their calls is not compared.

## A console that records

```
pub fn recorder(input: List<Str> = [])
    : Recorder

pub fn console(r: Recorder): Console
pub fn out(r: Recorder): Str
pub fn err(r: Recorder): Str
```

- `r.console` is a provider of `Console`. What the program prints is kept, and `readLine` gives the lines of `input` in order, then takes `end`.
- `r.out` is everything written with `write`, and `r.err` everything written with `writeError`.
- A `Recorder` is a plain value, as a `Mock` is.

```
test "greets by name" {
  let r = recorder(["Ann"])
  with Console = r.console
  greet()
  assert r.out == "Name?\nHello, Ann\n"
}
```

## Steps

```
pub fn step<..R>(name: Str,
    body: {() ..R}): () ..R
```

- A scenario with an order is one test with steps. Tests do not depend on each other.
- A failure inside a step ends the test, and the report names the step: the innermost one the `bug` was in.

```
test "checkout" {
  step("add to cart") { add(item) }
  step("pay") { pay(card) }
}
```

## Cases

A test can take parameters. An annotation supplies them.

```
pub annotation cases(..rows: Row,
    from: Option<Rows> = None)
```

- `@cases` gives one tuple for each run, or a value when the test has one parameter.
- Each case is reported as a test of its own, named with its values.
- The cases are checked against the types of the parameters when the test is compiled.
- `@cases(from: f)` takes the rows from a function with no parameters, which gives a list of them.
- `runCases` is what a test with parameters becomes: it runs a body once for each row.

```
@cases(("0", 0), ("42", 42), ("-7", -7))
test "parseInt reads integers"
    (text: Str, want: Int) {
  assert parseInt(text) == want
}
```

## Tags

```
pub annotation tags(..names: Tag)
```

- `@tags(slow)` marks a test. A tag is a value of the package, so a mistake in its name is an error of the compiler.
- `sndl test --tag slow` runs the tests with the tag, and `sndl test --tag -slow` those without it. The option takes the text in `Tag("slow")`. It can stand more than once, and a test that runs fits each one.

```
let slow = Tag("slow")

@tags(slow)
test "reads the whole archive" {
  ...
}
```

## Skipping a test

```
pub annotation skip(reason: Str) on test
pub annotation failing(reason: Str)
  on test

pub fn skip(reason: Str): Never
```

- `@skip(reason)` keeps a test out of the run. It is still compiled and checked.
- `@failing(reason)` runs the test and expects it to fail. A failure is reported as failed as expected. A pass fails the run, since the mark is out of date.
- `skip(reason)` ends a running test as skipped, for a reason found while it runs.
- The reason is required. The report gives it on a line under the name of the test.
- Neither a skipped test nor one that failed as expected fails the run. The summary counts both, beside the passed and the failed.

```
@failing("native code lacks tasks")
test "two tasks meet" {
  ...
}

test "pulls an image" {
  if not dockerRuns() then
    skip("no Docker here")
  ...
}
```

## Fixtures

`@matrix` runs a test for every combination of lists.

```
pub annotation matrix(..axes: Axis)
pub annotation unless(
    condition: Code<Bool>)
```

- `@matrix` gives a list for each parameter of the test, by its name. A list is checked against the type of its parameter, and it does not see the parameters.
- `@unless` leaves out the combinations for which its condition holds. The condition names the parameters.
- Each combination is a case, reported as a test of its own.
- `matrixAxis` and `matrixRow` are what the lists and the condition become.

```
@matrix(size: [0, 1, 4096],
        tls: [true, false])
@unless(size == 0 and tls)
test "upload round-trips"
    (size: Int, tls: Bool) {
  assert upload(size, tls) == size
}
```

A fixture is a function that gives a provider. The annotation gives it a lifetime.

```
pub annotation fixture(
    per: Lifetime = Test,
    exclusive: Bool = false)
pub annotation uses(fixture: Fixture)

pub data Lifetime =
  | Test | Module | Run
```

- `per` says how long what the fixture gives is kept: for one test, for the tests of one module, or for all the tests of a package. One that is kept is made by the first test that uses it, and sees only the fixtures it uses itself. What one test changes in it, the next one sees.
- `exclusive: true` says that the tests that use the fixture run one at a time. The tests of a program run one after another, so it changes nothing yet.
- `@uses` installs what the fixture gives before the body of the test runs. With `per: Test` each test has its own, also each case of `@cases`.
- Fixtures build on each other with `@uses`. The test sees those too, and each is made once for it.
- A test need not import the effect of a fixture to use it.
- Setup is the code of the fixture. There are no hooks before and after. A fixture that opens something gives a provider that owns it, as `resource Db`. It is closed at the end of the test, and one that is kept after the last test it is kept for.
- The tests of a program run one after another.

```
@fixture
fn tempDb(): Db =
  var rows = [42: 1250]
  .find(id) => rows.get(id) orelse 0
  .save(id, n) =>
    rows = rows with [id: n]

@uses(tempDb)
test "finds the seeded invoice" {
  assert find(42) == 1250
}
```

## Approved results

```
pub fn verify(text: Str, name: Str = "")
    needs Baselines
pub fn verifyBytes(
    data: Bytes, name: Str = "")
    needs Baselines
pub fn verifyCount(n: Int, name: Str = "",
                   percent: Int = 2)
    needs Baselines

pub effect Baselines =
  .compare(result: Bytes, name: Str,
           ending: Str)
  .count(n: Int, name: Str, percent: Int)
```

```
test "the help text" {
  verify(help())
}
```

- `verify` compares a text with the approved one, a file under `baselines/` of the package. The test ends in a `bug` that shows the lines that differ, or that says none is approved yet.
- `name` tells the results of one test apart.
- `verifyCount` compares a number that is the same on every run, such as a count of instructions. More than `percent` above the approved one is a `bug`. A lower one passes. It is approved for one target: the file is `name.linux-x64.count`.
- `sndl test` gives the provider, so a helper that calls `verify` says `needs Baselines` and a test says nothing. `sndl test --accept` takes the results as approved.
- The provider is `comparing` of the module `std/test.baselines`. Only a run with a test that compares results has that module. It reads what the tool says of the run in a file beside the program, `<program>.verify`. The other functions of that module are for `sndl test`, which reads and writes the same files. A test calls none of them.

## Limits

- Only an effect and a codata value can be replaced by a mock. An operation with type variables of its own has no stub.
- A replay does not run a block that a call takes as an argument, so what the block did in the recording does not happen again. A replay that ends before the tape does is not seen.
- The tests of a program run one after another, in one process. A test that never ends stops the run, unless `sndl test --timeout 60` gives each test a limit. The run ends at the test that passes it, since no code can be stopped from outside.
- A smaller failing value is looked for by its draws. It is the smallest that the search meets, which may not be the smallest there is.

## Prelude

`import std/test { * }` brings these names:

```
mock  spy  any  where
tape  recorded  replayed
expectBug  step  recorder
Arbitrary  arbitrary  forAll
verify  verifyBytes  verifyCount
```

`on`, `returns`, `exits`, `count`, `calls`, `order` and `provider` are called with a dot on a mock or a stub and need no import. So is `taped` on a tape.
