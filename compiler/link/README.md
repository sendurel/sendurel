# link

Linking a program for Linux and Windows, on x64 and arm64, and for macOS on arm64. The library has a linker of its own, written in Sendurel, and it can run lld in its place. No file of the host is read, so any host links for any target. A static program on Linux takes musl from the toolchain. The repository carries musl under `vendor/`. lld is one on the machine.

Its programs run on macOS. The checks here need no Mac: they run the programs in a loader that stands in for macOS, and read them.

The own linker links every program. With the variable `SNDL_LINKER` set to `lld`, lld links it.

```
import sndl/link
```

```
// src/app/build.sndl
import std/fs { Fs }
import std/os { Process, Env }
import sndl/link
import sndl/link { Job }

fn linkApp(objs: List<Str>)
    | bad: Str
    needs Fs, Process, Env =
  let job = Job(link.LinuxX64, objs,
    "out/app", "", 0, true, link.Musl)
  link.link(job)
    on bad(e) => exit bad(e.text)
```

## The own linker

`image` gives the bytes of the program, with no effect: it starts no process and reads no file.

```
// src/app/build.sndl
import sndl/link
import sndl/link { Job, LinkError }

fn program(objs: List<Bytes>)
    : Bytes | bad: LinkError =
  let job = Job(link.LinuxX64, [],
    "", "", 0, true, link.Glibc)
  link.image(job, objs, link.noFiles)
```

It links what the compiler makes, the C library, and static libraries of C.

- **Objects.** ELF objects of x86-64 or ARM64. For Windows, COFF objects too; an ELF object is taken as COFF (`coffOf`).
- **Names.** A name has one definition. A weak one gives way to another. Two that are not weak stop the link.
- **musl.** A member of `libc.a` goes in only when a name needs it. `LibcFiles` holds the start file, `crti.o`, `crtn.o` and the archive as bytes; `libcFiles` reads them from the folder of musl.
- **glibc and the DLLs.** A name that no object defines comes from `systemNames`. No stub or import library is written: the program's own tables name the library, the name and its version.
- **Static libraries.** `Job.archives` names them, and `image` takes their bytes as `Library`; its members are objects of the target's own format. A member goes in when a name needs it, and the archives are searched in order, the C library last, until no member is added. On glibc a name that only such a member uses comes from `libc.so.6` or `libm.so.6`.
- **Static libraries for Windows.** `windowsImage` takes the COFF members. A section that a second member defines again (COMDAT) is left out. A function asked for by its slot, `__imp_f`, gets a slot of the program's own. When a member has `.CRT$XC` or `.ctors`, the entry is a routine of the linker that calls those functions and goes on at the job's entry. The probe of the stack, `___chkstk_ms` and `__chkstk`, is the linker's. A name that nobody has is looked up in the list of the names that each DLL of `windowsLibraries` gives: first in `ucrtbase.dll`, then in the DLLs of `Job.needs`. The list is a file of the toolchain, `vendor/windows/names.txt`, and no part of the program. `image` takes its text as `dllNames`; `link` reads the file when a static library goes into a program for Windows. A link that has to look a name up and has no list is an error that names the file.
- **Import records and variables of a thread, for Windows.** A member that is the short record of an import library says which DLL has a name, and that DLL is imported for it; neither `Job.needs` nor the list is asked. The parts of a section, `name$suffix`, go in the order of their suffixes. `.tls` holds the first bytes of the variables of a thread, and `.CRT$XL` and `.CRT$XD` the functions that Windows calls for each thread. When a member defines `_tls_used`, as the start files of MinGW do, the program's table of thread variables names it. On ARM64 the offsets in a section and the branches on a condition or on a bit are linked. `.dtors`, the functions of C for the end of the program, are left out.
- **Static libraries for macOS.** A member is a Mach-O object, and the index is the one that macOS writes, `__.SYMDEF`. `elfOfMacho` (`machoelf.sndl`) makes the ELF object that it stands for, so it links as the compiler's own objects do; the tables for unwinding are left out. A variable of a thread keeps its entry in `__thread_vars` and its first bytes in `__thread_data` or `__thread_bss`: dyld gives each entry its routine when the program starts, and code takes the address of an entry and does not load it. The entries are aligned at 8 at least, and the first bytes of the variables at the larger alignment of `__thread_data` and `__thread_bss`, since the place of a variable counts from there. A name that nobody has comes from libSystem, or, with `Job.needs`, from any library that the program loads (a flat lookup).
- **What a program does not use of a static library is left out.** A section of code or data of a member stays only when something that stays names it. An entry for unwinding stays with its function and keeps nothing by itself: the entries of `.eh_frame` are taken out one by one, with a shared record that no entry goes by any more, and the entries of `.pdata` and `.xdata` go with the section of their function. The lines for a debugger keep nothing. A table that runs code at the start, `.init_array`, `.CRT$XC` or `.ctors`, runs when the program reaches its member in any way: by code, by data in a section of any name, by a variable of a thread or by a common symbol. A member that only code left out names runs none. The start files' table of thread variables for Windows, `_tls_used`, stays when a variable of a thread does.
- **What gcc and clang write.** The largest common symbol of a name wins. The first group of a name is kept. `.init_array.N` runs by priority. A variable of a thread is reached from the thread's pointer: each longer way to one is made a plain sum. The `.debug_` sections of a static library are left out.
- **Not linked.** An ifunc, `.ctors`, objects built with `-flto`, code that is not position independent in a program that is, and objects of another machine. Each stops the link with a message that names the member.

