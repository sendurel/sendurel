# os

The process and what surrounds it: arguments, the environment, other programs, and the standard streams.

```
import std/os { Env, Process }
```

```
// src/app/main.sndl
import std/os
import std/os { Env, Process }

fn main() =
  with Process = os.hostProcess
  let file = args().first orelse
    printError("usage: {programName()} FILE")
    quit(2)
  build(file)
```

Files and paths are in `fs`.

The examples below take the names of a type from an import, as `Low` comes with `Priority` and `Hangup` with `Signal`:

```
import std/os
import std/os { *, Priority, RunLimits }
import std/os { Signal, Stream }
```

## Env

```
pub effect Env =
  .args(): List<Str>
  .programName(): Str
  .programFile(): Path | io: IoError
  .processId(): Int
  .env(name: Str): Str | none
  .vars(): Map<Str, Str>
```

- `args` gives the arguments without the name of the program.
- `programName` gives the name the program was started under, as it was written there: `pn`, `./pn` or a whole path. A bare name need not be on the `PATH`, since a shell of Windows starts a program from the current folder too. So `run(programName())` does not always start the program again, and the file that `programFile` gives does.
- `programFile` gives the file the program was read from, as an absolute path, so a program finds what lies beside it. On Linux and macOS links are followed. On Windows a program that was started through a link may get the path of the link.
- The answer is of no use for a check of safety: the file may be moved or replaced while the program runs. On Linux a file that is gone, or that a new version has replaced, still gives its old path.
- `programFile` takes `io` where the system does not say, as on a Linux with no `/proc`.
- `processId` gives the number of the process. It is what `id` of a `Child` gives to the program that started this one.
- The interpreter has neither `programFile` nor `processId`: a program has no file and no process of its own there. A call ends the program with a message.
- `env` gives one variable, and takes `none` when it is not set.
- `vars` gives every variable.
- The operations are called by their bare names: `env("HOME")`. The full form is `Env.env("HOME")`.
- Every app is given a provider of `Env`. A test puts its own in its place.

```
let port = env("PORT") orelse "8080"
```

```
with Fs = fs.hostFs
let at = programFile()
  on io(_) => fail("where am I?")
let dir = fs.parent(at) orelse at
let page = fs.readText(dir.join("help.txt"))
  orelse "no help"
```

## The copied files

```
pub fn filesDir(package: Str = ""): Path
    | io: IoError needs Env
```

- `filesDir()` gives the folder of the files that the build copied for the program, as `files` under `[app]` of its manifest says: the folder of the program's own file.
- With the name of a library it gives the folder of that library's files, where the app put them. A library names itself: `filesDir("acme/fonts")`.
- It takes `io` where `programFile` does, and `NotFound` for a library whose files the program does not have: it has none to copy, or the app leaves them out.
- In an app bundle of macOS the folder is `Contents/Resources`, beside `Contents/MacOS` with the program.
- Nothing says that the folder or a file in it is there. Reading one is `Fs`'s.
- On the interpreter a call ends the program with a message, as one of `programFile` does.

```
with Fs = fs.hostFs
let dir = filesDir()
  on io(_) => fail("where am I?")
let level = fs.readText(
  dir.join("levels", "1.txt"))
  orelse "no level"
```

[Packages](../../docs/toolchain/03-packages.md), "Files beside the program", has the rules of the key.

## The PATH

```
pub fn pathDirs(): List<Path> needs Env
pub fn findProgram(program: Str): Path | none
    needs Env, Fs
```

- `pathDirs` gives the directories of the variable `PATH`, in their order. An empty part is left out. The list is empty when `PATH` is not set.
- `findProgram` finds the file that `run` would start: a name in the directories of the `PATH`, and a path as it is. It takes `none` when there is no such file.
- On Linux and macOS a file counts when somebody may run it. A directory never counts.
- On Windows the directory of the system comes first, and a name with no `.` stands for one that ends in `.exe`.
- Both read `Env`, so a test gives them a `PATH` of its own, and files of its own with `memoryFs`.
- `run` looks for the program again. A program that wants the file it found passes that path to `run`.

```
with Fs = fs.hostFs
let git = os.findProgram("git")
    orelse fail("git is not installed")
print("git is {git}")
```

## Host

Facts about the machine, and the limits the program runs under.

