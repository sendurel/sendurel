# Builds, targets and native libraries

Build inputs live in the manifest, not in source. There is no preprocessor, and code that exists on one platform only is isolated in its own files.

**Build-time variables** are declared in the manifest with a type and a default. Code reads them as compile-time constants. Not in version 0.1: a build refuses the key, as [The manifest](04-manifest.md) says.

```
// manifest
[vars]
telemetry = false
apiBase   = "https://api.example.com"

// code
if build.vars.telemetry then
  startTelemetry()
```

- The branch not taken is removed from the binary.
- Compile-time code has no effects, so it cannot read the environment. Every build input is in the manifest, which keeps builds reproducible.
- Secrets are runtime configuration, never build variables.

**Target platforms** are handled with providers selected per target.

```
// src/fs/linux.sndl
@file:when(build.target.os == Linux)

given Fs =
  .open(path) => ...

// src/fs/windows.sndl
@file:when(build.target.os == Windows)

given Fs =
  .open(path) => ...
```

A file marked `@file:when(...)` is compiled only for matching targets. It is the same `@when` annotation that tests use, applied to a whole file, with a narrower condition: which files a module has depends on the target alone. Its condition compares `build.target.os` or `build.target.arch` with `==` or `!=`, and `and`, `or` and `not` join such comparisons. Another condition is a compile error. Both files belong to module `fs`, the module that declares the effect `Fs`, and each target gets exactly one `given Fs`.

The example shows the form for an effect with a default provider. `Fs` itself has none: `main` is given `Env` and `Console` only, and installs `Fs` with `with`, as Packages says. The host's provider is the value `fs.hostFs`, marked `@builtin`, so the compiler supplies it for each target.

**Any declaration can differ by target** the same way. Files marked `@file:when` may each declare the same name, a value, a function or a type. Each target compiles exactly one of them, and every one has the same type. Two whose conditions hold for one target are a compile error, and so is none.

```
// src/term/unix.sndl
@file:when(build.target.os != Windows)

pub let lineEnd: Str = "\n"

// src/term/windows.sndl
@file:when(build.target.os == Windows)

pub let lineEnd: Str = "\r\n"
```

**A declaration with no condition is the default** beside its versions. A target takes the version whose condition holds, and the default where none does.

```
fn turned(x: U32): U32 = plain(x)

@when(build.target.arch == X64)
fn turned(x: U32): U32 =
  unsafe bswap(x)
```

- The interpreter and compile time always take the default. So a function in assembly has a twin in Sendurel that both can run.
- The versions may stand beside the default or in files marked `@file:when` of its module.
- They have one signature: the same parameters, result, exits, effects, `pub` and `@cpu`. A call may reach any of them.
- It holds for functions of Sendurel, and for a value whose versions are in files of their own. A function of an `extern`, a given and a test have no default.

- Application code uses `Fs` and never mentions the operating system.
- A capability that exists on one platform only, such as the Windows registry, is an effect whose provider file exists only there. Using it elsewhere is a compile error unless a fallback provider is supplied.

**Small differences** need no module. `build.target` is a compile-time constant, so an ordinary `if` or `match` on it works anywhere, and the branch not taken is removed.

```
let newline = match build.target.os
  Windows => "\r\n"
  _       => "\n"

let separator =
  if build.target.os == Windows then "\\"
  else "/"
```

Every branch is type-checked on every target, so a mistake in the Windows branch is caught when building on Linux. The cost of that rule is that a branch can only use things that exist on all platforms. A call to an API that exists on one platform only belongs in a file marked `@file:when`.

**Native libraries** come from a `native` package, and are bound in one wrapper module.

```
// manifest
[dependencies]
"ext/sqlite3" = { version = "3.45",
  grant = ["native"] }

// module
extern "C" lib "sqlite3"
  fn sqlite3_open(path: CStr,
      db: !Ptr<Sqlite3>): CInt

pub fn open(path: Path): Db
    | fail: DbError =
  ...
```

- The wrapper turns return codes into exits and handles into `use` resources. The rest of the program never sees `unsafe`.
- A package that depends on one that links native code or uses `unsafe` must grant it, in the line of its manifest.
- The declarations of a C library are ordinary source. A separate tool may write them from a header, and its output is committed. The toolchain reads no C.
- The `native` package carries the built files, one folder for each target, under `native/` of its archive, with the library's license. The toolchain builds no C, and the user needs no C compiler. [The manifest](04-manifest.md), "[native]", has its keys.
- Cross-compiling needs nothing installed. A package serves the targets its author built files for.

