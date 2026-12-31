# locale

Numbers, dates, lists, plurals and sorting as the readers of a language expect them.

```
import ext/locale { * }
import ext/locale.languages { en, hu }
```

```
// src/app/main.sndl
import ext/locale { formatMoney, collator }
import ext/locale.languages { en, hu }

fn main() =
  print(formatMoney(1234.5, "EUR",
    locale: en))
  // €1,234.50
  let words = ["zsák", "cukor", "csak"]
  print(words.sort(less: collator(hu)))
  // ["cukor", "csak", "zsák"]
```

- The data is that of Unicode's CLDR, which most systems and languages use: 107 languages, with 434 regional forms.
- The package carries the data. Every system gives the same answers, and none of its libraries is used.
- `Show` and text insertion know no language. A text for a reader goes through this package.

## The languages of a program

A program names its languages in its code, and carries only those:

```
import ext/locale.languages { en, hu }

let ours = [en, hu]
```

- Each is a value of type `Locale`, with all its regional forms: `en` has `en-GB` and `en-IN` in it.
- The name is the code of the language. Three of them are keywords and have a line at the end: `as_`, `is_` and `or_`.
- `allLanguages()` of the same module gives the list of all. A program that calls it carries all of them.

```
pub opaque data Locale

pub fn localeFor(tag: Str,
                 from: List<Locale>)
    : Locale | none
pub fn bestLocale(tags: List<Str>,
                  from: List<Locale>)
    : Locale | none
pub fn acceptedLanguages(header: Str)
    : List<Str>
```

- `localeFor` takes a tag of BCP 47, such as `en-GB`, or a name as Linux has it, such as `hu_HU.UTF-8`.
- A region without a form of its own is left to the language: `hu-RO` gives Hungarian.
- `bestLocale` takes the tags in the order that the user wants them.
- `acceptedLanguages` reads the header `Accept-Language` of a web request.

```
let wanted = acceptedLanguages(
  "hu, en;q=0.8")
let l = bestLocale(wanted, ours)
  orelse en
```

`tag`, `region` and `isRightToLeft` say what a locale is. `withLatinDigits` gives the locale with the digits 0 to 9, for a language that has others.

## The locale of the user

Each function has a parameter `locale`. Its default is the effect `CurrentLocale`, so a program chooses once:

```
fn greet(count: Int)
    needs CurrentLocale, Console =
  print(formatNumber(count))

fn main() =
  with CurrentLocale = inLocale(hu)
  greet(12345)  // 12 345
```

A server installs one for each request. The effect has no provider unless the program gives it one, so nothing depends on the machine unseen.

## The invariant locale

`invariant` is the locale of no language. It writes what `Show` writes, on every machine and in every release. It is for tests, and for the case that no language of a program fits.

- `formatNumber(1234.5, locale: invariant)` is `1234.5`, and a date is `2026-12-24`.
- It sorts by code point, and its upper and lower case are those of core.
- `localeFor` gives it for the tags `C` and `POSIX`.

## Numbers

```
pub fn formatNumber<T>(
    x: T, places: Places = Usual,
    grouped: Bool = true,
    locale: Locale = userLocale())
    : Str needs Numeral<T>
pub fn formatPercent<T>(...): Str
pub fn formatMoney<T>(
    x: T, currency: Str,
    places: Places = Usual,
    sign: CurrencySign = Symbol,
    accounting: Bool = false,
    locale: Locale = userLocale())
    : Str needs Numeral<T>
pub fn formatShort<T>(
    x: T, long: Bool = false,
    locale: Locale = userLocale())
    : Str needs Numeral<T>
```

| Call | Text |
| --- | --- |
| `formatNumber(1234567.891, locale: en)` | `1,234,567.891` |
| `formatNumber(1234567.891, locale: hu)` | `1 234 567,891` |
| `formatNumber(1.5, places: Exactly(2), locale: de)` | `1,50` |
| `formatPercent(0.451, places: UpTo(1), locale: de)` | `45,1 %` |
| `formatMoney(5, "USD", locale: hu)` | `5,00 USD` |
| `formatMoney(5, "USD", sign: Narrow, locale: hu)` | `5,00 $` |
| `formatShort(12345, locale: en)` | `12K` |
| `formatShort(12345, long: true, locale: hu)` | `12 ezer` |

