# The sequent form

The main choices of the sequent form are decided: its three forms, under "The text form", and the 13 choices under "Choices", each of which says what was decided. The proper compiler builds the form in the library `sndl.form`: its tree in memory, its text, its checker, and the lowering from core. The library `sndl.eval` runs it. Each choice says what the built form does.

The sequent form is the lower level of the intermediate code. Core, the upper level, is described in Core. The compilation model says that the sequent form is designed as its own item. This page is that design.

In one paragraph: every value goes to a named continuation, a covariable. A statement cuts a producer against a consumer. A call passes a continuation for its result and one for each exit of the callee. A bug and a cancellation are two more continuations, `bug` and `cancel`, which every call forwards. Inside a `use` or a `defer`, each continuation that leaves is a pad: a label that runs the cleanup and jumps on. The body of a `for` over a generator is padded the same way, with pads that drop the generator. Giving a value to a covariable is a jump. A jump visits nothing, unless it leaves a handled block, a task scope or a `shield`.

## The forms

The form has three sorts of term, as the sequent calculus has.

- A **producer** is a value, or a computation that will give one.
- A **consumer** is a continuation: what happens to a value.
- A **statement** runs. It does not give a value: it gives one to a consumer.

A **covariable** is a name for a consumer. It is bound by `mu` and used only in consumer position. No form produces a covariable as a value, so a covariable cannot be stored. This is what makes an exit second-class.

This page states the rules in a short notation. The examples are in the text form, which writes the same terms as flat lines. The text of the sequent form, its own page, specifies it.

**Producers**

```
x               a variable
42  "a"  ()     a literal
mu k. s         a computation: s gives
                its value to k
lam(x, y) mu k. s
                a function
obj T { .m(x) mu k. s ... }
                a codata value
place x         a lent variable
place x.f.g     a lent field path
```

- `mu k. s` binds the covariable `k`. It is how a computation stands where a value is expected, and how a join point is made.
- A function is codata with one observation, the call. Its body is a `mu`: the covariable is where its result goes.
- An object answers observations. Each clause is a function body in the same shape.
- `place x` is an argument only. It lends the slot of `x` to an in-out parameter.

**Consumers**

```
k               a covariable
bind x. s       names the value, then s
case { C(x) -> s; D(y) -> s;
       _ -> s }
                a test of the
                constructor
cond(s1, s2)    a case on Bool
call(a, b)[c; E]
                the observation of a
                function: arguments,
                where the result goes,
                and the exits E
.m(a)[c; E]     an observation of an
                object, or a dot call
exit e          the exit e of the
                function
fail "m"        raises the bug m
```

- `bind x. s` is the consumer that names a value. It binds a name or `_`, nothing deeper.
- `case` tests the constructor of one value. It has an arm for each constructor it tests, and a last arm, `_` or a name, for every other value. The parts of an arm are names or `_`.
- `call(...)[c; E]` and `.m(...)[c; E]` are the destructors of codata. A call and a method call are the same kind of thing.
- `E` lists a continuation for each exit of the callee, in the callee's order. It may end with `..`, which forwards the function's other continuations. `bug` and `cancel` are forwarded unless `E` names them.
- The arguments of a consumer are atoms: variables, literals, functions and places. A computation is bound to a temporary first.

**Statements**

```
<p | c>         a cut
op(a, b)[c]     a primitive, such as +
store x, a; s   writes a slot
loop c. s       a recursive join point
become f(a)     a tail call
abort k, v; s   drops a captured part
                unless it was resumed
```

A `var` is a slot. `slot a` makes one, `load x` reads it, and `store x, a` writes it. `slot` and `load` are primitives. Every other name is bound once.

A temporary is bound once in its frame: the scope of a unit, a round of a loop, an arm or a clause. Names are resolved before the lowering, so a name of the program means one binding in its declaration, and no statement makes a scope for names.

A label may take several values, and a loop or a `for` may carry values from round to round. The tree and the text have both. The lowering makes neither. The pass `slots` makes both, for a slot it turns into values.

```
vals(a, b)      several values, given to
                a label or a loop that
                takes several
binds x, y. s   a label of several
                parameters
loop c(p = a). s
                a loop that carries p
```

A call that builds a case with every field given by position, of a type with no refinement, is a primitive: `make "Shape.Rect"(a, b)[c]`. It runs no program code.

The statements that bind the continuations of the code after them:

```
use x = a, E in s      binds a resource
defer E in s           a cleanup
supervise bug k in s   catches a bug
```

`E` here names the pads of `bug`, `cancel` and the rest `..`. A bug that does not come from a call, such as an index out of range, goes to the `bug` in force. The `use`, `defer` and `supervise` lines bind it for the rest of the path. They are not context nodes, and nothing walks them, but they are extents of a kind.

And the statements that add a node to the context for `s`:

```
with E = a in s        a provider
handle b. s { ... }    a prompt
for c x in (mu g. s) do s
                       a prompt for yield
taskscope n in s       waits for tasks
```

**The context.** Every statement runs with its names, its covariables, and a context. The context is a chain of nodes: providers, prompts, task scopes, `shield`, and the root of a task. The body of a `for` over a generator is not a node: it has pads. A call passes its context to the callee unchanged. A node is added for the statement inside it and is gone after.

Two rules of the form:

- **A label has the context of the place where its `join` stands.** A jump to the label runs it in that context, whatever the context of the jump was.
- **A continuation carries what a jump must restore.** The form names the frame. A machine with a stack also restores its stack pointer. How a back end lays that out is its own choice.

