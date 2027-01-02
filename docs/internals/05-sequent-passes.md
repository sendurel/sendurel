# Passes over the sequent form

A pass takes a module of the sequent form and gives a module that means the same. The lowering writes plain code: a `var` is a slot, a `for` over a range makes a range, a small function is called. The passes make that code smaller and faster, and place the counts that free memory.

The passes are in the library `sndl.passes`, under `compiler/passes/`. [The sequent form](03-sequent-form.md) has the form, and [its text](04-sequent-text.md) the spelling of the examples here.

## The eleven passes

| Pass | What it does |
| --- | --- |
| `chains` | A chain of `map`, `filter` and the like becomes one loop |
| `arms` | A row of questions about one value becomes one `switch` |
| `loops` | A `for` over a range of whole numbers becomes a plain loop, or is written out round by round |
| `append` | Adding to a list becomes one line |
| `consts` | A list, a map or a record of constants becomes data |
| `counts` | Places the counts, and makes changes happen in place |
| `slots` | A variable that nothing captures becomes plain values |
| `inline` | A small function takes the place of its call |
| `known` | A test whose answer is known is decided |
| `forward` | A label that only passes its values on goes |
| `early` | An in-out variable gives up its old value sooner |

They run in this order:

```
chains
arms
loops
append
consts
counts
slots
inline, known, forward
inline, known, forward
early
```

- `inline`, `known` and `forward` run twice, since each makes work for the others. No pass runs until nothing changes.
- `chains` comes first: the loop it writes over a range is then one for `loops`. It reads the whole program, so it knows the functions of other packages that a step calls.
- `loops`, `append` and `consts` come before `counts`: a range that is not made, a list of one item that is not made and a constant need no counts.
- The others come after it. They keep the counts right, or leave alone what would need new ones.

## When they run

- A build runs them over the whole program, the standard library and the runtime with it, after the lowering and the compile-time code, and before the machine code. A build that takes every object from the cache has nothing to run them on.
- A debug build and a release build run the same passes. No option of `sndl` turns them off.
- The machine first runs each module through `slots`. Then `inline` can reach a function of another file of the same package.
- The interpreter runs the form without them: `sndl eval` and `comptime` code. A program means the same with and without them.
- `counts` is the one pass that decides when memory is freed. The others only make the program faster and smaller.

The compiler's own tool prints the form after all passes. It is built from `compiler/passes/tools/main.sndl`:

```
main counts --passes --no-pos <path>
```

It runs them on each file alone, so it inlines only functions of the same file. The examples below show a function before and after one pass. Hidden names, as `$s1` and `s$p9`, are the compiler's. A line wider than the page is wrapped and indented.

## `chains`: a chain as one loop

```
fn total(xs: List<Int>): Int =
  xs.map(x => x * 2)
    .filter(x => x > 4).sum
```

Before, `map` and `filter` each make a list, and call a function value for each item. After all passes there is one `for`, with the lines of both lambdas in its body:

```
fn total(xs: List<I64>) done(I64) ..:
  join E5
  for C6($acc0$p7: I64 = 0)
      $x22: I64 in xs -> [E5]
  $s3$h23: I64 = mul.i64 $x22, 2
  $s13$h24: Bool = gt.i64 $s3$h23, 4
  br $s13$h24, Y9($acc0$p7),
    C6($acc0$p7)
Y9($acc0$p8: I64):
  $h25: I64 = $acc0$p8
  $h26: I64 = add.i64 $h25, $s3$h23
  jump C6($h26)
E5(drop, $acc0$p9: I64):
  release xs
  $s25: I64 = $acc0$p9
  jump done($s25)
```

A chain is a source, steps and an end:

- The source is a collection of core: a list, an array, a range, a text, bytes, a set or a map.
- The steps are `map`, `filter`, `flatMap`, `indexed`, `zip`, and `take` and `drop` of a list.
- The end is `fold`, `sum`, `count`, `any`, `all`, `find`, `first`, `has`, `size`, `isEmpty`, `min` or `max`, the `for` that walks the result, or a list. `sum`, `min` and `max` are for numbers.

One step alone becomes a loop too. `take`, `drop`, `zip`, `first`, `has`, `size` and `isEmpty` alone stay calls, since the call is as quick. So does `sort`, which needs the whole list: a chain ends before it and another begins after it.

**A lambda is put in place** when it is written in the chain or used there alone. Any other function is called in the loop, and so is a lambda with a function inside that the value of a `comptime` block holds. The pair that `indexed` or `zip` gives is not made when the lambda or the `for` only reads its parts.

**Which steps join.** Run in turns, the steps must not be told apart from steps that run one after the other, but by which bug ends the program. The pass puts each step in one of three groups:

