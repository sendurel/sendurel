# FFI and unsafe code

A program calls functions of C through a declaration in an `extern`. Foreign code knows nothing about exits or captured continuations, so the boundary translates both.

```
extern "C"
  @lastError
  fn open(path: CStr, flags: CInt,
          ...): CInt
  fn close(fd: CInt): CInt

fn openFile(path: Str): CInt
    | io: IoError =
  let (fd, err) = unsafe open(path, 0)
  if fd < 0 then exit io(fromErrno(err))
  fd

export "C" fn lib_init(): CInt =
  init() orelse return -1
  0
```

- Foreign functions have no exits. A wrapper turns return codes into exits, and exported functions turn exits back into codes.
- A foreign declaration states its effects, as any signature does: `needs Fs` after it, and nothing for a pure function. The compiler cannot check the claim, so it must cover every call. There is no effect for foreign code as such.
- Only native code calls C. The interpreter and compile time stop at a foreign call with a bug that names the function.

## unsafe

`unsafe` is a prefix of an operand, at the level of `-` and `!`. It marks one step that the compiler cannot check.

```
let n = unsafe strlen(text)
let b = unsafe p.offset(2).load()
let c = unsafe crc32(0, a.ptr, 16)
```

- These need it: a call of a foreign function, a call through a `Ptr`, `bindLate`, `Kept.at`, `Kept.release`, `a.ptr`, the functions `load`, `store`, `offset`, `cast`, `field` and `Ptr.at`, `Bytes.fromPtr`, `Str.fromCStr`, and `Library.open` of `std/os`. Without it the call is an error.
- One `unsafe` covers its whole operand: the call, its receiver and its arguments.
- It is not a reserved word: it is the prefix only where an operand follows it on its line, and elsewhere it is a name.
- `unsafe` needs a grant in the build manifest, and so does a function of an `extern`, in C or in assembly. The grants are the trace of foreign code through the tree of dependencies. [Packages](../toolchain/03-packages.md) has them.

## What a declaration holds

```
extern "C" lib "sqlite3"
  fn sqlite3_open(path: CStr,
      db: !Ptr<Sqlite3>): CInt
      needs Fs

  @symbol("sqlite3_close")
  fn closeDb(db: Ptr<Sqlite3>): CInt

var db = nullPtr<Sqlite3>()
let rc = unsafe sqlite3_open(path, !db)
```

- **`lib "NAME"`** names the library. A package of kind `native` among the dependencies provides it. With no `lib`, the functions are those of the C library of the target. [Builds and targets](../toolchain/06-builds-and-targets.md) has the linking.
- **What crosses:** numbers, `Bool`, `Ptr<T>`, data with C's layout, and a `CStr` as a parameter. A `Bool` is one byte, 0 or 1. Any other type in a declaration is an error.
- **An out-parameter is in-out.** C gets the address of a raw word, and the word is copied back after the call. It is written as any in-out parameter, and passed with `!`.
- **`@symbol("name")`** gives the C name when the Sendurel name differs, so a wrapper can keep the name its users expect. The name is written exactly, on Windows too: `@symbol("CreateFileW")`.
- **A name that begins with `sndl_` is a function of the runtime.** Only the runtime and the packages of `std` may declare one. A C library with such a name needs a small wrapper in C.
- **A foreign name stands alone.** It does not join the functions of the same name in core or anywhere else. A call of it is always the call into C. It is not a value: it cannot be passed or kept.
- **`@lastError`** on a declaration, or before the `extern` for all its functions, makes a call give the pair of the result and the thread's error number, a `CInt`. The number is cleared before the call and read right after it, on the same thread. A function with no result gives the number alone. It is the C library's `errno` on every system.
- **`@systemError`** does the same with the last error of the Windows system, which `GetLastError` gives, as a `CUInt`. It stands where `@lastError` does. A function has one of the two at most, and on a target that is not Windows the annotation is an error, so the declaration is in a file for Windows.
- **A `CStr` is made at the call** from a `Str`. C gets the address of its bytes, which end in a zero, and may not keep it past the call. A `Str` with a zero byte in it is a `bug` at the call. `CStr` is a parameter's type only.

