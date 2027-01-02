# Calling functions

There are six ways to write a call, and each has one job.

| Form | Example | Used for |
| --- | --- | --- |
| Parentheses | `total(invoice)` | The ordinary call |
| Dot | `invoice.total` | Calling on the first argument, and chaining |
| Statement | `require a != 2` | Functions declared as commands |
| Braces | `retry(3) { fetch(url) }` | Passing a block of code |
| Template | `sql"select ..."` | Passing a string in parts |
| Operator | `a + b` | Givens such as `Add` |

**Arguments** are positional or named. Named ones can follow positional ones, and a parameter can have a default.

```
connect(host, port: 8080)
User(name: "Ann", age: 31)

fn connect(host: Str, port: Int = 443,
           timeout: Duration = 5.sec) = ...
```

- A call gives each parameter that has no default. One missing, or one too many, is a compile error.
- A named argument names a parameter, once. A parameter given by position is not named again.
- When the first argument is named, the argument that names a function's first parameter chooses the function, wherever it stands. If two functions of the name each have their first parameter named in the call, the call is a compile error: no order of the names chooses one. Write the first argument by position.

```
connect("a")             // ok
connect()                // error
connect("a", prot: 80)   // error
connect("a", 80,
  port: 81)              // error
```

**A default is evaluated at the call.** The names in a default are looked up where the function is declared: in its module and among the earlier parameters. The expression runs at the call, once for each call that leaves the argument out, so its effects and exits are the caller's.

```
fn format(x: Decimal, style: Str,
          locale: Locale = userLocale())
    : Str

format(total, "N2")
// userLocale() runs here
// the caller needs CurrentLocale

format(total, "N2", locale: hu)
// needs nothing
```

- An effect or a given that the default uses is needed only by a caller that leaves the argument out. `format` itself does not need `CurrentLocale`.
- A default may name a private function of its module. A name in scope at the call does not change what the default means: a local `less` beside `sort` does not replace the one of `Ord`.
- This is the pattern for an optional locale and an optional comparer: a parameter, with the usual choice as its default.
- The default expression is part of the public signature. Changing it changes what callers need.
- An operation of an effect takes a default by the same rule. Effects and providers shows it.

**A rest parameter** takes any number of arguments of one type. The function sees them as a list.

```
fn run(cmd: Str, ..args: Str) = ...

run("git", "commit", "-m", msg)
run("ls")              // args is []
run("git", ..flags)    // flags: List<Str>
```

- A function has at most one, after its fixed parameters. A block in braces may still follow the call.
- Every argument has the type after the colon. It may be a type parameter: `fn max<T>(first: T, ..rest: T)`. A fixed parameter before it is the way to demand at least one argument.
- No argument at all gives an empty list.
- A parameter declared after the rest parameter can only be passed by name.
- The rest parameter itself is never passed by name. A list goes in with the spread, so there is one way to write it: `run("git", ..flags)`, not `run("git", args: flags)`.

```
fn run(cmd: Str, ..args: Str,
       cwd: Path = here()) = ...

run("git", "status", cwd: repo)
```

- A spread may stand among written arguments: `run("git", "commit", ..flags)`. The rest is built as a list literal is, and Literals has the spread inside one.
- A list is spread only into a rest parameter. `f(..xs)` for a function with no rest parameter is a compile error, so a call always has a known number of arguments. A pack of types is the one other thing that is spread: Function values has it.
- A spread may be the only argument: `count(..xs)` for `fn count(..xs: Int)`. Where a call is chosen by the type of its first argument, a spread counts as its items.
- A function value has no rest parameter. The type of `run` is `(Str, List<Str>) -> ...`, and a lambda cannot declare one.
- An in-out argument, `!x`, cannot go into the rest.
- A statement function has one parameter, and it is not a rest parameter.

The call builds the list, so nothing below the front end knows about it. Use a rest parameter when callers usually write the items out, and a list when they usually hold a collection. In the library, the `join` of paths and `run` take one.

