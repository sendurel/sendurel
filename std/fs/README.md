# fs

Files, directories and paths. The effect `Fs` is the file system, and a program reaches files only through it.

```
import std/fs { Fs, Path }
```

`main` is not given `Fs`. It installs one with `with`.

```
// src/app/main.sndl
import std/fs { Fs }

fn main() =
  with Fs = fs.hostFs
  let text = fs.readText(path("in.txt"))
      orelse return
  print(text.lines.size)
```

A program that wants less wraps the provider, and a test puts one in memory in its place.

```
with Fs = fs.hostFs
with Fs = fs.readOnly(path("data"))

test "counts the lines" {
  with Fs = fs.memoryFs(
    [path("in.txt"): b"a\nb\n"])
  assert countLines() == 2
}
```

## Path

```
pub opaque data Path = Path(Str)

pub fn path(text: Str): Path
pub fn join(a: Path, ..parts: Str): Path
pub fn parent(p: Path): Path | none
pub fn name(p: Path): Str
pub fn extension(p: Path): Str | none
pub fn stem(p: Path): Str
pub fn withExtension(p: Path, ext: Str)
    : Path
pub fn normalize(p: Path): Path
pub fn relativeTo(p: Path, base: Path)
    : Path | none
pub fn isAbsolute(p: Path): Bool
```

- A path is written with `/` on every platform. The provider turns it into what the system wants.
- A drive is written `C:/a`. On Windows `path` also accepts `\` in its text, as the user types it, and keeps it as `/`.
- `path` drops a `/` at the end and joins repeated ones: `path("a//b/")` is `a/b`. It keeps `.` and `..` as they are written. On Windows two at the start stay two, since `//server/share` names a share of a server.
- `path` of an empty text is a `bug`.
- `join` adds the parts, one after the other: `dir.join("src", "main.sndl")`. A list goes in with a spread, `dir.join(..names)`. A part that is absolute or empty is a `bug`. With no part it gives `dir`.
- `parent` takes the exit `none` for the root `/` and for a bare name such as `a.txt`. A loop that walks up ends by itself.
- `name` is the last part. The root has the name `""`.
- `extension` is what follows the last `.` of the name, and takes `none` when there is none. A name that only starts with a dot, such as `.hidden`, has none.
- `stem` is the name without that extension and its dot. `withExtension` gives the path another one, adds one where there is none, and takes it off for `""`. The extension is written without a dot. A dot before it is a `bug`, and so is a path that has no name, as `/` or `..`.
- `normalize` takes out each `.`, and each `..` with the part before it. `relativeTo` gives the way from a directory to a path, with `..` where it leads up, and `.` for the same path. It takes `none` when no way is known, as from `a` to `/b`. Both look at the text only. After a part that is a link, `..` leads elsewhere on the disk, and `resolve` tells where.
- `isAbsolute` is true for a path that starts with `/`, or with a drive such as `C:/`.
- `Path` has `Eq`, `Ord` and `Show`. It is shown as its text.

```
let out = path("out").join("a.s")
out.name          // "a.s"
out.extension     // "s"
out.parent        // out
out.withExtension("o")   // out/a.o
out.relativeTo(path("src"))
                  // ../out/a.s, or none
```

## Fs

```
pub effect Fs =
  .open(path: Path): File | io: IoError
  .create(path: Path,
          mode: Mode = Mode.fromBits(0o644))
      : File | io: IoError
  .createNew(path: Path,
             mode: Mode = Mode.fromBits(0o644))
      : File | io: IoError
  .append(path: Path,
          mode: Mode = Mode.fromBits(0o644))
      : File | io: IoError
  .modify(path: Path): File
      | io: IoError
  .exists(path: Path): Bool
  .info(path: Path): FileInfo
      | io: IoError
  .list(dir: Path): List<Path>
      | io: IoError
  .makeDir(dir: Path,
           mode: Mode = Mode.fromBits(0o755))
      | io: IoError
  .remove(path: Path) | io: IoError
  .rename(from: Path, to: Path)
      | io: IoError
  .workDir(): Path
  .tempRoot(): Path
  .createTemp(prefix: Str, suffix: Str)
      : (Path, File) | io: IoError
  .makeTempDir(prefix: Str): Path
      | io: IoError
  .resolve(path: Path): Path
      | io: IoError
  .mode(path: Path): Mode | io: IoError
  .setMode(path: Path, m: Mode)
      | io: IoError
  .owner(path: Path): Owner
      | io: IoError
  .setOwner(path: Path, user: Str = "",
            group: Str = "")
      | io: IoError
  .makeLink(target: Path, at: Path)
      | io: IoError
  .makeHardLink(file: Path, at: Path)
      | io: IoError
  .readLink(path: Path): Path
      | io: IoError
  .linkInfo(path: Path): FileInfo
      | io: IoError
  .setModified(path: Path, time: Instant)
      | io: IoError
  .syncDir(dir: Path) | io: IoError
```

