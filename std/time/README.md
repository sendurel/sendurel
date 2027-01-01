# time

The clock, the calendar, and time as text.

```
import std/time { * }
```

Core has `Instant`, `Duration`, their arithmetic and the effect `Clock`. This package has clocks for tests, waits, and turns an instant into a date and back.

```
fn remind(job: Job) needs Clock, Console =
  let left = job.due - now()
  if job.due < now() then
    print("{job.name} is late")
  else if left < 1.days then
    print("{job.name} is due today")

test "a late job is named" {
  let r = recorder()
  with Clock = fixed(date("2026-01-08"))
  with Console = r.console
  remind(Job("report", date("2026-01-07")))
  assert r.out == "report is late\n"
}
```

## The clock

Core declares the clock, in `core.time`, so every file has it.

```
pub effect Clock =
  .now(): Instant
  .elapsed(): Duration
```

- `now()` is the time of day, as the system has it. It can jump, forward or back, when the system's clock is set.
- `elapsed()` is the time since a start that the provider chose. It never goes back, and it does not jump. Only the difference of two readings means something.
- `Clock` has a default provider, the system's clock. `main` gets it without asking.

```
// in core
pub fn systemClock(): Clock

// in this package
pub fn fixed(t: Instant): Clock
```

- `systemClock()` is the default provider, for a program that installs it by name.
- `fixed(t)` is a clock that stands still: `now()` is always `t`, and `elapsed()` is always zero. A test installs it with `with`.
- `sched.clock` is the clock of a scheduler, from core: under `deterministic` it reads the virtual time.

```
pub fn measure<pinned T, ..R>(body: {T ..R})
    : (T, Duration) ..R
    needs Clock
```

`measure` runs the block and gives its value with the time it took, by `elapsed()`. The value may be unique, as an `Array` is.

```
let (rows, took) = measure { load(path) }
print("{rows.size} rows in {took}")
```

## A clock a test moves

```
pub fn manualClock(start: Instant)
    : ManualClock

pub fn clock(m: ManualClock): Clock
pub fn advance(m: ManualClock,
               d: Duration)
```

- A `ManualClock` is a plain value, as a `Recorder` of `test` is.
- `m.clock` gives `now()` and `elapsed()` from a time that moves only when the test says so.
- `advance(d)` moves it forward by `d`. A negative `d` is a `bug`.

```
let m = manualClock(date("2026-01-01"))
with Clock = m.clock
let c = cache(ttl: 5.minutes)
c.put("a", 1)
m.advance(6.minutes)
assert c.get("a") is None
```

## Waiting

```
pub fn sleep(d: Duration) needs Async
```

`sleep` ends after at least `d`. The other tasks run meanwhile. The timer is the scheduler's, so under a scheduler of a test no real time passes.

## Dates and times of day

```
pub data Date =
  (year: Int, month: Int, day: Int)

pub data TimeOfDay =
  (hour: Int, minute: Int,
   second: Int = 0, nanos: Int = 0)

pub data DateTime =
  (date: Date, time: TimeOfDay)

pub data OffsetDateTime =
  (date: Date, time: TimeOfDay,
   offset: Duration = 0.sec)

pub data Weekday =
  | Monday
  | Tuesday
  | Wednesday
  | Thursday
  | Friday
  | Saturday
  | Sunday
```

- The calendar is the Gregorian one, also for the years before it was in use.
- `month` is 1 to 12, and `day` is 1 to the length of the month.
- A day has 86,400 seconds. There is no leap second: `second` is 0 to 59.
- `nanos` is the nanoseconds past the second, 0 to 999,999,999.
- A `DateTime` is a local date and time: it has no offset, so it is not one instant.
- An `OffsetDateTime` is one instant. `offset` is what the local time is ahead of UTC. In Budapest in winter it is `1.hours`.
- The four have `Eq`, `Ord`, `Hash` and `Show`. `Show` writes the ISO 8601 form. Two `DateTime` compare by date, then by time. Two `OffsetDateTime` compare by their instant.
- `Weekday` has the same givens. Monday is the first, as in ISO 8601, and `Show` writes the English name, `Monday`.

```
let a = OffsetDateTime(Date(2026, 1, 7),
  TimeOfDay(10, 30), 1.hours)
let b = OffsetDateTime(Date(2026, 1, 7),
  TimeOfDay(9, 30))
a == b          // true
```

```
pub fn isValid(d: Date): Bool
pub fn isValid(t: TimeOfDay): Bool
pub fn isLeapYear(year: Int): Bool
pub fn daysInMonth(year: Int, month: Int)
    : Int
```