Neither adds anything to the text of the form.

**A `for` over a generator** is told from a `for` over a collection by the type of its source. A `for` over a collection walks it with its given, and its body has no pads. Only a `for` over a generator is a prompt, and only its body is padded.

**The call site and a type argument are ordinary arguments.** The lowering adds them to the call, so every name in the form has a binding and the checker of the form can see it.

```
// src/here.sndl
fn here(at: Site = callSite()): Site = at

fn f(): Site = here()
```

The function `f` in the text. A line wider than the page is wrapped here; the tool writes it on one line.

```
fn f() done(Site [ptr]):
  $s1: Site [ptr] = make `Site.Site`
      "src/here.sndl", 3, 16, "f", 58
  $s2: Site [ptr] = @here($s1)
  jump done($s2)
```

- A call that leaves out a parameter whose default is `callSite()` passes the `Site` of the call: the file, line, column, the function around the call, and an id.
- A generic function takes a descriptor for each type variable, `$type0`, `$type1`, after its givens. A call gives it by name. The line `type` makes the descriptor of a type:

```
  $ty1: _ [ptr] = type @Str
  $s2: Bool = @same("a", "b",
      $g0: @`Eq<Str>`, $type0: $ty1)
```

**How a cut reduces.** Each rule removes one cut.

```
<v | bind x. s>
  => s, with x bound to v

<mu k. s | c>
  => s, with k bound to c

<C(v) | case { C(x) -> s ... }>
  => s, with x bound to v

<lam(x) mu k. s | call(v)[c; E]>
  => s, with x = v, k = c, and
     the exits of s from E

<v | k>
  => give v to what k is bound to

<v | exit e>
  => give v to the continuation
     passed for e
```

A call passes a continuation for every exit its callee lists, so an exit always has one. A jump that leaves a prompt, a task scope or a `shield` visits that node; "Effects" says what a prompt does.

A primitive works on atoms of a class and gives its result to its consumer. `add.i64 a, b` adds two whole numbers of 8 bytes. An operator through a given is a call of the given's operation, with the exits of a call. The primitive `index` reads a built-in collection; an index through a given of a library type is a call of the given's `index`, since it passes exits: "Choices", point 5.

## What the form carries

**Types and classes.** Each value has a type on the line that binds it, and a class: a whole number of 1, 2, 4 or 8 bytes, signed or not, a float of 4 or 8 bytes, a counted pointer, a pair of two words, a record of three or four plain numbers held as its words, a word, or unit. The class is written only where the type does not give it: `s: Shape [ptr]`. An operation names the class it works at: `add.i64`, `mul.f64`. `Bool` is a byte, `Char` 4 bytes. `_` is a type the lowering does not know.

**Numbers.** In a unit, the values, the slots and the labels are numbers into three tables, which keep their names and types for the text. A frame is three arrays indexed by them. Labels 0 to 3 of every unit are `done`, `bug`, `cancel` and `..`; the exits follow.

**A table of names.** A module names every declared thing it uses once, in a table: a function, a case, a given, a module value, a type, an operation. An atom names an entry of the table: `@half`. An entry has a package, a module, a name, and the type that tells two entries of one name apart. Modules are linked by these keys.

**Units.** A function, a lambda, an object, a clause of an object or a handler, a test, a module value and a given are units of the module, each with its number and the number of the unit around it. A nested unit lists what it holds of the unit around it: a value, a slot or a label. A captured `var` is a captured slot.

**Exits by position.** A call has an entry for each exit its callee lists, in the callee's order, then its rest. An exit that the callee's rest carries and an `on` around the call takes has an entry by its name after them. An exit that a catch-all takes, `orelse` or `capture`, has its own entry too, to a block that makes it a captured value.

**Labels with several parameters**, and loops and `for` lines that carry values: see "The forms".

**Counts.** Six words hold, release and test the holders of a value:

```
hold x       one more holder of x
release x    one holder fewer; the
             last one frees it
take p       reads the value out of
             a place, and leaves the
             place empty
takefield r.f
             reads field f out of a
             record the frame holds
put p, x     fills an empty place
only x       a Bool: is this the one
             holder
```

`takefield r.f` gives the field with a count of its own. When the frame holds the record's words, or the record's object has one holder, the field is left empty; else the field is read and held. Until an update of the same field fills it, only a read of another field, an update and a release name the record.

The pass `counts` places them. The lowering places none, and the interpreter frees nothing: `hold` and `release` do nothing there, and `only` gives true.

**Positions.** Each line has the line and column of the source it comes from.

## From core to the sequent form

Each expression of core is lowered against a consumer: the statement it becomes gives its value there. A consumer used in more than one place is bound once to a join point, with `mu`. A consumer is used only in the context where it was made. A block, an `if`, a `match`, a loop and every statement that adds a context node therefore bind their consumer to a covariable first, outside, and give their value to that covariable.

The examples are what the tool of `sndl.form` prints with `main lower --no-pos`, without the header, the module line and the table of names. A line wider than the page is wrapped and indented; the tool writes it on one line. Core is shown as its dump. In the text, `join j` binds the covariable `j` with `mu`, and the label `j` further down is its consumer. `L2` is a block: a statement written apart. The text of the sequent form explains every line.

**A call with a result and two exits.** `orelse` and `on` at the call.

