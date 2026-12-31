# terminal

What a terminal can do beyond lines of text: color, links, single keys, the mouse, and the whole screen.

```
import std/terminal
```

A tool prints in color with no more than this:

```
// src/app/main.sndl
import std/terminal
import std/terminal { red, bold }

fn main() =
  terminal.printStyled(
    "error".red.bold + ": no such file")
```

A program takes the terminal over for a block, draws, and reads keys:

```
import std/terminal
import std/terminal { *, draw }

fn main() =
  terminal.open { count() }
    on noTerminal =>
      print("this needs a terminal")

fn count() needs Terminal =
  var n = 0
  loop
    terminal.frame {
      terminal.clear()
      draw("{n}, or q to end")
    }
    let e = readEvent() orelse return
    match e
      Press(Up, _) => n += 1
      Press(Down, _) => n -= 1
      Press(Typed('q'), _) => return
      _ => ()
```

## Where it works

It works on Linux and macOS, and on Windows 10 and later. The calls of the system run in native code only, not on the interpreter.

## Styled text

```
pub opaque data Styled

pub fn red(s: Str): Styled
pub fn bold(s: Str): Styled
pub fn color(s: Str, c: Color): Styled
pub fn behind(s: Str, c: Color): Styled
pub fn underline(s: Str,
    line: Underline = Straight,
    color: Color = Inherit): Styled
pub fn styled(s: Str, style: Style): Styled
pub fn text(t: Styled): Str
pub fn parts(t: Styled)
    : List<(Str, Style)>
```

- The colors are `black`, `red`, `green`, `yellow`, `blue`, `magenta`, `cyan`, `white` and `gray`. The marks are `bold`, `dim`, `italic`, `underline`, `reverse` and `strike`.
- `underline` also takes the kind of line and its color. The kinds are `Straight`, `Double`, `Wavy`, `Dotted` and `Dashed`. Without `TrueColor` each is a straight line in the color of the text, and so in a terminal that does not know the others.
- Each takes a `Str` or a `Styled`, so they follow each other: `"error".red.bold`.
- A `Styled` joins with `+` to another and to a `Str`, on either side.
- A part that has a color keeps it when the whole gets another. Marks add up.
- `styled` takes a whole `Style`. `terminal.plain` is the one that changes nothing, so a style starts from it: `plain with (color: Red, bold: true)`.
- `parts` gives the pieces with their styles, for a program that lays out the text itself.
- Each `+` copies the pieces. A text of thousands of pieces is faster printed in parts, such as one for each line.
- `Show` gives the text alone. So `print(t)` and `"{t}"` have no color, and `printStyled` has.

```
let t = ("a".red + "b").green
// a is red, b is green
let word = "teh".underline(Wavy, Red)
```

```
pub data Color =
  | Inherit
  | Black | Red | Green | Yellow
  | Blue | Magenta | Cyan | White
  | BrightBlack | BrightRed | BrightGreen
  | BrightYellow | BrightBlue
  | BrightMagenta | BrightCyan
  | BrightWhite
  | Palette(index: U8)
  | Rgb(r: U8, g: U8, b: U8)
```

- The first sixteen are the terminal's own: the user's theme says how they look.
- `Rgb` and `Palette` are brought to the nearest color that the terminal has.
- `Inherit` is the color of what is around it.

## Links

```
pub fn link(s: Str, url: Str): Styled
```

```
printStyled("See "
  + "the guide".link("https://a.b/guide"))
```

- `link` takes a `Styled` too. A part that is a link already stays the one it is.
- A terminal without links shows the text alone, and a program cannot ask which it is. A file or a pipe gets the text alone too. So write the address out where the reader needs it.
- A byte of the address that is no visible ASCII is written as `%20`.

## Printing

```
pub fn printStyled(t: Styled)
    needs Console, Env
pub fn printStyledError(t: Styled)
    needs Console, Env
pub fn colorDepth(s: Stream): ColorDepth
    needs Console, Env
pub fn codes(t: Styled,
    depth: ColorDepth): Str
```