A `Date` is plain data, so `Date(2026, 2, 30)` can be written. `isValid` says whether the day exists. Every function below is a `bug` on a date or a time that is not valid.

```
pub fn weekday(d: Date): Weekday
pub fn dayOfYear(d: Date): Int
pub fn addDays(d: Date, n: Int): Date
pub fn addMonths(d: Date, n: Int): Date
pub fn daysBetween(a: Date, b: Date): Int
```

- `dayOfYear` is 1 on 1 January.
- `addMonths` keeps the day, or takes the last day of the month when the month is shorter.
- `daysBetween(a, b)` is how many days `b` is after `a`. It is negative when `b` is earlier.

```
Date(2026, 1, 7).weekday    // Wednesday
Date(2026, 1, 31).addDays(1)
                 // 2026-02-01
Date(2026, 1, 31).addMonths(1)
                 // 2026-02-28
daysBetween(Date(2026, 1, 1),
            Date(2026, 12, 25))  // 358
```

## Zones

```
pub opaque data Zone = ...

pub let utc: Zone
pub fn fixedOffset(d: Duration): Zone
```

- A `Zone` says what the offset from UTC is at an instant.
- `utc` has the offset zero.
- `fixedOffset(d)` has the same offset always. It has whole minutes, and it is less than 24 hours either way. Another `d` is a `bug`.
- Zones by name, such as `Europe/Budapest`, and summer time are in [`ext/zones`](../../ext/zones/README.md), whose `TimeZone` is a type of its own.

## Between an instant and a date

```
pub fn toDateTime(t: Instant,
                  zone: Zone = utc)
    : OffsetDateTime
pub fn toInstant(d: OffsetDateTime)
    : Instant
pub fn toInstant(d: Date): Instant
```

- `toDateTime` gives the date and the time of day that `t` is in the zone.
- `toInstant` of a `Date` is midnight in UTC, the start of that day.

```
let t = date("2026-01-07T09:30:00Z")
let cet = fixedOffset(1.hours)

t.toDateTime().time.hour      // 9
t.toDateTime(cet).time.hour   // 10
Date(2026, 1, 7).toInstant
  == date("2026-01-07")       // true
```

## Unix time

Core has the functions between an instant and a number: `unixMs`, `fromUnixMs`, `unixSeconds`, `nanosOfSecond` and `fromUnix`, with `inMs` and `inNanos` of a duration. Its page on time lists them.

```
fromUnixMs(0).toDateTime().date
                    // 1970-01-01
fromUnix(0, 1500).nanosOfSecond
                    // 1500
```

## Time as text

```
pub fn date(text: Str): Instant

pub fn parseInstant(text: Str): Instant
    | bad: ParseError
pub fn parseDate(text: Str): Date
    | bad: ParseError
pub fn parseDateTime(text: Str)
    : OffsetDateTime | bad: ParseError
pub fn parseLocalDateTime(text: Str)
    : DateTime | bad: ParseError
pub fn parseTimeOfDay(text: Str)
    : TimeOfDay | bad: ParseError

pub fn iso(t: Instant, zone: Zone = utc)
    : Str

pub fn parseDuration(text: Str): Duration
    | bad: ParseError
```

These read and write ISO 8601, in the forms of RFC 3339:

```
2026-01-07
2026-01-07T09:30:00Z
2026-01-07T09:30:00.250Z
2026-01-07T10:30:00+01:00
```

- Reading also takes a space or a small `t` for the `T`, and a small `z`, as RFC 3339 allows. Writing has the one form.
- Reading also takes a time with no seconds, `09:30`, as TOML 1.1 allows. It has no fraction, and its seconds are zero. Writing always gives the seconds.
- A date alone is midnight in UTC.
- A date with a time has `Z` or an offset. `parseInstant` takes `bad` for one that has neither.
- `parseLocalDateTime` reads a date and a time with no offset, `2026-01-07T09:30:00`, and `parseTimeOfDay` a time alone, `09:30:00`. Each takes `bad` for an offset.
- The fraction has one digit or more. Nine are kept, to the nanosecond; the digits past them are cut off, not rounded.
- `date` is for a time written in the program. Bad text is a `bug`.
- `parseInstant` is for text that comes from outside. Bad text takes the exit `bad`, with the offset of the mistake.
- `parseDateTime` keeps the offset as written. `parseInstant` gives the same instant and forgets it.
- `iso` writes the third form in UTC, with `Z`, and the fourth in another zone. It leaves the fraction out when it is zero, and else writes three, six or nine digits: milliseconds, microseconds or nanoseconds.

```
date("2026-01-07") + 2.days
        // 2026-01-09T00:00:00Z

let t = parseInstant(line) orelse
  return skip(line)

iso(date("2026-01-07T09:30:00Z"),
    fixedOffset(1.hours))
        // "2026-01-07T10:30:00+01:00"
```

