# The extended packages

The packages of the group `ext`: official, and outside the compatibility promise of `std`. A package starts here when it is useful to many programs but not to most. A name may match one of `std`, as `ext/math` beside `std/math`.

- One folder per package, with the layout of a standard package: `README.md`, `package.toml`, `src/` and `tests/`. A new one is a copy of `std/.template/` with the name `ext/<name>`.
- The release archive carries them in `ext/`, beside `std/`.
- A program names one by a version alone:

```
[dependencies]
"ext/<name>" = "0.2"
```

- An extended package may use `std`, and another extended package by such a line of its own. It does not use a package from outside the toolchain.

`docs/toolchain/04-manifest.md` has the line.
