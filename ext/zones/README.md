# zones

Time zones by name, with summer time.

```
import ext/zones { * }
```

```
// src/app/main.sndl
import std/time { * }
import ext/zones { * }

fn main() =
  let home = timeZone("Europe/Budapest")
    orelse bug("no such zone")
  let t = date("2026-07-07T09:30:00Z")
  print(t.inZone(home))
  // 2026-07-07T11:30:00+02:00
```

- The names and the rules are those of the IANA time zone database, which most systems and languages use.
- The package carries the data. Every system gives the same answers, Windows too, and no file is read.
- The types of dates and times are the ones of `std/time`. A `TimeZone` is a type of its own beside the `Zone` there, which is a fixed offset.

## Finding a zone

```
pub opaque data TimeZone

pub fn timeZone(name: Str): TimeZone
    | none
pub fn name(zone: TimeZone): Str
pub fn zoneNames(): List<Str>
pub fn zoneRelease(): Str
```

- `timeZone` takes the IANA name, `Europe/Budapest`. The capitals count.
- Each call reads the zone from the tables, so keep the result.
- Older names work too, as `Asia/Calcutta` for `Asia/Kolkata`. `name` gives the one that was asked for, and `Show` writes it.
- Two zones are equal when their names and their rules are.
- `zoneNames` has every name, sorted, the older ones too.
- `zoneRelease` is the release of the data, such as `2026f`.

## From an instant to a local time

```
pub fn inZone(t: Instant,
              zone: TimeZone)
    : OffsetDateTime
```

The result has the date, the time of day and the offset at that instant. `format` of `std/time` writes it in any form.

```
let there = timeZone("Asia/Tokyo")
  orelse return
now().inZone(there)
  .format("d MMM, HH:mm")
```

An `OffsetDateTime` goes from one zone to another through its instant: `d.toInstant.inZone(there)`.

## From a local time to an instant

```
pub fn inZone(d: DateTime,
              zone: TimeZone)
    : OffsetDateTime
```

`d.inZone(zone).toInstant` is the instant at which the clocks of the zone show `d`. On two days of the year that is not simple:

- **An hour is skipped** when the clocks go forward. In Budapest there is no 02:30 on 25 March 2018. The time moves forward by what is skipped: `inZone` gives 03:30.
- **An hour comes twice** when the clocks go back. On 28 October 2018 there are two 02:30. `inZone` gives the first, which is still summer time.

A date or a time that does not exist in the calendar is a `bug`.

`timesIn` tells the cases apart:

```
pub fn timesIn(d: DateTime,
               zone: TimeZone)
    : LocalTimes

pub data LocalTimes =
  | Once(time: OffsetDateTime)
  | Twice(first: OffsetDateTime,
          second: OffsetDateTime)
  | Skipped(earlier: OffsetDateTime,
            later: OffsetDateTime)
```

`earlier` and `later` are the time moved back and forward by what is skipped: 01:30 and 03:30 for the skipped 02:30.

```
match alarm.timesIn(home)
  Once(t) => set(t)
  Twice(_, second) => set(second)
  Skipped(_, _) =>
    print("There is no such time.")
```

## Days

```
pub fn startOfDay(d: Date,
                  zone: TimeZone)
    : OffsetDateTime
```

- It is midnight. Where the clocks skip midnight, the day starts later, and `startOfDay` gives that.
- Samoa skipped 30 December 2011 as a whole. The start of such a day is the start of the next one.
- A day is not always 24 hours. For "tomorrow at the same time", add to the date and not to the instant:

```
// import std/time { DateTime }
let d = t.inZone(home)
let tomorrow = DateTime(
  d.date.addDays(1), d.time)
  .inZone(home)
```

## Offsets and changes

```
pub fn periodAt(zone: TimeZone,
                t: Instant): Period
pub fn nextChange(zone: TimeZone,
                  t: Instant): Change
    | none

pub data Period =
  (offset: Duration, saving: Bool,
   short: Str)

pub data Change =
  (at: Instant, before: Period,
   after: Period)
```

- A `Period` is what holds between two changes: the offset from UTC, whether it is summer time, and the short name.
- The short name is for people: `CET`, `CEST`. It names no zone, since `CST` is used in America, China and Cuba. A zone without letters has its offset there, as `-03`.
- `nextChange` gives the first change after `t`. It takes `none` when no change is known.

