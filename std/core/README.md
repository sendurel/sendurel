# core

The core library. Every file has it with no import.

```
// src/app/main.sndl
fn main() =
  let words = "to be or not".split(" ")
  print(words.sortBy(.byteSize))
```

Core is kept small. What most files do not need is in a standard package.

## Modules

Core is one package of several modules. Each has a page.

| Module | What it holds |
| --- | --- |
| [number](docs/number.md) | Conversions, rounding, bits, parsing, literals |
| [text](docs/text.md) | `Str`, `Char`, `ParseError`, `Template` |
| [bytes](docs/bytes.md) | `Bytes`, sizes in bytes |
| [option](docs/option.md) | `Option`, `Result`, `bug`, `Bug` |
| [list](docs/list.md) | `List`, sorting |
| [map](docs/map.md) | `Map` |
| [set](docs/set.md) | `Set` |
| [array](docs/array.md) | `Array` and slices |
| [foreign](docs/foreign.md) | `Ptr`, the number types of C, `sizeOf`: what a binding of a C library uses |
| [range](docs/range.md) | `Range` |
| [seq](docs/seq.md) | `Seq`, `Each`, `Yield`, the functions that walk |
| [compare](docs/compare.md) | `Eq`, `Ord`, `Hash`, `Show`, `Monoid` |
| [keypath](docs/keypath.md) | `KeyPath` |
| [control](docs/control.md) | `timeout`, `shield`, `lazy`, `assert`, `swap`, `exchange` |
| [handler](docs/handler.md) | `Call`, `Op`, `Answer`, `Effect`, `answering`: one handler over a whole effect |
| [time](docs/time.md) | `Instant`, `Duration`, `Clock` |
| [task](docs/task.md) | `spawn`, `start`, `Task`, `Shared`, `Weak`, `greenThreads`, `threadPool`, `deterministic`, `clock` |
| [console](docs/console.md) | `Console`, `print` |
| [build](docs/build.md) | `build`, `embed`, `callSite`, `Site`, `Annotated`, `TestInfo` |
| [simd](docs/simd.md) | `Simd`, `Mask`, `U8x16` and the other vectors |
| [cpu](docs/cpu.md) | `cpu.has`, `CpuFeature`: what the processor can do |
| [codec](docs/codec.md) | `Codec`, `CodecKey`, `Plain`, `DecodeError` |

## How to read a declaration

```
pub fn find<C, T, ..R>(c: C,
    p: T -> Bool ..R): T ..R
    | none
    needs Seq<C => T>

pub fn pop<pinned T>(xs: !List<T>): T | empty
```

- Functions are free functions. `xs.find(p)` is another spelling of `find(xs, p)`.
- `..R` stands for the exits and effects of the function that is passed: they pass through.
- Each named exit has its own bar. `needs` lists the effects and givens.
- `!` marks an in-out parameter. A function that only changes a value returns the new one.
- A pure function with no further arguments is called without parentheses: `xs.size`.

## The prelude

These names are in every file with no import.

- Every core type with its cases: `Option` with `None` and `Some`, `Result` with `Ok` and `Err`, `List`, `Map`, `Set`, `Shared` and the rest.
- Every core effect with its operations, such as `Yield` with `yield`.
- The functions that have no receiver to hang a dot on:

```
print    printError  assert   bug
capture  toList      toMap    toSet
parseInt timeout     shield   lazy
larger   smaller     same     toOption
nameOf   callSite    embed    char
notImplemented
```

Everything that is called with a dot stays out. A call finds it through the type of its first argument, or through an interface such as `Seq`.

```
let s = "  hello "
let t = s.trim  // found through Str
let a = char(0x41) orelse '?'  // a bare name
```

A function that stays out can still be imported by name from its module.

```
import std/core.text { trim }
```

## Names

| Kind | Convention | Examples |
| --- | --- | --- |
| Number of elements | `size` | `xs.size` |
| Counting matches | `count(p)` | `xs.count(.isValid)` |
| Membership | `has` | `seen.has(n)` |
| Emptiness | `isEmpty` | `xs.isEmpty` |
| Returns a changed value | A plain verb | `add`, `remove`, `reverse` |
| Changes its receiver | A verb, in-out | `pop()`, `popLast()` |
| Conversion that cannot fail | `toX` | `n.toFloat` |
| Conversion that can | `tryX` | `n.tryI32` |
| Reading text into a value | `parse`, exit `bad` | `parseInt(s)`, `parseHex(s)` |
| Predicates | `is` prefix | `isEmpty`, `isDigit` |

## Exits

| Exit | Meaning |
| --- | --- |
| `none` | There is nothing to find: a key, an item, a match |
| `empty` | The collection has no element to give |
| `bad: ParseError` | Text could not be read as a value |
| `invalid` | A value failed a check on construction |
| `overflow` | A number did not fit |
| `zero` | A division by zero |
| `late` | A time limit passed |
| `end` | The input has nothing more to give |

A mistake of the program is not an exit. An index out of range, a missing key under `m[k]` and a failed `assert` are each a `bug`.
