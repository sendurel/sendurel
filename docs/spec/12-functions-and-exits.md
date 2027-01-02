# Functions and exits

A function returns through its primary exit or through one of its named alternate exits. There is no exception mechanism.

```
fn parse(s: Str): Int | bad: ParseError =
  if s.isEmpty then exit bad(Empty)
  ...

let a = parse(text)         // propagates
let b = parse(text) orelse 0  // default
let c = parse(text)
  on bad(e) =>    // handle
    info(e)
    0
```

- An exit that is not handled must appear in the caller's signature. Inside a module this is inferred.
- A public signature is complete: an exit it does not list is a compile error.
- A private function that writes no exits has them inferred, even when it writes its result type.
- A private function may write some of its exits and end them with `| ..`, which means: and whatever else the body takes. Without `| ..`, the exits it writes are all it has. A public function still lists every exit.

```
fn load(id: Id): User
    | unknown
    | .. =
  let raw = fetch(id) // its exits too
  if raw.isEmpty then exit unknown
  decode(raw)
```

- Private functions that call each other have their exits inferred together. An `on` clause that binds the value of an exit needs its type. When the exit comes only from such a group, one function of the group writes it.

```
fn even(n: Int): Bool =
  odd(n - 1)
    on low(v) => v == 0

fn odd(n: Int): Bool | low: Int =
  if n < 0 then exit low(n)
  even(n - 1)
// without `| low: Int` on odd,
// the type of v is not known
```

- An exit that is written and never taken is allowed on a public function and a warning on a private one.
- `orelse` handles every alternate exit with one value. `on` handles a named exit.
- After a chain of calls, one `orelse` takes the exits of every call in it. The compiler warns where it takes exits of different names from more than one call, since an `orelse` meant for the last call would hide an error of an earlier one. An `on` clause for each exit says which is meant.
- One call may have `none` and an exit of another name, as `| none | fail: Str`. An `orelse` after it takes both, so a fault reads as no value. The compiler warns there too. `on none =>` takes the one that is meant, and the other goes on.
- Exits are not only for errors. A function can use one to report a cheaper outcome:

```
fn filter<T>(xs: List<T>, keep: T -> Bool)
    : List<T>
    | same

let ys = filter(xs, isValid)
  on same => xs   // nothing allocated
```

**Several exits of one call** are handled with one `on` clause each, one per line. An exit with no clause passes on to the caller.

```
let inv = find(id)
  on missing => return notFound()
  on fail(e) => return unavailable(e)
```

**A value that might be missing** has two forms, each with its own job.

- A function that may have no result takes an exit. It does not return an `Option`.
- `Option<T>` is for data: a field or an element that may be absent, and what a JSON `null` becomes.
- `opt.get` takes the exit `none`, so an `Option` is used like any call. `toOption { find(id) }` goes the other way. It turns the exit `none` into `None`, and every other exit passes on.

```
data User =
  (name: Str, manager: Option<User>)

let boss = user.manager.get orelse ceo
let item = find(id) orelse return notFound()
```

- The library uses two names for this. `none` means there is nothing to find, as in `m.get(k)` and `xs.at(i)`. `empty` means a collection has no element to give, as in `xs.pop()`.
- The first rule is a convention. A function that returns an `Option` still compiles, and its callers write `.get`.

**A block after `orelse`.** When the `orelse` of a call ends its line, the indented lines below are its block, as they are after `on name =>`. The block gives the value or leaves.

```
let clo = env.funs.get(key) orelse
  native(name, args, env)
  return
```

- With an expression on its line, `orelse` is as before: `find(id) orelse 0`.
- An assignment may stand there too, as after `on name =>`: `let _ = f() orelse n += 1`.
- The block runs outside the call, as the body of an `on` clause does.

**Nothing to handle.** An `orelse` after an expression that can take no exit is a compile error. So is an `on` clause for an exit the expression cannot take.

```
let m: Option<User> = user.manager

let a = m orelse ceo      // error
let b = m.get orelse ceo  // accepted
```