- `Places` says how many digits stand after the decimal sign: `Usual`, `Exactly(n)`, `UpTo(n)` or `Between(least, most)`. What is left out rounds, half to even.
- `CurrencySign` is `Symbol`, `Narrow` or `Code`. The currency is a code of ISO 4217, and `currencyDigits` says how many digits it has.
- Some languages put a no-break space between the parts. Compare with a text only in a test that knows this.
- Some write a number of four digits with no separator, as Hungarian: `1234,50 EUR`.
- Zero has no minus.

## Reading numbers

```
pub fn parseNumber(text: Str, ...)
    : Decimal | none
pub fn parsePercent(text: Str, ...)
    : Decimal | none
pub fn parseMoney(text: Str,
                  currency: Str, ...)
    : Decimal | none
```

They read what a person typed. The separators may be left out, and the ones that are there must stand in the right places. `1,23` is refused in English and not read as 123.

## Plurals

```
pub data Plural =
  | Zero | One | Two | Few | Many | Other

pub fn pluralOf<T>(n: T, ...): Plural
pub fn ordinalOf(n: Int, ...): Plural
pub fn pluralsOf(...): List<Plural>
pub fn ordinalsOf(...): List<Plural>
```

- `pluralOf` says which form of a word follows a number, and `ordinalOf` which ending an ordinal has.
- The digits that are shown count: `1` is `One` in English and `1.0` is `Other`.
- `pluralsOf` gives the forms that a language has. Arabic has all six.

```
fn days(n: Int): Str =
  match pluralOf(n, locale: en)
    One => "{n} day"
    _ => "{n} days"
```

## Dates and times

```
pub data Length =
  | Full | Long | Medium | Short

pub fn formatDate(d: Date,
    length: Length = Medium, ...): Str
pub fn formatTime(t: TimeOfDay,
    length: Length = Short, ...): Str
pub fn formatDateTime(t: DateTime,
    date: Length = Medium,
    time: Length = Short, ...): Str
```

| Length | English | Hungarian |
| --- | --- | --- |
| `Full` | `Thursday, December 24, 2026` | `2026. december 24., csütörtök` |
| `Medium` | `Dec 24, 2026` | `2026. dec. 24.` |
| `Short` | `12/24/26` | `2026. 12. 24.` |

```
pub data DateParts =
  | YearMonth
  | MonthDay
  | WeekdayMonthDay
  | YearOnly
pub fn formatDateParts(d: Date,
    parts: DateParts,
    length: Length = Long, ...): Str
```

- `formatDateParts` writes some parts of a date, such as "December 2026" or "Thu, Dec 24". `Long` has the names written out, `Medium` abbreviated and `Short` numbers, and `Full` is `Long`.
- The types are the ones of `std/time`. The last two also take an `OffsetDateTime`, and write its offset where `time` is `Full` or `Long`.
- An instant has no date before it has a zone: `t.inZone(home)` of `ext/zones` gives one.
- All dates are of the Gregorian calendar.
- `monthName`, `weekdayName` and `firstWeekday` are for a calendar on the screen.

`formatRelative` says how far a time is from now:

```
formatRelative(3, Days, locale: hu)
  // 3 nap múlva
formatRelative(-1, Days, locale: en)
  // yesterday
formatRelative(-1, Days,
  words: false, locale: en)
  // 1 day ago
```

`parseDate` reads a date that a person typed, in the short form of the language with numbers. `24/12/2026` is read in British English and refused in American. `2026-12-24`, with all four digits of the year, is read in every language.

## Lists

```
let xs = ["A", "B", "C"]
formatList(xs, locale: en)
  // A, B, and C
formatList(xs, Or, locale: hu)
  // A, B vagy C
```

`Units` joins with no word, as in `3 h, 20 min`.

## Sorting

```
pub fn collator(
    locale: Locale = userLocale(),
    numeric: Bool = false,
    ignoreCase: Bool = false,
    ignoreAccents: Bool = false,
    ignorePunctuation: Bool = false)
    : keep (Str, Str) -> Bool
pub fn sorting(...): Sorting
pub fn key(order: Sorting,
           text: Str): SortKey
```

