# core.console

Lines of text in and out: the effect `Console`, `print` and `printError`, and `debugPrint` for hunting a fault.

```
fn main() =
  print("Name?")
  let name = readLine() orelse return
  print("Hello, {name}")
```

## print

```
pub fn print<T>(x: T)
    needs Console, Show<T>
pub fn printError<T>(x: T)
    needs Console, Show<T>
```

- `print` writes the plain form of the value and a line feed, in one `write`. A text is written as it is, with no quotes.
- `printError` does the same on the error stream.

## debugPrint

```
@discardable
pub fn debugPrint<T>(x: T,
    at: Site = callSite()): T
    needs Show<T>
```

- `debugPrint` writes the file and the line of the call, then the value in its literal form, to the error stream, and gives the value back.
- It needs no `Console`, so it works deep in a chain of calls and in a public function. It writes past any provider of `Console`.
- A release build writes nothing. A `debugPrint` on a line of its own is left out of it, with its argument.
- On a line of its own the argument may only look: it changes no variable, needs no effect, takes no resource over, and no exit leaves it.
- Every use is a warning, so none stays in finished code. The setting `warn.debugPrint = false` of the tool turns it off.

```
debugPrint(state)
// src/app.sndl:12: State(n: 3)
let next = debugPrint(advance(state))
```

The rule is in the reference, Bugs and assertions.

## Console

```
pub effect Console =
  .write(text: Str)
  .writeError(text: Str)
  .readLine(): Str | end
```

- `write` adds no line break.
- A line break is a line feed on every platform. The provider turns it into what the system wants.
- `readLine` gives the line without its break, and accepts a carriage return before the line feed. It takes the exit `end` when the input has no more lines.
- `readLine` does not say whether the last line ended with a break. A tool that must keep its input as it is reads the raw stream of `os`.
- Text is UTF-8 on every platform. The provider converts where the system wants something else. There is no encoding setting.

A console app is given a provider of `Console`. A test puts its own in its place.

```
with Console = recorder
greet()
```

## When the output is written

- On a terminal, the default provider writes each line as it ends.
- Into a pipe or a file, it writes in blocks.
- What waits is written before the console is read, and when the program ends.
- `printError` writes at once.
- A program that is killed loses what waits.

## What is elsewhere

- The raw streams as a `Reader` and a `Writer`, and `isTerminal`, are in `os`.
- Color, the cursor, single key presses and raw mode are in the package `std/terminal`.
- An interrupt from the keyboard cancels the main task. Cancellation has the rule.