```
pub effect Host =
  .hostName(): Str
  .userName(): Str
  .homeDir(): Path | none
  .userGroups(): List<Str>
  .findUser(user: Str): User | none
  .findGroup(group: Str): Group | none
  .cpuCount(): Int
  .parallelism(): Int
  .memoryTotal(): Int
  .limits(): Limits
  .timeZoneName(): Str | none
  .localeName(): Str | none

pub data Limits =
  (cpu: Option<Float>,
   memory: Option<Int>,
   tasks: Option<Int>)

pub data User =
  (name: Str, id: Str, home: Option<Path>,
   groups: Option<List<Str>>)

pub data Group = (name: Str, id: Str)
```

- `hostName` gives the name of the machine on its network.
- `userName` gives the user the program runs as. On Linux it is the name in `/etc/passwd`. Where the system has no name for the user, as in many containers, it is the user's number as a text.
- `homeDir` gives the home directory of that user: the variable `HOME`, or `USERPROFILE` on Windows. When it is not set or is empty, it is what the system has for the user. It takes `none` when there is neither. The directory may not exist.
- `userGroups` gives the groups whose rights the program has, each once. A group with no name is given by its number. On Windows a name has its domain before it, as `BUILTIN\Users`, and Windows may have it in its own language. `BUILTIN\Administrators` is in the list only when the program runs as administrator.
- `findUser` looks up a user, and `findGroup` a group, by name, or by number where nobody has that name. They take `none` when there is no such one. `id` is the number as text, `1000` on Linux and macOS and an identifier such as `S-1-5-18` on Windows, so it is what `setOwner` of `std/fs` takes. Linux reads `/etc/passwd` and `/etc/group`, and does not find a user that only a directory service has.
- `home` of a `User` is what the system has, with no look at a variable. `groups` is the names of the groups of the user. On Windows it is `None` for every user but the one the program runs as. There a name has its domain before it, and `SYSTEM` counts as a group.
- `cpuCount` gives the logical processors of the machine.
- `parallelism` is the number to size a pool with. `threadPool()` with no number takes the same, except under a job of Windows, whose limit it does not read, and 255 at most. It is the smallest of three: the processors of the machine, those this process may run on, and the limit of its container rounded up. A limit of 1.5 processors gives 2. It is at least 1.
- `memoryTotal` gives the memory of the machine in bytes. A limit of a container does not change it.
- `limits` gives what a container of Linux or a job of Windows sets, each `None` when there is no limit. `cpu` is a count of processors, such as 1.5. `memory` is in bytes. `tasks` is the most processes and threads; a job of Windows counts processes only. On macOS all three are `None`.
- `timeZoneName` gives the time zone of the machine by the system's own name. On Linux and macOS that is an IANA name, such as `Europe/Budapest`: of the variable `TZ` when it is set, else of `/etc/localtime`, else on Linux of `/etc/timezone`. A `TZ` with a rule, such as `CET-1CEST`, is given as it is. An empty `TZ` is `UTC`, and so is a Linux with no `/etc/localtime`. On Windows it is the English name that Windows uses, such as `Central Europe Standard Time`, and `TZ` is not read. The name is not looked up anywhere. It takes `none` when the system has no name.
- `localeName` gives the language and country of the user as the system writes them. On Linux and macOS it is the first of the variables `LC_ALL`, `LC_MESSAGES` and `LANG` that is set and not empty, as it stands: `hu_HU.UTF-8`, or `C`. On Windows it is a name such as `hu-HU`, from the settings of the user, and the variables are not read. It takes `none` when there is no name, as in a program that macOS starts with no terminal.
- Each call asks the system again, since a limit can change while a program runs. A program that wants one answer keeps it in a `let`.
- Every app is given a provider of `Host`. A test puts its own in its place, so code that sizes a pool is tested for 1 and for 64 processors on any machine.
- Under the interpreter `parallelism` is 1, since one thread runs the program there, and `limits` is not built. `homeDir` without its variable, `userGroups`, `findUser` and `findGroup` work there on Linux only. `memoryTotal` works there on Linux only. Code that runs at compile time cannot ask the machine.

```
let n = parallelism()
print("{hostName()}: {n} workers")
```

```
let u = findUser("www-data")
  orelse bug("no such user")
fs.setOwner(site, u.id)
```

```
match limits().memory
  Some(n) => print("at most {n} bytes")
  None => print("no limit")
```

## Process

