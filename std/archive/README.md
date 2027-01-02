# archive

Archives of files: zip and tar, and the packages of office files. It is written in Sendurel, over `std/compress` and `std/xml`.

| Module | Holds |
| --- | --- |
| `archive.zip` | Zip archives, with zip64 |
| `archive.tar` | Tar archives: ustar, the long names of GNU tar, the extended headers of pax |
| `archive.opc` | The Open Packaging Conventions: parts, content types and relationships, the base of `.docx`, `.xlsx` and `.pptx` |
| `archive` | What the two share: an entry, the error, the limits |

```
import std/archive.zip as zip
import std/archive.tar as tar
import std/archive.opc as opc
```

The prefix of a module is its path, `archive.zip`. The examples name it `zip` with `as`.

## An entry

Each format has its own type of entry. Both begin with the same five fields.

```
// archive.zip
pub data Entry = (
  name: Str,
  kind: EntryKind,
  size: Int,
  mode: Int,
  modified: Instant,
  method: Int,
  packedSize: Int,
  crc: U32,
)

// archive.tar
pub data Entry = (
  name: Str,
  kind: EntryKind,
  size: Int,
  mode: Int,
  modified: Instant,
  owner: Int,
  group: Int,
  ownerName: Str,
  groupName: Str,
)

// archive
pub data EntryKind =
  | Regular
  | Directory
  | Link(target: Str)
  | Special
```

- `name` is the path in the archive, with `/` between its parts. A directory has none at its end.
- `size` is the size of the bytes, unpacked.
- `mode` is the permission bits, as `0o644`. It is 0 when the archive does not say.
- A zip archive keeps a time with no zone, in steps of two seconds. It is read as UTC.
- `method` is the number of the way a zip entry is packed, 0 for stored, 8 for deflate and 93 for Zstandard. `packedSize` is its size in the archive, and `crc` the CRC-32 of its unpacked bytes.
- `owner` and `group` are the numbers a tar archive keeps, and `ownerName` and `groupName` their names, or `""`.

What both say is an `Item`. Code for both formats takes it.

```
pub data Item = (
  name: Str,
  kind: EntryKind,
  size: Int,
  mode: Int,
  modified: Instant,
)

zip.item(e)   // of a zip.Entry
tar.item(e)   // of a tar.Entry
tar.entry(i)  // owner and group 0
```

- `archive.file(name, size)` and `archive.directory(name)` make an item for a writer, with mode `0o644` and `0o755`.
- The writer of a zip archive takes an `Item`, since it works out the rest. The writer of a tar archive takes a `tar.Entry`.

## Reading a zip archive

```
pub fn open(p: Path,
    methods: List<Method> = [flate.method],
    limits: Limits = defaultLimits)
    : Archive
    | io: IoError
    | bad: ArchiveError
    needs Fs
pub fn read(data: Bytes,
    methods: List<Method> = [flate.method],
    limits: Limits = defaultLimits)
    : Archive | bad: ArchiveError

pub resource codata Archive =
  .entries(): List<Entry>
  .read(name: Str): Bytes
      | missing
      | io: IoError
      | bad: ArchiveError
  .open(name: Str): Reader
      | missing
      | io: IoError
      | bad: ArchiveError
  .fs(): Fs
  .limits(): Limits
  .close()
```