```
@file:when(build.target.os == Windows)

@systemError
extern "C" lib "kernel32"
  @symbol("CloseHandle")
  fn closeHandle(h: Ptr<U8>): CInt

let (ok, err) = unsafe closeHandle(h)
```

## The number types of C

```
CChar   CUChar     char
CShort  CUShort    short
CInt    CUInt      int
CLong   CULong     long
CLongLong
CULongLong         long long
CSize              size_t
```

- Each is C's type on the target. `CLong` is 64 bits on Linux and macOS and 32 on Windows, so a binding that writes a fixed width is right on one of them only.
- `CChar` is signed on every target.
- They are number types of their own, with arithmetic, comparison and `Show`. A literal takes the type where one is expected.
- Each converts to and from `Int`: `n.toInt`, `k.toCInt`, and `tryCInt` and `wrapCInt` as the sized types have. A conversion to a sized type goes through `Int`.

```
let fd: CInt = 3
let size = (unsafe strlen(s)).toInt
```

## Pointers

`Ptr<T>` is a typed address. A pointer to a database and one to a statement are different types. A binding declares an opaque type for each C struct it only names, and marks it `@pinned` when the library ties its values to one thread.

```
var a = Array<CInt>(3)
let p = unsafe a.ptr
unsafe p.offset(1).store(20)
let second = unsafe p.offset(1).load()

let bytes = unsafe p.cast<U8>()
let same = unsafe Ptr.at<CInt>(p.address)
if p.isNull then ...
```

| Function | Gives | `unsafe` |
| --- | --- | --- |
| `p.load()` | The `T` at the address | yes |
| `p.store(v)` | Writes a `T` there | yes |
| `p.offset(n)` | The address `n` items of `T` on | yes |
| `p.cast<U>()` | The same address as a `Ptr<U>` | yes |
| `Ptr.at<T>(address)` | A pointer from a `USize` | yes |
| `p.field(.name)` | The address of a field | yes |
| `p.address` | The address as a `USize` | no |
| `p.isNull` | Whether it is zero | no |
| `nullPtr<T>()` | The zero pointer | no |

- There are no operators on a `Ptr`. `offset` counts items, as C does, and takes a negative count.
- `T` is a number, a `Bool`, a `Char`, a pointer or a data type with C's layout, each of its own width. `load`, `store` and `offset` need it written out: a type parameter has no width.
- **An array lives while its address is in use.** `unsafe a.ptr` gives the address of the first item of an array or a slice. The array then lives to the end of the scope of `a`, or until `a` gets another value, also when the code does not use `a` again. An array with no name lives to the end of the block. The address is not valid after that.
- **C writes into a buffer through `a.ptr`.** There is no other way to lend an array to C.
- **An array of C structs is an array of bytes.** `a.ptr` takes an array or a slice of numbers, `Bool`, `Char` or pointers, which lie in it as in C. An array holds any other item apart, also data marked `@layout(C)`, and its `ptr` is an error. Make the room in bytes, and write each item:

```
let n = points.size
var room = Array<U8>(n * sizeOf<Point>())
let p = unsafe room.ptr.cast<Point>()
for (i, v) in points.indexed
  unsafe p.offset(i).store(v)
let rc = unsafe draw(p, n.toCInt)
```

- **A list has no address.** `xs.ptr` of a list is an error, whatever it holds. Copy its items, as `let a: Array<T> = [..xs]`. A slice may be a part of a list, so a function that gives C the address of a `&[T]` lets C read there and not write. A slice that generic code made of a list of small numbers has no address: `s.ptr` of it is a `bug`.
- **A `Bytes` is not lent to C.** `b.toArray` copies it into an array, as one block, and the array is lent. It needs no `unsafe`.

```
let from = data.toArray
let sum = unsafe crc32(0, from.ptr,
  data.size.toCUInt)
```