A Linux program has these parts, each kind of memory on pages of its own:

| Memory | Sections |
| --- | --- |
| Read only | the tables for the loader, `.rodata`, `.eh_frame_hdr`, `.eh_frame` |
| Code | `.init`, `.text`, `.fini`, `.plt` |
| Written at start, then read only | `.init_array`, `.fini_array`, `.data.rel.ro`, `.dynamic`, `.got` |
| Data | `.data`, `.bss` |

- An imported function is called through a stub in `.plt`, which jumps through the name's slot in `.got`. The loader fills every slot at start. Nothing is bound later.
- A position independent program lists each address the loader must move in `.rela.dyn`. One in read-only memory stops the link.
- `.debug_*` sections of the objects are kept and relocated. A `.symtab` names the symbols, for a debugger, unless the job's `symbols` is false.
- When no object has a `.debug_info` and the job's `debug` is true, the linker writes the sections of DWARF 4 itself (`dwarf.sndl`): `.debug_abbrev`, `.debug_info`, `.debug_line`, `.debug_ranges`, `.debug_aranges` and `.debug_frame`. It reads the section `.sndl_debug` of each object, which names each function by its symbol and gives its name, file, lines and the rules of its frame, and writes them with the final addresses, only for the functions that stay. The section itself is not in the program. The frame of `sndl_gen_entry`, whose caller is on another stack, goes by a shared record with the mark of a signal's frame. The sections are not loaded, and the same objects give the same bytes.
- `.note.gnu.build-id` has the build id: 16 bytes, a hash of the whole file as it is with zeros in their place. A debugger finds the file by it, and the `sndl` tool names itself by it.
- Sections are not merged by content. A section of the job's own objects, of musl or of a static library that nothing reaches is left out.

A program for Windows leaves out what nothing reaches from the entry, in the ELF objects it takes. A COFF object is kept whole.

A section `.pdata` of an ELF object, the entries that say how to unwind a function, is kept with the function and does not keep it. The linker sorts the entries by address. A relocation `R_X86_64_32` in it is an address from the base of the program.

A Windows program has `.text`, then the read-only sections and `.idata`, then `.data` and `.bss`, then `.reloc`. After it come the sections of DWARF that the linker writes from the `.sndl_debug` of the objects, as for Linux, unless the job's `debug` is false. Each starts at the next page of the addresses, so there is no gap, and is not loaded; its long name is in the table of strings. An object of ELF written as COFF keeps its `.sndl_debug` as a section that is no part of the program.

