# vendor

What a link takes besides the objects: files of other projects, each at a pinned version, and a list of names. The repository carries them, so a link for Linux or Windows needs nothing installed. The toolchain carries them too, and a build takes those of the toolchain first.

| Folder | What | Version | License |
| --- | --- | --- | --- |
| `musl/x64/` | musl's `libc.a` and start files for x86-64 | 1.2.6 | MIT |
| `musl/arm64/` | the same for ARM64, with the parts of compiler-rt below | 1.2.6 | MIT |
| `compiler-rt/src/` | the source of 15 functions of LLVM's compiler-rt | 18.1.3 | Apache 2.0 with the LLVM exception |

`sndl.link` reads musl for a static program. The variable `SNDL_MUSL` names another folder of it. lld is not carried: the own linker links every target, and a link with `SNDL_LINKER=lld` runs an lld of the machine, the one `SNDL_LLD` names or the one on the path.

## What each folder holds

- `PIN` has the version and the sha256 of the source tarball.
- `update.sh` downloads that tarball, checks the hash, builds, and puts the files in place.
- `musl/<arch>/BUILT` has the compiler that built the files and the sha256 of each.
- The license of the project: `musl/COPYRIGHT`.

## windows

`windows/names.txt` is no file of another project. It lists the names that the DLLs of Windows give, as Windows Server 2025 has them, a name on each line. `sndl.link` looks up there which DLL has a function that a static library calls. It is a file and not a part of the tool, so the tool holds no names of functions that it does not call. To add a name, write it below its DLL.

## Size

| Part | In the folder | In a clone |
| --- | --- | --- |
| musl for one processor | 2.7 MB | about 1 MB |
| compiler-rt | 130 KB | about 40 KB |
| `windows/names.txt` | 250 KB | about 80 KB |

## Moving a pin

```
vendor/musl/update.sh 1.2.7 <sha256>
vendor/musl/update.sh --arch arm64
```

- `--arch` picks the processor, `x64` when it is left out. Move the pin with one and then build the other. ARM64 takes a cross compiler, `aarch64-linux-gnu-gcc`.
- With no argument a script builds the pinned version again.
- The sha256 is that of `musl-<v>.tar.gz` from musl.libc.org.
- `MUSL_URL` names another place for the same tarball. The hash is checked either way.
- musl builds in half a minute with gcc and make. It gives the same bytes each time with the same compiler.
- Commit the changed files, then run `compiler/link/scripts/check-own.sh`.

## musl

- Five files: `libc.a`, `crt1.o`, `rcrt1.o`, `crti.o`, `crtn.o`. No headers: nothing here compiles C against musl.
- Built with `-fPIE`, so a static program can be position independent.
- A patch in `musl/patches/` is applied before the build. There is none.
- Two advisories are open against 1.2.6: CVE-2026-40200, in `qsort` on machines of 32 bits, and CVE-2026-6042, a slow `iconv` decoder. A static program holds only the parts of `libc.a` it calls, and the runtime calls neither.

## compiler-rt

A `long double` is 16 bytes on ARM64, and the processor has no instruction for it: a compiler of C calls a function for each operation. musl's `snprintf` and `strtod` use such numbers. `update.sh --arch arm64` builds the functions from the source here and adds them to `libc.a`. The source is unchanged from the release of LLVM.

## Licenses

- compiler-rt is under Apache 2.0 with the LLVM exception; `compiler-rt/LICENSE.TXT` has the text. The exception frees a program that holds the compiled functions from its notices.

- musl is under the MIT license; `musl/COPYRIGHT` lists its authors and the parts under other permissive licenses. A program linked with musl holds its code, so the notice goes with a distributed program.