- Of an entry the list gives the name. A name is UTF-8, or in the code page 437 of DOS when it does not read as UTF-8 and the archive does not say that it is. When the archive says so and is wrong, each wrong byte becomes a mark, and two such names may come out alike.
- A list with more entries than the archive counts is `Corrupt`. An archive with other bytes before it, such as a program that unpacks itself, is read: where the list of entries is not at the place it is said to be, it is taken from just before the end record, and every offset counts from there.
- `open` reads the list of entries from the end of the file. The bytes of an entry are read and unpacked when they are asked for.
- `read` does the same for an archive in memory.
- `ar.read(name)` gives the bytes of an entry, checked against its size and its CRC-32. Of two entries with one name it is the later one.
- `methods` are the ways of packing the archive may use, each a `Method` of `std/compress`. Stored entries are always read. An entry packed another way takes `bad` with `Unsupported`.
- An entry packed with Zstandard is read when the list has `zstd.method`, of `std/compress`. The writers do not pack with it.
- An encrypted entry is read when `open` or `read` is given its `password`, as `zip.read(data, password: b"secret")`. AES of 128, 192 and 256 bits in the form of WinZip (AE-1 and AE-2) is read, and the old way of zip (ZipCrypto). A wrong password takes `bad` with `Corrupt`, and changed bytes of an AES entry with `Checksum`. An encrypted entry with no password is `Unsupported`. An AES entry is held whole while it is read, also by `ar.open`. An encrypted link has a target only when the password was given. `ar.fs()` reads with the password, and `zip.openFs` takes none.
- `open` and `openFs` read a split archive: the path names the last part, `name.zip`, and `name.z01` and on stand beside it. A part that is not there takes `io`. `read` and `appending`, which have the bytes of one file only, take `bad` with `Unsupported` for it.

```
use ar = zip.open(lib,
  [flate.method, zstd.method])
```

```
fn names(lib: Path): List<Str>
    | io: IoError
    | bad: ArchiveError
    needs Fs =
  use ar = zip.open(lib)
  ar.entries().map(.name)
```

**A large entry** is read piece by piece with `open`, which gives a `Reader`.

```
let r = ar.open("video.bin")
loop
  let piece = r.read(65536)
    on end => break
  use(piece)
```

- The size and the check of the entry are verified at its end. A broken entry takes `io` with `Invalid`.
- The limit of an entry does not hold for it. The limit of all entries does.
- `zip.extract` unpacks every entry this way, so it holds no entry in memory.

## Writing a zip archive

```
pub unique codata ZipWriter =
  .add(name: Str, data: Bytes)
      | io: IoError
      | bad: ArchiveError
  .addEntry(e: Item, data: Bytes)
      | io: IoError
      | bad: ArchiveError
  .start(name: Str)
      | io: IoError
      | bad: ArchiveError
  .write(data: Bytes)
      | io: IoError
      | bad: ArchiveError
  .finish() | io: IoError

pub fn writer(to: Writer,
    level: Level = defaultLevel,
    method: Method = flate.method)
    : ZipWriter
pub fn pack(files: List<(Str, Bytes)>,
    level: Level = defaultLevel)
    : Bytes | bad: ArchiveError
```

- `add` adds a file with mode `0o644`. `addEntry` adds what the entry says: a file, a directory or a link. It takes the size from `data`.
- `start` begins a file whose bytes come in pieces, and each `write` adds some. They are packed and written on at once, so a file of any size below 4 GiB is written without holding it. The next `start`, `add`, `addEntry` or `finish` ends it. A `write` with no file started is a `bug`.
- `finish` writes the list of the entries. Without it the bytes are no archive.
- An entry of `add` that does not get smaller by packing is stored. One of `start` is always packed, and its sizes stand after its bytes.
- A name that is absolute, or has a part `..`, takes `bad` with `Unsafe`.
- A zip archive can say the years 1980 to 2107. A time outside them is written as a time inside. So an entry with the time zero is written as the start of 1980, and the same files give the same bytes.
- An entry with mode 0 is written with no mode.

```
let data = zip.pack([
  ("a.txt", b"alpha"),
  ("dir/b.txt", b"beta")])
```

## Encrypted and split archives

```
pub fn encryptedWriter(to: Writer,
    password: Bytes,
    level: Level = defaultLevel,
    method: Method = flate.method)
    : ZipWriter needs Entropy
pub fn splitWriter(target: Path,
    partSize: Int,
    level: Level = defaultLevel,
    method: Method = flate.method)
    : ZipWriter | io: IoError needs Fs
```

```
let z = zip.encryptedWriter(out, b"secret")
z.add("a.txt", b"alpha")
z.finish()
```

- `encryptedWriter` writes each file with AES-256 in the form of WinZip (AE-2). 7-Zip and WinZip read it, and the Explorer of Windows does not. Names, sizes and times are not hidden. A short password is found by trying. The old ZipCrypto is broken and is never written.
- A file that `start` began is held in memory until it ends, since it is encrypted as a whole.
- `splitWriter(path("b.zip"), 1000000)` writes `b.z01`, `b.z02` and on, and `b.zip` last. A part has at most `partSize` bytes, which is at least 65,536. A header or a record of the list is not cut in two, so a part may end a little early. An ending other than `.zip` is a `bug`.
- A split archive is not encrypted.

