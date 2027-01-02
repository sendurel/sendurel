# Test blocks that do not pass

Every test block of the suite that does not pass, and why. `tests/outcomes/` holds the same blocks for the runner, and `tests/check-suite.sh` reports each difference from it.

A block that is added here needs a reason and the version that closes it. A block that passes now leaves both lists.

## Compiled programs and the interpreter

| File | What it needs | Placed |
| --- | --- | --- |
| `lang/data/waiting/comptime` | Quoted code, `Code<F>` | 0.2 |
| `workloads/crawler` | The connections of `std/net` | 0.2 |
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
- Forty-three blocks of `std/os` that start another program, give it limits, read a signal or ask for the program's own file. The interpreter has no such calls, so they are not built. Compiled they pass.
- "one mark covers the arguments" of `lang/tests/primitives/unsafe_operand`. It calls a function of C, which only compiled code does.
- Twenty-one blocks of `std/net` that open a socket of the system, in `tcp`, `udp` and `local`. A socket is a function of C, which only compiled code calls. The network in memory runs on the interpreter.
- Four blocks of `std/http`, in `sockets`, for the same reason. The client and the server over the network in memory run on the interpreter.
- "the disk of the machine" of `std/fs`, in `sync`, and "a file of the machine" of `std/io`, in `readinto`. For the files of the machine the interpreter has no `sync`, `syncDir` and `readInto`, so they are not built. Compiled they pass.
- Two blocks of `core` on `sameObject`: "a value is one object with itself" and "the two branches of a doubled tree are one object". The interpreter does not keep one object for each value.

The suite leaves the packages of the compiler and the tool out for the interpreter, because one of them takes over ten minutes there. They run compiled.

## What the compiler gets wrong

What the compiler is known to get wrong or not to build, with the program that shows it. A gap leaves this page when it is fixed.

