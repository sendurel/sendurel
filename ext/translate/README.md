# translate

The texts of a program in several languages. The messages are a data type, each language has a file of texts, and the compiler checks the files against the type.

```
import ext/translate { * }
```

```
// src/shop/main.sndl
import ext/locale {
  CurrentLocale, bestLocale, inLocale,
}
import ext/locale.languages { en, hu }
import ext/translate { * }

data Msg =
  | Welcome(name: Str)
  | Cart(count: Int)
  derives Message

let texts: Texts<Msg> = comptime {
  translations(embedDir("data/messages"),
    [en, hu])
}

fn main() =
  with CurrentLocale = inLocale(hu)
  print(texts.tr(Welcome("Anna")))
  print(texts.tr(Cart(3)))
```

```
# data/messages/en.mf2
@locale en
---
Welcome = Welcome, {$name}!

Cart = .input {$count :integer}
  .match $count
  0   {{Your cart is empty.}}
  one {{{$count} item in your cart.}}
  *   {{{$count} items in your cart.}}
```

A text for a message that does not exist, a name that the message does not have, or a form that the language lacks is an error of the build. The message starts with the place of the `comptime` block, and the file and the line of the text are inside it:

```
src/shop/main.sndl:13:25: an exit leaves
this comptime block: exit bad(TextError(
message: "Welcome: the message has no
field `nam`", file: "hu.mf2", line: 3))
```

A shorter message comes from `bug`, on a line after the call of `translations`:

```
let texts: Texts<Msg> = comptime {
  translations(embedDir("data/messages"),
    [en, hu])
    on bad(e) => bug("{e}")
}
```

```
src/shop/main.sndl:13:25: a bug leaves
this comptime block: hu.mf2:3: Welcome:
the message has no field `nam`
```

It is written in Sendurel, over [ext/locale](../locale/), which has the forms of numbers, dates and plurals.

## Messages

- A type whose cases have named fields derives `Message`. Each case is a message, and the name of the case is the name of its text.
- `@name("errors.required")` on a case gives its text another name.
- The fields can be `Int`, `I32`, `U8`, `U16`, `U32`, `U64`, `Float`, `Decimal`, `Str`, `Bool`, `Date`, `TimeOfDay`, `DateTime`, `OffsetDateTime` and `List<Str>`.
- A field can also be a type of the program whose cases have no fields, when it derives `Insert`. Such a value chooses a sentence and cannot be written.

```
data Role = | Admin | Guest
  derives Insert

data Msg =
  | Joined(name: Str, role: Role)
  | @name("errors.required")
    Required(field: Str)
  derives Message
```

```
Joined = .input {$role :string}
  .match $role
  Admin {{{$name} joined as an admin.}}
  *     {{{$name} joined.}}

[errors]
required = {$field} is required.
```

The names of the cases are checked: `Admn` as a key is an error.

## Reading the texts

```
pub fn translations<M>(
    files: Map<Str, Bytes>,
    locales: List<Locale>,
    complete: Bool = false)
    : Texts<M> | bad: TextError
    needs Message<M>
pub fn gaps<M>(texts: Texts<M>): List<Gap>
pub data Gap =
  (language: Str, name: Str, missing: Str)
```

- In a `comptime` block a mistake stops the build, and the program starts with the texts ready.
- The same function runs in the program, on files that a user adds. A mistake is then the exit `bad`.
- The language of a file is its `@locale`, and not its name. A language can have several files, and a text stands in one of them.
- The first of `locales` is the source. It must have every text. Another language may lack some: the source's text stands in, with the numbers and dates of the source.
- `gaps` lists what the languages lack: a file, a text, or a form such as `few`. A test can ask for none:

```
test "every text is translated" {
  assert texts.gaps == []
}
```

- With `complete: true` a gap is a mistake too.
- A language with a region, such as `en-GB`, needs only the texts that differ, and is listed for no gap of a text. The others come from the file of `en`, and so does every text for a region with no file. A script, such as `zh-Hant`, is a language of its own here.
- About 200 texts fit the usual limit of a `comptime` block. For more, write `@limit(steps: 100_000_000)` on the line before the `let`. A thousand texts add about ten seconds to a build that changes the program. A type with a thousand cases is slow to compile as well, so a large program has several types, each with its files.

## Writing a message

```
pub fn tr<M>(texts: Texts<M>, message: M,
    locale: Locale = userLocale()): Str
    needs Message<M>
pub fn trParts<M>(texts: Texts<M>,
    message: M,
    locale: Locale = userLocale())
    : List<Part> needs Message<M>
```

