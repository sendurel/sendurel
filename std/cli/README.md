# cli

The arguments of a command line: flags, options with a value, positional arguments, subcommands, and the help text.

```
import std/cli { * }
```

A program says what it takes, as a value. `parse` reads the arguments against it.

```
import std/cli { * }
import std/os { Env, hostProcess, Process }

// tally [-l] [-w] [-o FILE] FILE...
fn tally(): Command =
  command("tally", "Counts lines and words.")
    .flag("-l --lines", "lines only")
    .flag("-w --words", "words only")
    .option("-o --out", "where to write",
            value: "FILE")
    .positional("file", "a file to count",
                many: true)

fn main() needs Env, Console =
  with Process = hostProcess
  let a = tally().parseOrQuit()
  if a.flag("lines") then print("lines")
  let out = a.value("out") orelse "-"
  for file in a.values("file")
    print("{file} to {out}")
```

## Saying what a program takes

```
pub opaque data Command

pub fn command(name: Str, about: Str = "",
    version: Str = ""): Command
pub fn flag(c: Command, names: Str,
            help: Str, key: Str = "")
    : Command
pub fn option(c: Command, names: Str,
              help: Str,
              value: Str = "VALUE",
              default: Str = "",
              many: Bool = false,
              key: Str = "",
              env: Str = "",
              choices: List<Str> = [])
    : Command
pub fn exclusive(c: Command,
    keys: List<Str>): Command
pub fn positional(c: Command, name: Str,
                  help: Str,
                  required: Bool = true,
                  many: Bool = false)
    : Command
pub fn subcommand(c: Command, sub: Command)
    : Command
```

- A `Command` is a plain value. Each function gives a command with one more part.
- `names` is written as the user types it: a short name, a long name, or both with a space between. `"-o --out"`, `"--out"`, `"-o"`.
- A part is read back by its key only. The key is the long name without the dashes, `"out"`, or the short one where there is no long name, `"o"`. `key` gives it another, and two parts with one key are a `bug`.
- A `flag` takes no value. It may be given several times.
- An `option` takes one value. `value` is the word that stands for it in the help. `default` is what it has when it is not given. With `many: true` it may be given several times. `env` names a variable of the environment that gives the value when no argument does: "A value from the environment" below.
- A `positional` is an argument with no dashes. They are filled in the order they are declared. Only the last one may have `many: true`, and one that is not required comes after those that are.
- A `subcommand` is a command of its own, chosen by its name as the first positional argument. A command has subcommands or positionals, not both.
- `choices` are the only values an option takes. Another value is a mistake, and the completion of a shell offers these.
- `exclusive(c, ["json", "yaml"])` says that no two of these flags or options may be given at once. A value from a variable or a default does not count.
- A name may start with `+`, as old programs have it: `"+x"`, or `"-j +j"`. An option takes its value attached, as `+j4`, or as the next argument. An argument with `+` that names no part is a positional. An option with a short name takes `-j4` in the same way.
- Every command has `-h` and `--help`. With a `version` it has `--version`, which takes the exit `help` with the name and the version.
- A mistake about an option or a command whose name is close to a real one asks "did you mean".
- A command is built by a function, as here. A module value calls no function, so `let tally = command(...)` at the top of a file is a compile error.
- A mistake in the description is a `bug` when the part is added: a name with no dash, the same name twice, a positional after one with `many`.

```
fn git(): Command =
  command("git")
    .flag("-v --verbose", "say more")
    .subcommand(
      command("add", "Adds files.")
        .positional("file", "what to add",
                    many: true))
    .subcommand(
      command("commit", "Records changes.")
        .option("-m --message",
                "the message"))
```

## Reading the arguments

```
pub fn parse(c: Command, args: List<Str>,
             vars: Map<Str, Str> = [:])
    : Parsed
    | usage: Str
    | help: Str
```

- `args` are the arguments without the name of the program, as `args()` of `Env` gives them.
- `vars` are the variables of the environment, as `vars()` of `Env` gives them. Only an option with `env` reads them.
- A mistake of the user takes the exit `usage` with one line that says what is wrong.
- `-h` or `--help` takes the exit `help` with the help text of the command or of the subcommand it stands after. The help of a subcommand names the whole command, as `Usage: git commit [-m VALUE]`.

**How the arguments are read.**

| Written | Read as |
| --- | --- |
| `--lines` | The flag `lines` |
| `-l` | The same, by its short name |
| `-lw` | The flags `l` and `w` |
| `--out report` | The option `out` with a value |
| `--out=report` | The same |
| `-o report`, `-oreport` | The same, by its short name |
| `-lo report` | The flag `l`, then the option `o` |
| `--` | Everything after it is positional |
| `-` | A positional argument |
| Anything else | A positional argument |

