# Railway-oriented style

The two tracks are built in. The primary exit is the success track and the named exits are the failure track, so no `Result` type and no combinators are needed.

| Railway concept | Here |
| --- | --- |
| Two tracks | The primary exit and the named exits |
| Bind | A `let`, or a chain of calls |
| Map | Calling a plain function on the result |
| Map the error | `on` with `exit` |
| Recover | `orelse`, or `on` with a value |
| Side step (tee) | A statement that handles its own exits |
| Collect all errors | An effect that resumes |
| `Result` as a value | `capture` |

**Bind is a `let`.** Each step runs only if the one before it stayed on the success track.

```
fn register(req: Request): User
    | invalid: Str
    | taken
    | fail: DbError =
  let form  = decode(req)      // invalid
  let email = checkEmail(form) // invalid
  let user  = create(email)    // taken, fail
  user
```

The same pipeline as a chain. `x.f(a)` is another spelling of `f(x, a)`, used for chaining.

```
fn register(req: Request): User
    | invalid: Str
    | taken
    | fail: DbError =
  req.decode.checkEmail.create
```

**Map is an ordinary call.** A plain function applied to a result runs only on the success track.

```
let name  = lookup(id).name.trim.upper
let total = parse(a) + parse(b)
```

**Mapping the failure track** translates one exit into another.

```
let cfg = load(path)
  on io(e) =>
    exit config(Unreadable(path, e))
```

**Recovering** switches back to the success track.

```
let user = cache(id) orelse db(id)
let text = env("PORT") orelse "8080"
let port = parse(text) orelse 8080
```

**A side step** that must not derail the pipeline handles its own exits.

```
sendWelcome(user) orelse warn("mail failed")
```

**Collecting every failure** instead of stopping at the first needs an operation that resumes. `yield` and `toList` do it. They are described under Handlers and generators.

```
fn check(f: Form): Form
    | invalid: List<Str> =
  let errs = toList {
    if f.name.isEmpty then
      yield("name is required")
    if f.age < 18 then
      yield("must be an adult")
  }
  if errs.isEmpty then f
  else exit invalid(errs)
```

**Turning a track into data.** `capture` runs a block and returns its outcome as a value, for the cases where a result must be stored or sent. `.value` puts it back on the tracks.

```
let r = capture { parse(line) }
// r is Done(n) or Bad(e)

let rs = lines.map(l => capture { parse(l) })
let n  = r.value   // takes exit bad again
```

The value has one case for the result, `Done`, and one case for each exit of the block. The case has the name of the exit with a capital letter, and holds the value of that exit. The compiler makes this type from the exits. Nothing is lost: `.value` takes exactly the exits that were captured.

```
let r = capture { find(id) }

match r
  Done(item) => show(item)
  Missing  => notFound()
  Fail(e)  => unavailable(e)
```

- The capital keeps the rule for patterns whole: a capitalized name is a case, and a lower-case name binds. The signature says `| missing`, and the pattern says `Missing`.
- The case for the result is `Done`. It is bare when the block gives no value. An exit may not be named `done`: that is a compile error where the exit is declared.
- A `match` on the value that names a case it does not have, such as `Bad` when the block cannot take `bad`, is a compile error. So is one that has no arm for `Done` or for an exit the block can take; `_` stands for the rest.
- `done` is one word for the normal end everywhere: the case `Done` here, the clause `done` of a handler, and the continuation `done` of a function in the sequent form. Before, the case was `Ok` and the continuation was `ret`.
- The cases appear only in patterns: in a `match`, after `is`, and in a `let` with `orelse`. A captured value is made only by `capture`, never built in an expression.
- A test checks an exit with `is`: `assert capture { parse("") } is Bad(Empty)`.

- An exit with no value becomes a case with no fields.
- Two captured values compare with `==` when their parts do.
- When the type has to be written, as for a field or a parameter, it lists the result and the exits the way a signature does: `Captured<Item | missing | fail: DbError>`.
- `Result<T, E>`, with `Ok` and `Err`, stays as a plain type for values a program builds itself.

Mapping a failing function over a list without `capture` stops at the first failure: `lines.map(parse)` has the exit `bad`.
