# Testing

The language has one testing construct, the `test` declaration. Everything else is an annotation or a library function. A `comptime` value collects the tests and their annotations at compile time, as `comptime { package.tests() }`, and the test program is built from it, so no runtime reflection is involved.

| Need | How | Kind |
| --- | --- | --- |
| Declare a test | `test "name" { }`. The name is a plain string on one line, with no insertions | Language |
| Tags, conditions, cases, fixtures, benchmarks | Annotations on a test | Annotation |
| Assertions | `assert`, a function with a `Code` parameter | Core |
| Replace a dependency | A provider installed with `with` | Core |
| Mocks, call order and count | `mock<E>()`, generated per effect | Library |
| Record and replay | `recorded(real, into: t)` and `replayed(t)` on a `tape<E>()` | Library |
| Reusable fixtures | A function marked `@fixture` | Annotation |
| Retry, timeout, steps | `retry`, `timeout`, `step` | Library |
| Property tests | `arbitrary<T>()`, and a runner that shrinks | Library |
| Benchmarks | `@bench` with `measure` | Annotation and library |
| Load tests | `drive` in a tagged test | Library |

**Basics.** A test lives in the module it tests, so it sees private functions. It is in a test runner only, never in a program.

```
test "total sums the lines" {
  let i =
    invoice([line(2, 500), line(1, 250)])
  assert total(i) == 1250
}

test "empty input is rejected" {
  assert capture { parse("") } is Bad(Empty)
}
```

A failed `assert` is a `bug`, and the runner supervises each test. Under the line of a test that ended in a `bug`, the runner writes where it happened and the calls that led there. A named exit that leaves a `test` block also fails the test, and the runner reports the exit and its value, as `exit odd(3)`. The value is written as `:?` writes it, and it is left out where its type has no `Show`. A test does not have to handle the exits it does not expect. `return` is not allowed in a test, since the test would pass with its rest not run. A lambda or a local function in a test may use it. `assert` is part of the core library, so code outside tests uses it too.

A block that does not compile is "not built". The other blocks of the target still run. `sndl test` ends with exit code 0 only when every block was built and none failed.

A test that expects a `bug` wraps the code in `expectBug { }`. It runs the block as a supervised task and passes when the task ends in a `bug`. No rule is bent: a `bug` is still handled only at a task boundary. `expectBug` is in `std/test`. A test file imports it by name.

```
test "overflow is a bug" {
  let big: I32 = 2_147_483_647

  let b = expectBug { big + 1 }

  assert b.message.contains("overflow")
}
```

`expectBug` returns the `Bug`, so the test can check its message. It is marked `@discardable`, so a test that only needs the bug to happen writes `expectBug { ... }` on its own line.

A test with a missing provider does not compile, so it cannot reach the real network or file system by accident. The rule is the one for `main`: each effect that a test needs has a provider or a handler in the test, or a default provider.

```
test "the rate is read" {
  // error: the test provides no `Fs`
  assert rate() == 27
}
```

- `Clock`, `Random` and `Async` have a default provider, and a test gets it. It replaces one with `with`, as in `with Clock = fixed(t)`.
- `Console` is given to a test too.
- The runner gives what `verify` and `arbitrary` need.

## Mocks and call verification

Every operation of an effect has a data form, such as `.find(42)`. A mock records the calls it receives as a list of those values, so order and count are ordinary list assertions.

`.find(42)` is the data form wherever `find` is an operation in scope, also after an operator. Where `find` is no operation, the same text is a key path applied to `42`.

```
assert db.calls[0] == .find(42)
```

```
test "approve saves once, after loading" {
  let db = mock<Db>()
  db.on(.find(42)).returns(draft)
  db.on(.save(any)).returns(())

  with Db = db.provider
  approve(42)

  assert db.count(.save(any)) == 1
  assert db.calls == [
    .find(42),
    .save(draft with (status: Approved))
  ]
}
```