- An ELF object becomes COFF section by section. `.rodata` and `.data.rel.ro` go to `.rdata`, `.data` to `.data`, `.bss` to `.bss`. `R_X86_64_64` becomes `ADDR64`; `PC32` and `PLT32` become `REL32`, the addend written into the field; `GOTPCREL` becomes `REL32` to the slot `__imp_name`.

- The parts of a section named `name$suffix` go into `name`.
- COFF counts up to 65,279 sections in its usual form. An object with more is made in the large form (`bigobj`), which the linker also reads.
- A call of `name` goes through a stub at the end of `.text`; a use of `__imp_name` reads the slot.
- The program loads at any address (`DYNAMIC_BASE`, `HIGH_ENTROPY_VA`) with its 64-bit addresses in `.reloc`, and no data runs (`NX_COMPAT`).
- `.debug_*` sections are left out. The time stamp is zero.

The same objects give the same bytes.

With `SNDL_LINK_MAP` naming a file, a Linux link writes its map there: the address of each section, symbol and slot of the job's objects.

## How a link for macOS goes

- The objects are read as for Linux, and each name that none defines is looked up, with the `_` of C before it, among the names of `libSystem.B.dylib`.
- The sections that the entry reaches go into three segments: `__TEXT` for code and data that never changes, `__DATA_CONST` for the pointers to names and for data that is read only once its addresses are set, and `__DATA` for the rest. Each starts at a page of 16 KB.
- Before `__LINKEDIT` stands `__DWARF`, when the job's `debug` is true and an object has a `.sndl_debug`: the sections of DWARF as for Linux, named `__debug_info` and so on. It has bytes in the file, no size in memory and no rights, and each section is marked as a debugger's (`S_ATTR_DEBUG`), so nothing of it is loaded. The fixups count it among the segments, with nothing to set. It is not tested on a Mac.
- `__LINKEDIT` holds the chained fixups, the names the program gives others (`__mh_execute_header` and the entry), the starts of the functions, the symbols and the signature, in the order dyld wants them.
- Refused, each with a message: thread-local storage, a section of start or end routines (`.init_array`), `.eh_frame`, and an address in data that is not at a multiple of 4.

## How a link with lld goes

- The objects are read, and each name that they use and none of them defines is looked up among the system's names (`systemNames`), or with musl among the names of the index of its `libc.a`.
- With musl, the program is static: musl's start files and `libc.a` are linked in, and nothing is loaded at run time.
- With glibc, each library needed gets a stub: a shared object with the names and versions of glibc's `libc.so.6` or `libm.so.6`, and no code. The program needs the real library at run time.
- On Windows, each DLL needed gets an import library: an archive with one short import member for each function.
- On macOS, the program gets a text stub of `libSystem.B.dylib`, the `.tbd` that ld64 reads.
- A routines object goes first: with glibc `_start`, which calls `__libc_start_main` with `main`, and `atexit`; with musl `sndl_relro`, which makes relro read only; on Windows `snprintf`, which the UCRT has only in its headers, and `sndl_teb`, which gives the address of the thread's block.
- A name that no object and no system library defines stops the link before lld runs.

## Types

```
pub data Target =
  | LinuxX64 | LinuxArm64
  | WindowsX64 | WindowsArm64
  | MacosArm64

pub data Libc = | Musl | Glibc

pub data Job = (
  target: Target,
  objects: List<Str>,
  output: Str,
  entry: Str,
  stack: Int,
  pie: Bool,
  libc: Libc,
  shadow: Bool = false,
  home: Str = "",
  foreign: List<Foreign> = [],
  archives: List<Str> = [],
  symbols: Bool = true,
  needs: List<Str> = [],
  beside: Bool = false,
  loads: Bool = false,
  debug: Bool = true,
)
```