The operations are called by their bare names once `Fs` is imported: `exists(p)`. The full form is `Fs.exists(p)`.

- `open` opens a file for reading. `create` makes it, or empties it, for writing. `append` opens it for writing at its end, and makes it when it is missing.
- `createNew` makes a file that is not there yet, and takes `io` with `Exists` when anything is at the path, a link that leads to nothing too. The question and the making are one step, so of two programs only one gets the file: it serves for a lock file, and for never writing over a file.
- `modify` opens a file that is there, to read and write it at offsets. It is neither emptied nor made: a missing file is `io` with `NotFound`.
- `create`, `createNew` and `append` take `io` with `NotFound` when the directory is missing.
- `create`, `append` and `makeDir` take `io` with `Exists` when something of the other kind is at the path: a directory where a file is wanted, or a file where a directory is.
- On Linux and macOS, with a file above in the path, as in `notes.txt/x`, `makeDir`, `remove` and `rename` take `io` with `Exists`. Each other operation takes it with the system's own `Other`.
- `exists` is true for a file and for a directory.
- `list` gives the paths of the entries, each joined to `dir` as given, in sorted order. A result can be opened as it is, and the order is the same on every machine.
- `makeDir` makes the directory and those above it. One that is there already is no failure.
- `remove` removes a file or an empty directory. A directory that is not empty takes `io` with `Exists`.
- `rename` moves a file or a directory. It replaces a file that is at `to`.
- `workDir` is the directory that a path that is not absolute starts from.
- `tempRoot` is the system's directory for files that need not last. On Linux and macOS it is `TMPDIR`, or `/tmp` when that is not set or empty.
- `createTemp` makes a file in `tempRoot` under a name nobody else has, in one step, and gives its path and the file open for writing. The name is the prefix, a part the provider picks, and the suffix. The file is for its owner only. `makeTempDir` makes a directory the same way.
- `resolve` gives the real path: absolute, with every link followed and no `.` or `..`. The last part may be missing, as the name of a file to make; a missing directory is `io` with `NotFound`. A link that points at nothing is `io` with `Denied`.
- `mode` tells who may read, write and run a path, and `setMode` changes it. Both follow a link. See "Modes" below.
- `owner` tells whose a path is, and `setOwner` gives it to another user or group. Both follow a link. See "Owners" below.
- `makeLink` makes a link at `at` that leads to `target`. The target is kept as written: one that is not absolute is read from the directory of the link. The target need not be there. Something at `at` already is `io` with `Exists`.
- `makeHardLink` gives the file at `file` a second name, `at`. Both names are equal: a change through one is seen through the other, and the file stays until the last name is removed. A link at `file` is followed. Both names must be on one disk, and a disk with no such names (FAT) refuses. A directory is `io`, and something at `at` already is `io` with `Exists`. No right is needed for it on Windows.
- `readLink` gives the target of a link as it was written. A path that is no link is `io`.
- `linkInfo` describes the path itself: for a link its `kind` is `Link`, where `info` describes what the link leads to. For any other path the two agree. The `size` of a link is not the same on every system: the length of its target on Linux and macOS, and 0 on Windows.
- Every other operation follows a link, but `remove` and `rename`, which act on the link itself. `removeAll` removes a link and never what it leads to. `exists` is false for a link that leads to nothing.
- On Windows a program needs the right to make links, which a user has in developer mode or as an administrator. Without it `makeLink` is `io` with `Denied`.
- A path with a zero byte is `io` with `Invalid`, since the system would end it there and take another file. `exists` is false for it.
- A separator in the `prefix` or the `suffix` of a temporary entry is `io` with `Invalid`.
- Neither `createTemp` nor `makeTempDir` removes anything: the file or the directory stays until somebody removes it. So another process may pick it up. The resources below remove it at the end of a scope.