```
pub effect Process =
  .run(program: Str, ..args: Str,
       input: Bytes = b"",
       errors: Stdio = Piped,
       dir: Path = path("."),
       env: Map<Str, Str> = [:],
       unset: List<Str> = [],
       limits: RunLimits = RunLimits(),
       priority: Priority = Normal): Output
      | io: IoError
  .runAttached(program: Str, ..args: Str,
               dir: Path = path("."),
               env: Map<Str, Str> = [:],
               unset: List<Str> = [],
               limits: RunLimits = RunLimits(),
               priority: Priority = Normal): Int
      | io: IoError
  .start(program: Str, ..args: Str,
         dir: Path = path("."),
         env: Map<Str, Str> = [:],
         unset: List<Str> = [],
         input: Stdio = Piped,
         output: Stdio = Piped,
         errors: Stdio = Inherited,
         ownGroup: Bool = false,
         limits: RunLimits = RunLimits(),
         priority: Priority = Normal): Child
      | io: IoError
  .startInTerminal(program: Str,
         ..args: Str,
         rows: Int = 24,
         columns: Int = 80,
         dir: Path = path("."),
         env: Map<Str, Str> = [:],
         unset: List<Str> = [],
         limits: RunLimits = RunLimits(),
         priority: Priority = Normal): Child
      | io: IoError
  .signals(which: List<Signal>): Signals
  .quit(code: Int): Never

pub data Output =
  (code: Int, out: Bytes, err: Bytes,
   endedBy: Option<Int> = None)

pub let hostProcess: Process
```

- `run` starts a program, gives it `input` on its standard input, waits for it to end, and gives its exit code and everything it wrote.
- The input may be of any size: it is given while the output is read. A program that ends without reading all of it is no failure.
- `program` is a name or a path. A name is looked up in the directories of the `PATH`. Windows looks first in the directory of the system. The working directory and the directory of this program are not looked in, unless the `PATH` names them, so nobody can put their own `git.exe` in the way there. A program that comes with a helper beside it names the helper by its path.
- Each argument is passed as it is. No shell reads them.
- On Windows a `.bat` or a `.cmd` file is run by `cmd.exe`, which would read some arguments as commands. Each argument is quoted for it. One with a `"`, a `%` or a line end cannot be made safe: it takes `io` with `Invalid`.
- A program or an argument with a zero byte is `io` with `Invalid`.
- The arguments are a rest parameter: `run("as", "-o", obj, asm)`, or `run("as", ..flags)` for a list. `input` follows it, so it is passed by name: `run("cat", input: data)`.
- A program that ends with a code other than zero is no failure of `run`. The exit `io` means it could not be started: `NotFound` when there is no such program.
- `errors: SameAsOutput` puts both outputs in `out`, in the order the program wrote them, and `err` is empty. `errors` may also be `Inherited`, where they go to this program's own error stream, or `Ignored`.
- **A program that a signal ended** has the code 128 and the number of the signal, as in a shell. A program may also exit with such a code by itself. `endedBy` tells them apart: it has the number of the signal, 9 for one that was killed, and is `None` for a program that exited. On Windows it is always `None`. `runAttached` gives the code alone.
- `runAttached` starts a program on this program's own standard streams: it reads this program's input and writes where this program writes, as it runs. It waits for the program to end and gives its exit code. Output this program has buffered is written first. The rest is as for `run`.
- `dir` is the directory the program starts in. This program stays where it is. A directory that is not there takes `io`.
- `env` has variables that are set for the program, on top of those of this program. This program's own do not change. On Windows a name in small letters stands for the one in capital letters. A name that is empty or has a `=` takes `io` with `Invalid`.
- `unset` names variables of this program that the other one does not get. A name that is not set is no failure. `env` comes after it, so a name in both is set. With `unset: vars().keys.toList` the program gets only what `env` has.
- The program is looked for from here: on the `PATH` of this program, and a path that is not absolute starts from this program's directory, whatever `dir` and `env` say.
- `limits` is what the program may use, and `priority` its place among the others. See "Limits and priority" below.
- `start` starts a program that runs beside this one. See "A program beside this one" below.
- `signals` opens a list of signals to read. See "Signals" below.
- A file that this program has open is not open in a program that it starts.
- `startInTerminal` starts a program in a terminal that this one makes. See "A program in a terminal" below.
- The interpreter runs programs without `errors`, `dir`, `env`, `unset`, `limits` and `priority` only, and has no `start`, no `startInTerminal` and no `signals`. `endedBy` of an `Output` is always `None` there.
- `quit` ends this program with the code. Cleanup of the scopes that are open runs first.
- A `quit` in a cleanup gives the code from then on. The rest of that cleanup does not run, and the cleanups that are left do.
- A bug in a cleanup that runs because of `quit`, Ctrl+C or a terminate signal does not change the code. Its message goes to the error stream, and the cleanups that are left run. A `supervise` in the cleanup takes the bugs of its own block. This rule is not final.
- `main` is not given `Process`. It installs `os.hostProcess` with `with`.

