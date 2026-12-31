# text

What text needs beyond core: regular expressions, what Unicode says about characters, and text in other encodings.

```
import std/text { * }
```

Core has the everyday functions of `Str`: `split`, `trim`, `replace`, `chars` and the rest. This package holds the parts that carry a table or a small language of their own.

```
let date = regex("(\\d+)-(\\d+)") orelse
  bug("the pattern is wrong")

let m = date.find("due 2026-12") orelse
  return
// m.text == "2026-12"
// m.groups == [Some("2026"), Some("12")]
```

## Regular expressions

```
pub opaque data Regex

pub fn regex(pattern: Str): Regex
    | bad: ParseError
pub fn backtrackingRegex(pattern: Str): Regex
    | bad: ParseError
```

- `regex` reads a pattern. A pattern that cannot be read takes the exit `bad`, with the offset of the mistake.
- A `Regex` is a plain value. It is made once and used many times.
- With `regex`, one search takes time in proportion to the text, for every pattern. So its pattern has no back reference and no look-around.
- `findAll`, `replace` and `split` make one search after another. Each may read far beyond its match, as `a+b|a` does on a long row of `a`. Then all of them take time in proportion to the square of the text.
- `backtrackingRegex` reads those too. It tries one way after the other, and some patterns take very long on some texts. It is for a pattern the program wrote itself, not for one that comes from outside. A match of more than some hundred thousand choices ends in a `bug`, since the stack is full.
- Both give a `Regex`, and every function below works the same on either.

**The pattern.**

| Written | Matches |
| --- | --- |
| `a` | The character itself |
| `.` | Any character but a line end |
| `[a-z]`, `[^a-z]` | One of a set, or none of it |
| `\d`, `\w`, `\s` | An ASCII digit, word character, white space |
| `\D`, `\W`, `\S` | Any character the small letter does not match |
| `\n`, `\t`, `\r` | A line feed, a tab, a carriage return |
| `\p{L}`, `\P{L}` | A Unicode class, or not |
| `x*`, `x+`, `x?` | Zero or more, one or more, zero or one |
| `x{2}`, `x{2,5}` | A count |
| `x*?`, `x+?` | The shortest run that fits |
| `(x)` | A group |
| `(?<name>x)` | A group with a name |
| `(?:x)` | A group that is not kept |
| `^`, `$` | The start and the end of the text |
| `\b` | A word edge |
| `\1`, `\k<name>` | What the first group matched, or the named one, again. Only `backtrackingRegex` |
| `(?=x)`, `(?!x)` | `x` follows, or does not. Only `backtrackingRegex` |
| `(?<=x)`, `(?<!x)` | `x` comes before, or does not. Only `backtrackingRegex` |
| `(?i)` | Letters match in either case |
| `(?m)` | `^` and `$` match at a line too |
| `(?s)` | `.` matches a line end too |

- Two patterns side by side match one after the other. A bar between two patterns matches either.
- A pattern matches characters, never half of one.
- A backslash before a sign takes the sign itself: `\.` is a point.
- A switch such as `(?i)` holds from where it stands to the end of its group.
- A class may stand in a set: `[\w.-]`.
- A count is at most 1000, and groups stand at most 1000 deep in one another. A pattern that is too large, such as a large count of a large count, takes `bad`.
- In a text literal a backslash is written twice, and a brace has one before it.

```
regex("\\d\{4}")   // the pattern \d{4}
```

**A text in a pattern.**

```
pub fn escape(text: Str): Str
```

- `escape` gives a pattern that matches the text itself, for a text that the program does not know when it is written. Each sign that means something in a pattern gets a backslash.
- The result may stand alone, inside a larger pattern, or in a set, where it means the characters of the text.
- A count after it, as `+`, is for its last character only: `(?:...)` around it makes the count hold for all of it. A back reference before it needs the same when the text may start with a digit.

```
let price = escape("$1.50")
             // \$1\.50
regex("{price}\\b")
```

**A pattern made at compile time.** A pattern that the program writes itself can be read while the program is built.

```
let date: Regex = comptime {
  regex("(\\d+)-(\\d+)")
    orelse bug("wrong pattern")
}
```

- A pattern that cannot be read is a compile error.
- The `Regex` is static data. The program does nothing for it when it starts.
- Reading a pattern costs far more than one short search. So a pattern is made once, at compile time or before a loop, and not for each search.

**Matching.**

```
pub fn matches(r: Regex, s: Str): Bool
pub fn find(r: Regex, s: Str,
            from: Int = 0): Match | none
pub fn findAll(r: Regex, s: Str)
    : List<Match>
```

- `r.matches(s)` is true when the whole text matches.
- `r.find(s)` gives the first match, anywhere in the text. With several matches at one place it is the one the pattern prefers: the left side of a bar, and the longest run of `*`.
- `from` is a byte offset where the search starts. `^` still means the start of the text. An offset inside a character is a `bug`.
- `r.findAll(s)` gives every match, left to right. They do not overlap. An empty match is followed by a search one character on.

```
let word = regex("\\w+") orelse bug("")
word.matches("hello")      // true
word.matches("hello you")  // false
word.findAll("a bc").map(.text)
// ["a", "bc"]
```

**A match.**