## Adding to an archive

```
pub fn appending(data: Bytes, to: Writer,
    level: Level = defaultLevel,
    limits: Limits = defaultLimits)
    : ZipWriter

pub fn appending(data: Bytes, to: Writer,
    limits: Limits = defaultLimits)
    : TarWriter
```

`zip.appending` and `tar.appending` write the entries of the archive `data` to `to` as they are, and give a writer that goes on from there. `finish` ends the new archive. The old bytes are not changed. Of two entries with one name the later one counts.

```
let z = zip.appending(old, out)
z.add("notes.txt", b"new")
z.finish()
```

## Tar

A tar archive is read from its start to its end, one entry after the other.

```
pub unique codata TarReader =
  .next(): Entry
      | end
      | io: IoError
      | bad: ArchiveError
  .data(): Bytes
      | io: IoError
      | bad: ArchiveError

pub fn reader(src: Reader,
    limits: Limits = defaultLimits)
    : TarReader
pub fn read(data: Bytes,
    limits: Limits = defaultLimits)
    : List<(Entry, Bytes)>
    | bad: ArchiveError
```

`r.read(max)` gives the entry `next` gave piece by piece, where `data()` gives it whole:

```
  .read(max: PositiveInt): Bytes
      | end
      | io: IoError
      | bad: ArchiveError
```

- `next()` gives the next entry and `end` after the last. `data()` gives the bytes of that entry. An entry whose bytes were not asked for is passed over.
- A sparse file and an archive in several parts take `bad` with `Unsupported`.
- A hard link and a device are `Special`. `extract` writes a hard link as a copy of the file, and leaves a device out.
- A name that is not UTF-8 has a mark for each wrong byte, so two such names may come out alike.
- A `.tar.gz` is read through the plain reader of a gzip unpacker.

```
use f = open(path("site.tar.gz"))
let packed = gzip.reader(f.reader())
let r = tar.reader(packed.reader())
loop
  let e = r.next() on end => break
  info("{e.name}: {e.size} bytes")
```

A `.tar.zst` is read the same way, with `zstd.reader` of `std/compress` in place of `gzip.reader`.

Writing has the shape of a zip writer.

```
pub unique codata TarWriter =
  .add(name: Str, data: Bytes)
      | io: IoError
      | bad: ArchiveError
  .addEntry(e: Entry, data: Bytes)
      | io: IoError
      | bad: ArchiveError
  .finish() | io: IoError

pub fn writer(to: Writer): TarWriter
pub fn packedWriter(to: Packer): TarWriter
pub fn pack(files: List<(Str, Bytes)>)
    : Bytes | bad: ArchiveError
```

- `packedWriter` packs the archive as it is written, so a large `.tar.gz` is never whole in memory. Its `finish` also finishes the packer.

```
use f = create(path("site.tar.gz"))
let t = tar.packedWriter(
  gzip.writer(f.writer()))
t.add("index.html", page)
t.finish()
```

- A name of more than 100 bytes is written in two parts where it fits, and in an extended header of pax where it does not. So is a time before 1970.
- The owner and the group of every entry are 0, with no names.

**A tar as a file system.** `tar.files(data)` gives the archive in memory as a provider of `Fs` that only reads, as `ar.fs()` of a zip does.

## An archive from outside

An archive that a program did not make itself may be broken, or made to do harm. Reading it takes the exit `bad` and never a `bug`.

```
pub open data ArchiveError =
  | Corrupt(message: Str)
  | TooLarge(limit: Int)
  | Checksum
  | Unsafe(name: Str)
  | Unsupported(what: Str)
```

**Limits.** A small archive can unpack to any size. So a reader has limits, and past one it takes `bad` with `TooLarge` and the limit.

```
pub data Limits = (
  entry: Int,
  total: Int,
  entries: Int,
)
pub let defaultLimits: Limits
```

