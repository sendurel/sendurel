# Syntax sheet

One canonical example of each construct, copied from the reference. It is given as context whenever tests or examples are generated, so they all use the same spelling.

The reference files decide. When this sheet and a reference file disagree, fix the sheet. When the syntax changes, change both in the same commit.

## Functions and exits

```
fn parse(s: Str): Int | bad: ParseError =
  if s.isEmpty then exit bad(Empty)
  ...

// called on the type name
pub fn List.repeat<T>(x: T, n: NonNegInt)
    : List<T> = ...
let row = List.repeat(0, 8)

fn register(req: Request): User
    | invalid: Str
    | taken
    | fail: DbError =
  let form  = decode(req)
  let email = checkEmail(form)
  create(email)

fn sign(n: Int): Str =
  if n < 0 then return "negative"
  if n == 0 then return "zero"
  "positive"
```

- The last expression is the result. `return` leaves early through the primary exit.
- `exit name(v)` leaves through a named exit. An exit can carry no value: `| same`.
- Each exit has its own bar. `needs` comes last and names the effects and givens a public function requires.

```
pub fn find(id: Id): Item
    | missing
    | fail: DbError
    needs Db
```

- A private function may write some exits and end with `| ..`: and whatever else the body takes.

```
fn load(id: Id): User
    | unknown
    | .. =
  decode(fetch(id))
```

- The functions of a block see each other in any order.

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

## Handling exits

```
let a = parse(text)         // propagates
let b = parse(text) orelse 0  // default
let c = parse(text)
  on bad(e) =>    // handle
    info(e)
    0

let id = parse(req.path[1])
  on bad(_) => return badRequest()

let id = parse(req.path[1])
  on bad(e) => exit invalid(e.message)

let inv = find(id)
  on missing => return notFound()
  on fail(e) => return unavailable(e)

let s = status(host)   // by pattern
  on fail(Down) => "down"
  on fail(Unknown(k)) => "code {k}"

let cfg = load(path)
  note "loading config {path}"

let r = capture { parse(text) }
let n = r.value   // back on the tracks
let kept: Captured<Int | bad: ParseError> = r

assert parts > 0            // a bug if false

fn later(x: Int): Str =     // not written
  notImplemented()          // a warning

supervise
  on bug(b) =>
    error(b.message)
    restart
  serve(8080, routes)

let n = supervise
  on bug(b) =>
    error(b.message)
    0
  compute()
```

## Data and codata

```
data Shape =
  | Circle(r: Float)
  | Rect(w: Float, h: Float)

data User = (name: Str, age: Int)
  derives Eq, Codec

data Token =
  | Num(value: Int)
  | Word(text: Str)
  | End
  derives Eq        // needed for ==

// a case of one name in two types:
// the type goes before the case
let t = Token.End

codata Stream<T> =
  .head: T
  .tail: Stream<T>

fn nats(n: Int): Stream<Int> =
  .head => n
  .tail => nats(n + 1)

// an observation with a type variable
codata Range =
  .step<R>(make: Range -> R): R

// self is the receiver, an implicit
// parameter
fn rect(w: Float, h: Float): Shape =
  .area => w * h
  .name =>
    let big = self.area > 100.0
    if big then "big rect" else "rect"

resource codata Subscription =
  .close()

// holds a resource, so is one
resource data Session =
  (conn: Connection, id: Int)

pub open data DbError =
  | Timeout | Conflict

data Port = Int where 1 <= it <= 65535

// for a parameter: an Int, checked per call
alias NonNegInt = Int where it >= 0

// with what the condition needs
alias Positive<T> = T where it > 0
    needs Real<T>
alias NonEmpty<C> = C
    where not it.isEmpty
    needs Seq<C => _>

data HttpStatus: U16 =  // cases as numbers
  | Ok = 200
  | NotFound = 404
  | Other(code: U16)   // every other one

let s = HttpStatus.from(299)
let n = s.value
```

## Objects

