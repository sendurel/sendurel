# Patterns

A pattern tests the shape of a value and binds names to its parts. Patterns are used by `match`, by `let`, and by the single-pattern test `is`. `match` itself, and a `let` whose pattern might not match, are described under Blocks and control flow.

```
match shape
  Circle(r) if r > 10 => "big circle"
  Circle(_)           => "circle"
  Rect(w, h)          => "rect {w} by {h}"
```

| Pattern | Matches |
| --- | --- |
| `_` | Anything |
| `x` | Anything, bound to `x`. A name that binds starts with a lower-case letter |
| `42`, `-1`, `"hi"`, `'a'`, `b'-'`, `true` | That literal |
| `1..=9`, `'a'..='z'` | A value in the range |
| `Circle(r)` | A constructor and its fields |
| `Click(button: b, ..)` | A constructor, with a field by its name |
| `End`, `None` | A case with no fields. A case starts with a capital letter |
| `log.Level.Info` | A case, with its type or its module before it |
| `.find(id)` | A call as data, on a `Call` of an effect. Effects and providers has it |
| `(a, b)` | A tuple |
| `(name: n, ..)` | A record, naming some of its fields or pure functions |
| `[]`, `[a, b]`, `[first, ..]`, `[first, ..mid, last]` | A list by its shape, with one `..` at any place. `..mid` names the part it stands for |
| `x :: rest` | A list's first element and the remainder. Of a slice the remainder is a slice |
| `p as x` | What the pattern `p` matches, with the whole value bound to `x` as well |
| `Html(src)` on a `Body` | A constructor of a view type, through a View given. See Patterns over opaque types, under Opaque types and views |

A case can list alternatives with a bar between them, and each alternative binds the same names. A name binds once in a pattern, so `(x, x)` is a compile error. The order of the names does not matter. A guard follows the pattern with `if`. A guard ends at `=>`: no lambda is read inside it, and one that is wanted there goes in parentheses.

**A name may have another type in each alternative.** The arm is then checked once for each alternative, and compiled once for each, as if each had the guard and the body for itself.

```
data Column =
  | Ints(ints: List<Int>)
  | Floats(floats: List<Float>)
  | Texts(texts: List<Str>)

fn len(c: Column): Int =
  match c
    Ints(xs) | Floats(xs) | Texts(xs) =>
      xs.size
```

- The guard and the body must be right for every alternative. A message that holds for one of them names it: "in the arm as checked for the alternative `Texts(xs)`".
- The arm gives one type, whichever alternative matched, as the arms of a `match` do.
- An alternative inside a pattern counts too: `Cell(Ints(xs) | Texts(xs), n)` is checked for each way through it. A pattern with more than 64 ways is a compile error when a name has two types in it.
- The code of the arm is made once for each alternative, so a long body under many alternatives belongs in a generic function that the arm calls.
- Alternatives whose names agree in type are one arm, checked and compiled once.
- Only an arm of a `match` takes them. In `is`, `let` and a parameter the types agree.

`as` binds a whole value and its parts in one pattern, so the value does not have to be built again. The pattern comes first and the name second, as in an import: `total as sum`.

```
match tree
  Node(l, _, _, Node(rl, ..) as right) =>
    join(l, popMin(right))
```

**How `as` binds.** `as` takes the whole pattern on its left, with all its alternatives, and a name on its right. In `Circle(n) | Square(n) as s` the name `s` stands for the value in both cases. A part is named with parentheses.

```
match xs
  a :: rest as all => f(all)
  // all is the whole list

match xs
  a :: (rest as r) => g(r)
  // r is the tail
```

The first letter decides what a name in a pattern means. A capitalized name is a case, and a lower-case name binds the value. The names of types and cases therefore start with a capital, and all other names with a lower-case letter. A misspelled case is then an unknown case, not a silent binding.

**Single-pattern tests.** `is` checks a value against one pattern and gives a `Bool`. Names bound by the pattern are available where the test is known to have succeeded: in the right side of an `and` after the test, in the `then` branch of an `if` and in the body of a `while` whose condition is the test. Nowhere else: not after `not`, not in the other side of an `or`, and not in the lines after an `if` that returned. `let Circle(r) = shape orelse return` binds for the lines that follow.

```
if shape is Circle(r) and r > 10 then
  big(r)

let ready = state is Running(_)
```

A `match` is still the tool when several cases matter, because it checks that none is missed.

**What a `match` must cover.** A `match` with a value that no arm takes is a compile error that names a missing value.

- What counts: the cases of a data type, through tuples and fields to any depth; `true` and `false`; the shapes of a list; the cases of one view.
- A list counts by its length and by its items from both ends. So `[]` and `[..init, last]` take every list, and so do `[]`, `[a]` and `[a, .., b]`.
- A number, a text, a `Char` and a range never cover their type. Such a `match` ends with an arm that cannot fail.
- An arm with a guard counts for nothing.
- An arm that no value can reach is a warning, not an error. So a `match` still compiles when a library removes a case.

```
match (a, b)
  (Some(x), Some(y)) => x + y
  (None, _) => 0
// error: (Some(_), None) is missing
```

**Which patterns can fail.** A pattern that takes every value of its type cannot fail: `_`, a name, the one case of a type with one case, and a tuple or a record of such patterns. Any other pattern can fail. So can a record pattern that calls a function with an exit, and a view pattern unless the view type has one case. A `let` whose pattern can fail needs an `orelse`. In a `for` and in the place of a parameter, as in `([a]) => a`, a pattern that can fail is a compile error.

```
let (x, y) = point     // cannot fail
let Num(n) = token
  orelse return 0      // can fail
```

**`var` takes a pattern too.** Each name it binds is a `var`. A name that any other pattern binds, as in a `let`, a `match` or a `for`, cannot be assigned. The pattern must be one that cannot fail.

```
var (lo, hi) = bounds
lo += 1
```

A type that hides its constructor can still be matched through record patterns and views. They are described under Patterns over opaque types, in Opaque types and views.

**Calls in a pattern.** A pattern may call a pure function, by naming it in a record pattern, or a view. Its extra arguments may read any name in scope outside the pattern. How many times such a call runs, and for which arm, is not specified. Purity makes the difference one of cost only.