- `entry` is the most bytes of one entry, unpacked: 1 GiB by default.
- `total` is the most bytes of all entries: 4 GiB.
- `entries` is the most entries: 65,535.
- An entry that unpacks to more than its size says is `Corrupt`. So the sizes in the list of a zip archive can be trusted once the entry was read.
- Two entries of a zip archive that share bytes are `Corrupt`.

`archive.text(e)` is an error as a sentence.

**Names.** `archive.safeName(name)` gives the name as a path that stays inside the folder an archive is unpacked into. A name that is absolute, has a part `..`, a part of dots and spaces alone, a backslash or a colon takes `bad` with `Unsafe`.

On Windows a part such as `CON`, `NUL.txt` or `com1` names a device, so unpacking stops with `Unsafe` there. `archive.diskName(name)` is `safeName` with that check, and `archive.isDevice(part)` tells of one part.

## Unpacking to a folder

```
// archive.zip
pub fn extract(ar: &Archive, to: Path)
    | io: IoError
    | bad: ArchiveError
    needs Fs
// archive.tar
pub fn extract(src: Reader, to: Path,
    limits: Limits = defaultLimits)
    | io: IoError
    | bad: ArchiveError
    needs Fs
```

- `extract` reads each file piece by piece, and holds the limits: a file above the limit of one entry stops it with `TooLarge`. `zip.extract` takes the limits the archive was opened with, and then writes nothing.
- Every file and directory is written under `to`, which is made when it is not there. A file gets its mode, but is never made writable for others than its owner. A directory gets its mode the same way, when all is written, and its owner may always read, write and enter it. The times of the entries are not set.
- Nothing is written outside `to`. A name that would leave it stops the work with `Unsafe`. A path that leaves it through a link that is already on the disk takes `io` with `Denied`: the files are written through `fs.rooted(to)`.
- A link is made when its target stays inside `to`: a target that is absolute, has a backslash or a colon, or rises above `to` stops the work with `Unsafe` and the name of the entry. So does a target with a `..` after a name, as `a/../b`: `a` may be a link that leads elsewhere. `safeLink(name, target)` is that check. A link in a folder that is reached through another link is judged from where it really lies.
- A file or a link takes the place of a link that an earlier entry made at the same name. Nothing is written through it.
- A special entry is left out. A hard link of tar is one, and `tar.extract` writes it as a copy of the file it names, with that file's mode. The file is one an earlier entry wrote, inside `to`. Without such an entry the work stops with `Corrupt`, and with `Unsupported` for a link to a directory, a symbolic link or a device. Each copy counts toward the limit of all entries.
- A name that is not UTF-8 is written as it reads, with a mark for each wrong byte. When two names, or their directories, would be one path only because of the marks, the work stops with `Unsupported` and the name. `zip.extract` then writes nothing. `tar.extract` has written what came before. In a tar, two entries with the same bytes of a name are no such case. In a zip, one name with a mark twice always stops the work.
- On Windows a link needs a right (see `std/fs`); without it the work stops with `io` and `Denied`.

```
use ar = zip.open(upload)
zip.extract(&ar, path("site"))
```

## Parts for another format

What `zip` and `tar` share is public in `archive`, for a package that reads or writes a format of its own.

```
pub fn safeLink(name: Str, target: Str)
    : Str | bad: ArchiveError
pub fn place(to: Path, e: Item,
    data: Bytes)
    | io: IoError
    | bad: ArchiveError
    needs Fs
pub fn clearLink(target: Path)
    | io: IoError needs Fs
pub let modeBits: Int
pub fn bytesFile(data: Bytes): File
pub fn le16(b: Bytes, at: Int): Int
pub fn le32(b: Bytes, at: Int): Int
pub fn le64(b: Bytes, at: Int): Int
pub fn putLe(out: !List<U8>, x: Int,
    n: Int)
pub fn daysOf(y: Int, m: Int, d: Int)
    : Int
pub fn dateOf(days: Int)
    : (Int, Int, Int)
```

- `place` writes one entry under a folder, as `extract` does for each. `clearLink` removes a link at a path, so that a file written there is not written through it.
- `modeBits` is `0o755`, the bits a file may get from an entry.
- `le16`, `le32` and `le64` read a number at an offset, the low byte first, and `putLe` adds one of `n` bytes to a list.
- `daysOf` counts the days from 1970-01-01 to a date, and `dateOf` gives the date back.