```
let r = run("as", "-o", obj, asm)
    orelse fail("as did not start")
if r.code != 0 then
  printError(r.err.decodeLossy)
  quit(1)
```

```
let r = run("git", "status",
    dir: path("../site"),
    env: ["LC_ALL": "C"])
    orelse fail("git did not start")
```

```
let r = run("make", "all",
    errors: SameAsOutput,
    unset: ["MAKEFLAGS"])
    orelse fail("make did not start")
if r.endedBy is Some(n) then
  printError("make: signal {n}")
```

```
let code = runAttached("make", "all")
    orelse fail("make did not start")
```

## Limits and priority

```
pub data RunLimits =
  (memory: Int = 0, cpu: Duration = 0.sec,
   files: Int = 0)

pub data Priority =
  | Idle | Low | Normal | High
```

A program that is started may be held to a limit. This program has no way to limit itself.

```
let r = run("convert", photo, "out.png",
    limits: RunLimits(memory: 1 << 30,
      cpu: 10.sec),
    priority: Low)
    orelse fail("convert did not start")
```

- A field that is 0 or left out sets no limit. One below zero takes `io` with `Invalid`.
- `memory` is in bytes. The program gets no more than that and ends as it does when a machine is full. On Linux it counts all the addresses the program has taken, so give more than it uses. With too little to begin, the program ends with a code of failure, or `run` takes `io`. Windows shows no message on the screen for a program that has a limit of `memory` or `cpu`, since it would wait for a person to close it.
- `cpu` is the time of the processor, rounded up to a second on Linux and macOS. A program that waits uses none. When it is used up the program ends, with the code 152 on Linux and macOS and another one than 0 on Windows. Windows looks at the time only now and then, so a program may run some seconds past its limit there. To limit the time on the clock, put `timeout` around a `start`.
- `files` is how many files and pipes the program may have open.
- A program that the program starts has the same limits, for itself. The limits are not a sum over all of them.
- A limit that this program has itself stays when it is lower.
- macOS holds no program to `memory`, and Windows none to `files`. The field does nothing there, with no failure, so do not rely on it to run a program you do not trust.
- `Normal` is the priority of this program. `Low` gives way to others, and `Idle` runs when no other program wants the processor. `High` comes before others: on Linux and macOS only an administrator may ask for it, and anybody else takes `io` with `Denied`.

## A program beside this one

```
pub data Stdio =
  | Piped | Inherited | Ignored
  | SameAsOutput
  | OutputOf(child: Int)

pub resource codata Child =
  .id(): Int
  .input(): Writer
  .closeInput()
  .output(): Reader
  .errors(): Reader
  .wait(): Int
  .endedBy(): Int | none
  .stop()
  .kill()
  .resize(rows: Int, columns: Int)
  .close()
```

- `start` takes what `run` takes, and gives a `Child` as soon as the program runs. It is a resource, so `use` holds it.
- `input`, `output` and `errors` say where each stream of the program leads. `Piped` is a pipe to this program. `Inherited` is this program's own stream. `Ignored` is nowhere: an input that is empty, and an output that is lost.
- `errors: SameAsOutput` sends the errors where the output goes, as `2>&1` does in a shell. `child.output()` then reads both, in the order the program wrote them. It is a `bug` for `input` or `output`.
- `input: OutputOf(a.id())` gives the program what the child `a` writes. See "A pipe between two children" below. It is a `bug` for `output` or `errors`.
- `child.input()` writes to the program, and `closeInput` ends its input. `child.output()` and `child.errors()` read what it writes. Each is a `bug` when the stream is not `Piped`.
- Read a stream that is `Piped`. A pipe holds little, 64 KB as a rule, and a program that writes more waits until somebody reads.
- Other tasks run while one reads, writes or waits.
- Writing to a program that has ended, or reads no more, is `io`. After the end of the block the writer and the readers take `io` with `Closed`.
- `wait` waits until the program has ended, and gives its exit code. A cancel or a `timeout` ends the wait.
- `stop` asks the program to end, with the terminate signal, and `kill` ends it at once. Neither waits. Both do nothing when it has ended. On Windows both end it at once.
- The code of a program that a signal ended is 128 and the signal: 143 after `stop`, 137 after `kill`. `endedBy` gives the number of that signal. It takes `none` while the program runs, when the program exited by itself, and always on Windows.
- At the end of the block the input ends. A program that still runs is stopped, and killed when it runs 5 seconds later. The block waits for that. Programs that the child has started itself are not stopped, unless it has a group of its own.
- When this program is killed from outside, no block ends, and a program that it started goes on.
- `id` is the number of the process.