**How a library is found.** `lib "NAME"` is looked up among the packages that the declaring package depends on directly: the one of kind `native` whose `[native]` has that `lib`.

| The library | Links on |
| --- | --- |
| Static, in the package | Linux, with musl and with glibc |
| Shared, in the package | Linux, when the program loads libraries |
| Shared, of the system | Linux, when the program loads libraries, Windows, macOS |

- **With no `lib`,** a function is one of the C library of the target: musl or glibc, `ucrtbase.dll`, `libSystem`.
- **The system DLLs of Windows need no package.** `extern "C" lib "kernel32"` is enough, and so for `user32`, `ws2_32`, `advapi32` and the others of the system.
- **A package says its way for each target.** A library can be static on Linux and the system's own on macOS. [The manifest](04-manifest.md), "[native]", has the keys.
- **A library that a package carries is read at the build,** a static one and a shared one. A declared function that is not in it is an error at the declaration.
- **A shared library of the system is not read at the build.** The program names the file, and the system's loader finds it at the start. A name that the library does not have shows then, with the loader's message.
- **A self-contained program for musl loads no shared library.** It is one static file. The build stops and says to build for glibc, to use a static library, or to build on the system. A program for glibc loads libraries, and so does one for musl that is built on the system. In a self-contained one, `Library.open` takes `notFound` as the program runs.

**A carried shared library goes beside the program.** The build copies the file into the folder of the program, and the program looks for it there first.

```
out/bin/app
out/bin/libvendor.so
```

On Windows the file is `vendor.dll`, and on macOS `libvendor.dylib`.

```
$ sndl build
build: beside the program, and needed where
it runs: out/bin/libvendor.so
```

- It is the same in every folder a build writes: `out/bin/`, `out/debug/` for `sndl run` and `out/test/` for `sndl test`.
- The program names the file by its own name, and looks in its own folder before the folders of the system. A program for macOS looks in its own folder alone.
- A dynamic library for macOS must be signed, at least ad hoc, or the system does not load it. The build copies the file as it is.
- Someone who copies only the program gets the loader's message at the start.
- Two packages that carry a file of one name are an error, since one folder holds them.

**What a self-contained build takes.** Self-contained means that nothing must be installed for the program to run. Such a build takes:

- a static library;
- a carried shared library, which goes beside the program;
- a library of the system that is a part of the system itself: a DLL that every Windows has, a path under `/usr/lib/` or `/System/` of macOS, and on Linux the files of glibc itself, for a glibc target.

Any other library of the system stops the build. The message names the package and the line to write:

```
src/zlib/raw.sndl:4:16: the library `z` of
the package `ext/zlib` is libz.so.1, which
somebody must install on the machine that
runs the program, and a self-contained
build takes no such library: write
link = "system" under [build.linux] in
package.toml [LIB]
```

**A build on the system** may need what is installed. It takes any library of the system. Where a package's section has `system`, the program names that file, and the carried file is left out.

| The package has | Self-contained | On the system |
| --- | --- | --- |
| Static | Linked in | Linked in |
| Static, and `system` | Linked in | The system's copy |
| Carried, shared | Beside the program | Beside the program |
| Carried, shared, and `system` | Beside the program | The system's copy |
| Of the system, a part of it | Named | Named |
| Of the system, installed | Refused | Named |

- **One name of C is one function in a program.** Two declarations that take it from two libraries are an error.
- The static library is built as position-independent code. What the linker cannot link is refused by name: a library built without `-fPIC`, one that picks functions at the start of the program (`ifunc`), and C++ with exceptions.
- On glibc, a static library's own calls into the C library are bound when the program starts. One that uses threads needs glibc 2.34.
- A static library says which other libraries of the system it calls with `needs`. A program for glibc names them. One for Windows imports each function from the DLL that has it, and one for macOS loads each library.
- A static library for Windows is built for the universal C runtime alone, as llvm-mingw and GCC of MinGW build. One that Visual C++ built with its usual switches asks for the static part of Microsoft's runtime, which the toolchain does not carry: the link names what is missing.
- The code that C runs before `main` runs: `.init_array`, `.CRT$XC` and `.ctors` of Windows, `__mod_init_func` of macOS. The probe of the stack that a C compiler calls for a large frame is in the linker. Other helper functions of a compiler, as a division of 128 bits, are not: a library brings them in its own archive.
- A static library may have variables of a thread on every system. For Windows the archive brings the table that names them, `_tls_used`, as the start files of MinGW do.
- An archive for Windows may hold the records of an import library. Each says which DLL has a name, so `needs` need not list that DLL.
- Code of C for the end of the program does not run on Windows, where `.dtors` is left out, and stops the link for macOS.