`parseDuration` reads what `Show` writes of a `Duration`, and what a person writes in a settings file:

- A number with its unit, or several from the largest unit to the smallest, each once: `90s`, `1h30m`, `7d`, `1d12h`, `250ms`. The units are `d`, `h`, `m` for minutes, `s`, `ms`, `us` and `ns`.
- A `d` is always 24 hours. It is not a day of the calendar, which may have 23 or 25 hours: `addDays` counts those. `Show` writes no `d`, so `7d` is written `168h0m0s`.
- The last number may have a fraction: `1.5h`. What is finer than a nanosecond is cut off, towards zero.
- A minus sign stands before the whole: `-1m30s`.
- Everything else is `bad`: a number with no unit, a blank, or a unit in capitals. So is a number that an `Int` does not hold.

```
let limit = parseDuration("1m30s") orelse
  return skip(line)
limit == 90.sec    // true
"{limit}"          // "1m30s"
```

## Other forms, by a pattern

```
pub fn format(d: OffsetDateTime,
              pattern: Str): Str
pub fn format(d: DateTime, pattern: Str)
    : Str
pub fn format(t: Instant, pattern: Str,
              zone: Zone = utc): Str

pub fn parse(text: Str, pattern: Str)
    : OffsetDateTime | bad: ParseError
```

A `DateTime` has no offset, so a pattern with `X` is a `bug` for it.

A pattern is text where a run of one letter stands for a part of the date or the time. How many times the letter stands says how the part is written.

```
let t = date("2026-01-07T09:05:00Z")

t.format("yyyy-MM-dd")    // 2026-01-07
t.format("d.M.yyyy")      // 7.1.2026
t.format("EEE, d MMM yyyy HH:mm")
          // Wed, 7 Jan 2026 09:05
t.format("h:mm a")        // 9:05 AM

let d = parse("7.1.2026", "d.M.yyyy")
  orelse return skip(line)
d.date    // 2026-01-07
```

| Letters | Part | Written |
| --- | --- | --- |
| `yyyy` | year | `2026`, `0033` |
| `yy` | year, two digits | `26` |
| `y` | year, as many digits as it has | `2026`, `33` |
| `M`, `MM` | month | `1`, `01` |
| `MMM`, `MMMM` | month by name | `Jan`, `January` |
| `d`, `dd` | day | `7`, `07` |
| `EEE`, `EEEE` | weekday | `Wed`, `Wednesday` |
| `H`, `HH` | hour, 0 to 23 | `9`, `09` |
| `h`, `hh` | hour, 1 to 12 | `9`, `09` |
| `a` | half of the day | `AM`, `PM` |
| `m`, `mm` | minute | `5`, `05` |
| `s`, `ss` | second | `3`, `03` |
| `S` to `SSSSSSSSS` | fraction, that many digits | `0`, `040` |
| `X` | offset | `Z`, `+01`, `+0545` |
| `XX` | offset | `Z`, `+0100` |
| `XXX` | offset | `Z`, `+01:00` |

- A letter of the English alphabet that is not in the table, or a count that is not, is a `bug`: `"YYYY"`, `"ddd"`. A pattern is written in the program.
- Any other character stands for itself: `-`, `.`, `:`, a space.
- Text between two `'` stands for itself, letters too: `"yyyy'T'HH"`. Two `'` together are one `'`.
- The names are English. Names in another language come with the locale package.

What `parse` does:

- One letter of a number reads one or two digits. Two letters read two. `yyyy` reads four, `yy` reads two and means 2000 to 2099, and `y` reads up to nine.
- A name is read as written, capitals too.
- A part the pattern does not name is taken from 1 January 1970, midnight, UTC.
- Text that does not fit takes `bad`, with the offset where it stopped. So does a day or a time of day that does not exist, and a weekday that is not the one of the date.

## Limits

- A zone is UTC or a fixed offset. Zones by name and summer time are in [`ext/zones`](../../ext/zones/README.md).
- Text has an offset in whole minutes. `OffsetDateTime` takes any `Duration`, and a part of a minute is lost when it is written.
- `parse` and `format` have no letter for the week of the year, the day of the year or a zone by name.
- With `HH` and `a` in one pattern, `parse` reads the `a` and does not compare it with the hour.
- There is no duration of the calendar, such as "a year and a month": `addMonths` and `addDays` do one each.

## Prelude

`import std/time { * }` brings these names:

```
date  sleep
```

`Clock` is core's, so every file has it, and `now()` and `elapsed()`, its operations, come with it.