- The mistake it catches: `orelse` written on an `Option`. Without the rule the `Option` came back unchanged, and the failure showed far from the line.
- The `orelse` of a `let` whose pattern might not match is still accepted, since it also runs when the pattern fails.
- This is a rule of the checker.

**One exit name from two sources.** An exit is known by its name. An `on` clause handles every exit of that name in the expression before it, from any call inside it.

```
let r = timeout(1.sec) {
  timeout(2.sec) { slow() }
}
  on late => 0   // either timeout
```

To tell the two apart, handle the inner one inside.

```
let r = timeout(1.sec) {
  timeout(2.sec) { slow() }
    on late => fallback()
}
  on late => 0   // only the outer
```

**A callee's exit under the caller's name.** An exit that is not handled passes on when the caller declares the same name, and nothing marks the line. No warning is given.

- Layers of a parser pass one exit `bad` on this way, on purpose.
- The price: two unrelated exits of one name that carry no value can meet silently. Handle the callee's exit at the call when its meaning differs.

**One exit name has one type in a function.** A function that would let `bad: IoError` through from one call and `bad: ParseError` from another is a compile error at the function, written or inferred. It handles one of them, or maps it with `on` and `exit`.

**An exit declared with no type carries no value.** A value may leave only by an exit whose type is written, and an exit with a type needs its value.

```
fn total(xs: List<Str>): Int
    | bad: ParseError =
  xs.fold(0, (a, x) => a + parseInt(x))
```

Written `| bad`, the line above is a compile error: `parseInt` lets a `ParseError` out by `bad`.

**A bug and a cancellation are not exits.** An exit may not be named `bug` or `cancel`: no `on` or `orelse` takes them.

```
// error: an exit named bug
fn half(n: Int): Int | bug: Str =
  if n % 2 == 1 then exit bug("odd")
  n / 2
```

**One exit name with two types.** When two calls in one expression have an exit of the same name with different value types, a clause that binds the value is a compile error. Split the expression, so that each exit is handled where its type is known. A clause that binds nothing is accepted, as `orelse` is.

```
// error: `bad` has two types here
json.decode<Draft>(body.decode)
  on bad(e) => return badRequest()

// write
let text = body.decode
  on bad(e) => return notText()
let draft = json.decode<Draft>(text)
  on bad(e) => return badRequest(e.path)
```

Exits of one name and one type can share a clause. A clause that binds nothing can share it whatever the types.

```
json.decode<Draft>(body.decode)
  on bad(_) => return badRequest()
```

**Type variables are declared.** A generic function names its type variables in angle brackets after its name, as in `fn walk<T>(t: Tree<T>)`. A type variable is never implied.

**A function called on a type name** has the type in its name.

```
pub fn List.repeat<T>(x: T, n: NonNegInt)
    : List<T> =
  ...

let row = List.repeat(0, 8)
```

- The call names the type, as `HttpStatus.from(299)` does. It is not a dot call on a value.
- The function is declared in the module of the type.

**The shape of a signature.** The primary exit comes first. Every named exit follows with its own bar, the way the cases of a `data` type are written. A `needs` clause comes last.

```
pub fn find(id: Id): Item
    | missing
    | fail: DbError
    needs Db

fn now(): Instant needs Clock
fn copy(src: Path, dst: Path) | io: IoError
```

- `Item` is the primary exit, the normal return.
- `missing` is a named exit that carries no value. `fail: DbError` is a named exit that carries one.
- The parentheses of the parameters are always there: `fn now()`. Only a statement function has none.
- `needs` lists the effects and givens the function requires, separated by commas. See Effects and providers.
- A type variable has no bound of its own: `<T: Eq>` is a compile error, and `needs Eq<T>` says it.
- A function with no primary value leaves the type out, as `copy` does.
- A function that writes no result type gives no value. If its last line has a value, and that value is not the result of a `@discardable` function, it is a compile error, and the message says to write the result type.
- A short signature fits on one line. When it wraps, each exit and the `needs` clause get a line of their own.
- A function type is written the same way: `Uri -> Page | net: NetError needs Net`.

