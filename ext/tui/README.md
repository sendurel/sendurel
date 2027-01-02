# tui

Programs that fill the terminal: buttons, fields, lists and dialogs, for the keyboard and the mouse. It is built on [`std/terminal`](../../std/terminal/README.md).

```
# package.toml
[dependencies]
"ext/tui" = { version = "0.1",
  allow = ["Fs", "Async", "Console",
           "Env"] }
```

`Fs` is there for the widget that picks a file.

```
// src/app/main.sndl
import ext/tui
import ext/tui { button, row, text }

fn main() =
  counter() on noTerminal =>
    print("this needs a terminal")

fn counter() | noTerminal =
  var n = 0
  tui.run {
    text("Count: {n}")
    row {
      if button("+1") then n += 1
      if button("Quit") then return
    }
  }
```

```
Count: 2
[ +1 ] [ Quit ]
```

- **The block says what is shown.** It runs again after each thing that the user does.
- **`button` is true once** when it was clicked. Enter and the space bar do the same while it has the focus.
- **The state is the program's own variables.** There is no model type and no message type.
- **`return` ends it.** It leaves the function, as in every block, and the terminal is put back.

Larger programs are in `examples/`: `tasks.sndl` has a list, dialogs and a task, `notes.sndl` the editor, the tree and the charts, `questions.sndl` the prompts, `chat.sndl` a conversation, `readme.sndl` shows Markdown files, `fractal.sndl` a picture, and `files.sndl` is a file manager with two panels.

## Running

```
pub fn run<..R>(
    body: {() ..R needs Ui},
    mouse: Bool = true,
    every: Duration = 1.hours,
    wake: Waker = waker())
    : () ..R
    | noTerminal
    needs Console, Env, Async
```

- It takes `noTerminal` when the input or the output is a file or a pipe. The block has not run then.
- **The mouse is on.** The user cannot mark text with it meanwhile. With `mouse: false` they can, and no widget can be clicked.
- `show` is the same on a terminal that is there: inside `terminal.open`, and in a test.
- **The block runs often,** and twice after most keys. Work in it is done again each time, unless it is behind an `if` such as `if button(..)`. So a file is read before `run`.
- A part of a picture is a function that `needs Ui`:

```
fn nameField(name: !Str) needs Ui =
  row {
    text("Name")
    input(!name)
  }
```

## Widgets

```
if button("Save") then save(file)
input(!name, width: 30, hint: "yours")
checkbox("Express", !express)
choices(["small", "large"], !size)
```

- A widget that changes something takes the variable with `!`.
- `button(label, enabled: false)` is dim and cannot be pressed.
- **`input`** is a field of one line. It is true once for each Enter in it. With `hidden` a dot stands for each character.
- **`choices`** is a list, of which `chosen` is a number from 0. It is true once for each Enter in it, and never when the list is empty. A list that does not fit scrolls.

| Key in a field | Does |
| --- | --- |
| Arrows, Home, End | Move the cursor |
| Ctrl and an arrow | Moves it by a word |
| Shift with a cursor key | Marks text. The mouse does too |
| Ctrl+A | Marks all |
| Ctrl+X, Alt+C, Ctrl+V | Cuts, copies, puts back |
| Ctrl+Z, Ctrl+Y | Undoes, does again |
| Ctrl+W | Deletes the word before it |
| Ctrl+U, Ctrl+K | Delete all before it, all after it |

The cursor moves by what a reader sees as one character, so an emoji with a skin tone is one.

```
table(files, [
  Column("Name", .name),
  Column("Size", f => "{f.size}",
    right: true),
], !at, grow: true)
tabs(["Files", "Log"], !page)
progress(done, width: 30)
spinner("loading")
keyHelp([("q", "quit"), ("/", "search")])
```

- **`table`** is used as `choices` is. A column is as wide as its longest text, or has a `width`, or takes the room that is left with `grow`. `look` gives the colors of a row. The titles stay when the rows scroll.
- **`sortable`** makes a column that sorts the rows: a click on its title sorts them up, then down, then not at all. The keys `>` and `<` go through the same ways, forwards and back.

