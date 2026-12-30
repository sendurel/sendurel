# Test blocks that do not pass

Every test block of the suite that does not pass, and why. `tests/outcomes/` holds the same blocks for the runner, and `tests/check-suite.sh` reports each difference from it.

A block that is added here needs a reason and the version that closes it. A block that passes now leaves both lists.

## Compiled programs and the interpreter

| File | What it needs | Placed |
| --- | --- | --- |
| `lang/data/waiting/comptime` | Quoted code, `Code<F>` | 0.2 |
| `workloads/crawler` | `std/net` | 0.2 |
| `workloads/web_service` | `std/net.http` and `std/db` | 0.2, and 0.x for `std/db` |

None of the three builds, so none of their blocks runs. The features are designed or sketched, and not started.

## Compiled programs only

Four blocks of `samples/effects`, all for one limit. The interpreter passes them.

- "a resume entered again before it returned"
- "a var inside the block is per branch when a resume nests"
- "a var outside the block keeps the writes of a nested resume"
- "a temporary after the operation is per branch"

**The limit.** A continuation cannot be resumed while a copy of its own block still runs. Here a `resume` hands the block a function that resumes a copy of the same block. The copy needs the place on the stack where the block that called it stands. The program stops with a bug that says so, and never with a wrong answer.

**Why it stays.** The runtime would have to put the running block aside and bring it back after the inner `resume`, also when that one ends by an exit, a bug or a kept continuation. Searches, retries, generators and state handlers do not need it: they resume from the clause, which runs outside the block. Version 0.2 is proposed for it.

## The interpreter only

- An in-out item of a map with a written `Ord`, by a key that is equal to one in the map and not the same, as `grow(!m[K(1, "y")])` where the map has `K(1, "x")`. The program stops with "the key is not in the map". Compiled it is right.
- Twenty-five blocks of `std/os` that start another program, give it limits or read a signal. The interpreter has no such calls, so they are not built. Compiled they pass.
- "one mark covers the arguments" of `lang/tests/primitives/unsafe_operand`. It calls a function of C, which only compiled code does.
- Two blocks of `core` on `sameObject`: "a value is one object with itself" and "the two branches of a doubled tree are one object". The interpreter does not keep one object for each value.

The suite leaves the packages of the compiler and the tool out for the interpreter, because one of them takes over ten minutes there. They run compiled.

## What the compiler gets wrong

What the compiler is known to get wrong or not to build, with the program that shows it. A gap leaves this page when it is fixed.