- `unsafe Bytes.fromPtr(p, n)` copies `n` bytes at the address into a `Bytes`. `unsafe Str.fromCStr(p)` copies the bytes up to the first zero into a `Str`; bytes that are not UTF-8 become U+FFFD, and a null pointer is a `bug`.

**Who frees.** Sendurel never frees what a `Ptr` points at, and a declaration does not say who does. The wrapper holds a pointer that C gave in a `resource`, and its `close` calls the library's function.

```
resource codata Db =
  .exec(sql: Str) | fail: DbError
  .close()

// close calls sqlite3_close
```

## Structs

A data type marked `@layout(C)` has the layout of a C struct with the same fields in the same order.

```
@layout(C)
data Timeval = (sec: CLong, usec: CLong)

extern "C"
  fn gettimeofday(t: Ptr<Timeval>,
                  zone: Ptr<U8>): CInt

var buf = Array<U8>(sizeOf<Timeval>())
let t = unsafe buf.ptr.cast<Timeval>()
let rc = unsafe gettimeofday(t,
  nullPtr<U8>())
let now = unsafe t.load()
print(now.sec)
```

- A struct crosses by pointer, or by value as below.
- The type has one record shape and no type parameters. A field is a number, a `Bool`, a `Ptr<T>`, another type with C's layout or an array of these.
- In Sendurel it is an ordinary value. `unsafe p.load()` reads every field from C's layout, and `unsafe p.store(v)` writes them.
- `sizeOf<T>()` and `alignOf<T>()` give the size and the alignment in bytes.
- The bytes of an array start at a multiple of 8, which is enough for every field type.

### An array in a struct

A field `items: Array<T, 16>` is C's `T items[16]`, whose items are inside the struct.

```
@layout(C)
data Gamepad = (
  connected: Bool,
  buttons: Array<U8, 15>,
  axes: Array<F32, 6>,
)

let pad = unsafe p.load()
print(pad.axes[0])
```

- The number of items is written out and at least 1. `Array<Array<F32, 4>, 2>` is C's `float m[2][4]`.
- `load` copies the items into an array of their own, and `store` writes them back.
- An array is unique, so a type that holds one is too: `store` and a call by value to C take the value over.

### The address of a field

`p.field(.name)` is the address of one field, so that a program reads or writes it alone.

```
let axes = unsafe p.field(.axes)
let first = unsafe axes.cast<F32>()
print(unsafe first.offset(2).load())
unsafe p.field(.connected).store(true)
```

- The names are written out, and a path goes into an inner struct: `p.field(.center.x)`. A stored `KeyPath` is refused.
- The address of an item is that of the array, with `cast` and `offset`.

### Unions

A data type marked `@layout(CUnion)` is a C union: its members are in the same bytes.

```
@layout(C)
data Key = (kind: U32, code: CInt)
@layout(C)
data Motion = (kind: U32, x: F32,
               y: F32)

@layout(CUnion)
data Event = (kind: U32, key: Key,
  motion: Motion, room: Array<U8, 128>)

let e = unsafe p.load()
if e.kind == 768 then print(e.key.code)
unsafe p.store(
  Event(key: Key(kind: 768, code: 27)))
```

- A union is built from one member, by its name. The bytes that the member does not fill are zero.
- `e.key` reads the bytes as that member. Nothing says which member C wrote, so the program finds it out, as C does. It needs no `unsafe`: any bytes are a value of each member.
- So no member is or holds a `Bool`, whose byte would have to be 0 or 1. Use a `U8`.
- A member is not changed alone, by assignment, by `with`, by `!` or by a key path. A program builds the union anew, or writes to `p.field(.key)`.
- A union has no pattern, no defaults, and derives nothing.
- A union, and a struct that holds one, crosses by pointer only.

### A struct by value

A type with C's layout is a parameter or a result as a number is, in a foreign function, in one of `export "C"`, and in the function type of a `Ptr`.