- `db.calls` is the full log in order. `db.count(pattern)` counts matching calls.
- `db.order(.find(any), .save(any))` checks relative order without pinning every call. It gives a `Bool`: true when calls of the log match the patterns in this order, with any calls between them. It is used with `assert`, as `count` and `calls` are.
- Patterns take `any` or a predicate: `.save(where(.total > 0))`.
- A stub can fail: `db.on(.find(99)).exits(missing)`.
- The argument of `exits` is read as an exit, as after `exit`, when it is a lower-case name alone or called with one value.
- `on`, `count`, `calls`, `order` and `provider` are found by a dot call on a `Mock`, with no import. `mock`, `spy`, `any`, `where`, `tape`, `recorded` and `replayed` are imported from `std/test`.
- A mock is installed with its provider: `with Db = db.provider`. The `Mock` itself is no `Db`, and stays to be read after the `with`.
- The value of `returns` has the operation's result type, and the exit of `exits` is one of the operation's exits. Both are checked when the test is compiled.
- A stub can vary by call. Each `returns` or `exits` adds the next answer. Calls take the answers in order, and the last one repeats.

```
db.on(.find(42))
  .exits(missing)
  .returns(draft)
// the first call misses, every later one
// finds the draft
```

- One `returns` alone means that value for every call. `returns` and `exits` give the stub back and are `@discardable`.
- When several stubs match a call, the one added last answers. So a general stub can come first and a special one after it.

```
db.on(.find(any)).returns(draft)
db.on(.find(99)).exits(missing)
// find(99) misses, every other finds
```

- A call that no stub matches is recorded in the log, and is then a `bug`: "the mock has no stub for .load(7)". So is a stub with no answer. This holds for an operation with no result too.
- `spy(RealDb)` records every call. A call that a stub answers gets the stub's answer, and every other call is forwarded to the real provider. So a test can fake one failing call of a real provider.
- `recorded(real, into: t)` writes each call of a real provider with its answer to a tape, and `replayed(t)` answers the same calls again with no provider. The page of `std/test` has the rules.

Only effects and codata values can be replaced. A direct call to a plain function is fixed at compile time. To substitute one in a test, make it an effect operation or pass it as a parameter.

The call data type is built in, and so is one handler over a whole effect, `answering`: it answers every operation from a function over the data form of a call. `mock` and `spy` are written in `std/test` on top of it, and so can a proxy that logs. Effects and providers has the rule.

- An operation with type variables of its own, as `choose`, cannot be stubbed: `on(.choose(any))` is a compile error. A spy forwards its calls, and a mock ends in a `bug` at one.

## Parameters

A test can take parameters. `@cases` supplies them, one tuple for each run.

```
@cases(("0", 0), ("42", 42), ("-7", -7))
test "parse reads integers"
    (text: Str, want: Int) {
  assert parse(text) == want
}
```

Each case is reported as its own test, named with its values. The cases are checked against the parameter types at compile time.

```
pass   parse reads integers ("0", 0)
pass   parse reads integers ("42", 42)
```

`@cases(from: loadCases)` takes the rows from a function with no parameters that gives a list of them. The function runs when the test does, so it may read a directory.

```
fn programs(): List<Str> = ...

@cases(from: programs)
test "is refused" (path: Str) {
  verify(messagesOf(path), name: path)
}
```

- With one parameter a row is the value itself, and with more it is a tuple.
- The type of a parameter has a `Show`, since the name of a case shows its row.
- A case that fails does not stop the others. A mark such as `@failing` holds for each case.
- A list with no row fails the test.

### Every combination

`@matrix` gives a list for each parameter, by its name. The test runs once for every combination of their values.

```
@matrix(size: [0, 1, 4096],
        tls: [true, false])
@unless(size == 0 and tls)
test "upload round-trips"
    (size: Int, tls: Bool) {
  assert upload(size, tls) == size
}
```

`@unless` leaves out the combinations for which its condition holds. The condition is an expression over the parameters of the test. Here five cases run, not six.

```
pass   upload round-trips (0, false)
pass   upload round-trips (1, true)
```