```
codata Greeter =
  .name: Str
  // a default
  .greet: Str = "hello, {self.name}"

fn plain(): Greeter =
  .name => "world"

// forward the rest to inner
fn loud(inner: Greeter): Greeter =
  .name => inner.name.upper
  ..inner

// forward with this object as self
fn louder(inner: Greeter): Greeter =
  .name => inner.name.upper
  ..inner as self

// another type: what both have
fn named(inner: Repo): NamedRepo =
  .name => "main"
  ..inner

fn logged(inner: Repo): Repo =
  .save(item) =>
    info("saving {item.id}")
    inner.save(item)
  ..inner
```

## Patterns

```
match shape
  Circle(r) if r > 10 => "big circle"
  Circle(_)           => "circle"
  Rect(w, h)          => "rect {w} by {h}"

// one arm for two cases with the same names
match event
  Click(at) | Tap(at) => press(at)
  Key(code: c, ..) => typed(c)

match xs
  []      => []
  x :: xs => f(x) :: map(xs, f)

match tree   // the whole and its parts
  Node(l, _, _, Node(rl, ..) as right) =>
    join(l, popMin(right))

match xs     // a part, in parentheses
  x :: (rest as r) => step(x, r)

match n
  -1 | 0 => "small"
  1..=9  => "digit"
  _      => "other"

match level    // a case by its path
  log.Level.Info => "info"
  _              => "other"

match xs
  [first, ..others] => step(first, others)
  []                => done()

if shape is Circle(r) and r > 10 then
  big(r)

let (x, y) = point
var (lo, hi) = bounds
let Num(n) = token orelse return bad()
let boss = user.manager.get orelse ceo
let (name: n, ..) = user
let op = ops.get(tok) orelse break
let clo = funs.get(key) orelse  // a block
  native(name, args)
  return
let _ = queue.pop()   // drop on purpose
let _ = parse(s) on bad(e) => said = e
```

In a pattern, a capitalized name is a case and a lower-case name binds. Types and cases start with a capital, and every other name with a lower-case letter or an underscore. Names use ASCII letters, digits and the underscore, and do not start with a digit. `$` is reserved for generated names.

## Conditions and loops

```
let size = if n > 100 then Big else Small

if n < 0 then
  info("negative")
else if n == 0 then
  info("zero")
else
  info("positive")

for x in xs
  print(x)

for i in 0..n      // half-open
  step(i)

for i in 1..=n     // inclusive
  step(i)

for (i, x) in xs.indexed
  print("{i}: {x}")

for i in (0..n).by(2)
  step(i)

for i in (0..n).reverse
  step(i)

while nextJob(queue) is Some(job)
  run(job)

loop
  let job = queue.pop() orelse break
  run(job)

// a checked tail call
fn run(s: State): Value | stuck: Str =
  if s is Ret(v, []) then v
  else become run(step(s))

for x in xs
  if x < 0 then continue
  if x > 100 then break
  info(x)

for row in grid
  for cell in row
    if cell == target then exit found(cell)
on found(c) => mark(c)
```

## Calls

```
connect(host, port: 8080)
User(name: "Ann", age: 31)

// a rest parameter and a spread
fn run(cmd: Str, ..args: Str) = ...
run("git", "commit", "-m", msg)
run("git", ..flags)
run("git", "commit", ..flags)
let all = [1, ..xs, 9]

users
  .filter(.age >= 18)
  .sortBy(.name)
  .map(.email)

xs.sort(Descending)
vs.sort(Descending, less: newer)

xs.reverse        // pure: no parentheses
counter.next()    // changes state

xs.map(x => x * 2)
pairs.map((a, b) => a + b)     // each pair

retry(3) { fetch(url) }

transaction { tx =>
  save(tx, order)
  audit(tx, order.id)
}

// a function that is kept
fn lazy<T, ..R>(body: keep {T ..R})
    : Lazy<T ..R>
// ..R: the rest of its signature
//   keep {T ..R}        exits and effects
//   keep {T | ..X}      exits only
//   keep {T needs ..E}  effects only

// a pack: all the parameter types
fn traced<T, ..P, ..R>(
    f: keep (..P) -> T ..R)
    : (keep (..P) -> T ..R needs Log) =
  (..args) =>
    info("call")
    f(..args)

alias Handler =
  keep Request -> Response
    | fail: DbError
    needs Db

data Route =
  (path: Str, handler: Handler)

fn require ok: Bool =
  if not ok then fail()

require a != 2
```