```
@layout(C)
data Vector2 = (x: F32, y: F32)
@layout(C)
data Color = (r: U8, g: U8,
              b: U8, a: U8)

extern "C" lib "raylib"
  @symbol("DrawCircleV")
  fn circle(center: Vector2,
            radius: F32, color: Color)
  @symbol("GetMousePosition")
  fn mouse(): Vector2

unsafe circle(unsafe mouse(), 8.0,
  Color(255, 128, 0, 255))
```

- The compiler puts each part where C takes it on the target: in registers, on the stack, or in a copy whose address is passed. The source says nothing of it.
- C gets a copy. A struct that C writes is a `Ptr<T>`, and never an in-out parameter.
- An argument after `...` is never a struct.
- A struct by value has at most 1,024 bytes. A larger one crosses by pointer.
- On `windows-arm64`, a struct of 9 to 16 bytes that comes after seven words, in a function with `...`, goes half in a register and half on the stack, as the convention says. A function compiled by MSVC or clang does not read it there. Pass such a struct by pointer.

## Variadic functions

A function of C that takes a variable number of arguments is declared with `...` as its last parameter.

```
extern "C"
  fn snprintf(to: Ptr<CChar>, n: CSize,
              fmt: CStr, ...): CInt

let n = unsafe snprintf(to, 200,
  "%d %s", count, name)
```

- An argument after the declared ones is a number, a `Ptr<T>` or a `Str`, which is passed as a `CStr`.
- C's rule for them holds: a whole number narrower than `CInt` is widened to it, and an `F32` to a `Float`.
- A literal there is an `Int` or a `Float`. Where C reads another width, give a value of that type.
- A declaration with fixed parameters for such a function is wrong on some targets, so `...` is always written.

## A function found at run time

Some functions of C are known only when the program runs: a library gives their addresses, or a struct holds them. There are two ways to call one.

`Library.open` of [os](../../std/os/README.md) loads a library by its name, and `find` gives the address of a function in it.

**A pointer is called.** A `Ptr` of a function type is called as a function is, inside `unsafe`.

```
let abs = unsafe find("abs")
  .cast<(CInt) -> CInt>()
let n = unsafe abs(-5)

@layout(C)
data Api = (
  size: CInt,
  log: Ptr<(CStr) -> CInt>,
)
let api = unsafe p.load()
let _ = unsafe api.log("started")
```

- The type has what a declaration has: numbers, `Bool`, `Ptr<T>`, `CStr` parameters, and `...` as the last parameter. `CStr` and `...` stand only in a function type written directly in `Ptr<...>` or `cast<...>`.
- It has no in-out parameter: take a `Ptr<T>`. It has no exits and no `needs`.
- The type is what the program says it is. Nothing checks it against the function at the address.
- A call through a null pointer is a `bug`. No other address is checked.
- Such a call is never `blocking`, and gives no `@lastError`. A `late` block has both.

**A `late` block is filled at run time.** It declares its functions as any `extern` does, and `late "NAME"` in the place of `lib` says that the program finds them.

```
extern "C" late "gl"
  fn glClear(mask: CUInt)
  fn glGetString(name: CUInt): Ptr<U8>

let missing = unsafe bindLate("gl",
  name => unsafe getProc(name))
for name in missing
  print("no function {name}")
unsafe glClear(0x4000)
```

- `bindLate` asks its function for the address of each function of the table, by its name in C. It gives the names that came back null.
- All that a declaration may have holds here: `CStr`, in-out parameters, `...`, `@symbol`, `@lastError` and `blocking`.
- A call of a function that was not found, or before `bindLate` ran, is a `bug` that names the function.
- The name of the table is a literal, of letters, digits, `_`, `-` and `.`. Several blocks may name one table.
- A table belongs to its package, and is one for the process. `bindLate` of another package does not see it. A second `bindLate` asks for each function again.
- Fill a table before other threads call its functions.
- Nothing is linked for a `late` block, and it needs no package of kind `native`.

## Functions that C calls