- Each combination is a case, as a row of `@cases` is: it is reported as a test of its own, named with its values.
- The combinations come in the order of the parameters, and the last parameter changes fastest.
- A list is any expression that gives a `List` of the parameter's type. It is worked out when the test runs, before the first combination. So a list does not see the parameters: a name in it is one of the module.
- A test has one `@matrix` and one `@unless`, and `@matrix` names a parameter once.
- Every parameter has a list, and every list names a parameter. A test takes its values from `@cases` or from `@matrix`, not from both.
- `@unless` stands only with `@matrix`. When it leaves out every combination, the test fails, as with no row.

**The test annotations are typed data,** like any other annotation.

- `@uses(tempDb)` takes a function by name. A module-level function is a constant.
- `@cases` takes rows of one type, and the runner checks that type against the test's parameters.
- `@matrix` takes lists, and each is checked against the parameter it names.
- `@tags(slow)` names a value the package declares, as `let slow = Tag("slow")`. `Tag` is a record of `std/test`, `pub data Tag = (name: Str)`. A tag with a typing mistake is an unknown name.

## Fixtures

A fixture is an ordinary function that returns a provider, marked `@fixture`. A test takes it with `@uses`.

```
effect Db =
  .find(id: Int): Int
  .save(id: Int, total: Int): ()

effect Invoices =
  .total(id: Int): Int

@fixture
fn tempDb(): Db =
  var rows: Map<Int, Int> = [:]
  .find(id) => rows.get(id) orelse 0
  .save(id, total) =>
    rows = rows with [id: total]

@fixture
@uses(tempDb)
fn seeded(): Invoices =
  save(42, 1250)
  let found = find(42)
  .total(_) => found

@uses(seeded)
test "finds the seeded invoice" {
  assert total(42) == 1250
  assert find(42) == 1250
}
```

`@uses(seeded)` does what these lines at the top of the test would do:

```
with Db = tempDb()
with Invoices = seeded()
```

- The fixtures are installed before the body of the test runs, in the order in which they are written. Each one sees those before it.
- A fixture that uses others comes after them, and the test sees them too. A fixture that is used twice is made once for the test.
- The effect is the one the fixture names, in its own module. A test that uses a fixture of another module imports the fixture, and the effect only when it names an operation of it.
- What a fixture gives counts for the rule that a test may not miss a provider.
- `@uses` stands on a test or on a fixture and takes the name of a fixture. A fixture takes no parameters, gives an effect, and does not use itself, also not through another one.
- Setup is the code in the fixture. There are no separate before and after hooks.
- The tests of a program run one after another.
- A fixture that opens something gives a provider that owns it, and the test closes it. The next section has the rules.
- Tests should not depend on each other. An ordered scenario is one test with `step("name") { }` blocks.
- Under a test that ended in a `bug`, the report says where: `in the step "pay"`, the innermost one; `in the setup of its fixtures`; or `in the cleanup`, past the last line of a test with fixtures.

### A fixture that closes what it opens

Its result is `resource Db`, a provider that owns a resource. Resources has the type.

```
@fixture
fn tempDb(): resource Db =
  use c = connect(url)
  .find(id) => c.query(id)

@uses(tempDb)
test "finds the invoice" {
  assert find(42) == 1250
}
// c is closed here
```

- It is closed at the end of each test, and of each case of `@cases`, after the `use` lines of the test. That holds too for a test that fails, skips itself or is canceled.
- Fixtures close in reverse. One that uses another closes before it.
- A bug in the `close` fails the test. The other fixtures still close.

### How long a fixture is kept

`per` says how long a fixture is kept, with a case of `Lifetime` of `std/test`:

- `per: Test`, the default: each test has its own, also each case of `@cases`. So a test never sees what another one changed.
- `per: Module`: one for the tests of each module that uses it.
- `per: Run`: one for all the tests of a package.

```
@fixture(per: Module)
fn prices(): Prices =
  let table = readPrices()
  .price(id) => table.get(id) orelse 0
```