```
sortable("Size", f => "{f.size}", .size,
  right: true)
```

- The third argument is what is compared, so sizes are sorted as numbers. The program's list stays as it is, and `at` is a place in that list.
- **`tabs`** only changes the number. What is on a page is an `if` or a `match` below it.
- **`progress`** takes a number from 0 to 100.
- **`spinner`** has the picture made again ten times a second, for as long as it is shown.
- **`keyHelp`** is a line that says which keys do what. It reads none.

## The editor

```
pub fn editor(value: !Str,
    width: Int = 0, height: Int = 0,
    grow: Bool = height == 0,
    numbers: Bool = false,
    wrap: Bool = false,
    syntax: Option<Syntax> = None)
    : Bool needs Ui
```

A field of many lines. It is true when it changed the text. With `wrap` a long line goes on in the next row, and without it the text moves sideways.

| Key | Does |
| --- | --- |
| Shift with a cursor key | Marks text. The mouse does too |
| Ctrl+A | Marks all |
| Ctrl+X, Alt+C | Cuts, copies, also to the clipboard |
| Ctrl+V | Puts back what was cut or copied here |
| Ctrl+Z, Ctrl+Y | Undoes, does again |
| Ctrl+Home, Ctrl+End | Go to the start and the end |
| Ctrl+F | Finds a text |
| Ctrl+R | Puts another text in its place |

- Ctrl+C ends the program, as everywhere, so copying is Alt+C.
- What the terminal pastes comes in as one step.
- The line ends of the text stay as they are, also those of Windows, and new lines get the same.
- While it finds, Enter and Down go to the next place, Up to the one before, and Escape ends it there with the place marked. Capitals of A to Z are found as small letters.
- **Ctrl+R replaces.** It shows a second field below, for the new text, and each Ctrl+R after that changes between the two. Enter in the second one replaces the place that is marked and goes to the next. Alt+A replaces all, and one Ctrl+Z takes that back.
- A text of 100,000 lines can be edited: a key takes some tens of milliseconds.
- **`syntax` gives colors to code.** `syntaxFor` knows some languages by the end of a file name, and gives `None` for the others.

```
editor(!t, syntax: syntaxFor("main.py"))
```

- It knows Sendurel, C, C++, C#, Java, JavaScript, TypeScript, Python, Rust, Go, shell scripts, JSON, TOML and YAML. For another one the program makes a `Syntax` of its own, with its words, its comments and its quotes.
- The colors tell words, texts, numbers and comments apart. They do not know what a name means.

## The tree

```
var at: List<Str> = []
if tree(folders, !at, name: .name,
    children: .inside, grow: true) then
  show(at)
```

- The nodes are of the program's own type. `name` and `children` say how to read one.
- What is chosen is a list of names, from the root to the node. Nodes in one place need different names.
- Right opens a node, and Left closes it. Enter, the space bar and a click do both. `open: 1` has the first level open at the start.
- It is true for Enter on a node with nothing in it.
- **`children` runs for each node that is seen, for each picture.** So it reads what is in memory, and not a disk.

## Charts

```
bars([("Mon", 3.0), ("Tue", 5.5)])
plot(temperatures, height: 8)
sparkline(load, width: 20)
```

- `bars` has a bar for each value, `plot` a line, and `sparkline` one row of small bars.
- `bars` start at 0. `plot` and `sparkline` go from the least value to the largest.
- They only show. A click on one does nothing.

## Markdown

```
scroll(grow: true) { markdown(readme) }
```

- `markdown` shows headings, lists, quotes, tables, links and code, with colors for the code of a language that `syntaxFor` knows.
- `fromMarkdown` gives the same as a `Styled`, for `say` and `log`.

## Pictures

```
picture(photo, width: 40)
```

- It takes a `Picture` of [`std/terminal`](../../std/terminal/README.md), and keeps its shape in the room that it gets.
- A terminal that can draw pictures shows its pixels. Another one shows two pixels in each place.
- While a dialog or a window is over it, or a part of it is scrolled away, it is shown in the coarse way in every terminal.
- [`ext/image`](../image/README.md) reads files such as PNG and JPEG.