```
src/zlib/zlib.sndl:3:16: no package gives
the library `z`: it comes from a package of
kind `native` whose [native] says lib = "z";
write a line for that package under
[dependencies] in package.toml [LIB]
```

## Debug and release

A build has one of two modes, `debug` or `release`.

- **A program means the same in both, and is as safe.** Every check of the language is in both: an index, a whole number that overflows, a division, a cast, a full stack. So are `assert`, the order of evaluation, the results of floats, when memory is freed, and the marks of the program. A test that passes in one mode passes in the other.
- **The modes differ in what serves the developer:** how long a build takes against how fast the program is, and the data for a debugger.
- **Code sees the mode as `build.debug`,** and in no other way. Nothing in core or the standard library changes a result by it.
- **`debugPrint` is the one exception.** A release build prints nothing for it, and leaves out a `debugPrint` that stands on a line of its own, with its argument. Such a line may only look at things, so the rest of the program does the same in both modes; a bug in its argument ends a debug build only. Two changes in such an argument are not seen, and a release build leaves them out: one to a `Shared` cell, and one by a local function that changes a variable it captured. Bugs and assertions has the rule.

| Command | Mode | Writes to |
| --- | --- | --- |
| `sndl build` | release | `out/bin/` |
| `sndl run` | debug | `out/debug/` |
| `sndl test` | debug | `out/test/` |

`--release` and `--debug` name the other mode on each of the three. `sndl check` and `sndl eval` are debug.

```
sndl build            // out/bin/app
sndl build --debug    // out/debug/app
sndl run --release
sndl test --release
```

```
@when(build.debug)
fn checkTree(t: Tree) = assert t.balanced

@when(not build.debug)
fn checkTree(t: Tree) = ()
```

- The modes are fixed. A manifest sets up none and adds none, and the keys of `[build]` hold in both.
- Both modes run the same passes and make the same code. A program that does not read `build.debug` has the same bytes in both.
- A module that does not read `build.debug` is built once for both.

## A debugger

A program for Linux or Windows holds what gdb, lldb and a profiler such as `perf` read: the line of each instruction, the name of each function, and how to find the caller of each frame. The format is DWARF, version 4.

```
gdb out/bin/app
(gdb) break invoice.sndl:12
(gdb) run
(gdb) backtrace
#0  billing.invoice.total ()
    at src/billing/invoice.sndl:12
#1  billing.main ()
    at src/billing/main.sndl:7
```

- **A function is named by its module and its own name,** as `billing.invoice.total`. A function inside another has both names, `total.line`, and a block of code inside a function its number, `total$3`. The code that starts a program has the name of `main` of its module, whose body it often holds; beside a `main` that stayed a function of its own it has a number, as `main$6`. A test is `test "name"`.
- **A path is the one a bug's trace shows:** from the package's folder, as `src/billing/invoice.sndl`, or from the toolchain's, as `std/core/src/core/list.sndl`. No path of the machine that built the program is in it, so the same source gives the same bytes anywhere. Start the debugger in the package's folder, or tell it where the sources are.
- **The callers are found across the segments of the stack.** From a generator, a task or a waiting block, the frames go on with the code that waits for it. gdb shows the place where the stack changes as `<signal handler called>`.
- **The runtime's functions have names and frames and no lines,** so a step goes over them.
- **A function that was put into its caller has no frame of its own.** Its lines show under the caller, and those of another file as the line of the call.
- **A profiler finds the callers by the frame pointers,** `rbp` or `x29`: `perf record -g`. The rules of the frames are in `.debug_frame`, which gdb and lldb read. A tool that reads only `.eh_frame`, as `perf record --call-graph dwarf` does, sees one frame.
- **Values and types are not described.** A debugger shows no variable.
- `sndl build --strip` leaves all of it out, with the table of names, as `symbols = false` in the manifest does. A bug's trace is the same without it.
- A program that lld links has none of it.