**Leaving a function.** There are three ways out, each with one spelling.

- The value of the last expression is the result. No keyword is needed.
- `return v` leaves early through the primary exit.
- `exit name(v)` leaves through a named alternate exit.

```
fn sign(n: Int): Str =
  if n < 0 then return "negative"
  if n == 0 then return "zero"
  "positive"
```

`return` is only for leaving early. The last line never needs it.

**Inside an `on` clause** there are three choices, and they mean different things.

```
let id = parse(req.path[1])
  on bad(_) => 0
// substitute: id becomes 0, carry on

let id = parse(req.path[1])
  on bad(_) => return badRequest()
// finish the function normally

let id = parse(req.path[1])
  on bad(e) => exit invalid(e.message)
// fail the function through its own exit
```

- A plain value replaces the result of the failed call, so it must have that call's type.

**An `on` clause may have a pattern** on the exit's value, and one exit may have several clauses. They are tried in order. If none fits, the exit passes on.

```
let s = status(host)
  on fail(Down) => "down"
  on fail(Unknown(k)) => "code {k}"
// any other fail passes on
```

**An `on` clause gives the value of the expression it follows.** It handles its exit wherever a call inside that expression takes it. Its value replaces the value of the whole expression, so it has that expression's type. For a single call, as above, this is the same rule.

```
Loaded(fetchOne(u))
  on net(e) => Failed(u, e)
```

- `fetchOne` takes `net`, and the clause handles it.
- `Failed(u, e)` replaces `Loaded(...)`, so it is an `Outcome`, not the type of `fetchOne`.
- `return` turns a failure into a result. The function's signature gains nothing: a 400 response is an ordinary `Response`.
- `exit` translates a failure into another failure. The signature gains `invalid`, and every caller must handle it.

**A function that must end** is marked `@total`. The compiler proves that it ends, or refuses it. The mark is opt-in, as `@inplace` is.

```
@total
fn size<T>(t: Tree<T>): Int =
  match t
    Leaf       => 0
    Node(l, r) => 1 + size(l) + size(r)

@total
fn gcd(a: Int, b: Int): Int =
  if b == 0 then a
  else gcd(b, a % b)
// error: `b` is not taken out of
// a parameter by a pattern
```

A `@total` function is a compile error unless all five hold.

1. Recursion is structural. Every call of the function itself, or of a function in its group, passes in one fixed position a value that a pattern took out of the parameter in that position.
2. Loops are bounded. A `for` walks a `List`, `Map`, `Set`, `Array`, a text, a slice or a range written with both ends. There is no `while`, no `loop` and no `for` over a generator.
3. It calls only total functions. A public function is total when it is marked. A private one is total when the check passes, with no mark. So is a given that `derives` makes; another given is total when it is marked.
4. It needs no effect.
5. A function, an object or a given it is passed is assumed to end. `map(xs, f)` is total given that `f` is.

- The parts of a parameter are what a pattern, a field or a `for` takes out of it: `for k in r.kids` gives parts of `r`.
- The position may differ when every argument is a part of some parameter, as in `same(m, l)` for `same(a, b)`.
- The check refuses some functions that do end, as `gcd` above. The way round is a bounded loop, as `for _ in 0..limit`.
- It refuses what it does not follow: `handle`, `with`, `use`, `select`, tasks, `unsafe`, an object that calls itself, and a function kept in a module value.
- The mark stands on a function of a module. The local functions in it are checked with it.
- `@total` promises that a function ends. It does not promise that it raises no `bug`, and it gives no bound on time.
- The functions of core carry the mark where the check passes.
- Every given of `Eq`, `Ord` and `Hash` in core and `std/` is `@total`: a loop in `less` or `hash` hangs every `Map` of the type. A program's own givens are not asked, and may carry the mark.
- On a given the mark stands above it, and every operation of the given is checked.

```
@total
given Eq<Point> =
  .eq(a, b) => a.x == b.x and a.y == b.y
```

- Taking the mark off a public function breaks its callers.
- The check runs after types are known.
- The check has no way out. A function that it cannot follow does not carry the mark.