## Your own widget

`widget` says what the user did, and `paint` draws.

```
fn stars(n: !Int) needs Ui =
  let w = widget()
  match w.event
    Some(Press(Left, _)) =>
      n = (n - 1).larger(0)
      handled()
    Some(Press(Right, _)) =>
      n = (n + 1).smaller(5)
      handled()
    _ => ()
  let line = "★".repeat(n)
  w.paint(_ => [line.styled(plain)],
    width: 5)
```

- `handled` says that the event was used, so that nothing else gets it.
- `event` has the keys while the widget has the focus, and the mouse on it, counted from its top left. `click` is where it was clicked.
- `paint` takes a function from the size to the lines. So a widget with `grow` draws for the room that it gets.
- `widget(focus: false)` is for the mouse alone, such as a bar of keys. `drags: true` also gives the mouse while its button is held.

## Long texts

`log` shows the last of many texts, for a log or a conversation. Only the rows that are seen are made.

```
log(messages, grow: true)
```

New texts are seen as they come. While the user reads back, what they read does not move.

## Fields of a record

`input`, `checkbox` and `choices` also take a cell and a key path. They read and write that field.

```
let order = Shared(Order("", false, 0))
tui.run {
  input(order, .name)
  checkbox(order, .express, "Express")
  choices(order, .size, sizes)
  if button("Send") then
    return send(order.value)
}
```

## Layout

```
row(grow: true) {
  pane("Files", width: 30) { files() }
  pane("Text", grow: true) { text(t) }
}
```

- `column` and `row` put parts below or beside each other. `pane` has a frame and a title.
- Each part gets the room that it needs, or the `width` and `height` that it is given.
- **What has `grow` shares the room that is left,** in equal parts. `space()` is empty room that grows.
- A long line of a `text` goes on in the next row. A `text` takes a `Styled` too, for colors.
- `scroll` shows a part of what is too high. The wheel, Page Up and Page Down move it, and so does the focus.

## Keys and the focus

- Tab and Shift+Tab move the focus, and so do the arrows where the widget has no use for them. A click gives the focus.
- **`key` is a shortcut.** It is true once when the key was pressed, wherever the focus is. A field that has the focus gets its characters first, so a `q` can be typed in a name.

```
if key(Typed('q')) then return
if key(Typed('s'), terminal.ctrl) then
  save(file)
```

- **A widget is known by its number** in the picture. When rows come and go above it, the focus would move to its neighbor. `named` gives the widgets in its block a name instead:

```
for t in tasks
  named(t.id) {
    checkbox(t.name, !t.done)
  }
```

- `focus("search")` gives the focus to the first widget in `named("search")`.

## Dialogs

A dialog is a call that waits for its answer.

```
if button("Delete") then
  if confirm("Delete {name}?") then
    delete(file)
```

- `tell(title, message)` shows a message until it is closed.
- `dialog(title) { }` has a block of your own, which ends with `return` in a function of its own.
- Escape is no in `confirm`, and closes `tell`.
- The picture below stands still meanwhile.
- It can be moved, as a window can.

### Picking a file

```
let file = tui.pickFile("Open", here,
    p => p.name.endsWith(".md"))
  on canceled => return
```

- `pickFolder` picks a folder. `pickTarget` picks where to write a file, with a field for its name, and asks before it gives a file that is there. The name can also be a whole path, and the name of a folder goes into it.
- Each is a dialog that waits, and takes `canceled`. They need `Fs`.

## Windows

A `window` is above the picture for as long as the block calls it, and the picture stays alive below.

```
if copying then
  window("Copying") {
    progress(done.value)
    if button("Stop") then copying = false
  }
```

- Keys and clicks go to the window alone, and with more than one, to the last.
- When it closes, the focus is where it was.
- A window whose title changes needs an `id`: `window(title, id: "editor")`.
- **The user can move it,** with the mouse on its upper edge, or with Alt and the arrows.
- **The user can change its size,** by dragging its lower right corner, or with Alt, Shift and the arrows. A widget that grows fills the new room.
- **With `modal: false` the user can go back to the picture** while it is open. A click changes to a window or the picture, and so does F6.

