# log

Logging with levels and fields, behind an effect.

A function says what happened. Where the line goes is the provider's choice, made once, in `main` or in a test.

```
import std/log
import std/log { Log, warn }

fn sell(item: Str, left: Int) needs Log =
  if left < 3 then
    warn("low stock", ["item": item])

test "low stock is logged" {
  let k = log.kept()
  with Log = k.log
  sell("lamp", 2)
  assert k.entries[0].message
    == "low stock"
}
```

## The calls

```
pub fn debug(message: Str,
    fields: Map<Str, Str> = [:],
    at: Site = callSite()) needs Log
pub fn info(message: Str,
    fields: Map<Str, Str> = [:],
    at: Site = callSite()) needs Log
pub fn warn(message: Str,
    fields: Map<Str, Str> = [:],
    at: Site = callSite()) needs Log
pub fn error(message: Str,
    fields: Map<Str, Str> = [:],
    at: Site = callSite()) needs Log
```

- The four differ in the level only.
- `fields` are names with values, kept apart from the message so that a program can search them.
- `at` is the place of the call. A caller leaves it out.
- A call never fails and has no exit.

```
info("started")
error("payment refused",
      ["order": "{o.id}", "code": code])
```

## A logger with a name

```
pub data Logger = (name: Str)
```

A `Logger` has the four calls too. Its name goes into each entry and says which part of the program the entry is from.

```
let db = Logger("db")

fn connect(host: Str) needs Log =
  db.info("connected", ["host": host])
// INFO db: connected host=a at=...
```

- It is a plain value, so a module keeps one as a module value.
- A name has points between its parts, from the outer to the inner: `http.client`. The levels below can speak of one part or of all of `http`.
- A call with no logger writes an entry with the empty name.

## Levels

```
pub data Level =
  | Debug
  | Info
  | Warn
  | Error
```

| Level | For |
| --- | --- |
| `Debug` | What helps while looking for a mistake |
| `Info` | What the program did |
| `Warn` | Something odd that the program got past |
| `Error` | Something that failed |

`Level` has `Eq` and `Ord`: `Debug < Info < Warn < Error`.

**A level for each part of a program.** `Levels` holds the lowest level that passes, for every entry and for loggers by name.

```
pub opaque data Levels

pub fn levels(text: Str): Levels
    | bad: Str
pub fn passes(ls: Levels, level: Level,
              logger: Str = ""): Bool
pub fn minLevels(ls: Levels, inner: Log)
    : Log
pub fn envLevels(
    inner: Log,
    name: Str = "LOG_LEVEL",
    at: Site = callSite()): Log
    needs Env
```

- `levels` reads a text: a level for every entry, and `name=level` for one logger and those under it, with commas between. A level is `debug`, `info`, `warn`, `error` or `off`, in small or capital letters. A part that is neither takes the exit `bad`.
- A logger has the level of the nearest name above it. At last it has the level for every entry, which is `Info` when the text gives none.
- `minLevels` passes on the entries that the levels let through.
- `envLevels` does the same with the text of a variable of the environment, read once. A variable that is not set or is empty means `Info`. One that cannot be read means `Info` too, and the log gets a `Warn` entry that says so.
- The log inside should drop nothing itself, so the console's is made with `consoleLog(log.Debug)`.

```
fn main() needs Env, Console =
  with Log = log.envLevels(
    log.consoleLog(log.Debug))
  run()
```

```
$ LOG_LEVEL=warn,db=debug shop
```

Every entry from `Warn` up is written, and every entry of `db` and `db.pool`.

## A field for a whole block

```
pub fn field<T, V>(name: Str, value: V,
                   body: {T needs Log})
    : T
    needs Log, Show<V>
```

Every entry written while the block runs gets the field, also from the functions it calls. A field of a call wins over a field of the block with the same name.

```
log.field("request", id) {
  info("start")      // request=41
  handle(req)        // its entries too
}
```

## The effect and an entry

```
pub effect Log =
  .write(entry: Entry)

pub data Entry =
  (level: Level, message: Str,
   fields: Map<Str, Str>, site: Site,
   logger: Str = "")
```

- A provider of `Log` is given each entry. It may write it, keep it, change it or drop it.
- An entry has no time. A provider that writes adds the time when it writes.

## Providers

```
pub fn consoleLog(level: Level = Info)
    : Log
    needs Console
pub fn textLog(w: Writer, clock: Clock)
    : unique Log
pub fn jsonLog(w: Writer, clock: Clock)
    : unique Log
pub fn minLevel(level: Level, inner: Log)
    : Log
pub fn noLog(): Log
```

- `consoleLog()` writes text lines to the error stream, for `Info` and above, or from another level: `consoleLog(log.Debug)`. With `Info` it is the default provider: `main` gets it without asking.
- `textLog` and `jsonLog` write a line for each entry to a writer, with the time of the clock in front. An entry is lost when the writer fails. They hold the writer, so their type is `unique Log`, and a `with` takes one over.
- `minLevel(level, inner)` passes on the entries of that level and above.
- `noLog()` drops everything.