- **On Windows** gdb and lldb read it from the program's file. Visual Studio and WinDbg read a `.pdb`, which is not written. lldb on Windows takes the callers from the unwind information of Windows, which cannot say that a generator's or a task's caller is on another stack: there its list ends at `sndl_gen_entry`. gdb goes on.

- **On macOS** it is in a segment `__DWARF` of the program's file, which is not loaded. lldb reads it there, with no `.dSYM` beside the program. It is not tested on a Mac yet.

## Executables and the system interface

An `app` is built in one of two ways, on every platform.

| | Self-contained | On the system |
| --- | --- | --- |
| Linux | static, with musl inside | dynamic, on the machine's glibc or musl |
| Windows | the system DLLs only | the same, and DLLs of the libraries |
| macOS | `libSystem` only | the same, and dylibs of the libraries |
| C libraries | linked in | linked in, or shared files |
| Loading a library by name at run time | not on Linux | yes |
| Runs in an empty container | yes | no |

```
[build.linux]
link = "self-contained"  # or "system"
```

`link = "system"` chooses which libraries a build may take; "Native libraries" above has the table. It does not change the C library of a Linux program: a program over glibc is built with `--target linux-x64-glibc` or `--target linux-arm64-glibc`.

With a musl target, a build on the system makes a program with no C library inside. It loads the machine's musl, as the programs of Alpine do, and other shared libraries with it. It runs where musl is installed: its loader is `/lib/ld-musl-x86_64.so.1`, or `/lib/ld-musl-aarch64.so.1`.

- **Self-contained is the default.** The result needs nothing installed: one file, or a program with the shared libraries that its packages carry beside it.
- **On the system** is for a program with a GUI, a driver, or a library that exists only as a shared file.
- The same source builds both ways, and `std` behaves the same in both.
- If a library must be installed on the machine, a self-contained build fails and names it. The tool does not switch by itself.
- Everything of Sendurel is linked statically in both: the program's packages, its dependencies and the runtime, which holds the scheduler, reference counting and continuation support.

**On macOS the target is arm64.** A program should run from macOS 11 on, and is tested on macOS 26. The program links against `libSystem` and is position independent.

**On Windows the runtime calls the documented system DLLs,** `kernel32` and `ucrtbase`, imported by name, and `bcrypt`, which it loads from the folder of the system. So a DLL that somebody puts beside a program is not taken in place of one of these. It takes a few functions of `ntdll`, the layer below, for the owner and the group of a file; Windows takes that DLL from its own folder too. For a DLL that a program names with `extern "C" lib`, Windows looks beside the program first, but for a few of its own.

**Every Linux program stands on a C library.** A thread that C code runs on must be made by the C library, so the runtime has one bottom layer, over a C library, and a program does not change it when it adds a native dependency. Self-contained, that library is musl, carried inside the file. The runtime makes no raw system calls of its own; that may come back later as a speed-up that changes no behavior.

**The output has one of two shapes.**

| Shape | When |
| --- | --- |
| One file | everything is linked in |
| A folder | a shared library is brought along. It lies beside the program |

A single file that unpacks its shared libraries at first start is not offered.

**Cross-compiling needs only a target setting.** The toolchain carries what each target needs as data: musl built for each Linux target, the list of glibc's names, and the names that each DLL of Windows gives. A call into a Windows system DLL needs only the names in its `extern` declaration, and a shared library of another system only the file's name in its package. One case does not cross: a `.lib` built with Microsoft's compiler that wants Microsoft's static runtime links only on Windows.

**The linker.** The toolchain has a linker of its own, written in Sendurel. It links every target, and signs a program for macOS itself.

- The variable `SNDL_LINKER=lld` makes LLVM's lld link in its place.
- lld is the program `SNDL_LLD` names, or `ld.lld`, `lld-link` or `ld64.lld` on the path.
- musl for a static Linux program is carried under `vendor/`. `SNDL_MUSL` names another folder of it.
- The names that the DLLs of Windows give are in `vendor/windows/names.txt`, a text file. The linker reads it when a static library goes into a program for Windows, to find the DLL of each function that the library calls.

**macOS.** A program for macOS is linked by the tool and signed ad hoc, with the hardened runtime. It runs on the Mac that built it and on others, but it carries no name of a developer.
