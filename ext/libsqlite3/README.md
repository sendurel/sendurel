# libsqlite3

The library of [SQLite](https://sqlite.org), as a native package. It has no code of Sendurel: [sqlite3](../sqlite3/README.md) has the calls, and a program names that package.

- The version of the package is SQLite's: 3.55.0.
- SQLite is in the public domain. `LICENSE` has its blessing, and a program that holds the library carries it in its notices.

## Targets

| Target | How it links |
| --- | --- |
| `linux-x64-musl`, `linux-x64-glibc` | A static library, inside the program |
| `linux-arm64-musl`, `linux-arm64-glibc` | The same; `scripts/build.sh` builds it, and it was not tried |
| `windows-x64` | A static library, inside the program. It is built, and was not run |
| `windows-arm64` | The same, once a library is built for it |
| `macos-arm64` | The library of the system, `/usr/lib/libsqlite3.dylib`. Its version is the system's. It is built, and was not run |

A program for Linux or Windows needs nothing installed, and is about 1.5 MB larger.

A program for Linux that is built over the system's libraries, with `link = "system"`, takes the system's `libsqlite3.so.0` instead.

## The built library

The built files are not in the repository. Two scripts make them from SQLite's one source file, `sqlite3.c` of the "amalgamation", which <https://sqlite.org/download.html> has.

```
ext/libsqlite3/scripts/prepare.sh /tmp/sqlite
S=/tmp/sqlite \
  ext/libsqlite3/scripts/build.sh \
  linux-x64-musl linux-x64-glibc
```

- It writes `native/<target>/libsqlite3.a`, which git does not keep.
- `S` names the folder with `sqlite3.c`. The script checks the file's sha256 against the one of version 3.55.0.
- It needs a C compiler for each target: `musl-gcc`, `gcc`, and the cross compilers of GCC for ARM64 and for MinGW. The archive for Windows is one of MinGW, `libsqlite3.a`. `CC_linux_x64_musl=...` names another one.
- Where no library is built, the tests of `sqlite3` are left out of the suite.
- `scripts/prepare.sh` fetches `sqlite3.c` of version 3.55.0 from sqlite.org into the folder. A file with another sha256 than the one in `build.sh` is not kept.
- `AR` names another archiver. The script takes `llvm-ar` where there is one, which the library for `windows-arm64` needs. `zig cc -target aarch64-windows-gnu` builds that one, and `zig cc -target aarch64-linux-musl` the one for `linux-arm64-musl`.

## How it is built

```
-O2 -fPIC
-DSQLITE_THREADSAFE=1
-DSQLITE_DQS=0
-DSQLITE_USE_URI=1
-DSQLITE_ENABLE_RTREE
-DSQLITE_OMIT_LOAD_EXTENSION
-DSQLITE_OMIT_DEPRECATED
-DSQLITE_OMIT_SHARED_CACHE
-DSQLITE_DEFAULT_MEMSTATUS=0
-DSQLITE_LIKE_DOESNT_MATCH_BLOBS
```

- `THREADSAFE=1`: a connection may be used from any thread, one at a time.
- `DQS=0`: a text in double quotes is a name, never a string. A misspelled column is an error then.
- `OMIT_LOAD_EXTENSION`: SQL cannot load code from a file.
- JSON is in, as in every SQLite. The full-text search FTS5 and the functions of mathematics are left out: they call the mathematics library of C, which a program for glibc would have to name.