## File

```
pub resource codata File =
  .reader(): Reader
  .writer(): Writer
  .readAt(offset: NonNegInt, max: NonNegInt)
      : Bytes | io: IoError
  .writeAt(offset: NonNegInt, data: Bytes)
      | io: IoError
  .size(): Int | io: IoError
  .setSize(size: NonNegInt) | io: IoError
  .sync() | io: IoError
  .lock(shared: Bool = false) | io: IoError
  .tryLock(shared: Bool = false): Bool
      | io: IoError
  .unlock()
  .close()

pub data FileInfo =
  (kind: FileKind, size: Int,
   modified: Instant)

pub data FileKind =
  | Regular | Directory | Link | Special
```

- A `File` is a resource: it is bound with `use`, and closed on every way out.
- `reader()` and `writer()` give the `Reader` and the `Writer` of `io` over the file. A file from `open` has no writer and one from `create` no reader: asking is a `bug`.
- A reader or a writer may outlive its file. Once the file is closed, each use of it takes `io` with `Closed`.
- A file that is open for reading sees what is written to it later: a read after the end gives the new bytes. Files from `append` add at the end of the file as it is at that moment, so two of them on one path both keep what they wrote.
- An open file stays the same file when its path is removed, renamed or given to another one. `memoryFs` does the same.
- A write may be kept back. `flush` of the writer and `close` push it out.
- `close` takes no exit, so a write that fails there is lost. A careful program calls `flush` first.
- `readAt(offset, max)` reads up to `max` bytes from `offset`, and fewer at the end. It moves nothing, so the reader and another `readAt` are not disturbed. A negative `offset` or `max` is a `bug`.
- `writeAt(offset, data)` writes all of `data` at `offset`. It moves no reader and no writer, and what a writer holds back is not counted: `flush` first. Past the end of the file it leaves zeros between. A negative `offset` is a `bug`.
- `writeAt` is for a file that was made, or opened with `modify`. On a file from `open` or from `append` it is a `bug`: a file that appends writes at its end only.
- A file from `modify` is read and written at offsets only. Its `reader()` and `writer()` are a `bug`.
- `size()` is the size of the file in bytes.
- `setSize(size)` cuts the file to `size` bytes, or lengthens it with zeros. It moves no reader and no writer: a writer that stood past the new end leaves zeros before what it writes next. It is for the same files as `writeAt`, and a `bug` on the others. A negative `size` is a `bug`.
- `sync()` and `Fs.syncDir(dir)` have what was written stay through a power cut: see "Through a power cut".
- `size` of a `FileInfo` is in bytes. `info` follows a link and describes what it points to.
- `setModified(path, time)` sets the time of the last change, which `info` gives as `modified`. It follows a link, and sets the time of a directory too. The disk keeps as much of the nanoseconds as it can. The time of the last read is left as it is, and has no operation.

```
fn save(p: Path, data: Bytes)
    | io: IoError =
  use f = create(p)
  let w = f.writer()
  w.write(data)
  w.flush()
```

```
fn stamp(p: Path, at: Int, mark: Bytes)
    | io: IoError =
  use f = modify(p)
  f.writeAt(at, mark)
```

## Through a power cut

`flush` gives bytes to the system, which writes them to the disk when it sees fit. Two calls have it write them now.

```
use f = fs.create(path("log.new"))
f.writer().write(data)
f.sync()
fs.rename(path("log.new"), path("log"))
fs.syncDir(path("."))
```