- `printStyled` writes the text and a line break, and `printStyledError` does so on the error stream.
- `colorDepth` says how many colors a stream shows:

| Depth | When |
| --- | --- |
| `NoCodes` | A file, a pipe, or `TERM` is `dumb`: the text alone |
| `NoColors` | `NO_COLOR` is set: bold and the other marks |
| `Colors16` | Any other terminal |
| `Colors256` | `TERM` has `256color` |
| `TrueColor` | `COLORTERM` is `truecolor` or `24bit`, `TERM` ends in `-direct` or names a terminal known to have it, such as `xterm-kitty`, or Windows |

- `codes` gives the text with its escape codes, for a program that writes it elsewhere.
- **A text brings no codes of its own.** A control character in it is drawn as `�`, except a tab and a line break. So the name of a file cannot clear the screen. `harmless` does this to a `Str`.

## Progress

```
pub resource codata Progress =
  .set(percent: Int)
  .busy()
  .close()
pub fn progress(): Progress
    needs Console, Env
```

```
use p = terminal.progress()
for i in 0..files.size
  p.set(100 * i / files.size)
  copy(files[i])
```

- The terminal shows it on its tab or in the taskbar. It ends with the scope.
- Windows Terminal, iTerm2, WezTerm, Ghostty and ConEmu have it. Another terminal gets nothing.

## A bell and a notification

```
pub fn printBell() needs Console
pub fn printNotification(message: Str)
    needs Console, Env
```

A program that only prints says that it is done, with no need to take the terminal over:

```
build(files)
terminal.printBell()
terminal.printNotification("built")
```

- The bell is a sound, a flash or a mark on the window, as the user has set it.
- Not every terminal has notifications, and one that has none shows nothing.
- A file and a pipe get neither.

## Marks for a shell

```
pub data Mark =
  | PromptStart
  | CommandStart
  | OutputStart
  | CommandEnd(code: Int)
pub fn mark(m: Mark) needs Console, Env
```

A program that reads commands says where each part starts. The terminal can then jump from command to command, select the output of one, and show which failed.

```
mark(PromptStart)
Console.write("> ")
mark(CommandStart)
let line = readLine() orelse return
mark(OutputStart)
let code = obey(line)
mark(CommandEnd(code))
```

- Windows Terminal, iTerm2, kitty, Ghostty, WezTerm and VS Code know them. Another terminal shows nothing.
- A file and a pipe get nothing.

## Without taking it over

```
pub fn size(): Size | none
    needs Console
pub fn readHidden(prompt: Str,
    evenPiped: Bool = false): Str | end
    needs Console
pub fn columns(s: Str): Int
pub fn fit(s: Str, most: Int): Str
```

- `size` is the window's `rows` and `columns`. It takes `none` when no stream is a terminal.
- `readHidden` reads a line that is not shown, such as a password. When the input is no terminal, it reads a line of the input.
- With `evenPiped` it asks at the terminal itself when the input or the output is a file or a pipe. So `cat notes | seal > notes.sealed` can ask for a password. It takes `end` when there is no terminal, and on Windows when a stream is no console.
- `columns` is the width of a text. A Chinese character and an emoji take two columns, and an accent written apart takes none. It takes a `Styled` too. Terminals differ on some new emoji, and the Windows console counts each part of a joined one by itself.
- `fit` is the longest start of a text that has room in so many columns.

## Taking it over

```
pub fn open<T, ..R>(
    body: {T ..R needs Terminal},
    fullScreen: Bool = true,
    mouse: Bool = false,
    interruptKey: Bool = false,
    exactKeys: Bool = false,
    keyReleases: Bool = false,
    stopKey: Bool = false,
    evenPiped: Bool = false)
    : T ..R
    | noTerminal
    needs Console, Env, Async
```