C may call back into a function it was given. Only a top-level `export "C"` function can be given.

```
export "C" fn byValue(a: Ptr<CInt>,
    b: Ptr<CInt>): CInt =
  unsafe a.load() - unsafe b.load()

extern "C"
  fn qsort(base: Ptr<CInt>, n: CSize,
    size: CSize,
    cmp: Ptr<(Ptr<CInt>, Ptr<CInt>)
             -> CInt>)

unsafe qsort(xs.ptr, 5, 4, byValue)
```

- The name of an `export "C"` function, used as a value, is its address: a `Ptr` of its function type.
- It captures nothing. Its state travels in the pointer that the C function takes and passes back, as a `Kept` below.
- Its parameters and result are types that cross, with no `CStr`, no out-parameter and no `...`.
- It is also an ordinary function, and Sendurel code may call it.
- Two exported functions of one C name in a program are an error, and so is the name `main`. So is the name of a function that the runtime calls, such as `write`: `@symbol` gives the function another name in C.
- `export "C"` stands before one function. It takes no `lib`, no `late` and no `blocking`, which are for an `extern`. A function of an `extern` has no body, and every other function has one, but below `@builtin`.
- A dependency with an `export "C"` needs the grant `native`, as one with an `extern` does.
- Four limits hold inside it, because a continuation cannot be captured across a foreign frame and nothing can unwind one: no exit leaves it, no effect leaves it unhandled, it cannot suspend, and a `bug` in it ends the process. So its signature has no exits and no `needs`.
- C may call it on any thread: the one that made the foreign call, or one that C started. It is written the same.

### A value kept for C

Many functions of C take a pointer beside the function, and pass it back at each call. `Kept` makes such a pointer from any plain value, so a closure travels as well.

```
extern "C"
  fn onEvent(f: Ptr<(Ptr<U8>, CInt) -> ()>,
             user: Ptr<U8>)

export "C" fn event(user: Ptr<U8>,
                    code: CInt) =
  let f = unsafe Kept.at<Int -> ()>(user)
  f(code.toInt)

let k = Kept<keep Int -> ()>(n => print(n))
unsafe onEvent(event, k.ptr)
```

- `Kept(v)` keeps `v` alive, and `k.ptr` is the word for C. `k.release()` lets the value go, and so does `Kept.release(p)` with the word, for a function that C calls when it is done.
- `Kept.at<T>(p)` gives the value. `T` is the type that was kept.
- The word is no address. A word that was released, one that `Kept` did not give, and another type than the one kept are each a `bug` with a message.
- The type is written out where the value is kept and where it is read. It is no type parameter.
- `Kept.at` and `Kept.release` need `unsafe`.
- The value may be read on any thread. To read it takes no lock.
- One function of `export "C"` serves every closure of its type.
- A value that is never released lives until the program ends.
- While a value is kept, a program whose tasks all wait goes on waiting: C may call a function that wakes one.

Where C passes no pointer back, the function has only what a module holds.

## A function in assembly

A function of an `extern` may have its body in assembly. The body is one `asm(...)`, and its text is the whole routine.

```
@when(build.target.arch == X64)
extern "sysv64"
  fn addOne(x: I64): I64 =
    asm(r"""
      lea rax, [rdi + 1]
      ret
      """)

@when(build.target.arch == Arm64)
extern "C"
  fn addOne(x: I64): I64 =
    asm(r"""
      add x0, x0, 1
      ret
      """)

let n = unsafe addOne(41)
```

