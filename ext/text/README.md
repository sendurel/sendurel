# text

Structures that find text: words by how they begin, words that are nearly the same, and every place of a pattern in a long text.

```
import ext/text.trie {
  TrieSet, toTrieSet,
}
```

A program that completes words keeps them in a `TrieSet`:

```
// src/app/main.sndl
import ext/text.trie {
  TrieSet, toTrieSet,
}

fn main() =
  let words =
    toTrieSet(["tea", "ten", "to"])
  for w in words.withPrefix("te")
    print(w)
```

Every structure is a value. A change gives a new value, and happens in place when nothing else holds the old one.

## Which one

| Need | Module |
| --- | --- |
| Keys by their beginning | `radix`, or `trie` |
| Words within some typing mistakes | `bktree` |
| The places of any pattern in one long text | `suffixarray` |
| Whether and how often a pattern stands in one text | `automaton` |
| Many patterns in any text, in one pass | `patterns` |

**Bytes or characters.** A `Str` is UTF-8, and a position in it is a byte offset. A structure that gives offsets works on bytes, and one that counts characters works on characters. No answer ever cuts a character in two.

| Module | Works on |
| --- | --- |
| `trie`, `radix` | Bytes |
| `suffixarray`, `patterns` | Bytes, and gives byte offsets |
| `automaton` | Characters |
| `bktree`, with `editDistance` | Characters |

A character is a code point. Two texts that look the same can differ in their code points, as `std/text` says; `normalize` them first.

## Trie and RadixTrie

Sorted maps from texts to values.

```
pub opaque data Trie<V>
pub opaque data TrieSet
pub opaque data RadixTrie<V>

pub fn Trie.empty<V>(): Trie<V>
pub fn toTrie<V>(
    xs: List<(Str, V)>): Trie<V>
pub fn put<V>(m: Trie<V>, k: Str, v: V)
    : Trie<V>
pub fn remove<V>(m: Trie<V>, k: Str)
    : Trie<V>
pub fn get<V>(m: Trie<V>, k: Str): V
    | none
pub fn contains<V>(m: Trie<V>, k: Str)
    : Bool
pub fn hasPrefix<V>(m: Trie<V>, p: Str)
    : Bool
pub fn withPrefix<V>(m: Trie<V>, p: Str)
    needs Yield<(Str, V)>
pub fn longestPrefixOf<V>(m: Trie<V>,
    text: Str): (Str, V) | none
pub fn nodeCount<V>(m: Trie<V>): Int
```

- A `Trie` has a node for each byte of a key. A `RadixTrie` has the same functions, with `toRadixTrie`, and puts a way with no branch in one node. It has at most two nodes for each key, and is the faster one.
- A lookup takes a step for each byte of the key, whatever the size of the map.
- `withPrefix` and a walk give the keys in ascending order, the order of `Str`.
- A loop that leaves `withPrefix` early does not walk the rest.
- `longestPrefixOf` gives the longest key that a text begins with, as a router or a tokenizer needs it.
- Both have givens of `Seq`, `Index`, `IndexStore` and `Eq`.

```
var hosts = toRadixTrie([
  ("/", 1), ("/docs", 2)])
hosts["/docs/api"] = 3
hosts["/docs"]            // 2
hosts.longestPrefixOf("/docs/x")
// ("/docs", 2)
```

A `TrieSet` holds words with no values. It has `TrieSet.empty`, `toTrieSet`, `add`, `remove`, `hasPrefix`, `withPrefix` and `longestPrefixOf`, and `has` from its given of `Seq`.

## SuffixArray

The offsets of a text, sorted by what stands there.

```
pub opaque data SuffixArray

pub fn toSuffixArray(text: Str)
    : SuffixArray
pub fn find(t: SuffixArray,
    pattern: Str): List<Int>
pub fn count(t: SuffixArray,
    pattern: Str): Int
pub fn longestRepeated(t: SuffixArray)
    : Str
pub fn longestCommon(a: Str, b: Str): Str
pub fn text(t: SuffixArray): Str
pub fn order(t: SuffixArray): List<Int>
pub fn sharedSizes(t: SuffixArray)
    : List<Int>
```