- `shadow` marks a program for Windows as one that works with shadow stacks, as `/CETCOMPAT` does. Windows then stops it at a `ret` that does not go back to its call. It is false unless given.
- `entry` "" is `_start` on Linux and `_main` on macOS. Windows has no default.
- `stack` 0 leaves the system's size of the stack.
- `pie` makes a Linux program position independent. Its objects must be. A program for macOS always is.
- `libc` is the C library of a Linux program. Other targets ignore it.
- `home` is the folder of the toolchain, where musl is looked for, or "".
- `foreign` are the functions of C that the program declares, each with its shared library.
- `archives` are the files of the static libraries, for the own linker only.
- `needs` are shared libraries of the system that the static libraries call. A program for glibc names each, after those whose names it uses. For Windows they are DLLs, as `kernel32.dll`, and for macOS full paths.
- With `beside`, a program that loads libraries looks for them in its own folder first: a run path of `$ORIGIN`.
- With `loads`, a program for musl has no C library inside. It names musl's loader and asks for the C library's names from `libc.so`, with no versions, as a program of Alpine does. Its start is the one of a program for glibc.
- Without `symbols`, a program for Linux or macOS holds no names of its own functions and data. One for Windows never does.
- Without `debug`, the own linker writes no lines and frames for a debugger.

`Kit` is what the toolchain carries for a link: the folder of musl and the names its `libc.a` defines. `noKit` is empty, for a link that needs none.

`Plan` is the work of a link: the inputs to write, as `Input` (a name and bytes), and the program to run with its arguments. `LinkError` has a text, and the names no library defines when that is why.

`Member` is a member of an archive, with the symbols that go in its index. `Export` is a name of a stub library with its version. `SystemName` is a name with its library and version.

## Functions

```
link(job: Job) | bad: LinkError
    needs Fs, Process, Env
image(job: Job, objects: List<Bytes>,
    files: LibcFiles,
    libs: List<Library> = [],
    dllNames: Str = "")
    : Bytes | bad: LinkError
linuxImage(job: Job,
    objects: List<Bytes>,
    files: LibcFiles,
    libs: List<Library> = [])
    : Bytes | bad: LinkError
windowsImage(job: Job,
    objects: List<Bytes>,
    libs: List<Library> = [],
    dllNames: Str = "")
    : Bytes | bad: LinkError
macosImage(job: Job,
    objects: List<Bytes>,
    libs: List<Library> = [])
    : Bytes | bad: LinkError
libcFiles(pie: Bool,
    arch: Str = "x64", home: Str = "")
    : LibcFiles | bad: LinkError
    needs Fs, Env
plan(job: Job, objects: List<Bytes>,
    dir: Str, kit: Kit)
    : Plan | bad: LinkError
muslKit(arch: Str = "x64",
    home: Str = "")
    : Kit | bad: LinkError
    needs Fs, Env
muslNotice(arch: Str, home: Str)
    : (Str, Str) needs Fs, Env
carriedMusl(arch: Str): Str
carriedDllNames: Str
dllNames(home: Str = ""): Str
    needs Fs, Env
carriedPath(rel: Str): Str | none
    needs Fs
variable(name: Str): Str | none
    needs Env
isLinux(t: Target): Bool
isWindows(t: Target): Bool
archName(t: Target): Str
undefinedOf(t: Target,
    objects: List<Bytes>)
    : List<Str> | bad: LinkError
systemNames(t: Target): List<SystemName>
runtimeLibrary(t: Target, name: Str)
    : Str
lldName(t: Target): Str
lldFlavor(t: Target): Str
archive(ms: List<Member>): Bytes
readArchive(b: Bytes)
    : List<Member> | bad: ArchiveError
archiveIndex(b: Bytes)
    : List<Str> | bad: ArchiveError
sharedNames(b: Bytes, t: Target)
    : List<Str> | bad: LinkError
importMember(dll: Str, name: Str,
    kind: ImportKind,
    arm: Bool = false): Member
importLibrary(dll: Str,
    names: List<Str>,
    arm: Bool = false): Bytes
stubLibrary(soname: Str,
    exports: List<Export>,
    machine: U16 = elf.emX64): Bytes
textStub(installName: Str,
    names: List<Str>): Bytes
elfHash(name: Str): Int
linuxStart(): Bytes
linuxStartArm(): Bytes
muslStart(): Bytes
muslStartArm(): Bytes
windowsStart(): Bytes
windowsStartArm(): Bytes
isElf(b: Bytes): Bool
coffOf(b: Bytes): pe.File | bad: Str
objectFile(b: Bytes): pe.File | bad: Str
machoOf(b: Bytes)
    : macho.File | bad: Str
```

