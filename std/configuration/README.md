# configuration

A program's settings, joined from files, the environment and the arguments, and read into a data type. Each value knows where it came from.

```
import std/configuration
```

```
// src/app/main.sndl
import std/configuration as config
import std/configuration { Names, Problem }
import std/fs
import std/fs { Fs, path }
import std/os { Env }

data Server = (host: Str, port: Int)
  derives Codec
data Settings =
  (server: Server, tags: List<Str>)
  derives Codec

fn load(): Settings
    | bad: Problem
    needs Env, Fs =
  let base = Settings(
    Server("localhost", 80), [])
  let c = config.combineOver(base, [
    config.file(path("app.toml"),
      optional: true),
    config.env(Prefix("APP_")),
  ])
  config.read<Settings>(c)

fn main() =
  with Fs = fs.hostFs
  let s = load()
    on bad(p) => return printError("{p}")
  print("{s.server.host}:{s.server.port}")
```

With `APP_SERVER__PORT=8o` in the environment, the program prints what is wrong and where:

```
the variable APP_SERVER__PORT: server.port:
a whole number expected, not a text
```

There are three steps: make the sources, combine them, read the result.

## Combining

```
pub opaque data Source
pub opaque data Config

pub fn combine(sources: List<Source>,
    options: CodecOptions = defaults)
    : Config
pub fn combineOver<T>(base: T,
    sources: List<Source>,
    options: CodecOptions = defaults)
    : Config
    needs Codec<T>
```

- A source is a plain value. A program puts its sources in a list, in the order it wants.
- **A later source wins over an earlier one.** The usual order is files, then variables, then arguments.
- **Tables are joined key by key.** A file that sets `server.port` leaves `server.host` as it was.
- **A list is replaced whole,** and so is every other value.
- `combineOver` starts from a value that holds the defaults, and every source wins over it. A field that is `None` there is a setting that is not set. A value that is not a record or a map is a `bug`.
- A null of YAML or JSON is a value: over a text or a number it makes the setting `None`. Over a table it changes nothing, since `server:` with no lines under it is a null in YAML.

## Files

```
pub data Format =
  | Toml | Json | Yaml | Ini

pub fn file(p: Path,
    format: Option<Format> = None,
    optional: Bool = false): Source
    | bad: Problem
    needs Fs
pub fn text(content: Str,
    format: Format, name: Str): Source
    | bad: Problem
```

- `file` takes the format from the name: `.toml`, `.json`, `.jsonc`, `.yaml`, `.yml` or `.ini`. Another name is `bad` when no `format` is given.
- A file that is not there is `bad`. With `optional: true` it is a source with nothing in it.
- `text` reads a text that the program has: one that it embeds, or one of a test. `name` is what a message calls it.
- The top of a file is a table. An empty file has no settings.
- JSON is read with comments and with a comma before a closing bracket. Where a key is there twice, the last one counts. TOML, YAML and INI refuse a second key. Every format takes a byte order mark at the start.
- Files for one machine or one environment need nothing special. They are one more source:

```
config.file(path("app.toml")),
config.file(path("app.local.toml"),
  optional: true),
```

**INI** has no standard. This is what is read:

```
; a comment
# a comment
name = "Ann"
[server]
port = 80
[server.limits]
size = 10
```

- A section and a key are split at the dots: `[server.limits]` with `size` is `server.limits.size`.
- A value ends at the end of its line. Blanks around it go, and so does one pair of quotes, `"` or `'`. There are no escapes, and no comment after a value.
- A key that is there twice is `bad`. So is a key that has a value and also keys under it, as `a = 1` and `[a]`.

## The environment

```
pub data Names =
  | Prefix(Str)
  | Only(Map<Str, Str>)

pub fn env(names: Names): Source
    needs Env
pub fn envFile(p: Path, names: Names,
    optional: Bool = false): Source
    | bad: Problem
    needs Fs
pub fn variables(start: Str,
    keys: List<Str>): Map<Str, Str>
```

`Names` says which variables are settings.

- **`Prefix("APP_")`** takes every variable that starts so. The rest of the name is the key, with `__` between its parts and `_` between the words of one part.

| Variable | Setting |
| --- | --- |
| `APP_PORT` | `port` |
| `APP_SERVER__PORT` | `server.port` |
| `APP_SERVER__MAX_SIZE` | `server.maxSize` |