## An archive as a file system

An open archive gives a provider of `Fs`. Inside its block, every function that needs `Fs` reads the archive.

```
fn manifest(lib: Path): Str
    | io: IoError
    | bad: ArchiveError
    needs Fs =
  use ar = zip.open(lib)
  readManifest(ar.fs())

fn readManifest(files: Fs): Str
    | io: IoError =
  with Fs = files
  readText(path("manifest.toml"))
    on bad(_) => ""
```

- The root `/` is the top of the archive. A path with no `/` before it starts there too.
- An entry is unpacked when it is opened, not when the archive is.
- It only reads. `create`, `remove` and every other operation that writes takes `io` with `Denied`.
- A broken entry takes `io` with `Invalid`.
- An entry whose name would leave the top of the archive cannot be reached. A link is not followed: `readLink` and `linkInfo` tell of it, and `gather` packs a link of a provider as a link.

**A provider that owns the archive.** `zip.openFs` opens the file and gives the provider in one step. `with` closes the file when its lines end.

```
pub fn openFs(p: Path,
    methods: List<Method> = [flate.method],
    limits: Limits = defaultLimits)
    : resource Fs
    | io: IoError
    | bad: ArchiveError
    needs Fs
```

```
fn manifest(lib: Path): Bytes
    | io: IoError
    | bad: ArchiveError
    needs Fs =
  with Fs = zip.openFs(lib)
  readBytes(path("manifest.toml"))
```

- The archive is opened in the file system around the `with`.
- A `File` it gave out holds its own bytes, so it may be read after the archive is closed.

Any list of entries can be a file system:

```
pub fn readOnlyFs(entries: List<Item>,
    read: keep Str -> Bytes | io: IoError)
    : Fs
```

`read` gives the bytes of the entry with a name. A tar archive read into memory is given this way.

**Writing through a provider.** `zip.create(target)` starts an archive whose provider keeps what is created in it.

```
pub resource codata NewArchive =
  .fs(): Fs
  .finish() | io: IoError
  .close()

pub fn create(target: Path,
    level: Level = defaultLevel)
    : NewArchive needs Fs
```

```
fn publish(target: Path, text: Str)
    | io: IoError needs Fs =
  use out = zip.create(target)
  fill(out.fs(), text)
  out.finish()

fn fill(files: Fs, text: Str)
    | io: IoError =
  with Fs = files
  writeText(path("manifest.toml"), text)
```

- The files are kept in memory. `finish()` writes the archive to `target`.
- `close` writes it when `finish` was not called. A failure is then a `bug`, since `close` has no exit.

`zip.createFs` gives the same as a provider that owns the new archive. The file is written when the lines of its `with` end.

```
pub fn createFs(target: Path,
    level: Level = defaultLevel)
    : resource Fs needs Fs
```

```
fn publish(target: Path, text: Str)
    | io: IoError needs Fs =
  with Fs = zip.createFs(target)
  writeText(path("manifest.toml"), text)
```

## Office files

A `.docx`, an `.xlsx` and a `.pptx` are zip archives with rules on top, the Open Packaging Conventions. `archive.opc` reads and writes them as such a package:

- A **part** is a file of the package. It has a name, such as `/word/document.xml`, and a content type.
- A **relationship** ties the package, or a part, to a part or to an address outside. It has an id and a kind, which is a URI.

What a part holds is not read: there is no model of a document or of a sheet. `std/xml` reads a part that is XML.

### Reading

```
pub fn open(p: Path,
    limits: Limits = defaultLimits)
    : Package
    | io: IoError
    | bad: ArchiveError
    needs Fs
pub fn read(data: Bytes,
    limits: Limits = defaultLimits)
    : Package | bad: ArchiveError

pub resource codata Package =
  .parts(): List<Part>
  .part(name: Str): Part | none
  .read(name: Str): Bytes
      | missing
      | io: IoError
      | bad: ArchiveError
  .open(name: Str): Reader
      | missing
      | io: IoError
      | bad: ArchiveError
  .relationships(source: Str)
      : List<Relationship>
      | missing
      | io: IoError
      | bad: ArchiveError
  .close()

pub data Part = (name: Str,
  contentType: Str, size: Int)
pub data Relationship = (id: Str,
  kind: Str, target: Str, external: Bool)
```