```
// src/f.sndl
fn half(n: Int): Int
    | odd: Int
    | neg =
  if n < 0 then exit neg
  if n % 2 != 0 then exit odd(n)
  n / 2

fn f(n: Int): Int | neg =
  let a = half(n) orelse 0
  let b = half(n)
    on odd(v) => v
  a + b
```

The core of `f`, as the dump:

```
fn f(n: Int): Int %exits(neg) =
  let a =
    %orelse
      half(n) %exits(neg, odd)
    orelse
      0
  let b =
    %on
      half(n) %exits(neg, odd)
      on odd(v) =>
        v
  (a + b)
```

Its sequent form:

```
fn f(n: I64) done(I64) neg:
  join j1
  join j2
  $s6: I64 = @half(n), neg C3, odd C4
  jump j1($s6)
j1($s1: I64):
  let a: I64 = $s1
  join j5
  join j6
  $s9: I64 = @half(n), neg neg, odd j6
  jump j5($s9)
j2(drop):
  jump j1(0)
C3($v2: _ [word]):
  $c3: _ [word] = captured "neg" $v2
  jump j2($c3)
C4($v4: _ [word]):
  $c5: _ [word] = captured "odd" $v4
  jump j2($c5)
j5($s7: I64):
  let b: I64 = $s7
  $s10: I64 = add.i64 a, b
  jump done($s10)
j6($v8: _ [word]):
  let v: I64 = $v8
  jump j5(v)
```

- The first call gives its result to `j1`, which binds `a`. `half` lists two exits, `neg` and `odd`, so the call has two entries. `orelse` takes both: each goes to a block, `C3` or `C4`, that makes the value a captured value, `captured "odd" v`, and jumps to `j2`, which drops it.
- The second call passes `j6` for `odd`. `on odd(v)` is the label `j6`, which takes the payload. It passes `neg` on to `f`'s own continuation `neg`.
- In `half`, `exit odd(n)` is a jump to the continuation the caller passed for `odd`. Nothing is searched.
- The value of an exit at a catch-all has no type in the text yet: `_ [word]`.

**A match on data.**

```
// src/area.sndl
fn area(s: Shape): Float =
  match s
    Circle(r) => 3.0 * r * r
    Rect(w, h) => w * h
```

```
fn area(s: Shape [ptr]) done(F64):
  join j1
  join F4
  switch s
  | Circle(r: F64) => L2
  | Rect(w: F64, h: F64) => L3
  | _ => F4
j1($s1: F64):
  jump done($s1)
L2:
  $s2: F64 = mul.f64 3.0, r
  $s3: F64 = mul.f64 $s2, r
  jump j1($s3)
L3:
  $s4: F64 = mul.f64 w, h
  jump j1($s4)
F4(drop):
  fail "no case of the match fits {}" s
```

- The arms that test the constructor of `s`, one after another, are one `switch`. Its last arm, `_`, takes every other value.
- A nested pattern is another `switch` on a temporary that holds the part. A guard is `br.guard`, whose false side jumps to a join label for the arms after it. Such an arm ends its switch: the arms after it are a switch of their own, under that label.
- When no arm fits, a visible line raises the bug, with core's message. `{}` stands for the value.

**A codata value and an observation.**

```
// src/counter.sndl
unique codata Counter =
  .next(): Int

fn counter(start: Int): Counter =
  var n = start
  .next() =>
    n += 1
    n

test "c" {
  let c = counter(0)
  c.next()
}
```

```
fn counter(start: I64) done(Counter):
  n: I64 = slot start
  $s1: Counter = #1
  obj #1 Counter holds n:
    clause #2 .next(self: Counter)
        k2(I64) holds n:
      $s3: I64 = load n
      $s4: I64 = add.i64 $s3, 1
      store n, $s4
      $s5: I64 = load n
      jump k2($s5)
  jump done($s1)

test "c" k1(I64):
  $s2: Counter = @counter(0)
  let c: Counter = $s2
  $s3: I64 = c.next()
  jump k1($s3)
```

- The object is a producer, the unit `#1`. It holds the slot `n`, since it is made in the scope that binds `n`. Its clause is the unit `#2`, which holds `n` too.
- A clause takes the object itself, `self`, after the member's parameters.
- The dot call is a consumer that meets its clause: the clause's answer `k2` is bound to the place the call's value goes, and its body runs.

**A loop with `break`.**

```
// src/down.sndl
fn down(n: Int): Int =
  var i = n
  loop
    if i == 0 then break
    i -= 1
  i
```

```
fn down(n: I64) done(I64):
  i: I64 = slot n
  join j1
  loop c2
  join j3
  $s1: I64 = load i
  $s2: Bool = eq.i64 $s1, 0
  br $s2, L4, L5
j1(drop):
  $s5: I64 = load i
  jump done($s5)
j3(drop):
  $s3: I64 = load i
  $s4: I64 = sub.i64 $s3, 1
  store i, $s4
  jump c2
L4:
  jump j1
L5:
  jump j3
```

- `loop c. s`, the line `loop c2`, ends its block. The body is the next block, and `c2` is its label: a jump to `c2` runs it again.
- `break` is a jump to the loop's consumer, `j1`, and `continue` a jump to `c2`. Neither is a signal.
- Every read of `i` is a `load` where it stands, so the order of reads is plain.

**A lambda that changes a `var`.**

```
// src/total.sndl
fn total(xs: List<Int>): Int =
  var sum = 0
  xs.walk(x => sum += x)
  sum

fn walk(xs: List<Int>,
    f: {Int -> ()}) =
  for x in xs
    f(x)
```