```
fn main() needs Clock =
  let file = ...   // a Writer
  with Log = log.minLevel(log.Warn,
    log.jsonLog(file, Clock))
  run()
```

## Files that rotate

`log.files` is a module of its own, since it needs `Fs`.

```
import std/log.files { rotating }

pub fn rotating(file: Path,
    max: PositiveInt = 10_000_000,
    keep: NonNegInt = 5): Writer
    | io: IoError
    needs Fs
```

It gives a `Writer` for `textLog` or `jsonLog`. Before the file would grow past `max` bytes, it gives way to a new one: `app.log` becomes `app.log.1`, the one before it `app.log.2`, and so on. `keep` is how many full files stay.

```
fn main() needs Clock =
  with Fs = fs.hostFs
  let file = rotating(path("app.log"))
    on io(e) => bug("no log: {e}")
  with Log = log.textLog(file, Clock)
  run()
```

- `rotating` opens the file once at the start. A directory that is missing takes the exit `io` there, and not later, when the log would drop its entries.
- A write is never cut. It goes whole into one file, also when it is larger than `max`.
- A file that is there already is gone on with.
- The file is opened for each write and closed after it. So there is nothing to close at the end, and the file is not open while it is renamed.
- On Windows a file that another program holds cannot always be renamed. The entries then go to the full file, and each later write tries again. No entry is lost.
- With `keep: 0` the file starts again empty.
- One program writes to a file. Two that rotate the same one may each rename it, and entries are then lost.
- A file is rotated by its size only, not by the day.
- A program that stops while it writes may leave half a line. The next entry follows on the same line.
- A smaller `keep` than before leaves the files with the higher numbers.

## In a test

```
pub fn kept(): Kept
pub fn log(k: Kept): Log
pub fn entries(k: Kept): List<Entry>
```

`k.log` is a provider that keeps every entry, and `k.entries` gives them in order. A `Kept` is a plain value, as a `Recorder` of `test` is.

## A line

```
pub fn text(e: Entry): Str
pub fn json(e: Entry): Str
```

`text` writes the level, the message, the fields in the order of their names, and the place:

```
WARN low stock item=7 left=2 at=shop.sndl:12
```

A field name or value that is empty, or has a space, a `"`, a `=` or a control character, is written as a JSON string: `note="two words"`.

An entry is always one line. A control character in the message or the logger's name is written as an escape: a line break shows as `\n`, and the character that starts a terminal color as `\u001b`. So a text from outside cannot forge a second entry. A tab stays. A message is not quoted, so one that holds `name=value` reads like a field. Use `jsonLog` when that matters.

The name of a logger stands before the message: `WARN db: slow at=shop.sndl:12`.

`json` writes one object:

```
{"level":"warn","message":"low stock",
 "at":"shop.sndl:12",
 "fields":{"item":"7","left":"2"}}
```

An entry of a logger has `"logger":"db"` after the level. It is on one line. `textLog` puts the time in front, and `jsonLog` puts `"time"` first in the object, both in the form `2026-01-07T09:30:00Z`, in UTC. A clock with a part of a second writes it too: `2026-01-07T09:30:00.25Z`.

## Typed values

```
pub data FieldValue =
  | Whole(number: Int)
  | Real(real: Float)
  | Truth(truth: Bool)

info("sold", values: ["count": Whole(3)])
```

Each log call takes `values` beside `fields`. The JSON log writes them as numbers and truth values, not as strings. A `Real` that is no number, or infinite, is a string.

## Messages built on demand

```
pub fn wanted(level: Level,
    logger: Str = ""): Bool needs Log
pub fn lazily(level: Level,
    message: {Str}, logger: Str = "",
    at: Site = callSite()) needs Log

lazily(Debug, { "state \{dump(s)}" })
```

`lazily` runs the block only when the log would keep the entry. `wanted` asks the same, for other work that only an entry needs. It rests on the operation `wanted` of `Log`, which a provider may leave out: it then keeps every entry.

## A writer in the background

```
pub fn inBackground<T>(
    body: keep {T needs Log},
    capacity: NonNegInt = 1024): T
    needs Log, Async

inBackground({ serve() })
```

The entries of the block go to another task, which writes them to the log around the call. At most `capacity` wait, and then the block waits: none is dropped. All are written before the call returns, also when the block ends by a bug or is canceled.

## A rotating file that programs share

`sharedRotating(file, max, keep)` is `rotating` for a file that several programs write. It needs `Fs` and `Clock`. The program that turns the files holds `app.log.lock` while it does, so no file is renamed over another. A lock older than a minute is removed.

## A file by day

```
pub fn daily(file: Path,
    keep: NonNegInt = 7): Writer
    | io: IoError
    needs Fs, Clock
```

`daily`, of `std/log.files`, writes `app.log.2027-01-31` for `app.log`, by the date in UTC. When a new day begins, the oldest files are removed until `keep` of earlier days are left.

## Prelude

`import std/log { * }` brings these names:

```
info  warn  debug  error
```

`import std/log.files { * }` brings `rotating`, `sharedRotating` and `daily`.