| Need | Use |
| --- | --- |
| An answer before the code goes on | `confirm`, `dialog` |
| Something that is seen while work goes on | `window` |

## Larger programs

State that one function uses is a variable. When a task, a second window or a test without a screen needs it too, put it in a model: a record of `Shared` parts, with a function for each action. The view then binds the model and calls it.

```
// a variable
input(!name)
if button("Save") then save(name)

// a model
input(m.fields, .name)
if button("Save") then m.save()
```

- Both can be in one picture.
- The model does not know the screen, so a test needs none.
- **A model that has to ask the user** takes an effect of the program's own. The view gives a provider that answers with a dialog, and a test one that answers from a list. `examples/files.sndl` has one.
- `hasFocus("left")` says whether the user is in the widgets of `named("left")`.

## Themes

A theme has the colors of a whole program. Call `theme` first in the block.

```
tui.run {
  theme(blueTheme)
  pane("Files", grow: true) { files() }
}
```

- `blueTheme` is a ready one. A theme of your own names what is to be different:

```
let mine = Theme(
  title: plain with (color: Green),
  chosen: plain with (behind: Cyan))
```

- `base` is for the whole picture. The others are for a part, such as `frame`, `button`, `field`, `focus` and `chosen`, and for the colors of code.
- A color that the program gives itself wins over the theme.
- `currentTheme()` gives the theme to a widget of your own.
- Without `theme`, a program has the colors of the user's terminal.

## Without the whole screen

```
tui.run(fullScreen: false) {
  if input(!line) then
    say("> {line}")
    line = ""
}
```

- The picture is as high as it needs, below what was printed, and is taken away at the end.
- **`say` prints above it.** What was said stays in the terminal, and scrolls away as usual.
- There is no mouse, so the user can mark text and scroll back.

## Work in the background

A task does slow work, so that the picture stays alive. It puts what it has in a `Shared`, and says so with `wake`.

```
let done = Shared(0)
let changed = tui.waker()
scope s
  s.spawn { load(done, changed) }
  tui.run(wake: changed) {
    text("Loaded {done.value} %")
    if button("Stop") then return
  }
```

- `return` leaves the scope too, and that ends the task.
- `every: 1.sec` runs the block again after that time without a task, as for a clock.

## Prompts

For a tool that asks a few things, and prints as usual. A prompt is drawn where the cursor is, and leaves the question with its answer.

```
let name = tui.ask("Name?")
let i = tui.choose("Size?", sizes)
let more = tui.chooseMany("With?", extras)
if tui.askYesNo("Order it?") then order()
```

```
Name? Ann
Size? medium
With? milk, ice
Order it? yes
```

- In `choose`, typing leaves only the items that have what was typed.
- `askHidden` is for a password, which is not left on the screen.
- `choose` gives a number, and `chooseMany` a list of them.
- Each takes `noTerminal` when there is no terminal, and `canceled` when the user presses Escape or the input ends.
- They take no mouse, so the user can mark text and scroll as usual.

## In a test

`user` is a user in memory, who finds a button by its label.

```
test "it counts" {
  let u = tui.user(
    [Click("+1"), Hit(Enter)])
  with Terminal = u.provider()
  counter()
  assert u.sees("Count: 2")
}
```

```
pub data Step =
  | Click(label: Str)
  | Write(text: Str)
  | Hit(key: Key, mods: Mods = noMods)
  | Pause(time: Duration)
  | Send(event: Event)
```

- Here `counter` uses `tui.show`, which draws on the terminal that is there.
- After the steps the input ends, and `show` with it. The last picture stays.
- `lines` gives the rows of the screen, and `screen` the screen with its colors.
- A `Click` on what is not there is a bug whose message has the screen.

## Where it works

It works where `std/terminal` does. It has been run on Linux x64 and Windows x64, and on Linux arm64 under an emulator. macOS was not tried.