`x.f(a)` is another spelling of `f(x, a)`.

A line indented further than the first line of its statement continues it, whatever it starts with. A line at the same column starts something new. Inside `( )` and `[ ]`, line breaks do not count.

```
assert capture { quarter(6) }
  is Odd("3 is odd, from 6")
```

## Effects, providers and handlers

```
effect Clock =
  .now(): Instant

// an argument of an operation may have a
// default, which runs at the call
effect Process =
  .run(program: Str, ..args: Str,
       input: Bytes = b""): Output

fn fixed(t: Instant): Clock =
  .now() => t

with Clock = systemClock()
with Db    = postgres(conn)
overdue(42)

with Db = tx          // only the block
  save(order)
  audit(order.id)

fn under<A, T>(a: A, body: {T needs A}): T
    needs Effect<A> =
  with A = a          // `A` stands for one
  body()

let t  = now()         // an operation
let t2 = Clock.now()   // the full form

effect Yield<pinned T> =
  .yield(x: T)

// an operation that may be resumed
// more than once
effect Coin =
  @multishot
  .flip(): Bool

fn toList<T>(body: {() needs Yield<T>})
    : List<T> =
  handle body()
    .yield(x) => x :: resume()
    done      => []

toList { yield(1); yield(2) }

// an exit of the handled block
handle parse(src)
  .yield(t) => t :: resume()
  done      => []
  on bad(e) => []

let squares = toMap {
  for x in xs
    yield((x, x * x))
}
let seen = toSet { walk(tree) }

// resume kept as a value: a unique
// Resume, used once; copy() gives another
fn begin<T>(
    body: unique keep {() needs Yield<T>})
    : Step<T> =
  handle body()
    .yield(x) => More(x, resume)
    done      => End

let k2 = k.copy()
k.resume(())

// a generator, one value at a time
var p = pull { squares(10) }
let Some(one) = next(!p) orelse return

// a call as data, an operation as a value,
// and one handler over a whole effect
let c: Call<Db> = .find(42)
match c
  .find(id) => id
  .save(_)  => 0

fn logged<E>(inner: E): E
    needs Effect<E>, Log =
  answering { c =>
    info("call {c.text}")
    c.send(inner)
  }

let a = reply(Db.find, draft)

// the clause for each operation of an
// effect that has no clause of its own
handle body()
  .save(d) => resume(0)
  call(c: Call<Db>) =>
    log(c.text)
    resume(c.pass())

// the clause for each call of a rest
fn traced<T, ..R>(body: {T needs ..R})
    : T needs ..R, Effect<..R> =
  handle body()
    call(c: Call<..R>) =>
      log(c.text)
      resume(c.pass())
```

## Resources and state

