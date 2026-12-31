# core.time

`Instant`, `Duration` and `Clock`.

Core has the types, their arithmetic, and the clock. Clocks for tests, calendars and formats are in the `time` package.

## Duration

```
pub opaque data Duration = ...

pub fn nanos(n: Int): Duration
pub fn micros(n: Int): Duration
pub fn ms(n: Int): Duration
pub fn sec(n: Int): Duration
pub fn minutes(n: Int): Duration
pub fn hours(n: Int): Duration
pub fn days(n: Int): Duration
```

- Each is called on a number: `250.ms`, `5.minutes`, `2.days`.
- A day is 24 hours.
- A `Duration` holds seconds and nanoseconds, so it is exact to a nanosecond over the whole range of an `Int` of seconds.

## Instant

```
pub opaque data Instant = ...
```

A point in time, as seconds and nanoseconds since 1 January 1970 in UTC. A program gets one from the clock, with `now()`.

## Arithmetic

Time uses `+` and `-`.

| Expression | Gives |
| --- | --- |
| `Instant + Duration` | `Instant` |
| `Instant - Duration` | `Instant` |
| `Instant - Instant` | `Duration` |
| `Duration + Duration` | `Duration` |
| `Duration - Duration` | `Duration` |
| `Duration * Int` | `Duration` |
| `Int * Duration` | `Duration` |
| `Duration / Int` | `Duration` |

- `/` rounds down to a nanosecond. A division by zero is a `bug`.
- `d.scaled(1.5)` is a duration times a `Float`, to the nearest nanosecond.

No function repeats an operator: there is no `plus`, and no `since`.

```
let due  = now() + 2.days
let left = due - now()
```

## Comparing and writing

`Instant` and `Duration` have `Eq`, `Ord`, `Hash` and `Show`. `Duration` has `Monoid`, with zero as its neutral.

- `Show` of an `Instant` writes ISO 8601 in UTC, with `Z`.
- `Show` of an `Instant` writes a fraction only when it is not zero, in groups of three digits.
- `Show` of a `Duration` writes units, as Go does: hours, minutes and seconds, or below a second `ms`, `us` or `ns`. A fraction has no trailing zeros. Zero is `0s`.

```
"{fromUnixMs(250)}"
    // 1970-01-01T00:00:00.250Z
"{90.sec}"         // 1m30s
"{3600.sec}"       // 1h0m0s
"{1500.ms}"        // 1.5s
"{250.micros}"     // 250us
"{0.sec}"          // 0s
```

## Time as a number

```
pub fn unixMs(t: Instant): Int
pub fn fromUnixMs(ms: Int): Instant
pub fn unixSeconds(t: Instant): Int
pub fn nanosOfSecond(t: Instant): Int
pub fn fromUnix(seconds: Int,
                nanos: Int = 0): Instant
pub fn inMs(d: Duration): Int
pub fn inNanos(d: Duration): Int
```

- `unixMs` is the milliseconds since 1 January 1970 in UTC. It is negative before. What is finer is cut off, to the earlier millisecond.
- `unixSeconds` is the whole seconds since then, to the earlier second, and `nanosOfSecond` the nanoseconds past them, 0 to 999,999,999.
- `fromUnixMs` and `fromUnix` make the instant of such numbers. The nanoseconds of `fromUnix` may be any count, negative too.
- `inMs` is a duration in milliseconds. What is finer is cut off, towards zero.
- `inNanos` is a duration in nanoseconds. One that does not fit an `Int`, past 292 years, is a `bug`.

```
fromUnixMs(0) + 1.sec
                // 1970-01-01T00:00:01Z
fromUnix(0, -1).unixSeconds      // -1
fromUnix(0, -1).nanosOfSecond
                        // 999999999
(90.sec).inMs           // 90000
```

Sizes in bytes, `1.mb`, are in [core.bytes](bytes.md).

## The clock

```
pub effect Clock =
  .now(): Instant
  .elapsed(): Duration

pub fn systemClock(): Clock
```

- `now()` is the time of day, as the system has it. It can jump when the system's clock is set.
- `elapsed()` is the time since a start that the provider chose. It never goes back.
- `systemClock()` is the default provider: `main` gets it without asking.
- A test installs another: `fixed` and a manual clock of the `time` package, or the clock of a scheduler, `sched.clock` in [core.task](task.md).

```
with Clock = sched.clock
let start = now()
```