```
fn total(xs: List<I64>) done(I64) ..:
  sum: I64 = slot 0
  $s1: (I64) -> () = #1
  lam #1 (x: I64) r2(()) holds sum:
    $s3: I64 = load sum
    $s4: I64 = add.i64 $s3, x
    store sum, $s4
    jump r2
  drop @walk(xs, $s1), ..
  $s5: I64 = load sum
  jump done($s5)

fn walk(xs: List<I64>, f: (I64) -> ())
    done(()) ..:
  join j1
  for c2 let x: I64 in xs -> [j1]
  drop f(x), ..
  jump c2
j1(drop):
  jump done
```

- The lambda is made where `sum` is bound to its slot, so it holds the slot and its `store` changes the variable of `total`.
- `walk` takes a block, whose exits pass on: the call of `f` forwards the rest, `..`, and so does the call of `walk`.
- A `for` over a list walks it: its body is the next block, which binds `x`. It has no pads.
- A `return` in a block in braces leaves the function around it. The block's unit takes it as an exit, `$return`, and each call in the owning function that passes on a rest takes it by an entry of that name, to a block that runs the cleanups and jumps to `done`. `break` and `continue` in a block are `$break` and `$continue`. After a colon the name says the package, the module, the file, the unit and the label that the exit goes to, as `$break:std/text:text:lines.sndl:4.7`. So a call takes only an exit to a place of its own unit, and one of the caller's block passes through a loop. A function that calls itself may meet the jump of a block of another call. So a unit that is given a function, or stands in one that is, has a slot `$left` for this. The block sets it before the jump. The entry reads it: when it is not set, the entry makes the exit again with `captured` and `.value`, and the exit goes on.

**`use` and `defer`.**

```
// src/save.sndl
fn save(p: Str) | io =
  use f = open(p)
  defer { log("done") }
  f.write("x")
```

```
fn save(p: Str) done(()) io:
  $s1: File = @open(p)
  join P1
  join P2
  use f: File = $s1, bug P1, cancel P2
  $c4: () -> () = #6
  lam #6 () r5(()):
    drop @log("done")
    jump r5
  join P3
  join P4
  defer bug P3, cancel P4
  drop f.write("x"), io P5
  cleanup $c4, ()
  close f, ()
  jump done
P1($v2: Bug [ptr]):
  close f, bug $v2
  jump bug($v2)
P2($v3: Bug [ptr]):
  close f, $v3
  jump cancel($v3)
P3($v6: Bug [ptr]):
  cleanup $c4, bug $v6
  jump P1($v6)
P4($v7: Bug [ptr]):
  cleanup $c4, $v7
  jump P2($v7)
P5($v8: _ [word]):
  cleanup $c4, $v8
  close f, $v8
  exit io($v8)
```

- Every continuation that leaves the `use` or the `defer` is a pad, bound with `join` before its line: here `bug`, `cancel`, and `P5` for the exit `io` of the call. The pads of `bug` and `cancel` are made always, a pad of an exit only where a call inside takes it.
- The normal way out runs the cleanups on its path, innermost first: `cleanup $c4, ()`, then `close f, ()`, then `jump done`.
- The pads of the `defer` go on to the pads of the `use`: `P3` jumps to `P1`.
- The block of the `defer` is a lambda bound once: `$c4`. `cleanup $c4, v` calls it, and the pad goes on where the call returns. So the pads share one body.
- `close f, v` closes the resource, unless `v` is `f` itself, the value that leaves.
- A `use` whose resource is moved later holds it in a slot of its own. The move empties the slot, and each pad closes what the slot still holds.
- A resource that a call or a literal takes over stays with its `use` until the line that takes it: the move stands right before that line, after the other operands. One with no name has a `use` of its own until then, and only where a later operand can leave. So `f(open(a), rest())` has a `use $h` around `rest()`.
- A parameter, or a name of a pattern, that holds a resource has a `use` of its own where something can leave before the name moves. A function that moves it first has no such line.
- A branch of `par` or `race` that gives a resource stores it in a slot of the unit around too, with a `use` that starts at `none`. The pads close what the branches that are over have left there. A branch of such a `race` gives its number, and a switch on the number takes the value out of the slot.
- A pad of `bug` attaches a bug of its cleanup to the first one: `close f, bug v`.
- `bug` and `cancel` are written on a call only inside a `use` or a `defer`, and on a `for` over a generator. Elsewhere they are forwarded without being written.

**`become`.**

```
// src/run.sndl
fn run(s: Int): Int =
  if s == 0 then 0
  else become run(s - 1)
```

```
fn run(s: I64) done(I64):
  join j1
  $s2: Bool = eq.i64 s, 0
  br $s2, L2, L3
j1($s1: I64):
  jump done($s1)
L2:
  jump j1(0)
L3:
  $s3: I64 = sub.i64 s, 1
  become @run($s3) done done
```

- `become @run($s3) done done` is the cut `<run | call($s3)[done]>`, run with the continuations the function was entered with. The stack and the context do not grow.
- The call may be one of a member: `become $t.go($n) done done`.
- The reference makes `become` an error where a cleanup is pending, so no pad stands between it and `done`. A `for` over a generator is left before the call: its `abort` comes first.

**An in-out argument.**

```
// src/take.sndl
fn take(todo: List<Int>): Int =
  var t = todo
  pop(!t) orelse 0
```