```
use server = start("server", "--port", "80")
    orelse fail("the server did not start")
var from = server.output()
let first = from.read(100) orelse b""
print("it says {first.decodeLossy}")
server.stop()
print("it ended with {server.wait()}")
```

## A group of its own

`stop` reaches the child alone. When the child is a shell, what the shell started goes on. With `ownGroup` the child is the first of a group, and every program that it starts is in the group too:

```
use c = start("sh", "-c", line,
    ownGroup: true)
    orelse fail("no shell")
let code = c.wait()
```

- `stop`, `kill` and the end of the block are then for the whole group. They reach what is left of it also when the child itself has ended.
- **Ctrl+C at the terminal does not go to such a group.** It cancels this program, whose block ends and stops the group. So do a terminate signal and a `timeout`.
- The group stands in the background of the terminal. A program in it that reads this program's own input from the terminal is stopped by the system. Give it `input: Ignored` or a pipe.
- A program that makes a group for itself, as a daemon does, leaves this one.
- On Windows the group is a job, and `stop` ends all of it at once.

## A pipe between two children

`OutputOf` leads the output of one child into the next, as `|` does in a shell. The bytes do not pass through this program:

```
use a = start("git", "log",
    input: Ignored)
    orelse fail("no git")
use b = start("wc", "-l",
    input: OutputOf(a.id()))
    orelse fail("no wc")
var from = b.output()
let n = from.read(100) orelse b""
```

- It takes the `id` of a child that is open and whose output is `Piped`. Anything else is a `bug`.
- The output of `a` then belongs to `b`. `a.output()` is a `bug`, and a reader from before takes `io` with `Closed`.
- When `b` ends first, `a` is told at its next write, as in a shell. On Linux and macOS most programs end by the signal 13 then.
- When `b` cannot be started, `a` keeps its output.

## A program in a terminal

Some programs write other things, or nothing at all, when their output is a pipe. `startInTerminal` makes a terminal and starts the program in it:

```
use c = startInTerminal("top",
    rows: 30, columns: 100)
    orelse fail("top did not start")
var keys = c.input()
keys.write(b"q") orelse ()
var shown = c.output()
let some = shown.read(4096) orelse b""
```

- The three streams of the program are the terminal. `output` reads all that it writes, with its escape codes, and `errors` is a `bug`. `Screen` of `std/terminal` makes a picture of it.
- `input` types: the terminal shows what is written there, and `b"\x03"` is Ctrl+C. A line ends with `b"\n"` or `b"\r"`.
- `closeInput` types Ctrl+D, which ends the input of a program that reads lines.
- `resize` gives the terminal another size, and the program is told. It is a `bug` for a child with no terminal, and so is a size outside 1 to 65535.
- The program has a group of its own, as with `ownGroup`.
- What kind of terminal it is stands in the variable `TERM`, which is this program's unless `env` sets it.
- It is not built for Windows: there it takes `io` with `Invalid`.

## Signals

```
pub data Signal =
  | Interrupt | Terminate | Hangup | Quit
  | User1 | User2 | Resize

pub resource codata Signals =
  .next(): Signal
  .close()
```

With nothing done, Ctrl+C and a terminate signal cancel the main task, as the page on cancellation says, and the system decides about the others. A list takes signals out of that:

```
use s = signals([Hangup, Terminate])
loop
  match s.next()
    Hangup => readSettings()
    _ => break
```