- A fixture that is kept is made by the first test that uses it. If a bug stops it, that test fails, and the next one tries again.
- It sees the default providers and the fixtures that it uses itself, not the others of that test. So it does not matter which test is first.
- It uses only fixtures that are kept as long as it is.
- What one test changes in it, the next one sees. A fixture whose state a test changes is better made for each test.
- One that owns a resource is closed by the runner: `per: Module` after the last test of its module, and `per: Run` after the last test of the package. One that no test made is not closed. The tests in between only borrow it.
- When its `close` fails, no test is at fault. The runner prints a line of its own, "closing the fixture `prices`", and the run fails.
- When the run is stopped with Ctrl+C, what is kept is closed on the way out.

`exclusive: true` says that the tests of a fixture run one at a time.

```
@fixture(per: Run, exclusive: true)
fn port(): Port = ...
```

The tests of a program run one after another, so it changes nothing yet. It is written for the fixture that could not stand two tests at once.

## Which tests run

`sndl test` writes the line of each block as the block ends, into a file or a pipe too. So the results before a test that hangs are there.

```
sndl test --name invoice
sndl test --tag slow
sndl test --tag -slow
sndl test --timeout 60
```

- `--name` runs the tests with that text in their name.
- `--tag slow` runs the tests marked with the tag, and `--tag -slow` those that are not. It takes the text in `Tag("slow")`. A test that runs fits each `--tag` and the `--name`.
- A test that is left out is still checked. It has no line in the report and counts in no total. When no test is left at all, the run fails.
- `--timeout` gives each test a limit in seconds, and none is the default. A test with `@cases` has it for all its cases together. The test that passes the limit fails, with its name, and the run goes on with the tests after it. No code can be stopped from outside, so the runner ends and is started again: what the test held is not closed by its `close`, and a fixture kept for a module or a run is made again.

**Tests beside each other.** When a run lasts longer than a fifth of a second, tests that reach nothing outside run beside each other, in several processes. `build.threads` of the settings says how many ([Tooling](02-tooling.md)).

- A test reaches outside when its code, or any code it may call, can read the clock, the environment, files, the network or standard input, start a process, call a function of C, or use a module value that changes. Such tests run one after another, in the order of the files.
- A run that keeps a fixture for more than one test has all its tests in one process.
- What is printed is the same as from one process, in the same order.
- A test that fails beside others runs once more alone, and that run is the one that is told. So does one that writes on the standard error.
- With `build.threads` at 1, all tests run in one process.

A test can have a limit of its own, with `@timeLimit` of `std/test`. It names the unit, and the number is written out: a bare `@timeLimit(5)` is refused. It wins over `--timeout`.

```
import std/test { timeLimit }

@timeLimit(seconds: 5)
test "answers in time" { ... }
```

## Control

```
@tags(slow)
test "becomes ready" {
  retry(3) {
    timeout(5.sec) { assert poll() == Ready }
  }
}

@when(build.target.os == Windows)
test "reads the registry" {
  ...
}
```

**A test that is off for now** is marked `@skip` with a reason.

```
@skip("waits for the second resume")
test "search finds two answers" {
  ...
}
```

- The reason is required. `@skip` alone is a compile error.
- The test is still compiled and checked. Only the run is left out.
- The report names it as skipped, with its reason, and the summary counts the skipped tests. A skipped test does not fail the run.
- `std/test` declares it: `pub annotation skip(reason: Str) on test`.

**A test that is known to fail** is marked `@failing` with a reason.

```
@failing("native code lacks tasks")
test "two tasks meet" {
  ...
}
```

- The test runs. A failure is reported as failed as expected, and does not fail the run.
- A pass fails the run, with a message to remove the mark. So the mark cannot outlive its reason.
- A test that would hang or end the process is marked `@skip`.
- **The report has a line for each.** The line of a skipped test starts with `skip`, and that of one that failed as expected with `xfail`. The reason stands after the name, and how the test failed on the next line. The totals always have both counts, also when they are zero, so skipped tests stay in sight. A test that passes under `@failing` is a `fail` with the text `this test passes now: remove its mark @failing`.

```
pass       a sum
skip       a page: it needs a printer
xfail      two tasks meet: native code
           lacks tasks
  bug: assert failed: n == 1 (n = 2)
tests: 3 blocks, 1 passed, 0 failed,
0 not built, 1 skipped, 1 failed as
expected
```