```
fn `take`(todo: List<I64>) done(I64):
  t: List<I64> = slot todo
  join j1
  join j2
  $s4: I64 = @pop(place t), empty C3
  jump j1($s4)
j1($s1: I64):
  jump done($s1)
j2(drop):
  jump j1(0)
C3($v2: _ [word]):
  $c3: _ [word] = captured "empty" $v2
  jump j2($c3)
```

- `place t` lends the slot of `t`. In `pop`, the parameter is that slot, `xs: !List<I64>`: a read is a `load` and a write a `store`. Nothing is written back.
- A write made before an exit, a bug or a cancellation is therefore kept.
- A place may be a path of fields and indexes of a variable, of any depth: `place s.rows[$s3]`. A write rebuilds each part on the path, as `with` does.
- `take` is written in backquotes: it is a word of the text.

## Effects

**A provider.** `with E = p` adds a provider node.

```
// src/clock.sndl
test "p" {
  with Clock = fixed(1)
  assert now() == 1
}
```

```
test "p" k1(()):
  join j1
  $s2: Clock = @fixed(1)
  with Clock = $s2
  $s3: I64 = @now()
  $s4: Bool = eq.i64 $s3, 1
  drop @`assert`($s4,
      $text: "now() == 1")
  jump j1
j1(drop):
  jump k1
```

`now` is an operation. A call of an operation looks through the context for the innermost handler or provider of its effect, and cuts the provider against the observation: `<p | .now()[k]>`. With none, it takes the effect's default given, then the host's.

**An object keeps the providers its clauses need.** A clause runs in the scope where its object is made, and it may be called in another. So the object takes the provider of each effect that a clause needs beyond its operation, and the clause runs under it.

```
fn hubOf(): Hub needs Say =
  .hub() => say("x")
```

```
fn hubOf() done(Hub):
  $s1: Say = provider @Say, 1
  let $scope: Say = $s1
  $s2: Hub = #1
  obj #1 Hub holds $scope:
    clause #2 .hub(self: Hub) k3(Str)
        holds $scope:
      join j1
      with Say = $scope
      $s5: Str = @say("x")
      jump j1($s5)
    j1($s4: Str):
      jump k3($s4)
  jump done($s2)
```

- `provider E` is the name of an effect as a value. With `1` after it, it gives a value that stands for the handler where a `handle` or a `for` answers the effect, and nothing where nothing does. `with` of nothing adds no node.
- An operation that finds such a value goes on at that handler. When the handler is not on the way out of the code that runs, the operation is a `bug`.
- A provider that is in force already adds no node either.

**A block given to an operation runs with the handlers of its writer.** Its type leaves its effects open, as in `.span<..E>(f: {Str needs ..E})`, and the clause runs in a scope of its own. So the call gives the block together with the context of the call, by the operation `scoped`, and the block runs in that context.

```
span { say("x") }
```

```
$s1: () -> Str = #3
$s2: () -> Str = scoped $s1, 0
$s3: Str = @span($s2)
drop scoped $s2, 3
```

- An object that keeps a function with such a type takes it by `scoped f, 2`, and the function runs under the providers of the place where the object was made.
- A clause that needs the effect of a type variable, as one that calls `g: keep {Int needs E}`, runs there as a whole, for no name says at compile time which provider to take. The object keeps a function that only runs the block it is given, taken by `scoped f, 2`, and the body of the clause is that block. What the operation itself needs is taken from the caller before, and is in force in the block.
- When the block of a `handle` stops at the operation, the handlers that stopped with it answer nothing. The clause takes the block by `scoped f, 1`, which leaves the providers of the stopped part.

**A handler.** `handle` adds a prompt. The handled block and each clause are units of their own, and one line starts the handler.

```
// src/ask.sndl
effect Ask =
  .ask(): Int

fn asked(): Int needs Ask =
  ask() + ask()

fn answered(): Int =
  handle asked()
    .ask() => resume(20)
```

```
fn answered() done(I64) ..:
  $s1: {() -> I64 | ..} = #2
  lam #2 () r2(I64) ..:
    $s3: I64 = @asked()
    jump r2($s3)
  $s4: () -> _ = #3
  lam #3 (resume: _ [ptr]) r5(I64):
    $s6: I64 = resume(20)
    jump r5($s6)
  $s7: I64 = handle "tail ::Ask.ask"
      $s1, $s4, ..
  jump done($s7)
```

- The handled block is a lambda of no parameters, `#2`, that passes on a rest. Its value is the block's.
- Each clause is a lambda that takes `resume` first, then the operation's parameters, `#3`. Its answer, `r5`, is where its value goes.
- The `handle` line names the mode, then the operation each clause handles, by its key in the table of names, then the units: the block, a unit per clause, `done` and each `on` clause when there are some. Its value is the handler's.
- `resume` is an ordinary call. Its value is what the rest of the block gives back.
- `resume` has no type in the text yet: `_`.

The mode says how the clauses use `resume`:

```
tail    each clause ends in its one
        resume: the clause's value
        goes back to the operation
co      a clause resumes at most
        once, and one may do more
        after it, or end without it
multi   a clause can resume more
        than once, or keeps resume
        as a value
```

A clause with a `resume` in each branch of an `if` or a `match` resumes at most once: one branch runs. A clause that does not resume, `.ask() => 0`, is `co`.

In a `co` handle, native code asks of each clause whether its `resume` is the last thing it does. Such a clause ends before the block goes on, so any number of operations takes no memory. A clause with work after its `resume` waits for it, and each one that waits takes memory. A clause that resumes twice is `multi`:

```
// src/coin.sndl
fn both(): List<Str> =
  handle pick()
    .flip() =>
      resume(true) + resume(false)
    done(v) => [v]
```

```
  lam #3 (resume: _ [ptr])
      r5(List<Str>):
    $s6: List<Str> = resume(true)
    $s7: List<Str> = resume(false)
    ...
  $s11: () -> _ = #4
  lam #4 ($d13: Str) r12(List<Str>):
    let v: Str = $d13
    $s14: List<Str> = list v
    jump r12($s14)
  $s15: List<Str> = handle
      "multi ::Coin.flip again:0 done"
      $s1, $s4, $s11, ..
```

Trimmed where marked: the sum of the two lists, through the given of `Add`.

- `done` is a unit of one parameter, the block's value. It gives the handler's value.
- In a `multi` handler the line also has `many:0` when operation 0 is marked `@multishot`, and so for each of them. `again:0` is for one without the mark whose clause can resume more than once.
- When an operation meets the prompt, the part of the computation between them is captured. It is the value of `resume` in the clause.

**`resume`, once, never, many times.** The interpreter does this:

- Once: the captured part is moved, and runs on.
- Never: a clause that does not resume drops the part through its `cancel`. So the cleanups of the part run. The clause's value then goes to its answer.
- Many times: the first `resume` moves the part, and each later one runs on a copy of the part as it was captured.
- Kept: a clause that keeps `resume` as a value leaves the part waiting. `k.resume(v)` runs it later under a new handler that handles no operation: the handler does not travel with it, and the answer, the bug and the exits of the part are those of the call.

**Leaving the block after a resume.** Decided with the rule that every way out is a pad: the compilation model has both. `resume` is a call, so the resumed block leaves through it. An exit of the block goes to the exits of the `resume` call, a bug to its `bug`, a cancellation to its `cancel`. So an `orelse` around the `resume` takes an exit of the block, and the cleanups of the clause run. A `return`, a `break` or a jump to a join outside the block is not passed at the call. It goes to the `cancel` of the `resume` call first, so the clause's cleanups run, then on to its target.

```
fn byReturn(): Int =
  let r = handle run {
      let a = ask()
      return a + 1
    }
    .ask() =>
      defer { print("clause") }
      resume(4)
  r * 100
```

`byReturn()` gives 5, and the `defer` of the clause runs.

**A generator under `for`.** `for` is a prompt for `yield`. At each `yield` the body runs once for the value, outside the generator, then the generator is resumed. The body is a region with pads: a way out of it other than its `continue` drops the generator first, `abort $s1, v`, so its cleanups run.

```
// src/gen.sndl
fn sumOf(): Int =
  var s = 0
  for x in numbers()
    s += x
  s
```

```
fn sumOf() done(I64) ..:
  s: I64 = slot 0
  $s1: {(I64) -> () | ..} = #2
  lam #2 () r2(()) ..:
    drop @numbers()
    jump r2
  join P1
  join P2
  join j3
  for c4 let x: I64 in $s1 -> [j3],
      bug P1, cancel P2, .. P5
  $s6: I64 = load s
  $s7: I64 = add.i64 $s6, x
  store s, $s7
  jump c4
P1($v3: Bug [ptr]):
  abort $s1, bug $v3
  jump bug($v3)
...
j3(drop):
  abort $s1, ()
  $s8: I64 = load s
  jump done($s8)
...
```

Trimmed where marked: the pads `P2` and `P5`, which have the shape of `P1` and jump to `cancel` and `..`.

- The generator is a lambda, `#2`, that runs the source. Each value it yields runs the body with the value bound to `x`.
- The `for` line ends its block. Its body is the next block, its end `j3`.

**The three kinds of continuation** of the compilation model appear like this:

- **Exit.** A covariable: a name bound by `mu`, or a continuation passed at a call. It occurs only in consumer position. It cannot be stored, because nothing produces it as a value.
- **Captured `resume`.** A producer, made by the prompt. It can be stored. It is entered once, or aborted.
- **Multi-shot `resume`.** The same value, entered again on a copy of the captured part.

## What the form makes simple

**A constructor meeting a match is a jump.** After `area(Circle(2.0))` is inlined, written by hand in the text form:

```
  $s1: Shape = make @Circle 2.0
  switch $s1
  | Circle(r: F64) => L2
  | _ => F4
```

The cut reduces at compile time to the block `L2`, with `r` bound to `2.0`. No value is built and no tag is tested.

**An exit meeting its handler is a jump.** Inline `half` into the first `let` of `f`, by hand:

```
  join j1
  join j2
  ...
  br $s1, L2, L3
L2:
  exit neg
  ...
C3($v2: _ [word]):
  $c3: _ [word] = captured "neg" $v2
  jump j2($c3)
```

`exit neg` goes to the continuation passed for `neg`, which is `C3` here, on the way to the catch-all of the `orelse`. The cut reduces to a jump to `j2`. A failure that stays inside one function, after inlining, costs a branch.

**A machine is simple in four places.**

- `return`, `break` and `continue` are jumps.
- An exit is a jump to the continuation its caller passed. No frame is visited.
- Cleanup is a pad on the path. Nothing in the context runs it.
- `become` is a jump with the function's own continuations.

## The text form

The sequent form has three forms with the same content.

- The form in memory is what a machine runs and what passes transform.
- A binary form is what the build keeps in its cache, and what a published package may hold.
- A text form is for people and for tests.