| Gap | What happens | What is right |
| --- | --- | --- |
| A step of 2^63 or more for a range of `U64` or `USize` | `(a..b).by(s)` is a `bug`, "by needs a step below 2^63". A range keeps its step in a signed word, whose sign is the direction | The values `a` and, when it is in the range, `a + s` |
| A clause that reads a variable while a generic function changes it in-out, as `set(!u, ..)` with `u` a pair or a record of two fields, in a compiled program | The clause reads the value from before the call. The variable has its new value when the call ends. The interpreter gives the value as it is | The clause reads the variable as the last finished change left it |
| Two items of one list passed in-out in one call, as `f(!xs[i], !xs[j])`, where `i` and `j` are equal when the program runs and the items are unique | Both parameters are the same item, with no message. A function that moves both into a list leaves one object there twice, so a change through one shows in the other | A `bug` at the call. The way around is `if i != j` before it |
| A name for a slice, as `let act = &s.act[0..]`, where `s.act` gets another array while the name is in use, by `s.act = ...` or by `renew(!s.act)` | It is accepted, and `act` still shows the old array | A compile error, as for another use of an array that is lent |
| A `by` after a `by` whose steps multiply past the greatest `Int` | The step is the greatest `Int`. For a range of `U64` that is longer than 2^63 a second value is then given, which the right step would not reach | The first value alone |
| An operation of more than 18 arguments in a compiled program | The build stops and names the limit. The interpreter runs it | The operation is called as any other. The first three arguments go in registers and the rest in one object of at most 15 words |
| An operation with type variables of its own, taken as data by a handler over a whole effect, in a compiled program | The build stops with "not built: a call of `.gen` as data", for an operation `gen<T>`. The interpreter runs it | The call is data as that of any operation |
| An interface that needs another one twice, as `needs Mul<T, T => T>, Mul<T, Float => T>` | A function that has only the first given gets the same `Mul` for both | Each `Mul` by its types |
| `sndl test` on a copy of `std/core` outside the toolchain | The tests of the copy run on the toolchain's core | They run on the copy, as those of the other packages of `std/` do |
| A `match` whose subject holds a captured value inside another value, as `match Some(capture { f(n) })`, with no arm for one of the exits | It is accepted, and a value with that exit ends in the `bug` "no case of the match fits". A captured value that is the subject itself is checked | The message B07, which names the exit |
| Two local functions of one name in one body, with a call of the first between them | It is refused as a call that may run the local function before its line. The reference does not say whether a second one is allowed | A message that says that the name is declared twice, if it is not allowed |
| `note "..."` after a call | It is accepted with the warning W09, and its text is never shown. An exit has no trace, and `Trace` and `span` do not exist | A failure carries the text, as the page on diagnostics says |
| A default of a parameter or a field that leaves by an exit, as `x: Int = one(xs)` where `one` has the exit `nothing` | A program with such a default does not build: "not built: a default that leaves by an exit" | The exit is the caller's |
| A default of a parameter of a local function that leaves by `return`, `exit`, `break` or `continue` | A compile error, "not built: a default of a local function that leaves by ..." (B17). An exit of a function that the default calls is the caller's, as it should be | It leaves the caller |
| Two local functions that call each other, in a compiled program | Each holds the other, so their objects are not freed when the block ends | They are freed |
| A block given to an operation, whose clause is one of a `handle` with a stack of its own, or runs the block in another task: the block performs an operation that a `handle` on the way answers | A `bug`, "not built: an operation whose handler is out of reach" | The reference does not say. The handler has stopped there |
| A `for` over a local function that yields and does not write `needs Yield<T>` | It is a compile error (B05) | The effect is worked out, as for a function of a module |
| A type whose only parameter is a rest, as `data Hold<..R> = (f: keep (Int) -> Int ..R)`, with that rest: `h: Hold<..R>` | The checker says that `Hold` takes no type arguments. The exits can be written out between the brackets | The rest is taken, as in `Lazy<T ..R>` |
| A lambda that calls a private function whose effects are worked out, given where the result carries the rest, as `comp(z => helper(z))` with a result `keep (Int) -> Int ..R` | The type of the result does not name the effect. Without a provider the program builds, and stops at the operation with a message | The type names it, and the build asks for the provider |
| A function with an exit in a field whose type is a type parameter, as `h = Bx(comp(even))` with `data Bx<T> = (v: T)`, called as `(h.v)(3)` where nothing takes the exit | It is accepted. When the exit happens, the program stops with the `bug` "an exit no one takes" | A compile error (X11), as for the same function in a tuple |
| A function with an exit that a lambda gives, as `let mk = (n: Int) => comp(even)`, called as `mk(1)(3)`. It is so too for the results of `map` and `fold` | The same: it is accepted, and the exit is a `bug` | A compile error (X11) |
| A lambda with a need, called in a `lazy` that a list, an `Option` or a record holds, as `[lazy { ((z: Int) => ask(z))(3) }]` | It is accepted in a function without the provider, and the program stops at the operation | A compile error, as for `[lazy { asks(3) }]` |
| A list of lambdas in an `Option` whose type is written, as `let h: Option<List<keep (Int) -> Int needs Ask>> = Some([(z: Int) => asks(z)])` | It is refused (X11), though the type says the need | It is accepted |
| `x ** y` of two floats, as `2.9 ** 3.0` | The last bit of the result can be wrong, for about one in nine of the cubes tried | The float nearest to the exact power, as the C library gives |
| A store in an `Array<T>` in a generic function, in a compiled program | 7 times as slow as in a function for one type | About the same time |
| A list given to an operation of an object whose clause changes it, as `ys = a.add(ys, x)` | The clause changes a copy: 40,000 pushes onto a list take 0.9 s, and 0.3 ms by a function | It is changed in place, as by a function |
| `run` and `start` of a program that holds much memory | A start costs 1.6 ms with nothing held and 5.2 ms with 300 MB, since `fork` copies the page tables | The same cost at any size |
| Tasks of a `threadPool` that call `giveWay()` before any work | They all stay on the thread of the task that made them: 160 ms where four threads take 45 ms | They spread over the threads |
| A resource that a pattern binds from a value with no name, as `if find() is Some(c) then use(&c)`, or that an exit carries, as `open() on bad(c) => 3` and `open() orelse 3` | It is accepted when nothing closes it, and it is never closed | A compile error (U09), as for a parameter |
| An operation whose `needs` names an effect | It is accepted | A compile error, as Effects and providers says |
| An `effect` with an operation of the name of a function of core, as `print`, imported from another module | A call `print("ready")` in the scope of the provider runs the operation, with no word of it | The import is refused, or the call says that the name is hidden |
| A type argument that is a list of functions with fewer exits, as a `List<keep Int -> Int>` where the functions of the list may leave by the exit `bad` | It is accepted, and runs right | The types differ, so it is refused |
| `Set<User>` where `User` has no `Ord`, in a signature | It is accepted, until an item is added | A compile error at the type |
| Parentheses that Calling functions asks for or leaves out, as `xs.reverse()` for a pure function and `xs.pop` for one that changes `xs` | Both forms are accepted | The form that the page gives, or a warning |
| A lambda over several lines that is not the last argument | It is accepted | A compile error, as Function values says |
| A tag that no value names, as `@tags(slow)` with no `slow` | It is accepted | A compile error for an unknown name |
| A dot call where two imported modules each have a generic function of that name, told apart only by their `needs` | The first one is taken, with no word | A compile error that names both |
| A provider with a `var` of its own, used by its name after the `with` that took it | It is accepted, and both reach one state | It has moved, so it is a compile error |
| An observation that takes `self` by value and gives the object back, as `.line(self, s): Draft` of a unique type | It is refused with B05, "no given `Draft` is known" | It is accepted |
| The trace of a `Bug` | `b.trace` is always empty | The calls, the innermost first |
| An exit that leaves a `test` | The report says `exit odd`, without its value | It says the value too |
| A map literal with one key twice, as `["a": 1, "a": 2]` | The last one counts, with no word | The reference does not say. In an update it is a compile error |
| An effect with a rest variable, as `effect Twice<T, ..E>` | It can be declared, and `with Twice = doubled<Int ..Console>()` is refused with R02 and B01 | It is installed, as a codata type with a rest is used |
| More than 16,384 kept continuations at one time | The program stops with the bug "the stack is full", since each keeps 64 KB of address space. With `SNDL_STACK_MB` raised, Linux allows about 32,000 | They take the memory that they use, and the message names them |
| A value of the library's types, as a `Heap`, in a `var` that the clauses of an object change, as `agenda .= push(x)` | The value is copied at each change: 40,000 pushes take 1.0 s, and 2 ms on a local `var`. `sndl run --copies` names the line | It is changed in place |
| A mistake in a doc example of a package that has files under `tests/` | `sndl test` says "not built" and "core: a hole of the checker" | It gives the checker's message with its line |
| An item read from a list that is a module value, in a loop | Twice as slow as from a local list | About the same time |
| A number literal through a generic function or as an operand of a further operator, as `f(id(1))` for a `U8` parameter, or `(1 << n) - 1` for a `U64` | The literal is an `Int`, so it is refused with B01 or B03 | It takes the type asked for |
| A generator that yields a value with an `Array` in it, as `needs Yield<Buf>` | It is refused with R09, since the `T` of `Yield` takes a plain type | The reference does not say |
| `sndl run --copies` where the copy is made in a map whose keys have a written `Ord` | It names the line of the comparison | It names the line that changes the map |
| `mapValues` of a map | It searches for each key again: 75 ms for 200,000 keys, where a walk takes 2 ms | It builds the map with the same shape, or in place |
| A kept continuation, held where a `@multishot` operation runs, that is out of sight: in a function value of the type `unique keep () -> Int`, in a value behind `&A` with `<unique A>`, or in a list with no name that a `for` walks | It is accepted, and a copy of the block has it too, so its `defer` runs twice | A compile error, as where it is held by a name |
| The kept continuations in a list or a tuple with no name that a `match` takes with `_` for each, in a compiled program, and in a list given to `let _` on the interpreter | The first one is dropped first | The last one first, as Saved continuations says |
| A clause that ends with its `resume`, in a handler where another clause may resume more than once or keeps `resume` | The clause keeps memory until its `handle` ends, about 180 bytes an operation. The result is right, and no object is left at the end. The way around is a handler of its own for each of the two effects | The memory is freed at each operation |

## No test

**A generator hidden in a stored function, held across a `choose`.** The checker refuses a local whose type holds a generator given to `pull`. It does not see one that a stored function captured. Such a generator is copied with the branch, and its cleanup runs once for each branch, in compiled programs and on the interpreter.

```
fn hide(g0: Pull<Int>)
    : unique keep () -> Int =
  var g = g0
  () => g.next().get orelse 0

let xs = search.all {
  let f = hide(pull { gen() })
  let x = f()
  let a = choose([1, 2])
  a * 10 + f() + x
}
```