- Inside the block each key is read at once, and is not shown.
- The block may do anything else a program does, such as read files. Its exits leave through `open`.
- **The terminal is put back at the end of the block,** also on an exit, a bug, Ctrl+C and a terminate signal. The message of a bug is written after that.
- With `fullScreen` the program draws on a screen of its own, and what the shell wrote is there again at the end.
- With `mouse` the events of the mouse come too. The user cannot mark text with it meanwhile.
- **Ctrl+C ends the program,** as everywhere. With `interruptKey` it is a key: `Press(Typed('c'), terminal.ctrl)`.
- **With `exactKeys` each key is told apart** from one that sends the same byte: Ctrl+I from `Tab`, Ctrl+M from `Enter`, and Shift+Enter from `Enter`. kitty, Ghostty, foot, Alacritty, iTerm2 and Windows Terminal 1.25 can do it. Another terminal sends the keys as before.
- Ctrl+C is then a key for the terminal too, so it ends the program at its next `readEvent` and not before.
- **With `keyReleases` a key that is let go is told too,** as a `Release`. It has all that `exactKeys` has. A terminal needs the whole of kitty's way for it. Another sends no `Release`, so a program must not wait for one.
- A `Release` names the key and not the character: after `@` typed with AltGr and Q it is `Typed('q')`. A key held down comes as a `Press` again and again.
- **Ctrl+Z is a key,** `Press(Typed('z'), terminal.ctrl)`. **With `stopKey` it stops the program,** as everywhere, at its next `readEvent`. The terminal is put back first. When the shell lets the program go on, it takes the terminal again, and `readEvent` gives a `Resized`: draw everything then. On Windows it stays a key.
- It takes `noTerminal` when the input or the output is a file or a pipe. The block has not run then.
- **With `evenPiped` it opens the terminal itself in that case,** `/dev/tty`. Keys come from there and the picture goes there, and the streams of the program stay as they are. So a program can choose from the lines of a pipe and print the choice into the next one. It takes `noTerminal` when the program has no terminal at all, and on Windows as without it.

```
terminal.open(mouse: true) { paint() }
  on noTerminal => usage()
```

```
// ls | choose | xargs rm
let one = terminal.open(evenPiped: true) {
  choose(names)
}
  on noTerminal => return 2
print(one)
```

```
pub effect Terminal =
  .emit(text: Str)
  .windowSize(): Size
  .colors(): ColorDepth
  .readEvent(): Event | end
  .askCursor(): Spot | none
  .askBackground(): Color | none
  .pictureForm(): PictureForm
```

- `emit` writes a text with its escape codes as it is. `draw` is the safe way.
- `askCursor` asks the terminal where the cursor is. It takes `none` when no answer comes within a second. Keys that come meanwhile stay for `readEvent`.
- `askBackground` asks for the color behind the text. Not every terminal answers. `isDark` says whether a color is dark, so a program can choose colors that can be read:

```
let dark = isDark(
  askBackground() orelse Black)
let name = if dark then BrightYellow
  else Blue
```

- `pictureForm` says how the terminal takes pictures, as a `PictureForm`: the `PictureWay` and the size of one place in pixels. It asks once.
- `readEvent` waits. Other tasks run meanwhile, and `timeout` ends the wait with nothing lost.

```
let e = timeout(1.sec) { readEvent() }
  on late => return tick()
```

## Drawing

```
pub fn draw(s: Str) needs Terminal
pub fn draw(t: Styled) needs Terminal
pub fn moveTo(row: Int, column: Int)
    needs Terminal
pub fn clear() needs Terminal
pub fn clearRest() needs Terminal
pub fn clearBelow() needs Terminal
pub fn clearHistory() needs Terminal
pub fn scroll(rows: Range<Int>, by: Int)
    needs Terminal
pub fn showCursor() needs Terminal
pub fn hideCursor() needs Terminal
pub fn setCursor(shape: CursorShape,
    blinks: Bool = false) needs Terminal
pub fn setTitle(title: Str)
    needs Terminal
pub fn bell() needs Terminal
pub fn notify(message: Str) needs Terminal
pub fn copyText(text: Str) needs Terminal
pub fn frame<T, ..R>(
    body: {T ..R needs Terminal}): T ..R
    needs Terminal
```