- `link` with the own linker reads the objects, calls `image`, writes the program, and marks it as a program with `chmod`. A program for Windows is marked so that WSL starts it; a host with no `chmod` leaves it as it is.
- `image` is `linuxImage`, `windowsImage` or `macosImage` by the job's target. `files` is `noFiles` unless the link is static.
- `plan` works everything out for lld and touches nothing. lld takes only COFF objects for Windows: an ELF object stops `lld-link`.
- `objectFile` reads an object for Windows: COFF as it is, ELF through `coffOf`.
- `muslKit` reads the folder that the variable `SNDL_MUSL` names, or `vendor/musl/<arch>` of the toolchain (`home`, or `SNDL_HOME`) or of the repository. It holds musl's `libc.a`, `crt1.o`, `rcrt1.o`, `crti.o` and `crtn.o` for that processor.
- `carriedPath` finds a path of the repository from the working folder or a folder above it. `carriedMusl` is the path of musl, and `carriedDllNames` that of the names of the DLLs. `dllNames` reads that file, from the toolchain or the repository, and gives "" when it is not there.
- `archiveIndex` reads only the index of an archive, of 4 or 8 bytes for an offset. An archive with no index, or a thin one, is an error.
- `sharedNames` gives the names that a shared library defines for other files: from the `.dynsym` of a `.so`, the table of exports of a DLL, or the table of symbols of a `.dylib`, whose names come without their `_` (`given.sndl`). A file that is no shared library for the target's processor is an error, and so is a universal file of macOS.
- `glibcLibraries` are the shared libraries that are glibc's own, and `windowsLibraries` the DLLs that every Windows has. A program that names one of them needs nothing installed.
- `link` with lld writes the inputs of the plan into the folder `<output>.link`, runs lld, and removes the folder when the link succeeds.
- The program run is the one the variable `SNDL_LLD` names, given `-flavor gnu`, `link` or `darwin` first. With no such variable it is `ld.lld`, `lld-link` or `ld64.lld` on the path.
- `archive` writes the `ar` format of GNU, with its index and its table of long names. `readArchive` also reads Microsoft's.
- A name of a function in an import library defines `name` and `__imp_name`; a value defines only `__imp_name`.

```
// an import library of one function
let b = link.importLibrary("bcrypt.dll",
  ["BCryptGenRandom"])
```

## Linux

Every program has relro, binds its names at start (`-z now`), and has no executable stack.

| Mode | Start | At run time |
| --- | --- | --- |
| musl, `pie` | `rcrt1.o` | nothing |
| musl | `crt1.o` | nothing |
| glibc, `pie` | `_start` | glibc |
| glibc | `_start` | glibc |

- With musl the program is static. With `pie` it is a static PIE: musl's `rcrt1.o` does its relocations at start. musl does not make relro read only in a static program, so `sndl_relro` does it from `.init_array`.
- With glibc the program uses the system's loader, `/lib64/ld-linux-x86-64.so.2` or, on ARM64, `/lib/ld-linux-aarch64.so.1`. It does the relocations and makes relro read only.
- Each name of glibc takes its oldest version for x64, so a program runs on the oldest system that can. On ARM64 none is before 2.17, glibc's first there. `stat` and `fstat` exist from glibc 2.33 on.
- A segment starts at a multiple of 4 KB, on ARM64 of 64 KB.
- Each name a program needs must be in musl's index, or in the table of glibc.

## Windows

- The program is a console program, linked with `/nodefaultlib`.
- The C library is `ucrtbase.dll`, which every Windows from 10 on has. The rest is `kernel32.dll`, and four functions of `ntdll.dll`.

## macOS