**Dot calls and chaining.** `x.f(a)` is another spelling of `f(x, a)`. Any function can be called this way on its first argument. A function may not have the name of a field of its first parameter's type, so `x.name` is never unclear between the two. A public function of an opaque type may, since its callers do not see the field: Modules and imports has the rule. When the field holds a function, `r.check(12)` reads the field `check` and calls what it holds. A function for a particular type may not have the name of an operation of an interface that the type has a given of: `fn show(m: Money)` beside `given Show<Money>` is a compile error, since `show(m)` would have two readings. The type is the first parameter's with `&` or `!` taken off: `fn size(xs: &List<Int>)` is refused too, since `xs.size` would call it. Write such a function as the operation in the type's own given, or give it another name. Without the given the function is allowed, so a collection that has no `Seq` given may have its own `size`. The error comes when the given is added, at the function. It holds for an interface that the file sees by its bare name: one of core, or one that it imports by name. The module that declares the interface may have such functions, and there a function for the type goes before the operation.

Both spellings find the same functions. A call looks in the module that defines the type of its first argument, in the module of an interface that type has a given for, and among the names in scope. A name can be defined once for each type of its first parameter, and the call picks by that type alone, so no candidates are ranked. The rules are described under Modules and imports.

```
users
  .filter(.age >= 18)
  .sortBy(.name)
  .map(.email)
```

A line that is indented further than the first line of its statement continues it, whatever it starts with. A chain of dot calls, a wrapped condition and an `on` clause all use this. Source text has the rule, under Layout.

```
assert capture { quarter(6) }
  is Odd("3 is odd, from 6")

if user.age >= 18
  and user.country == "HU" then
  admit(user)
```

A line that starts with `-` continues the line above only when it is indented further. At the column of the block it is a new statement, with a unary minus.

**When the parentheses are dropped.** A dot call with no further arguments drops its parentheses when the function needs no effect and changes nothing. Otherwise it keeps them.

```
xs.reverse       // pure: no parentheses
name.trim
list.isEmpty

counter.next()   // changes state
todo.pop()       // changes todo
spinner.show()   // needs Ui
count.get()      // needs Reactive

cell.value       // reads a Shared
ch.close()       // changes the channel
```

- A stored field and a computed value read the same way, so one can replace the other without touching callers.
- Parentheses on a dot call are a signal that something happens.
- Reading shared state counts as changing nothing, so `cell.value` drops them, though two reads may give different values. A call that changes shared state, such as `ch.close()` on a channel, keeps them.
- A dot call whose function takes its first parameter in-out changes the receiver, so it keeps its parentheses. See in-out arguments under State and borrowing.
- A call that changes its receiver or needs an effect, written without parentheses, is a compile error. There is one correct spelling for every call.
- The other way round, parentheses on a call that only gives a value, as `xs.reverse()`, are a warning. The compiler gives it where nothing shows that the call may do more: the function needs no effect, its first parameter holds no function, no object and no shared state, and neither its module nor one that it imports has a module value with state or a function of C. `become` takes a call, so a call after it keeps its parentheses.
- A function called without a dot always takes parentheses: `now()`, `fresh()`.

**Statement functions.** A function declared without parentheses around its single parameter is called the same way, and only as a whole statement. It may have named exits, and they are handled with `on` or `orelse` like those of any call.

```
fn require ok: Bool =
  if not ok then fail()

require a != 2
assert total == 1250
```

The declaration decides the form, so each function has exactly one way to be called.

- The argument starts at the first token after the name. `assert -7 / 2 == -4` passes the whole comparison.
- The argument ends before an `on` or an `orelse`, on the same line or a later one. They handle the call.
- The parameter has no default, and the function gives no value.
- Its exits follow the parameter, as they follow a result.

```
fn ensure ok: Bool | failed =
  if not ok then exit failed

ensure n > 0
  on failed => return "no"
```

Function values, blocks in braces and kept functions are described under Function values and blocks.

**Type arguments at a call.** A call that writes type arguments writes all of them, in the order of the declaration: `convert<Int, Str>(x)`. A rest variable is never written at a call. A type variable that no parameter and no result type names is allowed, and every call then writes it.

**Every type is known when its statement ends.** A type variable of a call is filled from the arguments, a written type argument or the type expected. A later line does not fill it in. One that stays unknown is a compile error that asks for the type.

```
var a: Set<Int> = Set.empty  // ok
var b = Set.empty            // error
let n = neutral<Int>()       // ok
```

**Handling exits at the call** uses `orelse` and `on`, described under Functions and exits.
