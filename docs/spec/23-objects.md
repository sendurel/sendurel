# Objects: codata and self

Object-oriented code is codata plus self-reference. There are no classes and no inheritance. An interface is a codata type, an object is a codata value, and a constructor is an ordinary function that returns one.

## An object

```
codata Shape =
  .area: Float
  .name: Str

fn circle(r: Float): Shape =
  .area => 3.14 * r * r
  .name => "circle"

fn square(side: Float): Shape =
  .area => side * side
  .name => "square"
```

- `circle` plays the part of a class and its constructor. The values it captures, here `r`, are the private fields.
- Nothing outside can reach `r`. Only the observations of `Shape` are visible.
- Any value of type `Shape` can stand where a `Shape` is wanted. That is all the polymorphism there is.

**When a clause runs.** An observation runs its clause when it is made. A clause that gives an object runs up to that object, and no further. So `s.tail` runs the whole clause of `.tail` at once, also a test that decides what the tail is. A tail whose work waits until it is observed is written as an object that does the work in its own clauses:

```
fn later<T>(
    force: keep {Stream<T>}): Stream<T> =
  .head => force().head
  .tail => later(() => force().tail)
```

- `later(() => rest(xs))` gives a stream at once. `rest(xs)` runs when its head or its tail is observed.
- The library has no such function. It cannot be written once for every codata type, and it is a few lines for one.

```
let shapes = [circle(1.0), square(2.0)]

for s in shapes
  print("{s.name}: {s.area}")
```

## Self

Inside a clause, `self` is the object the observation was called on. It lets one observation use another.

`self` is not a keyword. It is a named parameter that every observation has without declaring it, and its default is the receiver. A call such as `r.name` passes `r` as `self`.

```
fn rect(w: Float, h: Float): Shape =
  .area => w * h
  .name =>
    let big = self.area > 100.0
    if big then "big rect" else "rect"
```

A default in the codata type can use `self` as well. An object supplies the observations that have no default, and may replace one that has.

- A missing clause is a compile error, unless the observation has a default or `..inner` forwards it.
- A clause for an observation the type does not have is a compile error, and so is a second clause for one.
- A clause takes only the exits its observation declares.
- An observation or an operation may have type variables of its own, as in `.pick<U>(x: U): U`. Each stands for a type that the clause does not know: the caller chooses it. So the clause can pass such a value on, store it for the call and give it back, and `.pick(x) => 5` is a compile error. A clause of `handle` has the same rule for what it gives `resume`.
- To do more with such a value, the observation or the operation asks for a given in a `needs` of its own. The caller supplies it from the types of its arguments, and the clause uses it.

```
codata Writer =
  .text<U>(x: U): Str needs Show<U>

fn tagged(tag: Str): Writer =
  .text(x) => "{tag}: {x}"

tagged("id").text([1, 2])  // id: [1, 2]
```

```
codata Source =
  .next(): Int

fn source(s: Str): Source =
  .next() => parseInt(s)
// error: next declares no bad
```

```
codata Shape =
  .area: Float
  .name: Str
  .describe: Str =
    "{self.name}, area {self.area}"

fn square(side: Float): Shape =
  .area => side * side
  .name => "square"
  .describe => "a square of side {side}"
```

A default reaches a sibling in one of two ways, by the kind of codata. An observation that is called on an object uses `self`, as above. An interface whose operations take their values as parameters, such as `Ord`, calls a sibling by its bare name: `.greater(a: T, b: T): Bool = less(b, a)`.

`circle` gets `describe` from the default. `square` replaces it. This is what an abstract class with a template method does.

**Default implementations.** A codata type can define an observation in terms of the others. An implementation supplies the rest and may override a default. A default writes the types of its parameters and its result, as every operation does.

```
codata Ord<T> needs Eq<T> =
  .less(a: T, b: T): Bool
  .greater(a: T, b: T): Bool =
    less(b, a)
  .atMost(a: T, b: T): Bool =
    not less(b, a)
  .larger(a: T, b: T): T =
    if less(a, b) then b else a

given Ord<Version> =
  .less(a, b) => a.parts < b.parts
```

A default in an interface may call the operations of an interface it requires.

```
codata Rank<T> needs Ord<T> =
  .rank(x: T): Int
  .best(a: T, b: T): T =
    if less(a, b) then b else a
```

## State

An object that captures a `var` has state. Its type is declared `unique codata`, and a value of it can be moved, but not copied or shared between `par` branches.

```
unique codata Account =
  .balance: Money
  .deposit(amount: Money)
  .withdraw(amount: Money) | insufficient

fn account(opening: Money): Account =
  var total = opening
  .balance => total
  .deposit(amount) => total += amount
  .withdraw(amount) =>
    if amount > self.balance then
      exit insufficient
    total -= amount
```

## Reuse without inheritance

An object reuses another by wrapping it. `..inner` forwards every observation the wrapper does not define.

```
codata Greeter =
  .name: Str
  .greet: Str = "hello, {self.name}"

fn plain(): Greeter =
  .name => "world"

fn loud(inner: Greeter): Greeter =
  .name => inner.name.upper
  ..inner
```

A forwarded observation runs in the inner object, and `self` there is the inner object.

```
let g = loud(plain())

g.name    // "WORLD"
g.greet   // "hello, world"
```

- `greet` was forwarded, so it asked the inner object for its name.
- By default a wrapper does not change what the inner object calls on itself. This is the difference from inheritance, where an overridden method changes the behavior of inherited ones.

**Delegation.** A codata value can forward the observations it does not define to another value. This gives decorators and composition without inheritance.