- **The convention is the one after `extern`.** The arguments come in its registers, the result goes back in its register, and the text ends each way out with `ret`. `"C"` is the convention of the target. On x86-64 `"sysv64"` is that of Linux on every system, so that one text serves Windows too.
- **Numbers, `Bool` and `Ptr<T>`** cross, each in a register. An `Int` does not, as in any `extern`: write `I64`. Those past the registers of the convention are on the stack, where it puts them.
- **A call needs `unsafe`,** and a package that others depend on needs the grant `asm` for the function.
- `lib`, `late` and `blocking` do not stand on such a block, nor `@symbol` or `@inline` on the function.
- **`extern "none"` is the runtime's.** It stands before a routine that follows no convention, which only the code that the compiler writes enters. Anywhere else it is a compile error. A routine that names parameters or a result takes and gives words as a function of the runtime does, and the runtime's code may call it.
- **Only native code runs it.** The interpreter and compile time stop at the call with a bug that names the function. A default in Sendurel serves both, as [Builds and targets](../toolchain/06-builds-and-targets.md) shows.

**The text** is a literal with no insertion, an `embed("sum.s")`, or a `comptime` block that gives a `Str`. Any other expression is a compile error. It has the syntax of Intel on x86-64 and that of ARM on ARM64.

```
extern "sysv64"
  // the sum of the n words at p
  fn sum(p: Ptr<I64>, n: I64): I64 =
    asm(r"""
      xor eax, eax
      1:
      test rsi, rsi
      je 2f
      add rax, [rdi]
      add rdi, 8
      sub rsi, 1
      jmp 1b
      2:
      ret
      """)
```

A function builds the text in a `comptime` block, so that the call shows when it runs:

```
fn steps(n: Int): Str =
  "add rdi, 1\n".repeat(n)
    + "mov rax, rdi\nret"

extern "sysv64"
  fn addFour(x: I64): I64 =
    asm(comptime { steps(4) })
```

- One instruction stands on a line, and `//` begins a comment.
- A label is a number. `1b` is the last `1:` before, and `1f` the next one.
- `.byte` puts bytes in place, for an instruction that the assembler does not know. `.balign n` goes on at a multiple of `n`.
- An instruction the assembler does not know is a compile error with its line.

**A table** is a named argument after the text. It is a `Bytes`, or a `List` of whole numbers of one type, and it starts at a multiple of 64 bytes. The text has its address as `{name}`. In a literal that is not raw, the brace is written `\{`.

```
let squares: List<U32> = [0, 1, 4, 9]

extern "sysv64"
  fn square(i: I64): U32 =
    asm(r"""
      lea rax, [rip + {t}]
      mov eax, dword ptr [rax + rdi*4]
      ret
      """, t: table(squares))
```

On ARM64 two instructions read the address: `adrp x3, {t}`, then `add x3, x3, :lo12:{t}`.

**What the compiler checks.** The assembler knows what each instruction changes, and the compiler follows every way through the jumps. These are compile errors:

- a register that the convention keeps does not have its old value at some `ret`. The text may keep that value on the stack or in another register. On ARM64 `x18` is never changed;
- the stack at some `ret` is not where it was, or two ways meet at a label with the stack pointer in different places. So a loop takes from the stack what it puts there in each round;
- the stack pointer moves by an amount that the text does not write as a number. A text may align it with `and`, and put it back from another register;
- the text uses more than 4,096 bytes of the stack;
- memory below the stack pointer is used;
- the text calls something, or jumps out of itself;
- the text does not end at a `ret` or a jump;
- an instruction that not every processor has, in a function without the mark for it.

What the text does with memory is not checked. That is what the `unsafe` at the call says.

## A block of assembly

An `asm(...)` inside a function is a block: a few instructions in the middle of code in Sendurel. After the text come its operands, and the compiler puts each into a register.

```
@when(build.target.arch == X64)
@cpu(Crc32cNi)
fn step(c: U32, w: U64): U32 =
  unsafe asm(r"crc32 {c:64}, {w}",
    c: inout(reg, c),
    w: input(reg, w))
```

- **A block stands behind `unsafe`,** and a package that others depend on needs the grant `asm` for it.
- **The block has no convention.** Nothing comes in or goes out but the operands, and the text ends at its last line, with no `ret`.
- `asm` is no reserved word. Where a function or a value of that name is in scope, `asm(...)` is a call of it, and no block.
- **Only native code runs it.** The function stands under `@when` for its processor, and a default in Sendurel serves the interpreter and compile time, as for a function in assembly.