- The program is for arm64 and is position independent. Its file asks for macOS 11, so it should run from there on. It is tested on macOS 26.
- Its imported names are bound at start, by chained fixups. Their pointers are in `__DATA_CONST`, which the loader then makes read only. No name is bound lazily.
- The own linker takes the ELF objects of ARM64 as they are (`machoout.sndl`), so the back end makes one kind of object for each system. A name `write` of an object is `_write` in the program, as a name of C is.
- Its names are those of `libSystem.B.dylib`. A call of one goes through a stub of three instructions, which jumps through the name's pointer in `__DATA_CONST,__got`.
- Every address that moves with the program is in a chain that dyld walks at start. An address is never in `__TEXT`.
- What the entry does not reach is left out. The entry is `_main`, unless the job names another.
- No segment is both writable and executable, and the stack is not executable. Nothing is mapped at the first 4 GB.
- The program is signed ad hoc, as an arm64 Mac asks (`sign.sndl`): a SHA-256 hash of each 4 KB of the file, with no certificate. It asks for the hardened runtime: the system then lets the program map no page both written and run, and load no library that another signed. `codesign` may put another signature in its place.
- The program's number (`LC_UUID`) is made from those hashes, so the same objects give the same bytes. The signature holds the name of the output file, so another name gives other bytes there.
- The symbols of the objects are in the program's table, for a debugger and for the text of a crash.
- For lld, an ELF object is written as one of Mach-O before the link (`machoobj.sndl`). An object of Mach-O has at most 255 sections, so when there are more, those of one kind are joined. lld signs the program.

## The list of packages

`Job.packages` is a text that the program holds in a section of its own: `.sndl.packages` in an ELF file, `.sndlpkg` in a PE file and `__TEXT,__sndl_packages` in a Mach-O file. The section is read-only and loaded with the program, so a tool that strips a program leaves it. An empty text makes no section. A link with lld writes none.

`packagesIn(bytes)` reads the text back from a program of any of the three, with `none` for a program that has no such section (`packages.sndl`).

## Checks

`compiler/link/scripts/check-own.sh`, from the root, checks the own linker. It links the machine tool with glibc and with musl and has each build a program again. It links each native case of `compiler/machine` both ways and runs it beside the one gcc linked. It reads the marks of the four Linux modes with `readelf`, and wants a write to relro to fault. It compares each program with lld's: the kind of file, the segments and their flags, the libraries, the imported names and versions. `verify-relocations.py` works each relocation out again from the objects and the map. For Windows it links each case and the tool, from objects written as COFF, `verify-pe.py` checks each relocation and import of the program against the objects, and the marks, the stack and the imports must be those of lld's program. With `--run`, in WSL on Windows, it runs the Windows programs too.

`compiler/link/scripts/check.sh`, from the root, with lld, links the machine tool and has it build a program again, links each native case of `compiler/machine` for both targets, and runs those of Linux beside the ones gcc linked. With musl it links the tool and each case statically and runs them too. It checks relro, binding at start and the stack with `readelf` in the four Linux modes, and that a write to relro faults. It links an object for macOS and reads the program and the same marks with `llvm-objdump`. lld is the one `SNDL_LLD` names or the one on the path, and musl is the one under `vendor/`. With `--run`, in WSL on Windows, it runs those of Windows too. In both scripts `SHARD=k/n` takes one of `n` parts, so that they run beside each other. `sndl test compiler/link` runs the tests.

`compiler/link/scripts/check-macos.sh`, from the root, with the proper compiler's tool, qemu and a C compiler for ARM64, checks the own linker for macOS. It builds each native case for `macos-arm64`. `verify-macho.py` reads each program as dyld and the kernel would: the segments, the order of the tables, every chain of fixups, every stub, and every hash of the signature. The same objects must give the same bytes. With an lld on the machine it links the objects with it too, wants lld's program to pass the same reading and to have the same structure, and runs both in the loader `compiler/machine/scripts/macho-run.c` for the same output. With `SELF=1` it does the same for the compiler itself. None of this shows that a program runs on a Mac.