| Group | What it does |
| --- | --- |
| sure | It has no effect, cannot end in a bug, and always ends |
| quiet | It has no effect, and may end in a bug, as `x + 1` may |
| loud | It has an effect, leaves by an exit, or changes a variable around it |

- Quiet and sure steps join in any number.
- One loud step joins sure steps that read nothing it can change.
- A step that stops early, as `any`, `find` or `take`, wants each step before it to be sure: those steps no longer run for the items after the stop.
- A step does not join one that reads a variable it changes.

A function of the program is put in its group by its lines, and those of the functions it calls. A function value from elsewhere is loud.

Where a step does not fit, the chain is cut before it. The steps so far make a list, and the next loop walks that one. `sndl build --chains` lists each cut with its reason.

## `arms`: a row of cases as one `switch`

A derived `Eq`, `Ord` or `Show` goes over the cases of its type and asks for one after the other. So does a function with an `if k is ...` for each case. The pass joins such questions when they stand in a row and ask the same value:

```
  switch a
  | Add => L1
  | _ => j1
j1(drop):
  switch a
  | Num(n: I64) => L2(n)
  | _ => L3
```

```
  switch a
  | Add => L1
  | Num(n: I64) => L2(n)
  | _ => L3
```

The second `switch` must be alone in its block, and nothing else may go to that block. A case that an earlier arm has keeps the earlier arm. The machine level makes one jump of a long `switch`.

## `loops`: a range as a loop

```
fn sum(n: Int): Int =
  var s = 0
  for i in 0..n
    s += i
  s
```

Before, the `for` walks a range that is made for it:

```
fn sum(n: I64) done(I64):
  s: I64 = slot 0
  $s1: Range<I64> = range ".." 0, n
  join j1
  for c2 let i: I64 in $s1 -> [j1]
  $s2: I64 = load s
  $s3: I64 = add.i64 $s2, i
  store s, $s3
  jump c2
j1(drop):
  $s4: I64 = load s
  jump done($s4)
```

After, `i` is a number that a loop carries, and there is no range:

```
fn sum(n: I64) done(I64):
  s: I64 = slot 0
  join j1
  $l6: _ [u8] = lt.i64 0, n
  br $l6, L7, j1(())
L7:
  loop c8(let i: I64 = 0)
  $s2: I64 = load s
  $s3: I64 = add.i64 $s2, i
  store s, $s3
  jump c2
j1(drop):
  $s4: I64 = load s
  jump done($s4)
c2:
  $l7: I64 = addw.i64 i, 1
  $l8: _ [u8] = lt.i64 $l7, n
  br $l8, c8($l7), j1(())
```

- It takes `a..b` and `a..=b`, with `.by(s)`, `.reverse` or one of each. The range must be written in the `for`.
- A range with no value is found before the loop. No round adds past the end of the type.
- A step that is not written as a number above zero is tested once, before the loop.

**A short loop is written out.** When the ends and the step are written as numbers, the walk has at most 8 rounds, and the rounds have at most 128 lines together, the body stands once for each round. The number of the round stands in it as a literal.

```
fn triple(n: Int): Int =
  var s = n
  for i in 1..=2
    s = s * 2 + i
  s
```

```
fn triple(n: I64) done(I64):
  s: I64 = slot n
  join j1
  jump U7
U7:
  $s2$u7: I64 = load s
  $s3$u8: I64 = mul.i64 $s2$u7, 2
  $s4$u9: I64 = add.i64 $s3$u8, 1
  store s, $s4$u9
  jump U8
U8:
  $s2: I64 = load s
  $s3: I64 = mul.i64 $s2, 2
  $s4: I64 = add.i64 $s3, 2
  store s, $s4
  jump c2
c2:
  jump j1(())
j1(drop):
  $s5: I64 = load s
  jump done($s5)
```

A body that holds a loop, a function, a handler or a cleanup is not written out.

## `append`: one item more

```
fn join(xs: List<Int>,
    ys: List<Int>): List<Int> =
  xs.push(3) + ys
```

Before, `push` is a call, and `+` goes through the given of `Add`:

```
  $ty1: _ [ptr] = type @I64
  $s2: List<I64> = @`push`(xs, 3,
      $type0: $ty1)
  $ty3: _ [ptr] = type @I64
  $s4: _ [word] =
      @`Add<List<T>, List<T> => List<T>>`(
        $type0: $ty3)
  $s5: List<I64> = $s4.add($s2, ys)
  jump done($s5)
```

After:

```
  $s2: List<I64> = push xs, 3
  $s5: List<I64> = lcat $s2, ys
  jump done($s5)
```