- A part of the name is matched to a key that the sources before it have, with case, `-` and `_` not looked at. So `MAX_SIZE` finds `maxSize`, `max-size` and `max_size`. A key that no source has yet is written by the rule for names, see [Options](#options).
- A key is a value or a table. With `APP_X` and `APP_X__Y` both set, `read` takes `bad` and names both, as the order of variables means nothing. This holds within one source; a stronger source replaces what a weaker one said.
- **`Only(["PORT": "server.port"])`** takes the variables it names, each with its key.
- `variables` makes the names for `Only` with one `_` everywhere, from a list of keys. Two keys that would get one name are a `bug`.

```
let keys =
  ["cache.dir", "cache.max-size"]
config.env(Only(
  config.variables("TOOL_", keys)))
// TOOL_CACHE_DIR, TOOL_CACHE_MAX_SIZE
```

- A variable with an empty value is passed over, as one that is not set.
- `envFile` reads a file of variables, as `.env`. It does not change the environment of the program. Put it before `env`, and a real variable wins.

```
# a comment
export APP_NAME=Ann     # a comment
APP_RAW='as $written \n'
APP_TEXT="two\nlines"
```

- A value with no quotes ends at a blank and a `#`. In single quotes nothing is special. In double quotes there are `\n`, `\r`, `\t`, `\"`, `\\` and `\$`, and the value may go on over several lines.
- No `$NAME` is replaced.

## The arguments

```
pub fn options(p: Parsed,
    keys: Map<Str, Str>): Source
pub fn assignments(texts: List<Str>,
    name: Str = "--set"): Source
    | bad: Problem
```

- `options` takes what `std/cli` read, and a map from the key of each part to a setting. Only what was given counts: a default of the command does not win over a file. A flag that was given is `true`. An option with `many` is a list. A part that the command does not have is a `bug`.
- `assignments` takes texts such as `server.port=80`, from an option that sets anything.

```
let a = tool.parseOrQuit()
let c = config.combineOver(base, [
  config.file(path("app.toml")),
  config.options(a,
    ["port": "server.port"]),
  config.assignments(a.values("set")),
])
```

## Reading

```
pub fn read<T>(c: Config,
    key: Str = ""): T
    | bad: Problem
    needs Codec<T>
```

- `T` is a type with a `Codec`. Core's annotations, such as `@name`, work as in a file.
- With a `key` it reads a part: `config.read<Server>(c, "server")`.
- **A text reads as the kind that the field asks for,** since variables, arguments and INI have only texts. It is so in every source.

| The field | The texts |
| --- | --- |
| `Bool` | `true`, `false`, `1`, `0`, in any case |
| `Int`, `Float` | the number |
| `List<T>` | `a, b`: items with commas between; an empty text is an empty list |
| `Str` and the rest | the text as it is |

- The other way round it is not so: a number of a file does not read into a `Str`.
- A whole number reads into a `Float`.

## Where a value came from

```
pub data Origin =
  | InCode
  | InFile(name: Str, line: Int)
  | InVariable(name: Str)
  | InArgument(name: Str)

pub open data Problem =
  (message: Str, key: Str,
   origin: Option<Origin>)

pub data Setting =
  (key: Str, value: Str,
   origin: Origin)

pub fn origin(c: Config, key: Str)
    : Origin | none
pub fn settings(c: Config)
    : List<Setting>
pub fn unknown<T>(c: Config,
    key: Str = ""): List<Setting>
    | bad: Problem
    needs Codec<T>
```

- `Origin` and `Problem` have a `Show`. A problem shows its place, its setting and what is wrong: `app.toml:4: server.port: a whole number expected, not a flag`.
- `origin` of a problem is `None` for a setting that is missing.
- `origin` takes a key as a problem writes it: `server.port`, `ports[2].number`.
- `settings` lists every setting in the order of the keys, for a command that shows them. A value is there as it is, so the program leaves its secrets out of what it prints.
- `unknown` lists the settings that `T` does not have. `read` passes them over, and a program can warn:

```
let odd = config.unknown<Settings>(c)
  on bad(p) => return printError("{p}")
for s in odd
  printError("{s.origin}: "
    + "{s.key} is not a setting")
```

## Options

```
pub let defaults: CodecOptions
```

They are core's `CodecOptions`, and hold for every source and for `read`.

- `names` is the rule for the names of fields. With `Kebab`, the field `maxSize` is `max-size` in every file, and `APP_MAX_SIZE` makes the key `max-size`.
- `unknown: RefuseUnknown` makes an unknown setting `bad`.
- `matching: IgnoreCase` is for `read` alone. The keys of two sources are the same only when they are written the same.

```
import std/core.codec { Naming }

let kebab =
  config.defaults with (names: Kebab)
let c =
  config.combineOver(base, sources, kebab)
```

## Items of a list

A part of a key that is a number names an item, from 0.

```
APP_SERVERS__0__NAME=alpha
APP_SERVERS__1__NAME=beta
--set servers.0.port=8080
```

With a list from an earlier source, the item with that number changes, and a number past the end adds one. With no list, the numbers make one in their order. Numbers go up to 9999.

## Hidden settings

```
data App = (key: Hidden)
  derives Codec, Show
```

A `Hidden` field reads as a text and shows as `(hidden)`. `reveal(app.key)` gives the text. `settings` and `unknown` give values as they are, so leave secrets out of what they list.

## Watching a file

```
pub fn watch(p: Path,
    every: Duration = 2.sec,
    format: Option<Format> = None)
    needs Fs, Async,
      Yield<Result<Source, Problem>>

for r in watch(path("app.toml"))
  match r
    Ok(source) => apply(source)
    Err(problem) => warn("{problem}")
```

`watch` gives the file as it is, and again after each change of its text. It looks every `every`. It does not return: leave the loop, or cancel the task.

## In a test

A test gives its own `Env` and `Fs`, or makes a source with `text` or `assignments`.

```
import std/configuration { Format }

let s = config.text(
  "[server]\nport = 1", Toml, "test")
```

## What it does not do

- A name that `@alias` gives is another key. A file with the old name does not win over a default under the new one.
- An item of a list that is written as one text, `a, b`, cannot hold a comma.

## Prelude

`import std/configuration { * }` brings nothing.