- `f.sync()` returns when the system says that the file's bytes and size are on the disk. A buffered writer over the file is flushed first.
- `syncDir(dir)` does the same for the names in a directory: what was made, renamed or removed in it. A new file needs both. A rename from one directory to another needs both directories.
- The calls are `fsync`, `F_FULLFSYNC` on macOS (`fsync` where the file system has no such call) and `FlushFileBuffers` on Windows.
- `sync` is for a file that is written. On one from `open` it is a `bug`.
- A disk that says it has written what it has not can lose it all the same.

A test tries a power cut on a disk in memory, of the module `std/fs.testing`:

```
import std/fs.testing { testDisk }

let disk = testDisk([:])
with Fs = disk.fs()
save()
disk.powerCut()
assert load() == wanted
```

The module has these:

```
pub fn testDisk(files: Map<Path, Bytes>)
    : Disk
pub codata Disk =
  .fs(): Fs
  .powerCut()
```

- `fs` is the file system on the disk, as `memoryFs` has it. The files given at the start are synced.
- After `powerCut` a file has what its last `sync` wrote, or nothing. A name that was made, renamed or removed since the last `syncDir` of its directory is as it was before. Modes, owners and times stay with a name that stays.
- A file that was open before the cut no longer reaches the disk, and no lock is held.
- This is the least a disk may keep. A real one often keeps more, and a program that is right here does not count on that.

## Whole trees

```
pub fn copyTree(from: Path, to: Path)
    | io: IoError needs Fs
pub fn move(from: Path, to: Path)
    | io: IoError needs Fs
```

- `copyTree` copies a file, a link or a directory with all it holds, with the modes. A link stays a link. A special file is `Invalid`, and so is a `to` that is `from` or lies inside it, also when a link, `..` or another spelling leads there. Nothing is written then.
- `move` is a `rename` on one disk. To another disk it copies and then removes the source.

## Watching a directory

```
pub data Change =
  | Added(Path)
  | Changed(Path)
  | Removed(Path)

pub fn watch(dir: Path,
    every: Duration = 2.sec)
    | io: IoError
    needs Fs, Async, Yield<Change>

for c in watch(path("src"))
  rebuild(c)
```

`watch` looks at the tree every `every` and gives what differs: the kind, the size and the time of each path. It does not ask the system to tell it, so a change that is undone between two looks is not seen. It does not return.

## Locks

```
use f = modify(path("counter"))
f.lock()
let n = f.readAt(0, 8)
f.writeAt(0, next(n))
f.unlock()
```

A lock of the system is taken on an open file, and holds between open files: of one program or of several.

- `lock()` waits until it has the lock. While it waits the other tasks run, and a cancel ends the wait.
- `tryLock()` does not wait. It gives `true` when it has the lock.
- With `shared: true` many files hold the lock at once. Without it one holds it alone, and no sharer beside it.
- `unlock()` gives the lock back, and so does `close`. The system gives it back too when the program ends, however it ends.
- A file holds one lock at most. Asking again while it holds one is a `bug`: `unlock` first. Between the two another file may take it.
- Any file takes a lock, also one from `open`.
- On Linux and macOS the lock holds among the programs that ask for it: a program that does not ask reads and writes the file all the same. On Windows the system also refuses the reads and writes of other open files while one holds the lock alone, and every write while it is shared, also of the file that holds it; they take `io` with `Other`.
- `memoryFs` keeps locks between its open files. It does not wait: `lock` of a file whose lock is held takes `io` with `Other`.

The two kinds are apart by their names and by what they are asked of. A lock of the system is asked of a `File`: `f.lock()`. A lock file is made at a `Path`: `lockFile(p)`. The older name of it, `lock(p)`, is obsolete: a call of it is reported with a warning that names `lockFile`.

## Lock files

```
pub resource codata LockFile =
  .path(): Path
  .close() needs Fs

use l = lockFile(path("work.lock"))
  on taken => return
  on io(e) => exit io(e)
```

`lockFile(p)` makes the file with `createNew`, so only one of two programs gets it, and `close` removes it. The system knows nothing of such a lock. A program that is killed leaves the file behind, which a lock of the system never does. A lock file works on every disk, also on one shared over a network, where a lock of the system may not.

## Temporary files

A resource over `createTemp` and `makeTempDir`: it removes what it made at the end of its scope.

