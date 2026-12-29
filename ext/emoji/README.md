# emoji

Emoji by name, by short code and in a text.

```
import ext/emoji { * }
```

```
// src/app/main.sndl
import ext/emoji { * }

fn main() =
  print("Done :tada:".fillShortcodes)
  // Done 🎉
  let dog = emoji("dog") orelse
    "no such emoji"
  print(dog)   // 🐕
```

- An emoji is a `Str`, since it can be several `Char`: a flag, a family, or a hand with a skin tone.
- The package knows the emoji that Unicode recommends for use between systems. A joined emoji that is not in that list is no emoji here, even if one system draws it.
- `emojiVersion()` is the version of the list, `"18.0"`.

The star brings most names, listed under [Prelude](#prelude). `describe`, `flag` and `emojiVersion` are not among them, so a program imports them by name: `import ext/emoji { *, describe, flag }`.

## By name

```
pub fn emoji(name: Str): Str | none
pub fn fromShortcode(code: Str): Str
    | none
```

- `emoji` takes Unicode's English name, whole. The case of the letters does not count, and a straight quote stands for a curly one.
- `fromShortcode` takes a short code of GitHub, with or without its colons.
- The two sets of names are apart, because they disagree: `cat` is the whole animal for Unicode, and the face for GitHub.

```
emoji("party popper") orelse ""   // "🎉"
emoji("flag: Hungary") orelse ""  // "🇭🇺"
emoji("waving hand: dark skin tone")
  orelse ""                       // "👋🏿"
fromShortcode(":+1:") orelse ""   // "👍"
```

## What an emoji is

```
pub data Emoji =
  (text: Str, name: Str,
   codes: List<Str>, group: Group,
   subgroup: Str, since: Str)

pub data Group =
  | Smileys | People | Parts | Nature
  | Food | Travel | Activities | Objects
  | Symbols | Flags

pub fn describe(s: Str): Emoji | none
pub fn allEmoji(): List<Emoji>
```

- `text` is the form to write. Some emoji need the mark U+FE0F after a sign, or they are shown as a letter: `❤` is a sign, and `❤️` the emoji. `describe` takes both and gives the second.
- `codes` has the short codes, the usual one first. Some emoji have none, and one with a skin tone never has.
- `since` is the version of Unicode's emoji that has it first. An older system may not draw a newer one.
- `Parts` are the skin tones and the hair, which are parts of other emoji.
- `allEmoji` has them in the order for a list to pick from, with no `Parts` and no skin tones. It makes the list at each call, so keep it.

```
let e = describe("🎉") orelse return
e.name       // "party popper"
e.codes      // ["tada"]
e.group      // Activities
e.subgroup   // "event"
```

## In a text

```
pub fn isEmoji(s: Str): Bool
pub fn findEmoji(s: Str)
    : List<(Int, Str)>
pub fn replaceEmoji<..R>(
    s: Str, f: Str -> Str ..R): Str ..R
pub fn toShortcodes(s: Str): Str
pub fn fillShortcodes(s: Str): Str
```

- `isEmoji` is true for one emoji and nothing else. A digit is none, and neither is `©` or `❤` with no mark after it.
- `findEmoji` gives each emoji with its byte offset. A combined one is one emoji.
- A skin tone with no emoji to go with belongs to the character before it, so `findEmoji` leaves it.
- `toShortcodes` keeps an emoji that has no code, and one with a skin tone.
- `fillShortcodes` keeps a code that it does not know, so `10:30:45` stays.

```
"Hi 👋🏽!".findEmoji      // [(3, "👋🏽")]
"a 🎉".replaceEmoji(_ => "")   // "a "
"Done 🎉".toShortcodes   // "Done :tada:"
```

## Skin tones and flags

```
pub data Tone =
  | Light | MediumLight | Medium
  | MediumDark | Dark

pub fn withTone(s: Str, tone: Tone): Str
    | none
pub fn withoutTone(s: Str): Str | none
pub fn flag(region: Str): Str | none
```

- `withTone` puts the tone in the place of one that is there. Both people of a couple get it. A couple with two tones is found by its name.
- `flag` takes the two letters of a country or region, in either case.

```
"👋".withTone(Dark) orelse ""   // "👋🏿"
"👋🏿".withoutTone orelse ""     // "👋"
"HU".flag orelse ""            // "🇭🇺"
```

## Exits

| Exit | Meaning |
| --- | --- |
| `none` | No emoji has the name, code or region; the text is not one emoji; or it takes no skin tone |

## Prelude

`import ext/emoji { * }` brings these names:

```
emoji  isEmoji  findEmoji
replaceEmoji  fromShortcode
toShortcodes  fillShortcodes
withTone  withoutTone  Tone  allEmoji
```

## The data

- `data/` has the tables. The names, groups and versions are Unicode's, and the short codes are GitHub's. `NOTICE` has both licenses.
- `scripts/fetch-emoji.sh <folder>` downloads the sources, `scripts/emoji_tables.py <folder>` writes the tables, and `scripts/check-emoji.sh <folder>` compares the package with each line of Unicode's file.
- When `std/text` goes to a new version of Unicode, this package goes with it. A test compares the two.