- `xs + [x]` becomes a `push` too, and the list of one item is not made.
- `+` of two values of `Bytes` becomes `lcat` too.
- The machine changes the list in place when it has one holder and room.
- A join waits for the values it joins. In `out = out + a + f(x)` the call stands after the first join, and `out` has to keep its value while `f` runs. So the joins go down to the line that uses them, behind the call, and `out` grows in place. The read of `out` stays where it is, because the body of a `for` around it may give `out` another value while `f` runs.

## `consts`: constants as data

```
fn table(): List<(Int, Int)> =
  [(1, 2), (3, 4)]
```

Before:

```
  $s1: (I64, I64) = tuple 1, 2
  $s2: (I64, I64) = tuple 3, 4
  $s3: List<(I64, I64)> = list $s1, $s2
  jump done($s3)
```

After:

```
  $s3: List<(I64, I64)> = const
      "L2;T2;i1;i2;T2;i3;i4;"
  jump done($s3)
```

- The text holds the value, and the machine writes it into the program as data. No code runs for it, however long the table is.
- It takes lists, tuples, maps, sets and cases of data types whose parts are all constants.
- A map or a set is put in key order. Its keys are whole numbers or texts in the order of core. One with other keys, or with an `Ord` of the program, stays code.
- A case must be of a data type of the same file with no type variables.

## `counts`: who holds a value

A list, a text or a closure lives while something holds it. `counts` writes a `hold` where a value gets one holder more, and a `release` where a holder is done with it. The last one frees the value.

```
fn keep(xs: List<Int>)
    : (List<Int>, List<Int>) =
  (xs, xs)
```

```
  hold xs
  $s1: (List<I64>, List<I64>) =
      tuple xs, xs
  jump done($s1)
```

The function gets `xs` with one count and gives it away twice, so it needs one more. The second use takes the count the function had.

- A value is released after its last use on each path, not at the end of the function.
- What a parameter of a label gets needs no count when each jump to it passes a part of something lent. So a variable that walks down a lent tree, as in `while t is Node(l, _, _)`, counts nothing.
- A parameter that a function only reads is lent: neither side counts. The machine finds these over the whole program.
- A rule beside the pass checks its work: a value released twice, a leak, a use after the last count. The tests run it.

**A change in place.** A list with one holder can be changed where it is. So the pass, by the part of it called `place`, moves a variable's value out for a change and puts it back.

```
data Queue = (items: List<Int>, n: Int)

fn put(q0: Queue, x: Int): Queue =
  var q = q0
  q.items .= push(x)
  q
```

After `append` and before `counts`:

```
  $s1: Queue [(ptr, i64)] = load q
  $s2: List<I64> = $s1.items
  let $t1: List<I64> = $s2
  $s4: List<I64> = push $t1, x
  let $t2: List<I64> = $s4
  $s5: Queue [(ptr, i64)] = load q
  $s6: Queue [(ptr, i64)] =
      update $s5.items, $t2
  store q, $s6
```

After:

```
  $s2: List<I64> = take q.items
  let $t1: List<I64> = $s2
  $s4: List<I64> = push $t1, x
  let $t2: List<I64> = $s4
  put q.items, $t2
```

`take` empties the place, so `$s2` is the only holder of the list, and `push` copies nothing.

The same with `with`, where a field goes out of a record and back into it:

```
q with (items: q.items + [x])
```

```
  $s1: List<I64> = takefield q.items
  $s5: List<I64> = push $s1, x
  $s6: Queue [(ptr, i64)] =
      update q.items, $s5
```

**A variable that others see stays full while something can stop.** An in-out parameter is the caller's variable. A bug between `take` and `put` would leave it empty. So a change that can end in a bug gets a line `probe` before it, which does the part that can fail:

```
fn cut(xs: !List<Int>, n: Int) =
  xs = xs[..n]
```

```
  $s1: List<I64> = load xs
  hold $s1
  drop probe "slice" $s1, 0, n
  $cr3: List<I64> = take xs
  release $cr3
  $s2: List<I64> = slice $s1, 0, n
  release $s1
  store xs, $s2
  jump done
```

The bounds are checked while `xs` still holds its list. After the `probe` the slice cannot fail, so `xs` gives up its value.

Where the change calls a function of the program, the variable keeps its value over the call, and the list is copied. `early` mends some of these.

## `slots`: variables as values

`sum` once more, as `loops` left it. After `slots` there is no `slot`, `load` or `store`:

```
fn sum(n: I64) done(I64):
  join j1
  $l6: _ [u8] = lt.i64 0, n
  br $l6, L7(0), j1((), 0)
L7(s$p8: I64):
  loop c8(let i: I64 = 0,
      s$p9: I64 = s$p8)
  $s2: I64 = s$p9
  $s3: I64 = add.i64 $s2, i
  jump c2($s3)
j1(drop, s$p10: I64):
  $s4: I64 = s$p10
  jump done($s4)
c2(s$p11: I64):
  $l7: I64 = addw.i64 i, 1
  $l8: _ [u8] = lt.i64 $l7, n
  br $l8, c8($l7, s$p11),
      j1((), s$p11)
```