```
fn copy(src: Path, dst: Path) | io: IoError =
  use a = open(src)
  use b = create(dst)
  b.writer().write(a.reader().readAll())

fn export(path: Path) | io: IoError =
  status("exporting")
  defer { status("idle") }
  use f = create(path)
  f.writer().write(render())

// also one expression, or lines below
defer status("idle")
defer
  count -= 1

// a tuple: each resource part is closed
fn scratch() | io: IoError needs Fs =
  use (p, f) = createTemp("tmp", "")
  f.writer().write(render())

// a provider that owns a resource: its
// `with` closes it
fn openDb(url: Str): resource Db =
  use c = connect(url)
  .find(id) => c.query(id)

with Db = openDb(url)

// a value that must be finished: `use`
// closes it on an exit, a bug and a cancel
@finish
resource codata Tx =
  .insert(u: User) | db: DbError
  .close()

fn save(db: &Db, u: User) | db: DbError =
  use tx = db.begin()
  tx.insert(u)
  tx.commit()   // on each normal way

// a `for` that owns each item
for tx in txs.taken
  tx.commit()

fn sum(xs: List<Int>): Int =
  var total = 0
  for x in xs
    total += x
  total

// an object that captures a var:
// its type is marked unique
unique codata Counter =
  .next(): Int

fn counter(start: Int): Counter =
  var n = start
  .next() =>
    n += 1
    n

// a type with no fields says its kind
@builtin pub unique data Lazy<T ..R>

var attempts = 0
retry(3) { attempts += 1; fetch(url) }
let ids = words.map(w => intern(!table, w))

let xs = drain(&c, 3)   // lend
let ch = &s.child       // a name for a borrow

// a function gives back a borrow of
// what it is lent
fn leftOf(p: &Pair): &Counter = p.left
let c = leftOf(&p)      // holds `p`
// a generator that lends what it yields
fn each(b: &Bag)
    needs Yield<&Counter> = ...

let buf = Array<U8>(64)  // zeros
buf[0] = 7               // no var needed
let names = Array<Str>(3, fill: "")
fn checksum(bytes: &[U8]): U32 = ...
fn sort(xs: ![Int]) = ...
let header = &buf[0..16]   // reads
let body   = &buf[16..]
let win    = !buf[16..]    // stores

// a vector: 16, 32 or 64 bytes of lanes
let v: F32x4 = [1.0, 2.0, 3.0, 4.0]
let w = v * 2 + F32x4.splat(0.5)
let m = w.gt(v)          // Mask<F32, 4>
let most = m.select(w, v)
let n = U32x4.splat(7) +% [1, 2, 3, 4]
sort(!nums[..n])           // the call says so
// a list too: `&xs`, and `!xs` of a `var`
var xs = [3, 1, 2]
sort(!xs[1..])             // [3, 1, 2]
// a type with a slice in it is a borrow
data Window = (items: &[Int], at: Int)
let w = Window(&xs, 1)     // holds `xs`

fn pop<T>(xs: !List<T>): T | empty = ...

var todo = [1, 2, 3]
let x = pop(!todo)      // in-out
fix(!f.buf[i].arg[0])   // a place
let y = todo.pop()      // the same call
```

## Concurrency

```
fn page(id: Id): Page | fail: Error =
  par
    u = fetchUser(id)
    o = fetchOrders(id)
  render(u, o)

let r = race
  fetch(mirrorA)
  fetch(mirrorB)

scope s
  loop
    // the task owns the connection
    s.spawn(l.accept()) { conn =>
      use c = conn
      respond(c, routes)
    }

timeout(2.sec) { get(u) }
  on late => exit net(TimedOut(u))

scope s
  let ch = channel<Job>(16)
  s.spawn {
    for j in jobs
      ch.send(j) orelse break
    ch.close()
  }
  for i in 1..=4
    s.spawn {
      for j in ch.drain()
        work(j)
    }

// a channel of resources: the scope closes
// what is left
scope s
  let ch = s.channel<Conn>(16)
  s.spawn {
    loop
      use c = ch.receive() orelse break
      respond(c, routes)
  }
  ch.send(l.accept()) orelse ()

shield {
  charge(order)
  tx.commit()
}

// in a test: virtual time
let sched = deterministic(seed: 1)
with Async = sched
with Clock = sched.clock
```

```
select
  j = jobs.receive() orelse return
    => run(j)
  out.send(next) if ready
    => ready = false
  sleep(50.ms) => info("late")
```

## Search

```
fn triple(n: Int): (Int, Int, Int) =
  let a = choose(1..=n)
  let b = choose(a..=n)
  let c = choose(b..=n)
  require a*a + b*b == c*c
  (a, b, c)

let one = search.first { triple(20) }
let all = search.all   { triple(20) }

either
  "heads"
or
  "tails"
```

## Values, updates and text