(A line of the report is not broken as it is here.)

**A test can skip itself** when it finds the reason only as it runs.

```
test "pulls an image" {
  if not dockerRuns() then
    skip("no Docker here")
  ...
}
```

- `skip(reason)` is a function of `std/test` that gives `Never`.
- The runner reports the test as skipped, with the reason.

## Property tests

`arbitrary<T>()` makes a value of a type. `sndl test` runs a test that calls it on many values, and shrinks a failing case to a small one.

```
test "reverse twice is identity" {
  let xs = arbitrary<List<Int>>()
  assert xs.reverse.reverse == xs
}
```

- `arbitrary` is the operation of the interface `Arbitrary<T>` of `std/test`. A test that calls it imports `Arbitrary`. `any` is another thing, the matcher of a mocked call.
- `std/test` has a given for the plain types of core, and for tuples of up to four parts, `Option`, `Result`, `List`, `Set` and `Map` of types that have one. A data type gets one with `derives Arbitrary`, or has one written by hand.
- A test tries 100 values, small ones first. `--values <n>` sets another number.
- The values are the same in every run. `--seed <n>` picks others.
- When a run with another seed than 0 fails on a value, `sndl test` keeps the seed under `out/` and the next run takes it again, until a whole run passes. `--seed` wins over it.
- A failure says which value failed, the seed, and the message of the smallest failing case found.
- `forAll(values: 1000) { ... }` runs a block on a number of values of its own.

```
sndl test --values 1000 --seed 7
```

`arbitraryWhere<T>(rule)` gives only values that a rule of the test takes. When it takes none of 50, the case is given up.

```
let n = arbitraryWhere<Int>(n => n > 0)
```

A generator is made of draws. `draw(n)` of the effect `Draws` gives a whole number from 0 to `n - 1`, and `arbitrary` of another type gives a value to build on. The runner shrinks a case by making its draws fewer and smaller, so a generator needs no code for it. It gives its simplest value for draws of 0.

```
data Even = (n: Int) derives Eq, Show

given Arbitrary<Even> =
  .arbitrary() =>
    Even(draw(1000) * 2)
```

**The laws of givens.** `sndl test` tries the laws of every given the package declares, named ones too. A law is written in its interface, as Givens describes.

```
given Ord<Money> =
  .less(a, b) => a.cents < b.cents

// sndl test tries the laws of Ord
// on generated Money values
```

- No test names the given. A new given is checked without a line from its author.
- Each law of a given is a test block of its own, under the name of its file:

```
== src/shop/shop.sndl, laws
pass       law transitive of Ord<Money>
fail       law irreflexive of Ord<Rank>
```

- The runner tries a law as it tries a property test, and a failure shows the values: `false for a = Rank(0, "")`.
- `sndl test` on a package tries all its givens. On one file it tries the givens of that file.
- The values of a data type are made from its fields, and it needs no `derives Arbitrary` for its laws. A refinement gets the values of its base type that fit.
- An opaque type may keep a rule that its fields do not show, so its values are not made from them. Its laws are tried once it has a given of `Arbitrary`. When a law fails on values made from the fields of a public type, the message says so and names this remedy.
- That given stands in the module of the type. A `.test.sndl` file is the place for it, since no other package reads that file and no program holds it.
- A given with type variables is tried with `Int` for each of them.
- The law `associative` of `Monoid` speaks of sums that fit. Values whose sum overflows are given up, and others are made. In any other law an overflow is a failure.
- Some generated floats are tenths, whose sums round. So a `Monoid` of a type that holds floats needs a `nearSum`, as Givens describes, or this law fails.
- A derived given keeps the laws when its fields do, so it is not tried. The exception is one that stands beside a given written by hand: a derived `Hash` may disagree with such an `Eq`.
- A given whose type the runner cannot make values for is listed as skipped, with the reason.

## Examples in doc comments

`sndl test` compiles and runs the code under each `@example` of a doc comment. Comments has the rules.