- `collator` gives the comparison for `sort`. `sorting` takes the same options.
- `numeric` sorts numbers by value, so `item 9` stands before `item 10`.
- `key` works a text out once. Two texts are the same for an order when their keys are, so a key also serves for a search that ignores accents.
- `sort` and `sortBy` compare each text many times. For more than some hundred texts, keep the keys:

```
let order = sorting(hu)
let sorted = xs
  .map(x => (order.key(x), x))
  .sort(less: (a, b) => a.0 < b.0)
  .map(p => p.1)
```

A key belongs to one `Sorting` and to one release of the package. Do not store it.

## Names

```
import ext/locale.names as names

let known = [names.en, names.hu]
languageName("de-AT", known, hu)
  // osztrák német
regionName("HU", known, en)
  // Hungary
zoneCity("Europe/Vienna", known, hu)
  // Bécs
zoneName("Europe/Budapest",
  from: known, locale: en)
  // Central European Time
```

- The names are apart from the languages, since they are larger and few programs need them. `allNames()` gives all.
- `scriptName` is for scripts, such as `Cyrl`.
- `zoneName` takes a `Season`: `AllYear`, `Winter` or `Summer`. `periodAt` of `ext/zones` says which one holds.

## Upper and lower case

```
upperCase("title", locale: tr)
  // TİTLE
upperCase("Straße", locale: de)
  // STRASSE
```

`upper` and `lower` of core map one letter to one letter, in no language. `upperCase` and `lowerCase` have the rules of Turkish, Azerbaijani, Lithuanian, Greek and Armenian, the letters that become several, and the sigma at the end of a word.

## Exits

| Exit | Meaning |
| --- | --- |
| `none` of `localeFor`, `bestLocale` | the program does not carry the language |
| `none` of the functions that parse | the text is not in the form of the language |
| `none` of the names | no names in that language, or none for the code. The letters of a region are capitals, as `HU` |

## Prelude

`import ext/locale { * }` brings these names:

```
Locale  CurrentLocale  userLocale
inLocale  localeFor  bestLocale
invariant
```

All others are imported by name. The cases of a type come with it: `import ext/locale { Length }` brings `Short`.

## What a program carries

- A program that writes numbers in one language is about 0.5 MB larger than one that does not. With sorting it is about 1 MB.
- Most languages are 3 to 15 KB, and English is 38 KB with all its regions. The names of a language are 15 to 200 KB, where the program imports them.
- With `allLanguages()` it is about 2 MB. `allNames()` is 5 MB.

## The data

The files have no line about their origin in them, since a program carries them as they are. A script of `scripts/` writes each one:

| Files of `data/` | From |
| --- | --- |
| `languages/`, `names/` | CLDR 49.1 as JSON: the packages `cldr-core`, `cldr-bcp47`, `cldr-dates-full`, `cldr-localenames-full`, `cldr-misc-full`, `cldr-numbers-full` |
| `sorting/` | ICU 79.1, which has the root order and the rules of CLDR 49.0, and the combining classes of Unicode |
| `case/` | `SpecialCasing.txt`, `DerivedCoreProperties.txt` and `ppucd.txt` of Unicode 18, from the source of ICU 79.1 |

- `languages/`, `names/` and `sorting/` have a file for each language, and `src/locale/tables.sndl` is of the first row too. The comments of the scripts say what the lines mean.
- `NOTICE` has the license of Unicode, and each program that uses the package carries it.
- Against ICU, the package writes Coptic with the forms of its own that CLDR has, and money in the English of Europe by the pattern of CLDR 49.1. Some short dates of French in Mali, and names in Montenegrin Serbian in Cyrillic letters, differ too, and so do a few texts of Wolof, Cebuano and Scottish Gaelic.

A new release of CLDR, from the root of the repository:

```
S=ext/locale/scripts
$S/fetch-cldr.sh /tmp/cldr 49.1.0 79.1
$S/make-tables.sh /tmp/cldr
$S/check-locale.sh /tmp/cldr
```

`fetch-cldr.sh` downloads CLDR and ICU and builds ICU. `check-locale.sh` compares the package with ICU in all 434 forms, and with the test files of Unicode for sorting.