- The source of a relationship is a part name, or `/` for the package.
- A name is found in any case of its ASCII letters.
- `parts` does not list the parts that hold relationships.

The way into a file starts at the package:

```
fn mainText(p: Path): Str
    | missing
    | io: IoError
    | bad: ArchiveError
    needs Fs =
  use pkg = opc.open(p)
  let names = opc.related(&pkg, "/",
    opc.officeDocument)
  if names.size == 0 then exit missing
  let name = names[0]
  let data = pkg.read(name)
  data.decode orelse exit missing
```

### Targets

`target` is the text of the file: a part name, a path from the folder of the source, or an address.

```
pub fn follow(source: Str, target: Str)
    : Str | bad: ArchiveError
pub fn related(pkg: &Package,
    source: Str, kind: Str)
    : List<Str>
    | missing
    | io: IoError
    | bad: ArchiveError
pub fn isPartName(name: Str): Bool
```

- `follow` gives the part name a target leads to, and leaves a fragment off. A target that rises above the package, or that is no part name, takes `bad` with `Unsafe`.
- `related` follows every relationship of one kind that stays inside. A part it names may not be there.
- `officeDocument` is the kind of the tie to the main part. A file saved as strict Open XML uses another URI.

### Writing

```
pub fn writer(to: Writer,
    level: Level = defaultLevel)
    : PackageWriter

pub unique codata PackageWriter =
  .add(name: Str, contentType: Str,
      data: Bytes)
      | io: IoError
      | bad: ArchiveError
  .start(name: Str, contentType: Str)
      | io: IoError
      | bad: ArchiveError
  .write(data: Bytes)
      | io: IoError
      | bad: ArchiveError
  .relate(source: Str, kind: Str,
      target: Str): Str
      | bad: ArchiveError
  .relateExternal(source: Str,
      kind: Str, target: Str): Str
      | bad: ArchiveError
  .put(source: Str, r: Relationship)
      | bad: ArchiveError
  .finish()
      | io: IoError
      | bad: ArchiveError
```

- `add` writes a part. `relate` and `relateExternal` choose an id, `rId1` and on, and give it back.
- `finish` writes the content types and the relationships. Without it the bytes are no package.
- A relationship may come before its part. At `finish`, its source must be there. Its target is not looked for.
- The parts of relationships and `[Content_Types].xml` are the writer's own: `add` refuses them.
- The same parts give the same bytes.

```
let data = io.collect { w =>
  let pkg = opc.writer(w)
  let _ = pkg.relate("/",
    opc.officeDocument,
    "word/document.xml")
  pkg.add("/word/document.xml",
    mainType, body)
  pkg.finish()
}
```

`start` and `write` give a large part in pieces, as those of a `ZipWriter` do.

A package is changed by reading it and writing another: add each part, and `put` each relationship of `/` and of the parts.

### A file from outside

A package from outside takes the exit `bad`, never a `bug`. The limits of an archive hold, and these rules beside them:

- A part name starts with `/`. No segment is empty or ends in a dot. It has no backslash, control character or any of ``?#[]<>"|^`{}``. A `%` has two hex digits after it, and writes no `/`, backslash, ASCII letter, digit, `-`, `.`, `_` or `~`.
- A part name is ASCII with no space: what is beyond that is written with `%`. A package that leaves a space or such a letter as it is can still be read. The writer refuses it.
- Nothing is tied to a part of relationships: the writer refuses such a target.
- What has no part name, or no content type, is no part and is left out.
- Two parts whose names differ only in case, or a part that lies in another, as `/a` and `/a/b`, are `Corrupt`.
- The content types and each list of relationships are at most 16 MiB, and have no `DOCTYPE`.
- A target is checked when it is followed, not when it is read.
- An encrypted office file is no zip archive, so it is `Corrupt`.

The writer keeps the same rules for names. As `archive.zip`, it also refuses a colon in a name.