```
codata Repo =
  .find(id: Id): Item | missing
  .save(item: Item)
  .delete(id: Id)

fn logged(inner: Repo): Repo =
  .save(item) =>
    info("saving {item.id}")
    inner.save(item)
  ..inner
```

`..inner` forwards `find` and `delete` unchanged. Adding an observation to `Repo` later does not break `logged`.

The inner object may have another type. Then every observation that both types have, with the same signature, is forwarded, and the wrapper writes the rest.

```
unique codata Counted =
  .find(id: Id): Item | missing
  .save(item: Item)
  .delete(id: Id)
  .count: Int

fn counted(inner: Repo): Counted =
  var n = 0
  .save(item) =>
    n += 1
    inner.save(item)
  .count => n
  ..inner
```

- An observation of the wrapper that the inner type does not have needs a clause, unless it has a default. A missing one is a compile error.
- An observation that has the name but another signature is not forwarded. It needs a clause too.
- An observation that only the inner type has is left out.

A wrapper that wants the behavior of inheritance passes itself on as `self`.

```
fn loud(inner: Greeter): Greeter =
  .name => inner.name.upper
  .greet => inner.greet(self: self)

loud(plain()).greet   // "hello, WORLD"
```

- The inner `greet` now asks the wrapper for its name.
- A wrapper that was itself handed a `self` passes that one on. Through two such wrappers, the innermost object sees the outermost.
- Only `self` can be passed as `self`, and only from inside a clause. A wrapper gets the power a subclass has, and no other caller does.
- Without that limit any caller could supply a `self` of its own. `withdraw` above checks `self.balance`, and a false `self` would pass the check.

`..inner as self` does the same for every observation the wrapper does not define.

```
fn loud(inner: Greeter): Greeter =
  .name => inner.name.upper
  ..inner as self

loud(plain()).greet   // "hello, WORLD"
```

- `..inner` stays the plain form. The inner object remains itself, which is what a decorator wants.
- `..inner as self` is the form that behaves like inheritance. It brings the same risk: when the author of the inner object changes which observations it calls on itself, the wrapper's behavior changes, and no signature shows it.

**A wrapper that restricts.** A wrapper that takes something away writes out every clause and leaves `..inner` out.

```
codata Store =
  .read(key: Str): Str
  .write(key: Str, value: Str) | denied

fn readOnly(inner: Store): Store =
  .read(key) => inner.read(key)
  .write(key, value) => exit denied
```

- `..inner` also forwards an observation that the interface gains later. If `Store` gains `.remove`, a `readOnly` with `..inner` would pass it through, and nothing would say so.
- Written out, the new observation has no clause, and a missing clause is a compile error. The author of `readOnly` then decides what it does.
- A wrapper that adds something, as `logged` above, is the place for `..inner`.

**Objects with state.** Passing `self` on is allowed for them as well. The inner object then calls back into the wrapper while its own call is still running, as `withdraw` already does when it reads `self.balance`.

- After any call that passes `self`, the object's own `var`s may have changed.
- This is safe for memory. A unique object lives in one task, and a borrow cannot be stored or returned, so the re-entry ends when the call returns.
- The cost is the one every object-oriented language has: an object can be observed in the middle of its own update.

## A fluent builder

A builder needs neither state nor `self`. Each step returns a new object made by the same constructor.

```
codata Request =
  .header(k: Str, v: Str): Request
  .timeout(d: Duration): Request
  .send(): Response | net: NetError

fn request(url: Uri,
           headers: Map<Str, Str> = [:],
           limit: Duration = 30.sec)
    : Request =
  .header(k, v) =>
    request(url, headers with [k: v], limit)
  .timeout(d) =>
    request(url, headers, d)
  .send() => ...
```

```
let page = request(url)
  .header("accept", "text/html")
  .timeout(5.sec)
  .send()
```

- Every step is a value, so a half-built request can be kept and reused for several calls.
- The old object is usually unshared, so its parts are reused in place and little is copied.

## From classes to codata

| In a class-based language | Here |
| --- | --- |
| Interface | A codata type |
| Class and constructor | A function that returns a codata value |
| Private field | A captured value or `var` |
| Method | An observation |
| `this` | `self`, an implicit parameter |
| Abstract method | An observation with no default |
| Template method | A default that uses `self` |
| Inheritance | Wrapping, with `..inner` |
| Calling the base method | `inner.greet(self: self)` |
| Reference equality | None. An id and an `Eq` given |
| Static method | A plain function |

**An observation that takes the object over.** `self` is a borrow, and a borrow cannot be returned, so an object with state cannot return itself. An observation that names `self` in its parameter list takes the object over. The caller cannot use the object afterwards. One state can turn into another this way.

```
unique codata Draft =
  .add(self, line: Str): Draft
  .publish(self): Post

let post = draft
  .add("one")
  .add("two")
  .publish()
// draft is moved, and cannot be used
```

- It is the rule of a dot call on a function whose first parameter is owned: the call moves its receiver.
- The clause names `self` too, and may return it or give it to another function. A clause that leaves `self` out is a compile error.
- `..inner` does not forward such an observation, since it would leave the wrapper without its inner object. The wrapper writes the clause.

```
fn draft(lines: List<Str>): Draft =
  .add(self, line) =>
    draft(lines + [line])
  .publish(self) => Post(lines)
```

## Identity

Objects have no identity to compare. Comparing by where a value is stored would reveal whether it was copied or reused in place, and the language hides that everywhere else.

An object that stands for one particular thing carries an id and compares by it.

```
codata Account =
  .id: AccountId
  .balance: Money

given Eq<Account> =
  .eq(a, b) => a.id == b.id
```