A read gives the value of the last write. Where two ways meet, the label takes the value as one more parameter, and a loop carries it from round to round.

A variable stays a slot when:

- its value has a count, as a list or a text;
- a lambda, a block or an object captures it;
- it is lent to an in-out parameter, or is one;
- a pad, or the result or an exit of a call, leads to code that reads it.

## `inline`: small functions

```
fn half(n: Int): Int = n / 2

fn f(n: Int): Int = half(n) + 1
```

Before:

```
  $s1: I64 = @half(n)
  $s2: I64 = add.i64 $s1, 1
  jump done($s2)
```

After:

```
  $s1$i3: I64 = div.i64 n, 2
  $s1: I64 = $s1$i3
  $s2: I64 = add.i64 $s1, 1
  jump done($s2)
```

- It takes a function at the top of a file of the same package, of at most 12 lines without the counts. `@inline` on the function lifts the limit, and `@noinline` keeps every call.
- A function stays a call when it calls itself, holds a lambda, or has an in-out parameter, a rest of exits, a `use`, a `defer`, a `with`, a `supervise`, a task scope or a `become`.
- An `exit` of the function becomes a jump to the place where the caller takes it.
- A label that one jump reaches is put where the jump is. In `sum`, the lines of `c2` so go to the end of the loop's body.

## `known`: tests with a known answer

```
data Shape = | Sq(side: Int) | Dot

fn area(s: Shape): Int =
  match s
    Sq(a) => a * a
    Dot => 0

fn nine(n: Int): Int = area(Sq(n))
```

`inline` puts `area` into `nine`, so the case is built and tested in one function:

```
  $s1: Shape [ptr] = make Sq n
  join I7
  join I10
  switch $s1
  | Sq(a$i3: I64) => I8
  | Dot => I9
  | _ => I10
```

After `known`, the test is gone, and the other arms with it:

```
  $s1: Shape [ptr] = make Sq n
  join I7
  let a$i3: I64 = n
  jump I8
```

- It decides a `switch` on a literal and on a case built in the same function, and a `br` on `true` or `false`.
- It works out a comparison of two whole numbers written in decimal: `3 < 4` is `true`.
- The value that was tested is still built, since its counts are placed. An arm that binds a value with a count is left to the test.

## `forward`: labels that pass on

```
fn low(c: Bool, n: Int): Int =
  if c then 1 else n
```

Before:

```
  join j1
  br c, L2, L3
j1($s1: I64):
  jump done($s1)
L2:
  jump j1(1)
L3:
  jump j1(n)
```

After:

```
  br c, L2, L3
L2:
  jump done(1)
L3:
  jump done(n)
```

`j1` only gave its value to `done`, so each jump to `j1` goes to `done`. A label that a cleanup needs, or the body of a loop, stays.

## `early`: the old value goes sooner

```
fn more(xs: List<Int>, n: Int)
    : List<Int> =
  xs.push(n)

fn grow(xs: !List<Int>) =
  xs .= more(1)
```

`counts` saw a call of `more`, which could end in a bug, so `xs` keeps its list until the store. After `inline`:

```
  $s1: List<I64> = load xs
  hold $s1
  let $t1: List<I64> = $s1
  let n$i4: I64 = 1
  $s2$i5: List<I64> = push $t1, n$i4
  $s2: List<I64> = $s2$i5
  $cr3: List<I64> = take xs
  release $cr3
  store xs, $s2
  jump done
```

The list has two holders at the `push`, so it would be copied. Nothing here can stop, so `early` moves the two lines up:

```
  $s1: List<I64> = load xs
  hold $s1
  $cr3: List<I64> = take xs
  release $cr3
  let $t1: List<I64> = $s1
  let n$i4: I64 = 1
  $s2$i5: List<I64> = push $t1, n$i4
  $s2: List<I64> = $s2$i5
  store xs, $s2
  jump done
```

Now the `push` has the only holder. Where the change stores one item of a list, a `probe` of the index comes first.

## What is not done

- A `for` over a generator is not made a plain loop. So a chain over one, or over a type of a library, stays calls.
- A function of another package is not inlined, nor one given as a value.
- A number is not worked out through a function: `known` folds comparisons only, and `loops` the arithmetic on the number of a round.
- The same value worked out twice is worked out twice. The same test made twice on one path is made twice.
- A check that is the same in every round is not moved out of the loop. No pass removes the check of an index.
- `toSet`, `toMap` and `join` at the end of a chain get a list. The list that a chain gives grows item by item, also where its size is known.
- A list that never leaves its function still gets memory of its own.

Some of these are planned for the next versions.