| Gap | What happens | What is right |
| --- | --- | --- |
| A step of 2^63 or more for a range of `U64` or `USize` | `(a..b).by(s)` is a `bug`, "by needs a step below 2^63". A range keeps its step in a signed word, whose sign is the direction | The values `a` and, when it is in the range, `a + s` |
| A clause that reads a variable while a generic function changes it in-out, as `set(!u, ..)` with `u` a pair or a record of two fields, in a compiled program | The clause reads the value from before the call. The variable has its new value when the call ends. The interpreter gives the value as it is | The clause reads the variable as the last finished change left it |
| A `by` after a `by` whose steps multiply past the greatest `Int` | The step is the greatest `Int`. For a range of `U64` that is longer than 2^63 a second value is then given, which the right step would not reach | The first value alone |
| An operation of more than 18 arguments in a compiled program | The build stops and names the limit. The interpreter runs it | The operation is called as any other. The first three arguments go in registers and the rest in one object of at most 15 words |
| A type of more than 4,093 cases of which one has fields, in a compiled program | The build stops and names the limit. The interpreter runs it | The type is built as any other. An object has 12 bits for the number of its case |
| The clause `call(c: Call<E>)` of a `handle`, where `E` is a type variable, or beside a second clause `call` for another effect | A compile error (B140). The clause is built for one effect that is written by name, and for a rest | The clause is taken for the effect that the variable stands for, and for each of two effects |
| The clause `call(c: Call<..R>)` of a `handle` beside a clause of one operation | A compile error (B140) | An operation with a clause of its own goes to that clause |
| A call of a rest, `c` of `Call<..R>`, asked for its operation: `c.isOf(Db.find)`, or a `match` with the data form of a call | A compile error. `c.text` and `c.pass()` are built | `c.isOf(op)` tells whether the call is of an operation of a named effect |
| The block given for a rest whose calls a clause `call(c: Call<..R>)` takes calls a private function that writes no `needs` | The effects that only that function needs are not in the given `Effect<..R>`, so their calls pass by the clause | The clause takes each call of the block |
| Two types over different sets of effects, as `Answer<..R>` and `Answer<..Q>` | The checker takes one for the other. An answer of one given to a call of the other is a `bug` when the program runs | A compile error |
| The clause `call(c: Call<E>)` of a `handle` beside a clause of an operation of `E` that is marked `@multishot` and resumes more than once, in a compiled program | The program ends with the `bug` "not built: a copy of a continuation while a function of the runtime waits for the block". The interpreter runs it | Each `resume` goes on with the block |
| The clause `call(c: Call<E>)` of a `handle` with an operation of `E` that has a clause of its own | Each call of that operation is made data and passed on to its clause, so it costs more than a call with no clause `call` beside it | The call goes straight to its clause |
| An operation with type variables of its own, taken as data by a handler over a whole effect, in a compiled program | The build stops with "not built: a call of `.gen` as data", for an operation `gen<T>`. The interpreter runs it | The call is data as that of any operation |
| An interface that needs another one twice, as `needs Mul<T, T => T>, Mul<T, Float => T>` | A function that has only the first given gets the same `Mul` for both | Each `Mul` by its types |
| `sndl test` on a copy of `std/core` outside the toolchain | The tests of the copy run on the toolchain's core | They run on the copy, as those of the other packages of `std/` do |
| A `match` whose subject holds a captured value inside another value, as `match Some(capture { f(n) })`, with no arm for one of the exits | It is accepted, and a value with that exit ends in the `bug` "no case of the match fits". A captured value that is the subject itself is checked | The message B07, which names the exit |
| Two local functions of one name in one body, with a call of the first between them | It is refused as a call that may run the local function before its line. The reference does not say whether a second one is allowed | A message that says that the name is declared twice, if it is not allowed |
| An object whose operation has a rest or a type variable after `needs`, as `.rest<..R>(f: {Int ..R}): Int ..R`, and whose clause needs a type variable of the function around it other than by a function that it reads by name: one in a record or a list, one of more than five parameters, one that a local function calls, or one beside a `with E = p` inside the clause | The clause runs under the provider of the place that calls it. With none there, the call ends with the bug "an operation that no handler takes" | The object keeps the provider of its place, as it does for every other operation |
| `note "..."` after a call | It is accepted with the warning W09, and its text is never shown. An exit has no trace, and `Trace` and `span` do not exist | A failure carries the text, as the page on diagnostics says |
| A default of a parameter or a field that leaves by an exit, as `x: Int = one(xs)` where `one` has the exit `nothing` | A program with such a default does not build: "not built: a default that leaves by an exit" | The exit is the caller's |
| A default of a parameter of a local function that leaves by `return`, `exit`, `break` or `continue` | A compile error, "not built: a default of a local function that leaves by ..." (B17). An exit of a function that the default calls is the caller's, as it should be | It leaves the caller |
| Two local functions that call each other, in a compiled program | Each holds the other, so their objects are not freed when the block ends | They are freed |
| A clause of a `handle` keeps its `resume` in a local and gives an object, and the cleanup that runs when the local is dropped ends in a `bug` | The object that the clause gave is not freed. One that the clause gives where the cleanup's own operation is not resumed is freed | It is freed |
| A clause of a `handle` gives a pair or a small record that holds an object, and does not resume an operation that a cleanup performs | The object in it is not freed. A clause that gives the object itself frees it | It is freed |
| A block given to an operation, whose clause is one of a `handle` with a stack of its own, or runs the block in another task: the block performs an operation that a `handle` on the way answers | A `bug`, "not built: an operation whose handler is out of reach" | The reference does not say. The handler has stopped there |
| A `for` over a local function that yields and does not write `needs Yield<T>` | It is a compile error (B05) | The effect is worked out, as for a function of a module |
| A type whose only parameter is a rest, as `data Hold<..R> = (f: keep (Int) -> Int ..R)`, with that rest: `h: Hold<..R>` | The checker says that `Hold` takes no type arguments. The exits can be written out between the brackets | The rest is taken, as in `Lazy<T ..R>` |
| A lambda that calls a private function whose effects are worked out, given where the result carries the rest, as `comp(z => helper(z))` with a result `keep (Int) -> Int ..R` | The type of the result does not name the effect. Without a provider the program builds, and stops at the operation with a message | The type names it, and the build asks for the provider |
| A lambda with a need, called in a `lazy` that a list, an `Option` or a record holds, as `[lazy { ((z: Int) => ask(z))(3) }]` | It is accepted in a function without the provider, and the program stops at the operation | A compile error, as for `[lazy { asks(3) }]` |
| A list of lambdas in an `Option` whose type is written, as `let h: Option<List<keep (Int) -> Int needs Ask>> = Some([(z: Int) => asks(z)])` | It is refused (X11), though the type says the need | It is accepted |
| `x ** y` of two floats, as `2.9 ** 3.0` | The last bit of the result can be wrong, for about one in nine of the cubes tried | The float nearest to the exact power, as the C library gives |
| An item read through a slice of a list of small numbers, such as a `List<I32>` that generic code lends, in a compiled program | Right, and up to 7 times as slow as in the list itself, since each read is a call | About the same time |
| A vector read from, or stored into, a slice of a list of small numbers, such as a `List<F32>` that generic code lends, as `F32x4.load(s, at: 0)`, in a compiled program | It is a bug, which says to copy the items into an array | The lanes, as on the interpreter |
| A store in an `Array<T>` in a generic function, in a compiled program | 7 times as slow as in a function for one type | About the same time |
| A list given to an operation of an object whose clause changes it, as `ys = a.add(ys, x)` | The clause changes a copy: 40,000 pushes onto a list take 0.9 s, and 0.3 ms by a function | It is changed in place, as by a function |
| `run` and `start` of a program that holds much memory | A start costs 1.6 ms with nothing held and 5.2 ms with 300 MB, since `fork` copies the page tables | The same cost at any size |
| Tasks of a `threadPool` that call `giveWay()` before any work | They all stay on the thread of the task that made them: 160 ms where four threads take 45 ms | They spread over the threads |
| A resource that an exit carries and nothing names, as `open() on bad(_) => 3` and `open() orelse 3` | It is accepted, and the resource is never closed | A compile error (U09), as for `on bad(c)` where `c` is not closed |
| A `close` that needs an effect, where a bug or a cancel leaves a function that only gives the value on, or where an object of `resource Db` captured the value | The function needs no effect, and with no provider around it the `close` ends with a bug | A compile error (X02), as at the end of a `use` |
| A type argument that is a list of functions with fewer exits, as a `List<keep Int -> Int>` where the functions of the list may leave by the exit `bad` | It is accepted, and runs right | The types differ, so it is refused |
| Parentheses on a dot call where the types do not show what it does, as a call on a channel, a `Shared` or a value with a function in it, or of a function whose module has a module value with state or a function of C | Both spellings are accepted: `ch.close` for a call that changes shared state, and `cell.get()` for a function that only reads it | The form that Calling functions gives, or a warning |
| A map literal with one key twice, as `["a": 1, "a": 2]` | The last one counts, with no word | The reference does not say. In an update it is a compile error |
| An effect with a rest variable, as `effect Twice<T, ..E>` | It can be declared, and `with Twice = doubled<Int ..Console>()` is refused with R02 and B01 | It is installed, as a codata type with a rest is used |
| More than 8,192 kept continuations at one time, on Windows | The program stops with the bug "the stack is full", since each keeps 128 KB of address space. On Linux and macOS the oldest are put away, and the memory is the limit | They take the memory that they use, as on the other systems |
| `become` in a clause of a `handle`, of a call that has an exit, or where the `handle` stands in the block of another `handle` | The build stops with "not built: `become` in a clause of a call that has exits", or "... of a `handle` that stands in a block". Write `return` | The call takes the place of the function |
| Two continuations in turn with `become` in a clause, on the interpreter | The answer is right, and the memory grows by some 5 KB a jump, as it does for every `handle` that a function enters again from a clause. Compiled, it runs in constant space | Constant space |
| Many kept continuations whose block waits inside a `for` over a generator or inside a `handle` of its own, or more than 64 KB deep | Such a one is not put away: it keeps its 64 KB of address space, and some 16,000 of them fill the stack | It is put away as the others are |
| A block of a `handle` that is more than one call, and uses a `var` into which the kept continuation of that `handle` is then stored | The continuation and the block hold each other, and neither is freed. A block that is one call of a function value, as `(b.run)(i)`, is freed | Both are freed |
| A value of the library's types, as a `Heap`, in a `var` that the clauses of an object change, as `agenda .= push(x)` | The value is copied at each change: 40,000 pushes take 1.0 s, and 2 ms on a local `var`. `sndl run --copies` names the line | It is changed in place |
| An item read from a list that is a module value, in a loop | Twice as slow as from a local list | About the same time |
| A number literal through a generic function or as an operand of a further operator, as `f(id(1))` for a `U8` parameter, or `(1 << n) - 1` for a `U64` | The literal is an `Int`, so it is refused with B01 or B03 | It takes the type asked for |
| `sndl run --copies` where the copy is made in a map whose keys have a written `Ord` | It names the line of the comparison | It names the line that changes the map |
| A value that is not plain, such as an array, held in a generic function while it calls a function it was given, as `fn hold<..R>(f: () -> Int ..R)` does, and `f` performs a `@multishot` operation | It is accepted, and the runs of the block change the one array | A compile error (X20), as for a pending `use` there |
| An array held in a generator, where the body of the `for` that walks the generator performs a `@multishot` operation | It is accepted, and the runs of the block change the one array | A compile error (X20), as for a pending `use` there |
| An array held in the block of a `handle`, where a clause performs a `@multishot` operation before it resumes | It is accepted, and the runs of the block change the one array | A compile error (X20), as for a pending `use` there |
| A clause that ends with its `resume`, in a handler where another clause may resume more than once or keeps `resume` | The clause keeps memory until its `handle` ends, about 180 bytes an operation. The result is right, and no object is left at the end. The way around is a handler of its own for each of the two effects | The memory is freed at each operation |