- Options and positionals may be mixed in any order.
- A long name is written in full. A shortened one is not guessed.
- An option given twice without `many` keeps the last value.
- An argument that starts with a dash and a digit, such as `-5` or `-.5`, is a positional argument when the command has no short name that is its first character.
- A short option takes its value as `-o value`, `-ovalue` or `-o=value`.

**What takes `usage`.**

- A name the command does not have.
- An option with no value after it, or a flag with `=value`.
- A required positional that is missing, or one too many.
- A subcommand that is missing or not known.

## A value from the environment

An option with `env` takes its value from that variable when no argument gives one.

```
command("push")
  .option("-t --token", "who you are",
          env: "PUSH_TOKEN")
```

- The argument wins over the variable, and the variable over `default`.
- An empty variable counts as not set, since Windows cannot keep an empty one.
- For an option with `many` the variable gives one value, the whole text.
- The help names the variable: `who you are [env: PUSH_TOKEN]`.
- `parseOrQuit` reads the variables by itself. `parse` reads the ones it is given, so a test needs no `Env`.

## What was given

```
pub opaque data Parsed

pub fn flag(p: Parsed, name: Str): Bool
pub fn count(p: Parsed, name: Str): Int
pub fn value(p: Parsed, name: Str): Str
    | none
pub fn values(p: Parsed, name: Str)
    : List<Str>
pub fn subcommand(p: Parsed)
    : (Str, Parsed) | none
```

- `flag` is true when the flag was given. `count` says how many times, as for `-vvv`.
- `value` is the value of an option or of a positional. It takes `none` when it was not given and has neither a variable that is set nor a default.
- `values` is every value of a part with `many`, in the order given. It is empty when none was.
- `subcommand` gives the name of the chosen subcommand and what was given to it. The parts of the outer command stay on the outer `Parsed`.
- A name that the command does not have is a `bug`.
- Every value is text. A number is read by the program, as with `parseInt`.

```
let a = git().parse(["-v", "commit",
                     "-m", "first"])
  orelse return
a.flag("verbose")        // true
let (name, sub) = a.subcommand()
  orelse return
name                     // "commit"
sub.value("message") orelse ""  // "first"
```

## Every part

```
pub data Given =
  (key: Str, written: Str,
   isFlag: Bool, many: Bool,
   count: Int, values: List<Str>)

pub fn everyPart(p: Parsed)
    : List<Given>
```

- It is for code that does not know the parts by name, as `std/configuration`.
- `written` is how the part is written, `--out`, or `FILE` for a positional.
- `count` and `values` are what the command line has. A default is not among them, where `value` and `values` give it.

## The help text

```
pub fn help(c: Command,
    width: NonNegInt = 80): Str
pub fn usageLine(c: Command): Str
```

- The help names the choices and the default of an option. A text on the right that does not fit `width` is broken between words. `parse` takes the width from the variable `COLUMNS` in its `vars`, or 80.
- `usageLine` is one line: the name and what follows it. A positional stands as its name in capitals, with three points when it takes many, and in square brackets when it is not required.
- `help` is the usage line, the description, and one line for each part, in the order they were declared.
- A text of several lines stays in its column. A long line is not wrapped to the width of the terminal.

```
Usage: tally [-l] [-w] [-o FILE] FILE...

Counts lines and words.

Arguments:
  FILE...          a file to count

Options:
  -l, --lines      lines only
  -w, --words      words only
  -o, --out FILE   where to write
  -h, --help       show this help
```

## A program's main

```
pub fn parseOrQuit(c: Command): Parsed
    needs Env, Console, Process
```

- It reads the arguments of the program with `args()`, and the variables that the options name with `env()`.
- On `usage` it writes the line and the usage line to the error output and quits with the code 2.
- On `help` it writes the help text to the output and quits with the code 0.

```
$ tally --wrong
tally: unknown option --wrong
Usage: tally [-l] [-w] [-o FILE] FILE...
```

A program that wants other codes or texts calls `parse` and handles the two exits itself.

## Completion in a shell

```
pub fn completion(c: Command, shell: Shell)
    : Str

pub data Shell =
  | Bash | Zsh | Fish | PowerShell

pub fn Shell.named(name: Str): Shell
    | none
```

`completion` gives the text of a script. With it the shell completes the subcommands and the options of the program when the user presses Tab. A program prints it, often under a subcommand `completion`:

```
import std/cli
import std/cli { Command, Shell }

fn script(c: Command, name: Str): Str
    | unknown =
  let shell = Shell.named(name)
    orelse exit unknown
  cli.completion(c, shell)
```

The user loads it at the start of the shell:

