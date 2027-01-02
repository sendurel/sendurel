# Search and logic

Search is an effect whose provider resumes the caller several times, once per candidate.

```
fn triple(n: Int): (Int, Int, Int) =
  let a = choose(1..=n)
  let b = choose(a..=n)
  let c = choose(b..=n)
  require a*a + b*b == c*c
  (a, b, c)

let one = search.first { triple(20) }
let all = search.all   { triple(20) }
```

The handler picks the strategy: first solution, all solutions, depth-first or breadth-first. `search.all` is an ordinary function:

```
fn all<T>(body: {T}): List<T> =
  handle body()
    .choose(xs) =>
      xs.flatMap(x => resume(x))
    .fail()     => []
    done(v)     => [v]
```

Because `resume` is called more than once, the block is multi-shot and may not hold a `use` resource or a `defer`. The operation `choose` is marked `@multishot` in the declaration of its effect, and that mark is what the compiler reads. The same holds for a generator that the block loops over: its cleanup is pending while the body of the `for` runs.

Nor is a value that is not plain held across a `choose`, such as a unique object or a generator given to `pull`, when it is used afterwards. Each branch would need one of its own. Make it after the choice, or outside the search, where all branches take values from the one:

```
var ids = pull { numbers() }
let xs = search.all {
  let a = choose([1, 2])
  (a, ids.next())
}
```

```
pub effect Search =
  @multishot
  .choose<C, T>(options: C): T
      needs Seq<C => T>
  .fail(): Never
```

A provider for a marked operation may still resume once.

**How `require` is solved.** `require` is not built in. It is an ordinary function over `fail`:

```
fn require ok: Bool =
  if not ok then fail()
```

The three clauses of `all` then do the work between them:

- `.choose(xs)` runs the rest of the block once per candidate, in the order the candidates are given. For a range that is ascending order. Each `resume(x)` returns the list of solutions found with that choice, and `flatMap` joins the lists.
- `.fail()` does not resume. The branch is abandoned and contributes an empty list.
- `done(v)` means the block reached its end with every requirement met. That is one solution.

```
search.all {
  let a = choose([1, 2, 3])
  require a != 2
  a * 10
}

// choose: resume(1) + resume(2) + resume(3)
// a = 1: require passes, done(10) => [10]
// a = 2: require calls fail()     => []
// a = 3: require passes, done(30) => [30]
// result: [10, 30]
```

With several `choose` calls, each `resume` reaches the next `choose`, which fans out again. The result is a depth-first walk of every combination, pruned wherever a `require` fails. `search.first` has the same clauses but stops at the first candidate that produces a solution.

**State in a search.** The boundary is what was captured. A `resume` that runs more than once captures the part of the program between the operation and its handler: here, the body of the search block from the `choose` onwards. Each `resume` runs on its own copy of that part, as it was at the capture.

```
var tried = 0
let found = search.all {
  var path: List<Int> = []
  let x = choose(1..=3)
  tried += 1
  path .= push(x)   // this branch only
  require x != 2
  path
}
// found == [[1], [3]]
// tried == 3
```

- A `var` declared inside the block belongs to its branch. When the search goes on to the next candidate, it is back at the value it had at the `choose`.
- A `var` declared outside the block was never captured. It is not copied and keeps every write, so it counts or collects across branches.
- A `Shared` cell keeps every write too, wherever it was made.
- Where a variable is declared therefore decides what it does. Moving a declaration across the brace changes the program.

- A provider's clause runs in the scope of its `with`. When the clause calls `choose`, the clause is part of what is captured. Its scope follows the same rule: a `with` inside the block belongs to its branch, and one outside is shared.

```
effect Coin =
  .flip(): Bool

fn anyCoin(): Coin =
  .flip() =>
    info("flip")
    choose([true, false])

with Log = collector()
search.all {
  with Coin = anyCoin()
  (flip(), flip())
}
// one collector, 3 lines in all
```

The line of `Coin` stands inside the block, since its clause needs the `choose` that the block answers. With the line of `Log` inside too, each branch has its own collector, wound back at each `choose`.

**`either` chooses between blocks.** `either` opens a block on the lines below it. Each `or` starts a line at the column of `either` and opens the next block. There may be more than two. It is a `choose` whose candidates are the blocks, so each block is explored in turn, from the same state.

```
fn coin(): Str needs Search =
  either
    "heads"
  or
    "tails"
```

`either` is not a reserved word: elsewhere it is a name.

**Other orders.** `search.breadthFirst` and `search.cheapestFirst` keep each open branch as a value, with `k.copy()` for each candidate. [Saved continuations](19-saved-continuations.md) has the rules of such a value, and [the package](../../std/search/README.md) has the functions.

**A unique object of a branch.** An object such as a builder is made after the last choice, and each branch then has its own. One that is made before a choice is not used after it. Until the last choice, keep what was found in a `var` or a list, as `path` above.

**Logic variables** need no part of the language. `tests/programs/tests/workloads/logic.sndl` writes them in a program: a term, an effect that makes and joins them, and relations as functions over `either`. A library for it is a proposal.