```
pub data Match =
  (text: Str, start: Int,
   groups: List<Option<Str>>,
   names: Map<Str, Int>)

pub fn group(m: Match, name: Str): Str
    | none
```

- `text` is what matched, and `start` its byte offset in the searched text.
- `groups` has one entry for each group of the pattern, in the order of their opening brackets. `groups[0]` is the first group, the one a pattern calls `\1`. A group that took no part is `None`.
- `m.group(name)` is the group with that name. It takes `none` when the group took no part. A name the pattern does not have is a `bug`.

```
let kv = regex("(?<k>\\w+)=(?<v>\\w*)")
  orelse bug("")
let m = kv.find("x=1") orelse return
m.group("k") orelse ""   // "x"
m.groups[1]            // Some("1")
```

**Changing a text.**

```
pub fn replace(r: Regex, s: Str,
               new: Str): Str
pub fn replaceWith<..R>(
    r: Regex, s: Str,
    f: Match -> Str ..R): Str ..R
pub fn split(r: Regex, s: Str): List<Str>
```

- `r.replace(s, new)` puts `new` in the place of every match. `new` is plain text, with no signs of its own.
- `r.replaceWith(s, f)` puts `f(m)` in the place of each match `m`. This is how a group is used in the new text.
- `r.split(s)` cuts the text at every match. As with `split` of core, a text with no match gives one part, and a match at an end gives an empty part.

```
let date = regex("(\\d+)/(\\d+)")
  orelse bug("")
date.replaceWith("3/12", swap)
// "12.3"

fn swap(m: Match): Str =
  let day = m.groups[0].get orelse ""
  let month = m.groups[1].get orelse ""
  "{month}.{day}"

regex(", *").split("a,b,  c")
// ["a", "b", "c"]
```

## Characters

```
pub fn isUpper(c: Char): Bool
pub fn isLower(c: Char): Bool
pub fn isPunctuation(c: Char): Bool
pub fn category(c: Char): Category

pub fn unicodeVersion(): Str
```

- These read the Unicode tables. Core has `isDigit`, `isLetter` and `isWhitespace`.
- `category` is the general category of Unicode, as a data type with one case for each of the 30: `UppercaseLetter`, `DecimalNumber`, `SpaceSeparator` and so on. A code point with no character yet is `Unassigned`. The cases are in Unicode's order, and `Category` has `Eq`, `Ord`, `Hash` and `Show`.
- `isUpper` and `isLower` are true for the categories `UppercaseLetter` and `LowercaseLetter`. A title case letter, as `ǅ`, is neither.
- `isPunctuation` is true for the seven categories that end in `Punctuation`. `+` and `$` are symbols.
- `unicodeVersion()` is the version of the tables, `"18.0"`.
- A program holds only the tables of the functions it uses. The largest is 65 KB, for `normalize`. `category` has 22 KB, `graphemes` 7 KB and `foldCase` 4 KB.

## Text as a reader sees it

```
pub fn graphemes(s: Str): Graphemes
pub fn normalize(s: Str,
                 form: Form = Nfc): Str
pub fn foldCase(s: Str): Str

pub data Form =
  | Nfc | Nfd | Nfkc | Nfkd
```

- A grapheme is what a reader takes for one character. It can be several `Char`: a letter with an accent written apart, or a flag.
- `s.graphemes` is a view with a `Seq` given, as `s.chars` is. Each element is a `Str`. They are the extended grapheme clusters of Unicode's annex 29.
- `normalize` gives the text in one of the four forms of Unicode. Two texts that look the same can differ in their bytes, and are equal after `normalize`.
- `foldCase` gives a text for comparing without case. It is Unicode's full folding, with no locale. It is not for showing: `upper` and `lower` of core are.

```
let e = "e\u{301}"   // e, then an accent
e.charSize           // 2
e.graphemes.size     // 1
e.normalize == "é"   // true

"Straße".foldCase == "STRASSE".foldCase
// true
```

## Other encodings

A `Str` is UTF-8. Text in another encoding is `Bytes` until it is decoded.

```
pub data Encoding =
  | Utf16Le | Utf16Be
  | Latin1 | Windows1252

pub fn decodeAs(b: Bytes, e: Encoding)
    : Str | bad: ParseError
pub fn encodeAs(s: Str, e: Encoding)
    : Bytes | invalid
pub fn decodeLossyAs(b: Bytes,
                     e: Encoding): Str
```

- `decodeAs` takes `bad` for bytes that are no text in the encoding, with the offset.
- `encodeAs` takes `invalid` when a character has no place in the encoding. UTF-16 has a place for every character.
- `decodeLossyAs` puts U+FFFD in the place of what it cannot read.
- Every byte is a character in `Latin1` and in `Windows1252`, so only UTF-16 can take `bad`. The five bytes that Windows-1252 leaves empty read as the control character of the same number.
- A mark of the byte order at the start is not removed and not written.
- UTF-8 needs none of these: `decode` and `bytes` of core do it.

```
let b = "né".encodeAs(Latin1) orelse b""
// b"n\xE9"
b.decodeAs(Latin1) orelse ""   // "né"
```

## Prelude

`import std/text { * }` brings these names:

```
regex  Regex  Match
```

The functions of a `Regex` are called with a dot and need no import. Those of a `Str` or a `Char` are imported by name, as `import std/text { graphemes }`.