```
pub resource codata TempFile =
  .path(): Path
  .reopen(): File | io: IoError
      needs Fs
  .writer(): Writer
  .keep(): Path
  .moveTo(to: Path) | io: IoError
      needs Fs
  .close() needs Fs

pub resource codata TempDir =
  .path(): Path
  .keep(): Path
  .close() needs Fs

pub fn tempFile(prefix: Str = "tmp",
                suffix: Str = "")
    : TempFile | io: IoError needs Fs
pub fn tempDir(prefix: Str = "tmp")
    : TempDir | io: IoError needs Fs
```

- An operation that reaches the file system writes `needs Fs` and uses the `Fs` where it runs. The resource keeps no provider.
- `close` removes the file, or the directory with everything in it. A failure to remove is not reported, since `close` has no exit.
- `keep()` gives the path, and `close` then removes nothing. A program decides late that the file stays for another process.
- `moveTo(to)` moves the file to a lasting place, and `close` then removes nothing. Write a temporary file, then move it, and the file at `to` is written whole or not at all.
- `moveTo` is a `rename`, which does not cross disks. Where `tempRoot` is on another disk than `to`, it takes `io`, and the temporary file is removed at close.
- `reopen()` reads back what was written. It flushes the writer and opens the file again, so it takes `io` when either fails. It gives the file open for reading, which the caller binds with `use`.
- The host makes them under `tempRoot()`, named with the prefix, eight random letters and digits, and the suffix, for the owner only.
- The system may still remove what is in `tempRoot` on its own schedule.

```
use dir = fs.tempDir("build")
let obj = dir.path.join("main.o")
fs.writeBytes(obj, code)
link(obj, out)
// the directory goes here, on every way out
```

## Whole files

Plain functions over the operations. Each needs `Fs`.

```
pub fn readBytes(path: Path): Bytes
    | io: IoError
    needs Fs
pub fn readText(path: Path): Str
    | io: IoError
    | bad: ParseError
    needs Fs
pub fn writeBytes(path: Path, data: Bytes)
    | io: IoError
    needs Fs
pub fn writeText(path: Path, text: Str)
    | io: IoError
    needs Fs
pub fn copy(from: Path, to: Path)
    | io: IoError
    needs Fs
pub fn removeAll(path: Path)
    | io: IoError
    needs Fs
```

- `readText` takes `bad` when the file is not UTF-8.
- `writeBytes` and `writeText` replace the file, and flush before they return.
- `copy` copies one file and replaces a file at `to`.
- `removeAll` removes a file, or a directory with everything in it. A path that is not there is no failure.

```
let src = fs.readText(file) orelse return
fs.writeText(out, compile(src))
```

## Walking a tree

```
pub fn walk<..R>(dir: Path,
    into: Path -> Bool ..R = _ => true)
    : () ..R
    | io: IoError
    needs Fs, Yield<(Path, FileInfo)>
```

```
for (p, info) in fs.walk(path("src"),
    d => d.name != "out")
  if info.kind is Regular then
    print("{p} {info.size}")
on io(e) => return report(e)
```

- `walk` gives everything under a directory: a directory before what it holds, and the entries of one in sorted order. The directory it starts in is not given.
- A directory for which `into` is false is given and not entered.
- A link is given as a link, as `linkInfo` tells it, and never entered. So a walk ends.
- A directory that cannot be listed ends the walk with `io`. An entry that is gone before its turn is passed over.
- Paths that fit a pattern, and a walk that leaves out what git ignores, are in `ext/glob`.

## Modes

```
pub data Access =
  (read: Bool, write: Bool, run: Bool)

pub data Mode =
  (owner: Access, group: Access,
   others: Access)

pub fn bits(m: Mode): Int
pub fn Mode.fromBits(n: NonNegInt): Mode
pub fn runnable(m: Mode): Mode
```

