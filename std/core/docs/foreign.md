# core.foreign

What a binding of a C library uses: pointers, the number types of C, and the size of a type. [FFI and unsafe code](../../../docs/spec/31-ffi-and-unsafe.md) has the rules.

```
var a = Array<CInt>(3)
let p = unsafe a.ptr
unsafe p.offset(1).store(20)
print(unsafe p.offset(1).load())
```

- `Ptr<T>`, `CStr`, the number types of C, `extern`, `export`, `unsafe`, `@layout(C)` and `@layout(CUnion)` are part of the language.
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
pub fn field<T, F>(p: Ptr<T>,
    path: KeyPath<T, F>): Ptr<F>
pub fn Str.fromCStr(p: Ptr<CChar>): Str
```

- `Ptr.at`, `offset`, `cast`, `field` and `Str.fromCStr` are used inside `unsafe`.
- `offset` moves by `n` items of `T`, and `n` may be negative.
- `cast` names the new item type alone: `p.cast<U8>()`.
- `field` gives the address of a field of a type with C's layout. The path is written out, as `p.field(.center.x)`.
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

## Values kept for C

```
pub opaque data Kept<T>

Kept(v): Kept<T>
pub fn ptr<T>(k: Kept<T>): Ptr<U8>
pub fn release<T>(k: Kept<T>)

pub fn Kept.at<T>(p: Ptr<U8>): T
pub fn Kept.release(p: Ptr<U8>)
```

- `Kept(v)` keeps a plain value alive, and `ptr` is the word that C takes as its user pointer and passes back.
- `Kept.at` gives the value of a word. A word that was released, one that `Kept` did not give, and another type are each a `bug`.
- `Kept.at` and `Kept.release` are used inside `unsafe`.
- `T` is written out where the value is kept and where it is read: it is no type parameter.
- To read takes no lock, and any thread may do it. To keep and to release takes a short one.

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
