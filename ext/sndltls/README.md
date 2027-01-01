# sndltls

The library under `std/tls`: rustls with the ciphers of aws-lc-rs, as one static library with an interface in C.

A program does not use this package by itself. It imports `std/tls`, which names it.

## Parts

| Part | Version |
| --- | --- |
| rustls | 0.23.49 |
| rustls-webpki | 0.103.17 |
| rustls-platform-verifier | 0.7.1 |
| aws-lc-rs | 1.20.0 |
| aws-lc-sys | 0.48.0 |

`source/Cargo.lock` pins every crate. `NOTICE` has the licenses of all that is linked in, and a program that uses the package carries it.

## Layout

| Path | What it holds |
| --- | --- |
| `source/` | The crate of the interface: `src/lib.rs`, `Cargo.toml`, `Cargo.lock` |
| `source/windows/` | What a program for Windows lacks: two names of C, and the import names of three functions |
| `scripts/build.sh` | Builds the library for a target |
| `scripts/notice.py` | Writes `NOTICE` |
| `native/<target>/` | The built library, `libsndltls.a`. It is not in the repository |

## Building the library

Any machine builds every target.

```
bash ext/sndltls/scripts/build.sh \
  linux-x64-musl windows-x64 \
  windows-arm64 macos-arm64
```

It needs:

- Rust 1.100.1 with the Rust target of each, such as `aarch64-pc-windows-gnullvm`.
- zig 0.17.1, as `python3 -m ziglang` or named in `ZIG`, and `cargo-zigbuild`.
- `llvm-ar` and `llvm-dlltool`.

The script joins into one archive:

- The crate with all that it names.
- libunwind of LLVM, from zig, since a program of Sendurel has no unwinder.
- For Windows, the start files of mingw-w64 from zig, `source/windows/shim.c`, and the import records of `source/windows/synch.def`.

| Target | Size of the library |
| --- | --- |
| linux-x64-musl | 26 MB |
| windows-x64 | 32 MB |
| windows-arm64 | 32 MB |
| macos-arm64 | 18 MB |

The linker takes only what a program uses: a program with a client is about 2 to 3 MB larger.

## The interface

`source/src/lib.rs` has it, and `std/tls/src/tls/raw.sndl` declares it. Every function starts with `sndl_`.

- A session is a pointer from `sndl_tls_client` or `sndl_tls_server`, given back with `sndl_tls_free`.
- A function gives a count, or a code below zero: `-1` failed, `-2` closed, `-3` not checked yet, `-9` a fault inside.
- `sndl_trust_check` checks a chain for a host, with the system or with roots named.
- No function lets a fault of Rust pass into the program: each call catches it and gives `-9`.

## After a change

- Of a version: change `source/Cargo.toml`, run `cargo update` in `source/`, then `scripts/notice.py` and `scripts/build.sh`.
- Run the tests of `std/tls` on each target.