- The first row and the first column are 0.
- `clear` empties the screen and moves the cursor to its first place.
- `clearRest` empties the row from the cursor on, and `clearBelow` the rows below too. The cursor stays.
- `clearHistory` deletes the lines that the user could scroll back to, which are also those of earlier programs. They cannot be brought back, so a program does this only when the user asks for it. Some terminals, such as kitty, empty the screen with them, and others leave it. So call `clear` first, then `clearHistory`, and then draw. A terminal may refuse.
- `scroll` moves the text of some rows up, or down when `by` is below 0, and leaves empty rows. `scroll(1..20, 1)` keeps a title in row 0 and makes room in row 19. The cursor stays.
- The shapes of the cursor are `Block`, `Underscore`, `Bar` and `OwnShape`, which is the user's own. That one is back at the end of `open`.
- `bell` rings, flashes or marks the window, as the user has set it.
- `notify` shows a notification on the desktop, and `copyText` puts a text on the clipboard, also over SSH. Not every terminal does so, some ask the user first, and the program is not told.
- `frame` keeps what its block draws and writes it in one piece, so a picture does not flicker.

## Drawing only what changed

```
pub fn redraw<..R>(last: Screen,
    body: {() ..R needs Terminal})
    : Screen ..R
    needs Terminal
```

`redraw` draws a picture and writes to the terminal only the places that differ from the picture before. That is less to send, which counts over SSH.

```
let size = windowSize()
var last =
  Screen.blank(size.rows, size.columns)
loop
  last = terminal.redraw(last) {
    terminal.clear()
    paint()
  }
  let e = readEvent() orelse break
  obey(e)
```