**An operand** is a call of one of five words.

| Operand | What it is |
| --- | --- |
| `x: input(reg, v)` | The value `v` goes in |
| `x: output<T>(reg)` | A value of type `T` comes out |
| `x: inout(reg, v)` | `v` goes in, and the register comes out with the type of `v` |
| `x: inout<T>(reg, v)` | The same, and what comes out is a `T` |
| `k: table(t)` | The address of the constant `t` goes in |
| `n: number(16)` | A number known at compile time, written into the text |

- **The first argument is the place:** `reg` for a general register that the compiler chooses, `vec` for a register of floats, or the name of a register, as in `output<U32>(eax)`.
- **`{x}` in the text is the register of the operand `x`,** at the size of its type. `{x:32}` is the same register at another width, in bits. A number is written as it is. Braces around a name that is no operand are an error.
- An operand in `reg` or `vec` has a name. One in a named register may have none, since the text names the register.
- **Each operand has a register of its own.** The compiler takes none that the text names or that another operand has.
- **The types are numbers, `Bool`, `Char` and `Ptr<T>`,** each in one register. `Int` and `Float` are allowed here. An `F32` takes `vec`. A literal that goes in has the type in `<>`, else it is an `Int` or a `Float`.
- **The text may change a register that went in.** After the block the value of the program is as it was: the register was a copy.
- A table and a number follow the rules of a table of a function in assembly, and so does the text: a literal, an `embed` or a `comptime` block.

**The value of the block** is what comes out: nothing, the one value, or a tuple of the outputs in the order they are written.

```
// two values out of named registers
@when(build.target.arch == X64)
fn stamp(): (U32, U32) =
  unsafe asm("rdtsc",
    output<U32>(eax),
    output<U32>(edx))
```

```
let ks: List<U32> = [2, 3, 5, 7]

// a table, a loop and a number
@when(build.target.arch == X64)
fn sum(n: I64): U32 =
  unsafe asm(r"""
    xor {s}, {s}
    1:
    add {s}, dword ptr [{k} + {n}*4 - 4]
    sub {n}, {one}
    jnz 1b
    """,
    k: table(ks),
    n: input(reg, n),
    s: output<U32>(reg),
    one: number(1))
```

**What the compiler works out.** The assembler knows what each instruction changes, so a block lists no register that it changes and no flag. Around a block no value of the program is held in a register. These are compile errors:

- the stack pointer is not where it was at the end of the block, the text uses more than 4,096 bytes of the stack, or it uses memory below the stack pointer;
- the text changes the register of the frame or of the thread: `rbp` and `r15`, and on ARM64 `x29` and `x28`. On ARM64 `x18` is never changed, and `x19` to `x30` are stored before and loaded again;
- the text has a `ret`, calls something, asks the system, or jumps out of itself, or it ends at a jump;
- an instruction that not every processor has, in a function without the mark for it;
- two operands name one register, or an operand names one that no operand may have: the stack pointer, those above, and on ARM64 `x15` and up.

With `.byte` in the text the assembler knows nothing of those bytes. What they do to the stack and to the registers above is not checked.

**`options: [wipe]`** puts 0 into every register that the block changed or got, but those that come out. A block that works on a key leaves none of it behind in a register.

```
@when(build.target.arch == X64)
fn mix(key: U64, x: U64): U64 =
  unsafe asm(r"""
    mov rdx, {key}
    xor rdx, {x}
    mov {r}, rdx
    """,
    key: input(reg, key),
    x: input(reg, x),
    r: output<U64>(reg),
    options: [wipe])
```

- A fault in a block ends the process, as one in any native code does.
- A block leaves the direction flag, the rounding of floats and the x87 registers as they were. The compiler does not check that.

## What the processor has

Two processors of one architecture differ. `cpu.has(F)` asks for a feature as the program runs, and the mark `@cpu(F)` says that a function needs one.