```
let u  = User("Ann", 31, ["admin"])
let u2 = u with (age: 32)
let m  = ["a": 1, "b": 2]

let u3 = u with (
  address: (city: "Szeged")
)
assert p with (y: 5) == q   // binds tightly
let next = settings
  with ["theme": "dark"]

var seen = Set([start])
seen .= add(m)   // seen = seen.add(m)

let ys = xs with [2: 99]   // one element
let b2 = b with (slots: [3: x])
var heap = [5, 3, 8]
heap[0] = 9      // heap = heap with [0: 9]
grid[r][c] = v   // any fields and indexes
var ages = ["ann": 30]
ages["bob"] = 41
ages["bob"] += 1   // reads, then stores
m[i, j] = 2.0    // the key is (i, j)

// a type of a library: IndexStore
given IndexStore<Grid, Int => Int> =
  .store(g, i, v) => ...
// the same word on a keep type
// and on a type variable
fn ticker(): unique keep () -> Int
fn push<unique T>(xs: !List<T>, x: T)
// a `resource T` may be a resource too, and
// a `pinned T` of any type
fn hand<resource T>(c: Channel<T>, x: T)
fn keepAll<pinned T>(xs: !List<T>, x: T)

grid[3] = 7

@inplace var dist: Map<Node, Int> = Map.empty
dist = dist with [n: 0]

var big = List<Int>(capacity: 1000)
var raw = Bytes(capacity: 1000)

let s   = "area {a}"
let t   = "{price:.2} {id:08x}"
let dir = r"C:\temp\new"
let say = r#"say "hi""#   // own delimiter
let c   = 'a'
let nl  = '\n'
let get = b"GET "
let dash = b'-'           // a U8
let req = get + path.bytes
let b0: U8 = req[0]
let out = Bytes([0x01, 0xFF])

let cs   = "héllo".chars.toList
let s2   = Str(cs)
let word = text[start..end]  // byte offsets
let rest = text[start..]
let head = xs[..mid]
for (at, c) in text.offsets
  check(at, c)
let lit = "a \{ brace"

let q2 = """
  select *
  from users
  """
let re = r"""
  \d+\.\d+
  """

let price: Decimal = 19.99
let shown = "{price:.1}"   // 20.0
let small = x.toI32      // bug if too big
let maybe = x.tryI32 orelse 0
let low   = x.wrapI32    // keeps low bits

let n = 1_000_000
let h = 0xFF
let b = 0b1010
let o = 0o755
let f = 2.5e-3
let none: Map<Str, Int> = [:]
let q = sql"""
  select * from users
  where id = {id}
  """

let city: KeyPath<User, Str> =
  .address.city
let seconds = pairs.map(.1)
let config = lazy { parse(read(path)) }
```

## Operators

```
and  or  not      Bool only
**                power, right-associative
/  %              floored on integers
+%  -%  *%        wrap on overflow
&  |  ^  ~        bitAnd bitOr bitXor bitNot
..   ..=          half-open, inclusive
::                list cons
+                 also joins lists, strings
+=  .=            update a var
1 <= x <= 9       comparisons chain
```

## Givens

```
codata Show<T> =
  .show(x: T): Str
  .literal(x: T): Str = show(x)

given Show<Money> =
  .show(m) => "{m.amount} {m.currency}"

fn describe<T>(xs: List<T>): Str =
  xs.map(show).join(", ")

// an interface that requires another
codata Ord<T> needs Eq<T> =
  .less(a: T, b: T): Bool

  // a law, tried by sndl test
  law irreflexive(a: T) =
    not less(a, a)

// a given chosen by the result type
let s: Str = neutral()

// a given that depends on another
given<T> Show<List<T>> needs Show<T> =
  .show(xs) =>
    "[" + xs.map(literal).join(", ") + "]"

// a given with nothing to write
given Number<Vec3>

// an operator through a given
given Add<Vec3, Vec3 => Vec3> =
  .add(a, b) =>
    Vec3(a.x + b.x, a.y + b.y, a.z + b.z)
```

```
// named givens, used only where named
given Eq<Str> as noCase =
  .eq(a, b) => a.lower == b.lower
given Ord<Str> as noCase =
  .less(a, b) => a.lower < b.lower

var tags: Set<Str by noCase> = Set.empty

// a field that names a given for a derive
data LegacyOrder =
  (id: Int,
   placed: Instant by unixSeconds)
  derives Codec
```

## The entry point