The text form is specified first. The binary form is built for the cache of the build, and a published package may hold it in a later version; the Compilation model has its layout.

The text form is flat: one instruction per line, labels, and named values. A function's header lists its continuation parameters. A conditional jump has two targets and no fall-through, written `br $s2, L2, L3`. A `match` is a `switch`. A source position stands at the end of a line.

Its specification is the page The text of the sequent form. Everything there beyond these two paragraphs is a proposal. The tool of `sndl.form`, `compiler/form/tools/main.sndl`, reads and writes it:

```
main print <file.sndft>
main check <file.sndft>...
main lower [--fn <name>] [--no-pos]
           [--all] [--check] <path>
```

- `print` reads a text and writes it again.
- `check` runs the checker of the form on each text.
- `lower` checks a unit, lowers it, and prints the text of its own modules; `--all`, of every module it reaches. `--check` reads each text back and compares it with the tree instead of printing it.

## Choices

Every place where the design chose between two forms. For each: both designs, what each costs, the decision, and what the proper compiler builds.

1. **Exits: one covariable each, or names in the context.**
   - One covariable per exit: a call passes `[k; odd: k1; neg: k2]`. An exit is a jump to a known place, and the calling convention of the compilation model follows directly. It needs the exit set of each call, from types.
   - Names in the context: a call passes the context, and an exit searches it by name. It needs no types. An exit costs a search of the handler nodes.
   - **Decided:** a call passes a continuation for each exit, by name. The call lists a continuation for each exit handled at the call, and `..` forwards the caller's other continuations. `on` and `else` become labels. An exit is a jump to the continuation it was passed, and no context is searched. `..` stands only where the source has a rest variable `..R`. After the type check the names can become positions.
   - Built: exits by position. A call has an entry for each exit its callee lists, in the callee's order, and `..` only where the function passes on a rest. An exit that the callee's rest carries and an `on` around the call takes has an entry by its name after them. An exit that `orelse` or `capture` takes has its own entry, to a block that makes it a captured value.

2. **Cleanup: pads substituted, or pads walked.**
   - Substituted: `use` and `defer` rebind each covariable in reach to a landing pad, at compile time. A jump never visits anything. Every covariable that crosses a pad is rebound, including ones a block only might use.
   - Walked: a pad is a node of the context, and a jump walks the nodes between it and its target. Cheap to build; the walk is short, but it is a walk.
   - **Decided:** cleanup is substituted. Inside a `use` or a `defer`, each continuation that leaves is replaced by a pad: a label that runs the cleanup and jumps on. A jump never visits a context. The rest `..` is wrapped: any other exit runs the cleanup and is then forwarded. A bug and a cancellation are two hidden continuations, `bug` and `cancel`. Every call forwards them, and every `use` and `defer` pads them. A handler clause that does not resume jumps to the `cancel` of the captured call, so the cleanups of the captured part run. A native back end may later turn the pads of `bug` into unwind tables; the form does not know.
   - Built: as decided. The pads of a `defer` share one body, a lambda that `cleanup` calls. A pad of a `use` has one line of cleanup, `close`. The normal way out runs the cleanups inline, before its jump.

3. **A covariable: a frame, or a frame and a context.**
   - A frame only: a jump goes to the frame. The context the jump leaves must then be found another way, such as a signal sent down the frames.
   - A frame and its context: a jump walks from the current context to the covariable's. Every kept covariable must be padded where it is kept.
   - **Decided:** a frame and its context. After choices 1 and 2 the context holds only providers, handlers and scopes, and a jump walks nothing.
   - Built: in the interpreter a continuation is a value: a label of a frame with the context it restores. The context holds providers and handlers.

4. **A deep handler's answer: a link that `resume` sets, or a handler that is installed again.**
   - A link: the prompt's `h` is rebound by each `resume`. One mutable binding.
   - Installed again: each clause ends by handling the rest of the block anew, as a shallow handler does. No mutable binding, but a deep handler written as a library becomes a loop.
   - **Decided:** a handler clause takes its answer as a parameter: the continuation it gives its value to. `resume` is an ordinary call. It installs the handler again for the rest of the block, with the continuation of the `resume` call as the new answer. The form has no mutable binding for this. A machine attaches the captured part to the new prompt at each `resume`; for a `resume` that runs once it may use a link inside, and the form does not show it.
   - Built: a clause is a unit that takes `resume` first and has its answer as its `done`. One `handle` line starts the handler, with its mode.

5. **A second `resume`: enter the same frames, or copy them.**
   - Same frames: the frames are immutable, so a resume enters them again, and only the variables are wound back. Nothing is copied. It breaks if one `resume` is entered while an earlier call of it has not returned.
   - Copy: each resume runs on its own copy. A covariable bound inside the copied part points to the original. A copy must then rebind or relocate them.
   - **Decided:** each `resume` runs on its own copy of the captured part. The first may move the part, and a later one copies it whole: frames, scopes and slots. The stack is a list of segments, and a captured part is one segment whose only tie to what lies below is its base. Sharing the frames and copying only the slots, as first written here, is wrong: a frame holds continuations that point at the frames below.
   - Built in the interpreter: the first `resume` moves the part, and a later one runs on a copy of the part as it was captured. The copy holds what the continuation reaches: the frames newer than the handler, the cells made after it, and the handlers started inside it.

