# zlib

Compression and checksums, over the C library zlib. It is the example of a binding: copy it to bind another library.

```
import sample/zlib
```

The names are called with the prefix, as `zlib.crc32(data)`. Every function is safe, and none needs an effect.

```
let packed = zlib.compress(data)
let back =
  zlib.uncompress(packed, data.size)
```

## Depending on it

```
# package.toml
[dependencies]
"sample/zlib" = { path = "../zlib",
  grant = ["native", "unsafe"] }
```

The package links native code and uses `unsafe`, so its user grants both. The user's own code has neither.

It binds `ext/zlib`, a package of kind `native` that names the zlib of the system:

| System | File | Where it is from |
| --- | --- | --- |
| Linux | `libz.so.1` | The package `zlib1g` on Debian and Ubuntu |
| macOS | `/usr/lib/libz.1.dylib` | The system |
| Windows | `zlib1.dll` | Put beside the program |

- It takes zlib 1.2.9 or later.
- zlib must be installed where the program runs, so the package builds on the system: `link = "system"` under `[build]`. A program that uses the binding writes the same line.
- On Linux the tests run with a target of glibc. With a musl target the program loads the machine's musl, and needs a zlib built for musl there.

```
sndl test --target linux-x64-glibc
```

- With a static `libz.a` in the native package, its `link` is `static` and its `provider` is `bundled`. The binding stays the same, and it links into a self-contained program too, with no `link = "system"`.

## Checksums

```
pub fn crc32(data: Bytes,
             after: U32 = 0): U32
pub fn adler32(data: Bytes,
               after: U32 = 1): U32
```

Data in parts gives the same sum as the whole. The sum of one part is the `after` of the next.

```
var sum: U32 = 0
for part in parts
  sum = zlib.crc32(part, after: sum)
```

## Compression

```
pub fn compress(data: Bytes,
                level: Int = -1): Bytes
    | fail: ZlibError
pub fn uncompress(data: Bytes,
                  size: Int): Bytes
    | fail: ZlibError
pub fn compressBound(size: Int): Int
```

- `level` is from 0, which only stores, to 9, the smallest result. -1 is zlib's own choice.
- A stream does not hold the size of its data. `size` is the most that `uncompress` gives, and memory of that size is taken at once.
- `compressBound` is the most bytes that `compress` gives for so many.
- On Windows a C `long` has 32 bits, and data of 4 GB or more is a `bug` in these three.
- Each call copies the data once on the way in and once on the way out.

## Errors

```
pub open data ZlibError: CInt =
  | BadLevel = -2
  | BadData = -3
  | NoMemory = -4
  | TooSmall = -5
  | Other(code: CInt)
```

The numbers are zlib's return codes. `TooSmall` says that the data is larger than `size`.

```
let back = zlib.uncompress(packed, 100)
  on fail(TooSmall) => return retry()
  on fail(e) => exit bad("{e}")
```

## Version

`zlib.version()` is the version of the library that the program runs with, as `1.3.1`.

## How it is made

- `src/zlib/raw.sndl` declares the functions of C, with C's number types. Nothing in it is `pub`.
- `src/zlib/zlib.sndl` has the safe functions. They hold the buffers, and turn return codes into exits.
- `tests/zlib.sndl` compares with values of Python's zlib.

## Prelude

The list is empty: `import sample/zlib { * }` brings nothing.