- A `Mode` is data: it reads by name, updates with `with`, compares with `==` and prints with `show`.
- `m.bits` is the nine permission bits as one number, and `Mode.fromBits(0o640)` is the mode of such bits. Bits above the ninth are dropped; a negative number is a `bug`.
- `m.runnable` adds `run` wherever `read` is, as `chmod +x` does.
- The special bits (set user, set group, sticky) are not in a `Mode`. `setMode` keeps them as they are.
- On Windows `mode` gives the same `Access` to all three classes: `read` is true, `write` is false when the read-only attribute is set, and `run` is true for a directory and false for a file. `setMode` reads only `owner.write` and sets or clears the attribute. It ignores the rest, with no failure. A program that sets a key to owner only is not protected on Windows.
- `copy` gives the new file the mode of the old one. `rename` keeps the mode.
- `create`, `createNew`, `append` and `makeDir` take the mode of what they make as a second argument, so a file is never there with another mode, not for a moment. Left out, it is `0o644` for a file and `0o755` for a directory. The system's mask of the program takes bits away from it, as from every file a program makes. Something that is there already keeps its mode.
- `makeDir` gives the mode to the directory it was asked for. The directories it makes above that one get `0o755`.
- The file that made a file writes it, whatever the mode says: a file made with `0o400` is written once, by its maker.
- On Windows only `owner.write` of the mode of a new file counts, as for `setMode`, and a new directory has no mode.

```
let m = mode(out)
setMode(out, m.runnable)

setMode(key, Mode.fromBits(0o600))

// made for its owner only
use f = createNew(key, Mode.fromBits(0o600))
```

## Owners

```
pub data Owner = (user: Str, group: Str)
```

- `user` and `group` are the numbers the system keeps, as text: `1000` on Linux and macOS, and an identifier such as `S-1-5-32-544` on Windows.
- `setOwner` takes such numbers. A user or a group that is left out stays as it is. A text that is no number is `io` with `Invalid`, also a name.
- Only an administrator may give a file to another user. Anybody else may give a file of theirs to a group they are in, on Linux and macOS. What the system refuses is `io` with `Denied`.
- On Windows the owner of a file may be a group: a file that an administrator makes often belongs to the group of administrators.

```
let o = owner(log)
print("{o.user} {o.group}")
setOwner(log, group: "1000")
```

## Providers

```
pub let hostFs: Fs
pub fn memoryFs(files: Map<Path, Bytes>)
    : Fs
pub fn readOnly(dir: Path): Fs needs Fs
pub fn rooted(dir: Path): Fs needs Fs
```

- `hostFs` is the file system of the machine.
- `memoryFs(files)` is a file system in memory, for tests. It is a plain value, so `with Fs = m` does not move it, and a test can look into it afterwards.
- `memoryFs` reads a path from `/`, with its `.` and `..` folded: `in.txt`, `/in.txt` and `/a/../in.txt` are one file. It has links, and follows at most 40 of them for one path: a ring of links is `io`.
- `memoryFs` keeps a mode for each file and directory: `0o644` for a new file, `0o755` for a new directory, `0o600` and `0o700` for a temporary file and directory. It checks the owner's flags, as a disk does for a user who is not root. Reading a file without `read`, writing one without `write`, and making or removing an entry in a directory without `write` take `io` with `Denied`.
- In `memoryFs` every entry belongs to user `0` and group `0` until `setOwner` changes it. `setOwner` takes any text and refuses nobody.
- In `memoryFs` the working directory is `/`, the temporary one is `/tmp`, and a file is as old as 1970 until `setModified` gives it another time: it keeps no clock, and a write changes no time.
- In `memoryFs` the names of temporary files and directories count up from 1, as `/tmp/obj1.o` for the prefix `obj` and the suffix `.o`, so a test sees the same paths each time.
- `memoryFs` refuses what a disk refuses: a path below a file, a directory moved into itself, a path with a zero byte, and a separator in the name of a temporary entry. It has no limit on the length of a name.
- A directory in `memoryFs` behaves as on a real disk. `create` takes `io` with `NotFound` when the directory is missing, so a test finds code that forgot `makeDir`. The files given at the start imply their directories.
- `readOnly(dir)` wraps the `Fs` around it. It passes on what reads under `dir` (`mode` and `owner` too), and answers everything else with `io` and `Denied`, also `setMode`, `setOwner`, `setModified`, `syncDir`, `modify`, `createTemp` and `makeTempDir`.
- `rooted(dir)` wraps the `Fs` around it too, and passes on reading and writing under `dir`, `setMode` and `setOwner` too. Nothing under it can touch a file outside.