```
let c = home.nextChange(
  date("2026-07-01")) orelse return
c.at            // 2026-10-25T01:00:00Z
c.before.short  // "CEST"
c.after.short   // "CET"
```

Before the first zones, in Budapest until 1890, a place has its local mean time, with an offset in seconds. `Show` of an `OffsetDateTime` writes such an offset without its seconds.

## Names in Windows

```
pub fn ianaName(windows: Str,
                region: Str = "")
    : Str | none
pub fn windowsName(iana: Str): Str
    | none
```

Windows has names of its own for zones, such as `Central Europe Standard Time`. Such a name stands for the summer time too.

- `ianaName` gives the IANA name, for `timeZone`.
- Windows has fewer zones, so several places share a name. With a `region`, the two letters of a country, the answer is the place there. Any other region gives the usual place.
- The answer is the name of today, `Asia/Kolkata` and not `Asia/Calcutta`.
- `windowsName` goes the other way, and takes older names too. `Antarctica/Troll` has no name in Windows, and neither have `EST5EDT` and the three like it.

```
let w = "Central Europe Standard Time"
ianaName(w)         // "Europe/Budapest"
ianaName(w, "CZ")   // "Europe/Prague"
windowsName("Asia/Tokyo")
              // "Tokyo Standard Time"
```

## The zone of the computer

```
pub fn systemZone(name: Str): TimeZone
    | none
```

`timeZoneName` of the effect `Host` in `std/os` gives the name that the system has for its zone. `systemZone` finds the zone for it, whether it is an IANA name or one of Windows.

```
import std/os { * }
import ext/zones { * }

fn main() =
  let home = systemZone(timeZoneName())
    orelse return print("no time zone")
  print(now().inZone(home))
```

- It takes `none` for a name that is in neither list, such as a rule in the variable `TZ`.
- This package uses no effect itself. The program asks the system, and hands the name over.

## Files of the system

```
pub fn readTimeZone(name: Str,
                    file: Bytes)
    : TimeZone | bad: ParseError
```

Governments change the rules, sometimes with a few weeks of notice, and the data of a program is as old as its toolchain. `readTimeZone` reads the compiled files of the database, the form TZif. Linux and macOS have them in `/usr/share/zoneinfo` and update them; Windows has none.

```
fn fromSystem(name: Str): TimeZone
    | bad: ParseError
    | io: IoError
    needs Fs =
  let dir = path("/usr/share/zoneinfo")
  readTimeZone(name,
    fs.readBytes(dir.join(name)))
```

- A name that comes from outside may hold `..`. Look it up in `zoneNames` before it becomes a path.
- A file that counts leap seconds is refused. A system has those in the folder `right`.
- So is one with more than 256 offsets, or a short name of more than 255 bytes. No compiled zone has either.

## Exits

| Exit | Meaning |
| --- | --- |
| `none` | No zone has the name; Windows has none for it; or no change comes after the instant |
| `bad` | The bytes are no compiled zone, with the offset of the byte that is wrong |

## Prelude

`import ext/zones { * }` brings these names:

```
TimeZone  timeZone  systemZone
inZone  timesIn  startOfDay
nextChange
```

`periodAt`, `ianaName`, `windowsName`, `readTimeZone`, `zoneNames`, `zoneRelease` and the types with their cases are imported by name.

## The data

- `data/zones.tzif` has the compiled zones, and `data/zones.tsv` says where each name is in it: 597 names for 344 zones. `data/windows.tsv` has the names in Windows. They are 245 KB together. Only a program that uses the package carries them.
- The IANA database is in the public domain. The names in Windows are from CLDR of Unicode, and `NOTICE` has its license.
- The data form is `rearguard`: `saving` is true in the summer of Ireland, as people there say it. In the main form it is true in the winter.
- Before 1970 the database has the history of one place for several that agreed since, so older times of a smaller place may be those of its neighbor.

A new release of the database, and of CLDR, from the root of the repository:

```
S=ext/zones/scripts
$S/fetch-zones.sh /tmp/tz 2026f \
  release-49-1
python3 $S/zone_tables.py /tmp/tz
$S/check-zones.sh /tmp/tz
```

`check-zones.sh` compares the package with Python's `zoneinfo`, for each zone and around each change of its clocks. The tests have the release and the number of names, so they change with it.