```
// main is found by its name. The
// parameter and the result are optional.
fn main(args: List<Str>): U8 =
  let name = args.first orelse return 2
  print("Hello, {name}!")
  0
```

```
#!/usr/bin/env -S sndl run
// a program of one file: the lines outside
// its declarations are the body of `main`
//: [dependencies]
//: "acme/csv" = { path = "../csv" }

import acme/csv

let limit = 3   // constant: of the module

fn shout(s: Str): Str = "{s.upper}!"

let words = args.map(shout)
for w in words
  print(w)
if words.size > limit then return 2
```

## Modules

```
// src/billing/ids.sndl

import std/random
import std/time.calendar as cal
import billing.tax
import billing { Invoice, total as sum }
import billing.tax { * }
import std/log { *, minLevel }
// braces give the prefix too: `log.warn(x)`

// passes the name on as this module's own
pub import billing.rates { Rate }

pub opaque data InvoiceId = InvoiceId(Int)
pub alias Cents = Int

pub fn number(id: InvoiceId): Int =
  match id
    InvoiceId(n) => n

// one name, once per first parameter type
pub fn has<T>(s: Set<T>, x: T): Bool
pub fn has<K, V>(m: Map<K, V>, k: K): Bool

let roll = random.int(1..=6)

// a module-level value
pub let pi: Float = 3.141592653589793
```

## Compile time

```
// `as` names the record type of the note
annotation route(method: Method,
                 path: Str) as Route
  on fn

@route(Get, "/invoices/:id")
fn getInvoice(req: Request): Response = ...

// read back in a comptime block
let routes: List<Route> = comptime {
  package.functions(annotated: route)
    .map(f => f.note)
}

// a derive: ordinary code, run for each
// type that derives it
derive Eq<T> =
  match shape<T>
    Record(fs) =>
      .eq(a, b) =>
        for f in fs    // copied per field
          if f.of(a) != f.of(b) then
            return false
        true
    Union(cs) => ...
    _ => reject("no Eq for this type")

data User =
  (@name("user_id") id: Int, name: Str)
  derives Eq

// in a derive: the annotation of a field
let key = f.note(name).text orelse f.name

// an annotation of another module,
// through the prefix of its import
data Options =
  (@cli.flag("-v") verbose: Bool)

@discardable   // the result may be dropped
pub fn expectBug<T>(body: {T}): Bug

@builtin         // the compiler supplies it
pub fn byteSize(s: Str): Int
@builtin pub opaque data Regex
@builtin pub let hostFs: Fs
@builtin given Seq<Chars => Char>

@inline          // put in place of a call
fn rotl(x: U32, n: U32): U32 =
  x << n | x >> (32 - n)

@specialize      // a copy for each set of types
fn larger<T>(a: T, b: T): T needs Ord<T> =
  if a < b then b else a

@total           // must end, or an error
fn size<T>(t: Tree<T>): Int = ...

@obsolete("use totalWithTax")
pub fn total(i: Invoice): Money = ...

let crc = comptime { buildTable() }

// more than 1 million steps
@limit(steps: 50_000_000)
let big = comptime { buildBigTable() }

// source for the module, from a block
include comptime {
  proto.module(embed<Str>("data/a.proto"))
}

let schema: Str =
  embed("data/schema.sql")

fn info(msg: Str, at: Site = callSite()) =
  ...
let label = nameOf(retryCount)

// quoted code: the argument with its source
fn find(p: Code<User -> Bool>): Str =
  "where {p.text}"
find(u => u.age >= 18)

@file:when(build.target.os == Linux)

// a foreign function, and a call of it
@lastError
extern "C" blocking
fn read(fd: CInt, buf: Ptr<U8>,
        n: CSize): CLong

let (n, err) =
  unsafe read(fd, buf.ptr, 64)

// the error of the Windows system
@systemError
extern "C" lib "kernel32"
  @symbol("CloseHandle")
  fn closeHandle(h: Ptr<U8>): CInt

extern "C" lib "z"
  @symbol("crc32")
  fn crc(c: CULong, b: Ptr<U8>,
         n: CUInt): CULong

// a variable number of arguments
extern "C"
  fn printf(fmt: CStr, ...): CInt

// a pointer
let third = unsafe p.offset(2).load()

// a call through a pointer to a function of C
let f = unsafe q.cast<(CStr, ...) -> CInt>()
let n = unsafe f("%d", 1)

// functions that the program finds as it runs
extern "C" late "gl"
  fn glClear(mask: CUInt)

let lib = unsafe Library.open("libGL.so.1")
let missing = unsafe bindLate("gl",
  name => lib.find(name))

// a value that C carries as its user pointer
let k = Kept<keep Int -> Int>(n => n + 1)
unsafe onEvent(event, k.ptr)
let g = unsafe Kept.at<Int -> Int>(user)
k.release()

// a data type with the layout of C
@layout(C)
data Timeval = (sec: CLong, usec: CLong)

// an array in a struct
@layout(C)
data Pad = (n: CInt, axes: Array<F32, 6>)

// a union, built from one member
@layout(CUnion)
data Event = (kind: U32, time: Timeval)
let e = Event(kind: 1)

// the address of a field
let sec = unsafe p.field(.time.sec)

// one by value
extern "C"
  fn later(t: Timeval): Timeval

// a function that C calls
export "C" fn answer(): CInt = 42

// a function in assembly, with a table
@when(build.target.arch == X64)
extern "sysv64"
  fn at(i: I64): U32 =
    asm(r"""
      lea rax, [rip + {t}]
      mov eax, dword ptr [rax + rdi*4]
      ret
      """, t: table(squares))

// it needs a feature of the processor
@cpu(Crc32cNi)
extern "sysv64"
  fn step(c: U32, w: U64): U32 =
    asm(comptime { stepText() })

let c2 = if cpu.has(Crc32cNi) then
    unsafe step(c, w)
  else plainStep(c, w)

// a block of assembly with operands
@when(build.target.arch == X64)
fn stamp(seed: U64): (U64, U32) =
  unsafe asm(r"""
    rdtsc
    xor {s}, rax
    """,
    s: inout(reg, seed),
    output<U32>(edx),
    k: table(squares),
    n: number(16),
    options: [wipe])

// the default, and a version for a target
fn turn(x: U32): U32 = plain(x)
@when(build.target.arch == Arm64)
fn turn(x: U32): U32 = unsafe rev(x)
```

