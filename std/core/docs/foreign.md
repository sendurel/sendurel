# core.foreign

What a binding of a C library uses: pointers, the number types of C, and the size of a type. [FFI and unsafe code](../../../docs/spec/31-ffi-and-unsafe.md) has the rules.

```
var a = Array<CInt>(3)
let p = unsafe a.ptr
unsafe p.offset(1).store(20)
print(unsafe p.offset(1).load())
```

- `Ptr<T>`, `CStr`, the number types of C, `extern`, `export`, `unsafe` and `@layout(C)` are part of the language.
- `ptr`, `load`, `store` and `Bytes.fromPtr` are in [array](array.md).
- `toArray`, which copies a `Bytes` into an array to lend to C, is in [bytes](bytes.md).

## Pointers

```
pub fn nullPtr<T>(): Ptr<T>
pub fn Ptr.at<T>(address: USize): Ptr<T>
pub fn address<T>(p: Ptr<T>): USize
pub fn isNull<T>(p: Ptr<T>): Bool
pub fn offset<T>(p: Ptr<T>, n: Int)
    : Ptr<T>
pub fn cast<U, T>(p: Ptr<T>): Ptr<U>
pub fn Str.fromCStr(p: Ptr<CChar>): Str
```

- `Ptr.at`, `offset`, `cast` and `Str.fromCStr` are used inside `unsafe`.
- `offset` moves by `n` items of `T`, and `n` may be negative.
- `cast` names the new item type alone: `p.cast<U8>()`.
- `Str.fromCStr` copies the bytes up to the first zero. Bytes that are not UTF-8 become U+FFFD. A null pointer is a `bug`.

## Functions found at run time

```
pub fn bindLate<..R>(table: Str,
    find: Str -> Ptr<U8> ..R)
    : List<Str> ..R
```

- `bindLate` fills the table of an `extern "C" late` of the package that calls it, and is used inside `unsafe`. `table` is a literal.
- It calls `find` once for each function of the table, with its name in C, and gives the names for which `find` gave a null pointer.

```
extern "C" late "gl"
  fn glClear(mask: CUInt)

let missing = unsafe bindLate("gl",
  name => unsafe getProc(name))
```

## Sizes

```
pub fn sizeOf<T>(): Int
pub fn alignOf<T>(): Int
```

- Each gives bytes, for a number, a `Bool`, a `Char`, a pointer or a data type with C's layout.
- The type is written out. A type parameter is refused.

## The number types of C

Each of `CChar`, `CUChar`, `CShort`, `CUShort`, `CInt`, `CUInt`, `CLong`, `CULong`, `CLongLong`, `CULongLong` and `CSize` has the same five conversions, shown for `CInt`:

```
pub fn toCInt(x: Int): CInt
pub fn tryCInt(x: Int): CInt | overflow
pub fn wrapCInt(x: Int): CInt
pub fn toInt(x: CInt): Int
pub fn tryInt(x: CInt): Int | overflow
```

- `toCInt` is a `bug` when the value does not fit, `tryCInt` takes the exit `overflow`, and `wrapCInt` keeps the low bits.
- A conversion to a sized type goes through `Int`: `n.toInt.toU32`.

## Annotations

```
pub annotation symbol(name: Str) on extern
pub annotation lastError on extern
pub annotation systemError on extern
pub annotation layout(of: DocName) on type
```

- `lastError` gives the C library's `errno`, a `CInt`, on every system.
- `systemError` gives the last error of the Windows system, a `CUInt`. It stands only in a file for Windows.