**A directory nothing leaves.** A path is under `dir` by where it really leads, not by its text. `rooted` and `readOnly` ask `resolve` for the real path of each path they get, and refuse one that is not `dir` or under it:

- A path that leaves through `..`, as `uploads/../etc/passwd`, is refused.
- A path that leaves through a link is refused. A link that stays under `dir` is followed.
- `remove` and `rename` act on the entry itself, so a link is removed and not what it points to. Neither takes `dir` itself away.
- `linkInfo` of `dir` itself is answered, as `info` is. `removeAll(dir)` takes `io` with `Denied` and removes nothing.
- `createTemp` and `makeTempDir` are refused: the temporary directory is outside.
- A path that is not absolute starts from the working directory, as everywhere.

```
fn save(name: Str, data: Bytes)
    | io: IoError
    needs Fs =
  fs.writeBytes(uploads.join(name), data)

with Fs = fs.rooted(uploads)
save("../../etc/passwd", data)
// io(Denied)
```

An archive is unpacked under `rooted(dir)`, so a name such as `../x` in it fails.

The check and the operation are two steps. A program that can change the directory at the same moment can put a link between them. `rooted` is for names from outside, not for a directory an attacker writes to while it is served.

## Names that are not UTF-8

A `Path` is text, and Linux takes any bytes as a name. `hostFs` gives such a name as text all the same, and finds the file again by it:

- A byte that is part of no UTF-8 is two characters in the text: one of U+FDD8 to U+FDDF for its high half, then one of U+FDE0 to U+FDEF for its low half. Unicode keeps these for the inside of a program, and no text has them. The byte `ff` is `"\u{FDDF}\u{FDEF}"`.
- On the way to the system each such pair is its byte again. So a path from `list`, `readLink`, `resolve` or `workDir` opens the file it names, and `rename` and `remove` take it.
- A name that holds one of U+FDD8 to U+FDDF itself comes back with the three bytes of that character written as pairs: the text differs from the one that made it, and names the same file.
- `name`, `extension`, `join` and the other functions of a path treat a pair as the two characters it is.
- macOS refuses a name that is not UTF-8, as `io` with `Other`. On Windows a name is UTF-16: one with half a pair of UTF-16 alone is listed with U+FFFD in its place, and that text finds no file.
- Only `hostFs` knows the pairs. A program started with such a path as its folder or as an argument gets the characters of the pairs, not the byte.
- `memoryFs` has text only.

## Errors

The exit `io` carries the `IoError` of `io`.

| Case | When |
| --- | --- |
| `NotFound` | The path, or a directory on the way to it, is not there |
| `Denied` | The system or the provider refuses |
| `Exists` | Something is in the way, such as a directory that is not empty |
| `Other(code, message)` | Any other failure, with the host's number and text |

## A seeking reader

```
pub resource codata SeekFile =
  .read(max: PositiveInt): Bytes
      | end
      | io: IoError
  .seek(offset: NonNegInt) | io: IoError
  .position(): Int
  .size(): Int | io: IoError
  .close()

pub fn seeking(f: File): SeekFile
```

`seeking(f)` takes a file that is open for reading and reads it from a position. The operations are those of `SeekReader` of `std/io`. The file moves into the reader, whose `close` closes it:

```
use r = fs.seeking(fs.open(path("a.bin")))
r.seek(r.size() - 4)
let last = r.read(4)
```

It is no `SeekReader` itself, which may not hold a resource.

## Limits

- `readBytes`, `readText` and `copy` hold the whole file in memory. For a large file, use `io.copy` over `open` and `create`. Do not do that with two names of one file: `create` empties it.
- A `File` has no position of its own for `readAt` and `writeAt`: they name the place each time. `seeking` gives a reader with a position.
- A lock of the system covers the whole file: there is none for a part of it.
- `memoryFs` is for tests: `list` and `remove` look at every entry, so a tree of many thousand entries is slow.

## Prelude

`import std/fs { * }` brings these names:

```
Fs  File  Path
```

`Fs` brings its operations, and `path` is found with `Path`.