A value in a type:

```
data Vec<T, const N: Int> =
  (items: List<T>)

fn join<T, const A: Int, const B: Int>(
    x: Vec<T, A>, y: Vec<T, B>)
    : Vec<T, A + B> =
  Vec(x.items + y.items)

// the parameter is a value in the body
fn zeros<const N: Int>(): Vec<Int, N> =
  Vec(List.repeat(0, N))

let v = zeros<3>()
let speed: Qty<m / s> = distance / time
```

## Tests

```
test "total sums the lines" {
  let i =
    invoice([line(2, 500), line(1, 250)])
  assert total(i) == 1250
}

test "empty input is rejected" {
  assert capture { parse("") } is Bad(Empty)
}

// a test file with no manifest imports
// what it uses from std/test by name
import std/test { expectBug }

test "overflow is a bug" {
  let big: I32 = 2_147_483_647

  let b = expectBug { big + 1 }

  assert b.kind is Overflow
}

// arrange, act, assert
test "next counts up" {
  let c = counter(0)

  let first = c.next()
  let second = c.next()

  assert first == 1
  assert second == 2
}

// a mock, installed by its provider
test "approve saves once" {
  let db = mock<Db>()
  db.on(.find(42)).returns(draft)
  db.on(.find(99)).exits(missing)
  db.on(.save(any)).returns(())

  with Db = db.provider
  approve(42)

  assert db.count(.save(any)) == 1
}
```

Each test file starts with the tag line `// kind: run`, or `// kind: reject` for a program that must not compile.

## Comments

```
// An ordinary comment.

/// Documentation for the next declaration,
/// with a link to [total].
///
/// @param(net) A checked tag.
/// @example
///   assert withTax(100) == 127

// src/billing/billing.sndl
//! Documentation for the module,
//! in the file named after it.
```