- `tr` writes for the user's language, or for the one that is given. A server gives it for each request.
- Around each value, a text in a language from right to left has U+2068 and U+2069, so that the value's direction moves nothing beside it. Other languages have none.

### Bold text and links

A mark in a text, such as `{#b}`, means nothing to this package. `tr` leaves it out, and `trParts` gives the sentence in pieces.

```
pub data Part =
  | Said(text: Str, inserted: Bool)
  | Opening(name: Str,
      options: List<(Str, Str)>)
  | Closing(name: Str,
      options: List<(Str, Str)>)
  | Single(name: Str,
      options: List<(Str, Str)>)
```

```
Terms = Read {#link to=$address}the \
  {#b}terms{/b}{/link}.
```

```
fn html(parts: List<Part>): Str =
  var out = ""
  for p in parts
    out += match p
      Said(s, _) => escaped(s)
      Opening("b", _) => "<b>"
      Closing("b", _) => "</b>"
      _ => ""
  out
```

- `inserted` says that the text comes from a field. A page escapes every `Said`, whether inserted or not.
- The value of an option comes from the text or from a field. A page checks an address before it makes a link of it.
- Marks close in their order, and a translation has only marks that the source's text has.

## A text

A text is in MessageFormat 2 of Unicode.

- `{$name}` writes a field. `{$name :function option=value}` writes it with a function.
- `.input {$name :function}` at the start gives a field its function for the whole text, and `.local $other = {$name :function}` gives the result a new name. The sentence then stands in double braces.
- `.match $name` chooses the first variant that fits best. A key is a value, a form of the language such as `one`, or `*`. An exact value wins over a form, and a number stands as its plain digits: `1000`, not `1e3` or `1,000`. One variant has `*` for every name.
- A backslash stands before `{`, `}`, `|` and a backslash that are part of the text.
- A name in `.match` needs a function: `:string` for a text, a `Bool` (`true` and `false`) and a type with cases, or one of the number functions.

| Function | For | Options |
| --- | --- | --- |
| `:string` | A text, a number as its digits, a case | |
| `:number` | A number | `minimumFractionDigits`, `maximumFractionDigits`, `useGrouping`, `select` |
| `:integer` | A number with no fraction | `useGrouping`, `select` |
| `:percent` | A share: 0.5 is 50% | `minimumFractionDigits`, `maximumFractionDigits`, `select` |
| `:currency` | An amount | `currency`, `currencyDisplay`, `currencySign`, `fractionDigits` |
| `:offset` | A number and a fixed one | `add` or `subtract` |
| `:date` | A day | `length` |
| `:time` | A time of day | `precision` |
| `:datetime` | Both | `dateLength`, `timePrecision` |

```
length, dateLength: long medium short
precision, timePrecision: minute second
select: plural ordinal exact
useGrouping: auto always never
currencyDisplay: symbol narrowSymbol code
currencySign: standard accounting
```

- The value of an option can be a field: `{$amount :currency currency=$code}`. If a field gives a value that the option cannot have, the text shows the name in braces, as `{$amount}`.
- An unknown function or option is a mistake.
- The digits that are written choose the form: 1.0 with one digit after the point is `other` in English, and 1 is `one`.
- A form that the language does not have is a mistake: `few` in English. A form that has no variant is a gap.

## A file

A file is in the form that the W3C's draft of message resources describes. The draft can still change, and this package follows it until version 1.0.

- The file starts with `@locale`, its language, and a line `---`.
- `name = text` is one text. Lines after it that are indented belong to it. The blanks at both ends of a line are left out.
- `[errors]` starts a section: the names after it have `errors.` in front.
- A line with `#` is a note for the translator, and one blank after the `#` is not part of it. One with `@` is a property such as `@note`: a name, and after a blank its value. Both are read and left out of the texts.
- A byte order mark before the text is passed over.
- A backslash at the end of a line joins it with the next one. A backslash before a blank keeps it. `\n`, `\t`, `\r`, `\x41`, `\u00e9` and `\U01F600` are characters.
- A text with an equals sign, a `#` or an `@` inside needs nothing special.

## Libraries

A library has a message type and files of its own, and takes the locale from `CurrentLocale` as a program does. The program that uses it cannot replace its texts.

## Reading the forms alone

`ext/translate.format` has the two readers, for tools that work on the files. `readFile` gives the entries of a file, each with its note and its line, and `readPattern` reads one text.

## What it does not do

- It writes no files of texts, and reads no XLIFF and no PO.
- It has no functions of the program's own, and none for units.