```
== src/billing/billing.sndl, examples
pass       withTax, example 1
skip       fetchRates, example 1
```

- On a package it runs the examples of all its modules. On one file it runs those of that file, which it reads without the rest of its package.
- An example that does not compile is "not built", with a message at its line in the comment. The others still run.
- `@example(run: false)` is compiled only, and listed as skipped.

## Approved results

A test can compare a text with an approved copy kept in the package.

```
test "a missing name is reported" {
  let m = check("fn main() = prnt(1)")

  verify(m.render)
}
```

- `verify` is in `std/test`. The test fails when the text differs from the approved one, or when there is none. The report shows the lines that differ.
- The runner gives what `verify` needs, so the test needs no `Fs`.
- A test with more than one result names each: `verify(m.render, name: "message")`. `verifyBytes` compares `Bytes`.
- `verifyCount(n)` compares a number that is the same on every run, as the size of a file. It fails when `n` is more than 2 percent above the approved one, or what `percent:` says. Each target has its own file, `name.linux-x64.count`, and `sndl test` names each count that moved by a thousandth or more.
- The approved copies are in the folder `baselines/` at the package's root, under the test file's path and the test's name. They are committed, and never published.

```
baselines/tests/messages/
  a-missing-name-is-reported.txt
```

- A file's name has the letters `a` to `z`, digits and `-` of the test's name. Two results of one name in a run are a `bug`.
- A file `name.windows.txt` or `name.linux-arm64.txt` wins over `name.txt` on that target. A result cannot be named after a target.
- `\r\n` in an approved text is read as `\n`.
- A run writes a result that differs under `out/received/`, and never into `baselines/`. `sndl test --accept` takes the results of the run as approved.
- An approved file that no test asks for fails a run of the whole package. `--accept` removes it. A run of one file does not look for such files. The file of a test that did not pass, or was skipped, counts as used, and so does one that is for another target.

## What is still alive

A program frees a value once nothing uses it. Two values that hold each other are never freed ([Memory model](../spec/24-memory-model.md)). `sndl test` counts the objects, and names after the totals each test that left some.

```
alive: 2 objects after the test
  `parity` in tests/a.sndl
alive: 2 objects at the end of the run
```

Each `alive:` is one line in the output. The first is broken here for the page.

- Nothing is printed when no object is alive at the end of the run.
- The report does not fail the run.
- A module value is freed at the end of the run. Its objects are not counted for the test that is the first to use it.
- A test that did not pass is not named. What it left is in the last line.
- A `Weak` in place of one of the links of a cycle frees it.

The report has only the number of the objects that are alive, not their types. A test has no way to assert that it leaves nothing.

## Benchmarks

```
@bench
@cases(10, 1000, 100000)
test "parse lines" (n: Int) {
  let lines = sample(n)  // setup, not timed
  measure { lines.map(parse) }
}
```

- The runner handles warm-up, iteration counts and statistics.
- Allocation is an effect, so a counting provider reports exact allocations per iteration.
- Counts that are the same on every run are compared with a baseline in `baselines/bench/`, kept for each target: allocations, bytes allocated, and instructions where the machine can count them. More than 2 percent above it fails the run. `sndl bench --accept` takes the new numbers.
- Time differs between machines and from run to run, so it is never kept in the package. `sndl bench --save before` and `--against before` compare two runs on one machine.

## Load tests

A load test is a tagged test that uses a `drive` function and real providers.

```
@tags(load)
@uses(staging)
test "checkout holds 200 requests a second" {
  let report = drive(rate: 200.perSec,
                     for: 60.sec) {
    let c = login(arbitrary<User>())
    checkout(c)
  }
  assert report.p99 < 300.ms
  assert report.errorRate < 0.01
}
```

- Each simulated user is a task, and green threads keep tens of thousands of them cheap.
- Named exits are counted by name, which gives an error breakdown for free.
- The same scenario under a fake `Net` and the deterministic scheduler runs in-process as a fast model check.

End-to-end tests are not designed yet. They would be tests with real providers and a fixture that starts the system.