- It takes the picture that the terminal shows, and gives the new one for the next call. Start with an empty `Screen` when the terminal is clear, as after `open`.
- The block draws on a [`Screen`](#a-screen-in-memory) in memory, which starts as `last`. So it may clear and draw everything, or change a part.
- All of it goes out in one piece, as with `frame`. When nothing differs, nothing is written. When the block leaves by an exit, nothing is written either, and `last` is still right.
- When the window has another size than `last`, everything is written again. The block must draw everything then.
- Draw only through `redraw` between two calls. What is drawn past it is not known.
- A picture comes out as `Blocks`, and `clearHistory` does nothing.

## Pictures

```
pub opaque data Picture
pub fn Picture.rgb(width: Int,
    height: Int, pixels: Bytes): Picture
pub fn Picture.rgba(width: Int,
    height: Int, pixels: Bytes): Picture
pub fn drawPicture(p: Picture, rows: Int,
    columns: Int): Size needs Terminal
```

```
let p = Picture.rgb(64, 64, pixels)
let size = drawPicture(p, 20, 40)
moveTo(size.rows, 0)
```

- `drawPicture` draws with the top left at the cursor, as large as there is room for in so many rows and columns. The picture keeps its shape, and the cursor stays. It gives the rows and columns that were taken.
- It draws in the best way that the terminal has:

| Way | Where |
| --- | --- |
| `Pixels` | kitty, Ghostty and others with kitty's way |
| `Sixels` | Windows Terminal from 1.22 on, xterm when set to it, foot |
| `Blocks` | Anywhere: two pixels in each place, one over the other |

- `clear` takes a picture away. A text that is drawn over one may be hidden by it.
- A picture is its pixels. The package reads no files such as PNG.

## Events

```
pub data Event =
  | Press(key: Key, mods: Mods)
  | Release(key: Key, mods: Mods)
  | Mouse(act: MouseAct, at: Spot,
          mods: Mods)
  | Paste(text: Str)
  | Resized(size: Size)
  | Focused(on: Bool)

pub data MouseAct =
  | Pressed(button: Button)
  | Released(button: Button)
  | Dragged(button: Button)
  | Moved
  | WheelUp | WheelDown

pub data Button =
  | LeftButton | MiddleButton
  | RightButton

pub data Key =
  | Typed(c: Char)
  | Enter | Tab | Backspace | Escape
  | Up | Down | Left | Right
  | Home | End | PageUp | PageDown
  | Insert | Delete
  | Function(n: Int)

pub data Mods =
  (shift: Bool, alt: Bool, ctrl: Bool)
```

- `noMods`, `ctrl`, `alt` and `shift` are the usual `Mods`: `Press(Typed('s'), terminal.ctrl)`.
- Shift with a character is in the character: `Typed('A')`.
- A terminal sends the same byte for some keys. Ctrl+I is `Tab`, and Ctrl+M is `Enter`, unless `open` has `exactKeys`.
- `Release` comes only when `open` has `keyReleases`.
- A paste is one event, so a line break in it is no `Enter`.
- `Resized` comes within a quarter of a second after the window has another size.
- `events(bytes)` reads the events in bytes from elsewhere, such as a recording.

## In a test

`virtual` is a terminal in memory. The test says what the user does, runs the program, and looks at the picture.

```
test "up counts" {
  let v = terminal.virtual(3, 20,
    events: [
      Press(Up, terminal.noMods),
      Press(Typed('q'),
        terminal.noMods)])
  with Terminal = v.provider
  count()
  assert v.screen.lines[0]
    == "1, or q to end"
}
```

```
pub fn virtual(rows: Int = 24,
    columns: Int = 80,
    events: List<Event> = [],
    depth: ColorDepth = TrueColor,
    background: Color = Black)
    : VirtualTerminal
pub fn provider(v: VirtualTerminal)
    : Terminal
pub fn screen(v: VirtualTerminal): Screen
pub fn add(v: VirtualTerminal, e: Event)
```

- After the events the input ends, and `readEvent` takes `end`.
- It takes pictures as `Blocks`, so they are in its picture too.
- A `Resized` in the events gives the screen its new size.

## A screen in memory

A `Screen` is the picture of a terminal, as a value. It reads the text and the escape codes that a program writes.

```
let s = Screen.blank(24, 80)
  .write(output)
assert s.lines[0] == "ready"
assert s.cell(0, 0).style.bold
```

```
pub fn Screen.blank(rows: Int,
    columns: Int): Screen
pub fn write(s: Screen, text: Str): Screen
pub fn lines(s: Screen): List<Str>
pub fn text(s: Screen): Str
pub fn cell(s: Screen, row: Int,
    column: Int): Cell
pub fn cursorAt(s: Screen): Spot
pub fn cursorShown(s: Screen): Bool
pub fn isFullScreen(s: Screen): Bool
pub fn windowTitle(s: Screen): Str
pub fn cursorShape(s: Screen): CursorShape
pub fn bellCount(s: Screen): Int
pub fn notifications(s: Screen): List<Str>
pub fn copied(s: Screen): Str
pub fn screenSize(s: Screen): Size
pub fn resized(s: Screen, rows: Int,
    columns: Int): Screen
```

- The link of a place is in its style: `s.cell(0, 0).style.link`.
- `lines` and `text` leave out the spaces at the end of a row.
- A wide character is in the first of its two places. The second has the text `""`.
- It knows the codes that this package writes, and the usual ones for the cursor, clearing, colors, scrolling and the second screen. It leaves out any other.
- A code may be cut in two between two calls of `write`.
- A line feed also goes to the first column, as a terminal does for a program that prints.

## Prelude

`Terminal`, `Event`, `Key` and `Mods`. Everything else is called with the prefix, or imported by name.
