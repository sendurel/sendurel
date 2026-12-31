# semver

Versions by [Semantic Versioning 2.0.0](https://semver.org): the type `Version` with its order, and the range of versions that are compatible with one.

```
import std/semver
```

The names are called with the prefix, as `semver.parse`. The type `Version` is in the prelude. The tool reads the versions of manifests, lockfiles and git tags with this package.

```
import std/semver { * }

fn isNewer(found: Str, mine: Version)
    : Bool | bad: ParseError =
  semver.parse(found) > mine
```

## The type

```
pub opaque data Version

pub fn release(major: NonNegInt,
               minor: NonNegInt,
               patch: NonNegInt): Version
pub fn major(v: Version): Int
pub fn minor(v: Version): Int
pub fn patch(v: Version): Int
pub fn pre(v: Version): List<Str>
pub fn build(v: Version): List<Str>
pub fn isPre(v: Version): Bool
```

- A version is three numbers, then a pre-release after `-` and a build after `+`, if it has them. Each of the two is a list of parts, joined by dots.
- `release` makes a version of three numbers alone. A negative number is a `bug`.
- `isPre` says whether there is a pre-release.

```
let v = semver.of("2.0.0-rc.1+5114f85")
v.major     // 2
v.pre       // ["rc", "1"]
v.build     // ["5114f85"]
v.isPre     // true
```

## Text

```
pub fn parse(text: Str): Version
    | bad: ParseError
pub fn of(text: Str): Version
```

- `parse` reads what the specification allows and nothing else. `v1.4.0`, `1.4`, `01.4.0` and a space are `bad`.
- `of` is for a version written in the program. A text that `parse` refuses is a `bug`.
- `Show` writes the version as it was read, with its build. The literal form reads back as code: `semver.of("1.4.0")`.
- In a record that derives `Codec`, and as a key of a `Map`, a version is its text.
- Each of the three numbers is an `Int`, so one past 9223372036854775807 is `bad`. A number in a pre-release may be of any length.

The exit `bad` carries core's `ParseError`: `Empty`, or `Invalid` with a message and the offset where the text goes wrong.

## The order

`<` and `==` go by the precedence of the specification:

- The three numbers count first, each as a number: `1.10.0` is after `1.9.0`.
- A pre-release is before its release.
- Two pre-releases go part by part. Numbers go by value and before words, words by their bytes, and the longer list is the later one when all else is equal.

```
1.0.0-alpha
1.0.0-alpha.1
1.0.0-alpha.beta
1.0.0-beta.2
1.0.0-beta.11
1.0.0-rc.1
1.0.0
```

**The build does not count.** `1.0.0+a` equals `1.0.0+b`, and a `Map` or a `Set` takes them for one key. Compare the texts where the build matters.

```
assert semver.of("1.0.0+a")
  == semver.of("1.0.0+b")
```

## Ranges

A `Range` is the versions that are compatible with one: that version and later ones, up to the next that may break. It is what a line of [`[dependencies]`](../../docs/toolchain/04-manifest.md#dependencies) says.

```
pub opaque data Range

pub fn parseRange(text: Str): Range
    | bad: ParseError
pub fn accepts(r: Range,
               v: Version): Bool
pub fn low(r: Range): Version
pub fn below(r: Range): Version
```

| Text | From | Below |
| --- | --- | --- |
| `1.4` | 1.4.0 | 2.0.0 |
| `1.4.2` | 1.4.2 | 2.0.0 |
| `0.9` | 0.9.0 | 0.10.0 |
| `0.9.3` | 0.9.3 | 0.10.0 |
| `0` | 0.0.0 | 1.0.0 |
| `2.0.0-rc.1` | 2.0.0-rc.1 | 3.0.0 |

- A range is one to three numbers. With three, a pre-release and a build may follow.
- Before 1.0 the minor number counts as the major.
- **A pre-release is taken only when the range starts at a pre-release of the same three numbers.** `2.0.0-rc.1` takes `2.0.0-rc.2`, `2.0.0` and `2.1.0`. It does not take `2.1.0-rc.1`, and `2.0` takes no pre-release at all.
- The build does not count here either.
- There are no operators: `^1.4`, `>=1.4` and `1.x` are `bad`.
- `Show` writes a text that reads as the same range, with at least two numbers: `1` is written `1.0`. The range `0` stays `0`.

```
let r = semver.parseRange("1.4")
  orelse return usage()
r.accepts(semver.of("1.9.0"))      // true
r.accepts(semver.of("2.0.0"))      // false
r.accepts(semver.of("1.5.0-rc.1")) // false
```

## Tests

`data/node-semver.json` has the cases of [npm/node-semver](https://github.com/npm/node-semver) that apply here, under the ISC license in `data/node-semver-LICENSE`. `scripts/fixtures.js` makes the file from a checkout, and says which cases it leaves out and why.
