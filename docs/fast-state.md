# Fast code with much state

A parser, a compressor or a solver keeps tables, positions and counters, and changes them millions of times. This page shows which form of such a program is fast. Two rules bring the most:

- **A hot loop works on names of its own,** and not on the fields of a record.
- **A change happens in place,** and never on a copy.

Write the program in the plain way first. Then measure, and change the loops that count.

Where the page says how much a form costs, it was measured with small loops on Linux x64, built with `--release`. Take it as a rough size.

## Name the table before the loop

A record passed in-out, as `s: !State`, is a good way to hand state around. Inside a loop, each `s.win[i]` goes through the record again.

```
fn compare(s: !State, a: Int, b: Int) =
  var len = 0
  while len < 258 and
      s.win[a + len] == s.win[b + len]
    len += 1
  s.len = len

data State =
  (win: Array<U8>, len: Int, sum: Int)
```

Bind a slice of the array to a name, once, before the loop:

```
fn compare(s: !State, a: Int, b: Int) =
  let win = &s.win[0..]
  var len = 0
  while len < 258 and
      win[a + len] == win[b + len]
    len += 1
  s.len = len
```

- The first form takes more than twice as long.
- `&s.win[0..]` copies nothing. It is a view of the array.
- This slice reads. One that stores is made with `!`, as `!s.win[0..]`, and the change is then in `s.win`.
- Other fields of `s` can be read and changed while the name is in use.

**Do the same with numbers.** A field that changes in each round goes into a `var`, and back into the record after the loop:

```
fn sumAll(s: !State) =
  let win = &s.win[0..]
  var sum = s.sum
  for i in 0..win.size
    sum += win[i].toInt
  s.sum = sum
```

An exit or a `bug` in the loop skips the last line. If the caller needs the field then, write it back before leaving.

## Do not name it at each step

Making a slice costs an allocation. That is nothing before a loop, and much in a small function that the loop calls.

```
fn step(t: &Tables, i: Int) =
  let head = !t.head[0..]
  head[i & 1023] = i

data Tables =
  (head: Array<Int>, prev: Array<Int>)
```

Here the slice costs over twenty times as much as the store. Index the field directly:

```
fn step(t: &Tables, i: Int) =
  t.head[i & 1023] = i
```

Or make the slice in the caller, before its loop, and pass it as a parameter `head: ![Int]`.

## Split the state

When the hot path is a function for each step, one large record is not the fastest form:

```
data State =
  (head: Array<U16>, prev: Array<U16>,
   hash: Int, sum: Int)

fn step(s: !State, i: Int) =
  s.hash = ((s.hash << 5) ^ i) & 32767
  let old = s.head[s.hash]
  s.prev[i & 32767] = old
  s.head[s.hash] = i.wrapU16
  s.sum += old.toInt
```

Split it by how it changes. The arrays stay in one record, which is lent. The numbers go into a small record, which is passed in-out:

```
data Tables =
  (head: Array<U16>, prev: Array<U16>)
data Place = (hash: Int, sum: Int)

fn step(t: &Tables, p: !Place, i: Int) =
  p.hash = ((p.hash << 5) ^ i) & 32767
  let old = t.head[p.hash]
  t.prev[i & 32767] = old
  t.head[p.hash] = i.wrapU16
  p.sum += old.toInt
```

- The first form takes about a third longer.
- `&Tables` is enough to store into its arrays. A lent record cannot get a new array or a new number.
- **Keep the small record to four numbers.** Up to four are passed as plain values. With a fifth, the record is an object in memory, and a small step took half as long again.
- A small record inside the large one does not help. It has to be a variable of its own.
- What belongs to one block of the work is made inside the function for that block, and is in no record at all.

The price is longer lists of parameters. Do it for the few functions of the hot path, and leave the rest as they are.

## An array for a table

A `List` is changed in place too, but each store first asks whether the list has another holder. An `Array` has one owner, so it does not ask.

```
fn count(n: Int): Int =
  var seen = List.repeat(0, 256)
  for i in 0..n
    seen[i & 255] += 1
  seen[0]
```

With `Array<Int>(256)` in the first line, the same loop is more than four times as fast.

- Use an `Array` for a table of a fixed size: counts, hash heads, a window.
- Use a `List` for what grows, and for what is copied or kept.

## Keep changes in place

A value with one holder is changed in place. With two, it is copied first. In a loop, that turns time that grows with `n` into time that grows with the square of `n`.

**A second name.** `before` holds the list while it changes, so each round copies it:

```
fn fill(n: Int): Int =
  var xs: List<Int> = []
  var most = 0
  for i in 0..n
    let before = xs
    xs .= push(i)
    most = before.size
  most
```

Keep what you need of it, `let before = xs.size`, and nothing is copied.

**A function that gives a new value.** On an in-out variable, `w.items .= f(x)` keeps the old value until `f` is done. Unless `f` is very small, it works on a copy:

```
data Work = (items: List<Int>, seen: Int)

fn step(w: !Work, x: Int) =
  w.items .= addBoth(x)
  w.seen += 1

fn addBoth(xs: List<Int>, x: Int)
    : List<Int> =
  let ys = xs + [x]
  ys + [x * x]
```

Let the function take the value in-out:

```
data Work = (items: List<Int>, seen: Int)

fn step(w: !Work, x: Int) =
  addBoth(!w.items, x)
  w.seen += 1

fn addBoth(xs: !List<Int>, x: Int) =
  xs .= push(x)
  xs .= push(x * x)
```

On a `var` of the same function, `xs .= f(x)` makes no copy.

**An operation of an object.** A list that is given to an object and comes back is copied when the object changes it:

```
codata Rule =
  .apply(ys: List<Int>, x: Int)
    : List<Int>

fn small(): Rule =
  .apply(ys, x) =>
    if x < 0 then ys else ys + [x]

fn run(r: Rule, n: Int): Int =
  var ys: List<Int> = []
  for x in 0..n
    ys = r.apply(ys, x)
  ys.size
```

Let the object answer a question, and change the list outside:

```
codata Rule =
  .fits(x: Int): Bool

fn small(): Rule =
  .fits(x) => x >= 0

fn run(r: Rule, n: Int): Int =
  var ys: List<Int> = []
  for x in 0..n
    if r.fits(x) then ys .= push(x)
  ys.size
```

[Memory model](spec/24-memory-model.md) has the rule behind these, and more lines that hold a value twice.

## Small functions over any type

A function over `T` that stores into an array takes several times as long as one for a single type:

```
fn put<T>(a: ![T], i: Int, v: T) =
  a[i] = v
```

In a hot loop, write it for the type you have: `fn put(a: ![Int], i: Int, v: Int)`.

## Find the slow line

**Ask for the copies.** `sndl run --copies` lists the lines that copied the most, when the program has ended. For `fill(10000)` above, in a file `held.sndl`:

```
sndl run --copies held.sndl
```

```
copies: the lines that copied the most bytes
       bytes      copies  line
   399960000        9999  held.sndl:6
```

9,999 copies in 10,000 rounds: the line copies each time. [Tooling](toolchain/02-tooling.md) says what is counted.

**Run it at two sizes.** With four times the input, a program without copies takes about four times as long. One that copies in its loop takes far more.

**Have the checker watch a variable.** `@inplace` on a `var` makes each line that would copy it a compile error:

```
@inplace var xs: List<Int> = []
```

It looks at that function only. [U20](messages.md#u20) shows its message.

**Measure a release build.** `sndl run` builds for debugging, and `sndl build --release` for speed.