6. **Patterns: deep in `case`, or flat.**
   - Deep: an arm holds a pattern of core. The form stays close to the source and to core's matching.
   - Flat: a `case` tests one constructor, and the lowering builds a decision tree. Every test is then a cut a compiler can eliminate.
   - **Decided:** flat. A `switch` tests one constructor of one value, and the lowering builds the tree of tests. `x is P` is a `switch` whose success label takes the names it binds. When no arm matches, a visible line raises the `bug`. Core keeps deep patterns.
   - **Decided:** an arm that can fail after its constructor fits ends its `switch`. The lowering stays that simple, and a pass removes a test whose answer is already known on the path.
   - Built: as decided, with the arms that test the constructor of one value, one after another, in one switch, and `_` or a name last. An arm of a case of a view is tested on its own: the given's `view` first, then a switch on what it gives.

7. **Guards: in the arm, or join points.**
   - In the arm: an arm has a guard `mu`, and false tries the next arm.
   - Join points: each guard is a `cond` whose false branch jumps to a join point that matches the remaining arms.
   - **Decided:** join points. A guard is a `br` whose false side jumps to the label for the remaining arms. This follows from choice 6.
   - Built: as decided, written `br.guard`.

8. **Variables: names in a scope, or cells.**
   - Names: a `var` is a name that `set` replaces, and closures share the scope. A read of a variable is an atom only when nothing after it in the same expression may assign it; otherwise it is copied to a temporary.
   - Cells: `var` makes a cell, with primitives to read and write it. Every read is explicit, and its order is plain.
   - **Decided:** a `var` makes a slot. A read and a write are instructions: `slot`, `load` and `store`. Every other name is a value bound once. A later pass may turn a slot that no block or function captures into plain values, carried by labels with parameters. A slot made inside a captured part is copied with it, and a slot outside is not. The word is "slot" and not "cell", because the library has a `Shared` cell.
   - Built: as decided. A parameter or a `let` that the function assigns is a slot too. A `var` of a module is written by the operation `set`. The pass `slots` turns a slot into values when nothing captures or lends it and its value has no count.

9. **Temporaries: names in the scope, or slots in frames.**
   - Names: a temporary is a hidden name, `$s4`, bound into the current scope.
   - Slots: a frame holds the values its consumer needs. Nothing shared is written.
   - **Decided:** a temporary is a value bound once in its frame. This follows from choice 8.
   - Built: every value is a number of its unit, bound once, and a frame is an array indexed by the numbers. The value keeps its name for the text.

10. **Natives: host code that calls back, or natives in the form.**
    - Host code: a native of core runs on a hosting core machine. When it calls program code, the call is handed to the sequent machine, and the native's own continuation waits as a frame.
    - In the form: every native that calls program code is written in the form, or in Sendurel.
    - **Decided:** no native calls back. A native takes values and gives a value or an exit. Anything that calls program code is written in Sendurel on top of such natives. The bridge then goes.
    - Built in the interpreter: a host function never calls the machine. One that needs program code, as `print` needs the `Show` of the program, gives the machine the call and the host function that takes its value; the machine makes the call and goes on there.

11. **In-out arguments: nodes on both sides, or values on every exit.**
    - Nodes: the callee's node attaches the out values to an exit; the call site's node writes them back.
    - Values on exits: with one covariable per exit, each exit covariable of the call takes the payload and the out values.
    - **Decided:** neither. The call passes the place: the variable's slot, or its slot and a field path, and the function loads and stores through it. Exits stay as they are and nothing is written back. A write made before a bug is kept. A lent variable cannot be used elsewhere in the same call.
    - Built: as decided. A place is a slot and a path of fields and indexes.

12. **`if` and `while`: a `cond`, or a `case` on `Bool`.**
    - `cond` gives the message of core when the value is not a `Bool`.
    - A `case` with `true` and `false` is one form less.
    - **Decided:** `br`, the conditional jump with two targets that was decided for the text form.
    - Built: `br`.

13. **Captured parts: covariable and context, or a slice of frames.**
    - Covariable and context: the covariable of the operation and its context. Capture costs nothing.
    - A slice: the frames from the operation to the prompt, listed. Needed only if they are copied.
    - **Decided:** the frames from the operation to the prompt, as one segment of the stack. A copy needs to know what to copy. This follows from choice 5.
    - Built in the interpreter: the frames from the operation to the handler are one part, which a `resume` moves or copies.

## The checker

The checker of the form, in `sndl.form`, checks eight rules. Each finding names its rule.

| Rule | What it checks |
| --- | --- |
| shape | The units, blocks and labels are in their places, and each block ends with one jump |
| bound | Each label names a block or a label of the unit |
| kind | A jump gives a label as many values as it takes |
| exit | The exits of a call match the callee, and `..` stands only where the unit has a rest |
| name | Each value is bound once and named in its table |
| class | The values of a jump and the operands of an operation have the classes they take |
| order | On every path a value is bound before its use, and a slot is made before it is read |
| count | `take` and `put` name a slot or a place, and `only` gives a `Bool` |

- The rule on exits counts the exits of a call of a function of the same module only. After the callee's own, a call with a rest may have entries whose names begin with `$return`, `$break` and `$continue`.
- That each value is released or handed on once on every path is not checked here: that is the pass `counts`.
- A finding fails the run: the tool ends with code 1.

```
$ main check half.sndft
half.sndft: class: half: `br` takes a
  Bool, u8
half.sndft: kind: half: `done` takes 1
  values and is given 2
form check: 1 files, 1 units,
  0 messages, 2 findings
```

The lines are folded here.