```
@cpu(Crc32cNi)
extern "sysv64"
  fn step(crc: U32, w: U64): U32 =
    asm(r"""
      mov eax, edi
      crc32 rax, rsi
      ret
      """)

fn next(crc: U32, w: U64): U32 =
  if cpu.has(Crc32cNi) then
    unsafe step(crc, w)
  else plainStep(crc, w)
```

- A text uses the instructions that every processor of the target has, and those of the features its function is marked with. A block in a function follows the same rule with the marks of its function.
- `@cpu(Avx2, Fma)` names several. The mark stands on a function of an `extern`, before a whole `extern`, or on a function in Sendurel.
- **A marked function is used only where the program knows of the feature:** in the block of an `if cpu.has(F)`, after an `if not cpu.has(F)` that leaves, or in a function with the same mark. `and`, `or` and `not` are followed, and so are the guard of an arm and the condition of a `while`. Any other use is a compile error.
- What is known there is known in a lambda too, and a marked function may be a value there. The features do not change while the program runs, so the value stays right wherever it goes.
- A feature may hold others: after `cpu.has(Avx2)` a function marked `@cpu(Sse4)` may be called.
- `main` takes no mark, since nothing asks before it.
- The program asks the processor once, at the first question. On the interpreter and at compile time each answer is `false`, and so it is for a program run with `SNDL_CPU=plain`. A test uses that to run the code in Sendurel.

| Feature | On x86-64 | On ARM64 |
| --- | --- | --- |
| `Sse4` | SSSE3, SSE4.1, SSE4.2, `popcnt` | never |
| `Avx2` | AVX2, and the system keeps the wide registers. Holds `Sse4` | never |
| `Fma` | the product and sum in one step. Holds `Sse4` | always |
| `Avx512` | AVX-512 F, BW, DQ and VL. Holds `Avx2` and `Fma` | never |
| `Bmi` | BMI1, BMI2, `lzcnt` | never |
| `AesNi` | AES-NI. Holds `Sse4` | FEAT_AES |
| `ClMul` | PCLMULQDQ. Holds `Sse4` | FEAT_PMULL |
| `WideAesNi` | VAES and VPCLMULQDQ. Holds `Avx2`, `AesNi` and `ClMul` | never |
| `Sha1Ni`, `Sha256Ni` | SHA-NI. Hold `Sse4` | FEAT_SHA1, FEAT_SHA256 |
| `Sha512Ni` | never | FEAT_SHA512 |
| `Crc32cNi` | `crc32` of SSE4.2 | FEAT_CRC32 |
| `Crc32Ni` | never: `ClMul` does it | FEAT_CRC32 |

The assembler has no instruction yet for `Avx2`, `Fma`, `Avx512` and `WideAesNi`. A text writes those as `.byte`, which is not checked for a feature.

## Tasks and threads

- **A foreign call holds its thread** until C returns. No other task of that thread runs meanwhile, and a cancel waits for the call.
- **`blocking`** after `extern "C"` marks the calls that may take long: a read, a wait, a query. The scheduler may then run the thread's other tasks elsewhere. A call that is not marked and takes long stalls the tasks of one thread, and nothing else. `background` of `std/sync` around such a call gives it a thread of its own.
- **C runs on the system stack of its thread,** not on the small stack of a task. A call from a task switches to it and back.
- **A function that C calls may run tasks of its own.** It gives itself `Async` with a provider, and those tasks end before it returns. The other tasks of its thread wait meanwhile, as they do for the foreign call around it.
- **On a thread that C started, it may do the same.** The runtime sets the thread up at its first such call, which takes longer than a later one. On Linux and macOS the thread no longer gets the signals that the runtime handles, such as Ctrl+C: another thread does.
- **The process ends with `main`,** also while C calls a function on another thread. That function is cut off, and its cleanups do not run.
- **A function on a sound thread, or another that must be on time,** should take no memory and not wait. Nothing checks that.

```
extern "C" blocking
  fn sleep(seconds: CUInt): CUInt
```

Not in the language: a bit field in a struct.