- Building takes O(n log n) steps, and a search O(m log n) for a pattern of `m` bytes.
- `find` gives every offset, ascending. The places may overlap.
- An empty pattern is a `bug`.
- `order` is the array itself. `sharedSizes` is what is called the LCP array: how many bytes each offset shares with the one before it in `order`.

```
let t = toSuffixArray("banana")
t.find("ana")        // [1, 3]
t.longestRepeated    // "ana"
longestCommon("banana", "cabana")
// "bana"
```

## SuffixAutomaton

The smallest machine that reads every part of a text, with suffix links. It answers what a suffix tree answers.

```
pub opaque data SuffixAutomaton

pub fn toSuffixAutomaton(text: Str)
    : SuffixAutomaton
pub fn contains(a: SuffixAutomaton,
    pattern: Str): Bool
pub fn count(a: SuffixAutomaton,
    pattern: Str): Int
pub fn partCount(a: SuffixAutomaton): Int
pub fn longestCommon(a: SuffixAutomaton,
    other: Str): Str
pub fn stateCount(a: SuffixAutomaton)
    : Int
```

- Building takes a number of steps that grows with the text, times the number of characters that may follow one part. A search takes a step for each character of the pattern, whatever the size of the text.
- It does not know where a pattern stands. A `SuffixArray` does, in less memory.
- `partCount` is the number of different parts of the text, the empty one left out.
- `count` with an empty pattern is a `bug`.

```
let a = toSuffixAutomaton("banana")
a.count("ana")       // 2
a.partCount          // 15
```

## BkTree

A set that finds what is near a value.

```
pub opaque data BkTree<T>

pub fn BkTree.empty<T>(
    distance: keep (T, T) -> Int)
    : BkTree<T>
pub fn toBkTree(words: List<Str>)
    : BkTree<Str>
pub fn add<T>(t: BkTree<T>, x: T)
    : BkTree<T>
pub fn near<T>(t: BkTree<T>, x: T,
    within: Int) needs Yield<(T, Int)>
pub fn nearest<T>(t: BkTree<T>, x: T)
    : (T, Int) | empty

pub fn editDistance(a: Str, b: Str): Int
```

- The distance is a metric: 0 for equal values alone, the same both ways, and no shorter by a third value.
- `toBkTree` uses `editDistance`, the number of characters to add, leave out or change.
- `near` yields each value with its distance, in no promised order.
- A small `within` leaves out most of the set. A large one asks for the distance to nearly every value.
- Nothing is removed from a `BkTree`.
- `editDistance` takes a number of steps that grows with the product of the two sizes.

```
let words = toBkTree(["tea", "ten"])
for (w, d) in words.near("tee", within: 1)
  print("{w} {d}")
```

## PatternSet

Several patterns that are looked for in one pass: the automaton of Aho and Corasick.

```
pub opaque data PatternSet

pub fn toPatternSet(words: List<Str>)
    : PatternSet
pub fn findIn(p: PatternSet, text: Str)
    needs Yield<(Int, Int)>
pub fn standsIn(p: PatternSet, text: Str)
    : Bool
```

- `findIn` yields the byte offset of a match and the place of its pattern in the list. The matches may overlap. They come in the order of their ends, and the longest first of those that end together.
- An empty pattern is a `bug`, and so is one that is there twice.

```
let p =
  toPatternSet(["he", "she", "hers"])
toList { p.findIn("ushers") }
// [(1, 1), (2, 0), (2, 2)]
```

## Exits

| Exit | Meaning |
| --- | --- |
| `none` | `get`: the key is missing. `longestPrefixOf`: the text begins with no key |
| `empty` | `nearest`: the set has no values |

## Prelude

`import ext/text.<module> { * }` brings these names:

```
trie         Trie TrieSet toTrie
             toTrieSet
radix        RadixTrie toRadixTrie
suffixarray  SuffixArray toSuffixArray
             longestCommon
automaton    SuffixAutomaton
             toSuffixAutomaton
bktree       BkTree toBkTree editDistance
patterns     PatternSet toPatternSet
```

The other functions are called with a dot and need no import.