```
# bash, in ~/.bashrc
eval "$(tally completion bash)"

# zsh, in ~/.zshrc, after compinit
source <(tally completion zsh)

# fish, in ~/.config/fish/config.fish
tally completion fish | source

# PowerShell, in $PROFILE
tally completion powershell |
  Out-String | Invoke-Expression
```

- The name of the command is the one the user types, as `tally`.
- The value of an option and a positional are completed as the name of a file.
- zsh, fish and PowerShell show the help of each part beside it.
- The script holds what the command takes, and runs no program. A new version of the program needs a new script.
- `Shell.named` reads `bash`, `zsh`, `fish`, and `powershell` or `pwsh`.
- The scripts work with bash from 3.2 on, which is the bash of macOS.
- Windows PowerShell 5.1 offers nothing after a lone `-` or `--`. With one more letter it does, as after `--o`.

## A record that says what a program takes

The typed form: a record whose fields carry `@flag`, `@option` or `@positional`, with `derives Args`.

```
import std/cli
import std/cli {
  Args, flag, option, positional,
}
import std/os { Env, hostProcess, Process }

data Options = (
  @flag("-l --lines", "lines only")
  lines: Bool,
  @option("-o --out", "where to write",
          value: "FILE")
  out: Option<Str>,
  @positional("a file to count",
              many: true)
  files: List<Str>,
) derives Args

fn main() needs Env, Console =
  with Process = hostProcess
  let o = cli.parseOrQuit<Options>(
    "Counts lines and words.")
  for file in o.files
    print(file)
```

```
pub annotation flag(names: Str,
                    help: Str = "")
  on field
pub annotation option(names: Str,
                      help: Str = "",
                      value: Str = "VALUE",
                      default: Str = "",
                      many: Bool = false,
                      env: Str = "")
  on field
pub annotation positional(
    help: Str = "",
    required: Bool = true,
    many: Bool = false)
  on field
pub annotation subcommand()
  on field
pub annotation command(about: Str = "",
                       name: Str = "")
  on case

pub fn commandOf<T>(name: Str,
                    about: Str = "")
    : Command
    needs Args<T>
pub fn parse<T>(args: List<Str>,
                name: Str = "",
                vars: Map<Str, Str> = [:]): T
    | usage: Str
    | help: Str
    needs Args<T>
pub fn help<T>(name: Str,
               about: Str = ""): Str
    needs Args<T>
pub fn parseOrQuit<T>(about: Str = ""): T
    needs Env, Console, Process, Args<T>
```

- The record becomes a `Command`, and what was given is read into the fields. The key of each part is the name of its field, so a positional has the name of its field, and `p.flag("onlyLines")` reads the field `onlyLines` of a `Command` from `commandOf`.
- A field is read by its type: `Bool` for a flag, `Str`, `Int`, `Option` of one of them, `Shell`, and `List<Str>` for `many`.
- Write `about` in a call of `parseOrQuit<T>`. With no argument the call finds the `parseOrQuit` of a `Command`, and is a compile error.
- A value that does not fit the type leaves by `usage`. The message names the variable when the value is from one: `count takes a whole number, not two (from COPIES)`.
- `derives Args` gives the codata `Args<T>`, which adds the parts of `T` to a command and reads a `T` from what was given. `Arg<T>` reads one field by its type.

**Subcommands** are the cases of a type that derives `Args`. The fields of a case are what the subcommand takes, and `@subcommand` marks the field that holds the chosen one.

```
import std/cli { Args }
import std/cli {
  command, flag, option, positional,
  subcommand,
}

data Action =
  | @command("Adds files.")
    Add(@positional("what to add",
                    many: true)
        files: List<Str>)
  | @command("Records changes.")
    Commit(@option("-m --message")
           message: Str)
  derives Args

data Git = (
  @flag("-v --verbose", "say more")
  verbose: Bool,
  @subcommand
  action: Action,
) derives Args

fn run(git: Git): Str =
  match git.action
    Add(files) => "{files.size} files"
    Commit(message) => "saved: {message}"
```

- The word of a case is its name in small letters, with a dash before each later capital: `dry-run` for `DryRun`. `name` of `@command` gives it another.
- `about` of `@command` is the line of the help. A case without the annotation is a subcommand with no such line.
- A field of a case may be marked `@subcommand` too, for a second level.
- A program with nothing but subcommands reads the type with cases itself: `cli.parseOrQuit<Action>("Keeps versions.")`.
- A record has one field with `@subcommand` and then no `@positional`.

## Prelude

`import std/cli { * }` brings these names:

```
command  Command  Parsed
```

The rest is called with a dot on a command or on what `parse` gives. `Shell` is not among them, so a program that writes a completion script imports it by name: `import std/cli { Shell }`.