- `signals` opens a list, and `next` waits for the next signal of it, in the order they came. Other tasks run meanwhile. A cancel or a `timeout` ends the wait.
- Signals that come at the same moment may be in any order, and two of one kind may count as one: the system does not keep them apart.
- While the list is open, its signals do nothing by themselves. With `Interrupt` in it, Ctrl+C cancels nothing, also the second time. A program that then hangs is ended by another signal.
- At the end of the block each signal does again what it did before. One that nobody has read is dropped.
- A signal has one list at a time. To open a second one with it is a `bug`, and so is a list with no signals.
- A program that is started has none of this. It gets Ctrl+C from the terminal itself.

| Signal | Linux and macOS | Windows |
| --- | --- | --- |
| `Interrupt` | Ctrl+C, `SIGINT` | Ctrl+C |
| `Terminate` | `SIGTERM` | The user logs off, or the system stops |
| `Hangup` | `SIGHUP`: the terminal is closed, or a server is asked to read its settings again | The console is closed |
| `Quit` | `SIGQUIT`, which Ctrl and a backslash send | Ctrl+Break |
| `User1`, `User2` | `SIGUSR1`, `SIGUSR2` | Never |
| `Resize` | `SIGWINCH`: the terminal has another size | Never |

On Windows the system ends the program soon after `Hangup` and `Terminate`, about 5 seconds as a rule, whatever the program does.

## The standard streams

`print` and `readLine` of core work in lines of text. These give the raw streams, for piping bytes.

```
pub data Stream = | In | Out | Error

pub fn reader(s: Stream): Reader
    needs Console
pub fn writer(s: Stream): Writer
    needs Console
pub fn isTerminal(s: Stream): Bool
    needs Console
```

- `reader(In)` reads standard input. `writer(Out)` and `writer(Error)` write the two outputs.
- **`writer(Out)` keeps what it is given,** together with what `print` wrote, up to 64 KB, or up to the end of a line on a terminal. So a full disk or a closed output may be told, as `io`, at a later `write` or at `flush`. It is told once, also when it was a `print` that failed. A program that must know that its output has arrived ends with `flush`. A failure that no `write` or `flush` told ends the program with a message and code 1, as `docs/toolchain/03-packages.md` says under "The entry point".
- `reader` of an output and `writer` of `In` are a `bug`.
- `isTerminal` is false when the stream is a file or a pipe. A tool uses it to decide on color and on prompts.

```
import std/io { copy }

let n = os.reader(In).copy(&os.writer(Out))
```

## A library loaded as the program runs

```
pub opaque data Library

pub fn Library.open(name: Str): Library
    | notFound: Str needs Fs
pub fn find(lib: Library, name: Str)
    : Ptr<U8>
```

A binding whose library may be missing, as one for a graphics driver, loads it by name:

```
extern "C" late "vulkan"
  @symbol("vkEnumerateInstanceVersion")
  fn vulkanVersion(v: !U32): CInt

let lib = unsafe Library.open(
    "libvulkan.so.1")
  on notFound(why) => return print(why)
let missing = unsafe bindLate("vulkan",
  name => lib.find(name))
```

- `Library.open` needs `unsafe`, since a library runs code of its own as it is loaded. `notFound` has the message of the system.
- `find` gives the address of a function or of a variable by its name in C, or a null pointer. [FFI and unsafe code](../../docs/spec/31-ffi-and-unsafe.md) has what to do with it.
- **A library is never unloaded.** So an address from it stays good, and a `Library` has no `close`.
- The name of the file differs by system, as `libz.so.1`, `libz.1.dylib` and `zlib1.dll`. The program picks it with `build.target.os`.
- **A bare name is never looked for in the current folder.** Linux looks in the folders of its loader. On macOS it is the run path of the program, `/usr/local/lib` and `/usr/lib`. On Windows it is the folder of the program and that of the system, and not the `PATH`.
- A name with a `/`, or a `\` on Windows, is a path. On Windows a whole path is written with `\`.
- **A static program with musl loads no library,** and `Library.open` always takes `notFound` there. Build for `linux-x64-glibc` or `linux-arm64-glibc`.

## Limits

- `run` keeps all that a program writes in memory. For much output, or for output that is wanted as it comes, use `start`.
- Linux finds users and groups in its two files only, not in a directory service.
- This program cannot limit itself, change its own directory or its own variables, or become another program.

## Prelude

`import std/os { * }` brings these names:

```
Env  Host  Process
```
