# What the compiler promises and what it trusts

This page says what a program that compiles with the proper compiler can rely on, what that rests on, and what is known to fail. It is for testers of 0.1. Read it as a list of claims to try to break.

Nothing here is proved. The compiler is tested, not verified. Expect to find more holes than the list below has.

## What a build promises

If the checker accepts a program, then:

- **Types.** Every expression has the type the checker gave it, and a call matches its signature.
- **Exits.** A function leaves only by the exits in its signature, or by a `bug`. A caller must handle each exit, pass it on or leave through one of its own.
- **Effects.** A function uses only the effects in its `needs`. Effects the compiler can work out inside a module are worked out; a public function writes them.
- **Cleanup.** A resource opened with `use`, and a `defer`, run on every way out: a normal end, an exit, a bug and a cancel.
- **No data race.** A value is shared between tasks only by the rules of tasks and borrowing, also when `threadPool` runs them on several threads. A `var`, a unique value or a borrowed function that two tasks would share is a compile error. There are no lifetime annotations to write.
- **Unique values.** A unique value is used once. Using it twice, or after it moved, is a compile error.
- **Dependencies.** A dependency may use an effect only if the manifest names it in `allow`. The toolchain lists the effects that need no line, and today that is `Log` alone. A `debugPrint` in a dependency counts as `Console`.
- **Compile-time code.** `comptime` code has no effects, so it cannot read the environment or the network during a build.

What a bug is: an index out of range, a division by zero, an integer overflow, a failed `assert`, a call of `bug`. It ends the task and runs its cleanups.

## What a built program promises

- A bug ends the program with a trace of the calls and exit code 101, after the cleanups. Debug and release builds have the same checks.
- Ctrl+C and a terminate signal cancel the main task. Its cleanups run, and the program ends with code 130 or 143.
- Memory is freed. Native programs count references and free a value at its last use.
- A reference count that reaches its top value stays there, and the object is never freed.
- A program is position independent, with a random load address. Imported names are bound at start and then read-only. The stack is not executable.
- `Table` hashes with a key chosen at each run, so a sender cannot pick keys that collide.
- `Secret<T>` has no `Show`, `Codec`, `Eq` or `Hash`. Its bytes are wiped when the last reference is freed.
- `fs.rooted(dir)` refuses a path that leaves `dir`, through `..` or through a link.

## What it trusts

A passing compile is only as strong as these parts.

- **The checker.** A missed rule is a hole in every promise above. The checker has been run on the test suite, which is not complete.
- **The back end and the optimizer.** Passes rewrite programs. A wrong rewrite breaks a program the checker accepted.
- **The runtime**, written in Sendurel with `@builtin` and the host calls: memory, counts, tasks, the threads of `threadPool`, the keyed hash, the wipe of a secret.
- **The standard library.** `@builtin` functions have no body; the compiler supplies them, and the checker believes their signatures.
- **The linker.** `sndl.link` is our own. It writes the files, and drops code nothing reaches.
- **The C library.** Linux programs link static musl by default, or glibc. macOS uses the system library, and Windows calls its DLLs. A fault there is a fault of the program.
- **The operating system** and the host's file and process calls.
- **The kept compiler.** The compiler is built by an archive of an earlier commit, whose sha256 is in `dist/release/KEPT`. The first archive holds the bytes that stage 2, a compiler built by `gcc` from a kept assembly text, gave. Each later compiler is built by the one before it, so a fault of a compiler can be passed on. The fixed point shows that the compiler builds itself to the same bytes. It does not show that the bytes are right.
- **The interpreter** runs compile-time code, and must agree with native code.
- **The manifests, for licenses.** The check of `[licenses]` and the bill of materials read the `license` that each manifest says. No file of a package is read for it, so a wrong `license` passes.
- **`unsafe` and foreign code.** The compiler cannot check them. `unsafe` needs a grant in the manifest, and the grants show where foreign code enters the tree. The declaration of a C function is believed: a wrong one can break anything.

## Hardening of a built program

The goal is that a program the compiler builds has the security features of a modern toolchain. This is what each system has.

**Linux on x64, with musl or glibc**

- Built: position independent, so the program loads at a random address. Imports are bound at start and then read-only. No executable stack. A static program makes its relocated data read-only too.
- Built: every `ret` returns to its own `call`, so the back end is safe for a shadow stack. A jump past frames and a switch of stacks are marked in the source of the back end.
- Built: a program for Linux x64 asks the kernel for a shadow stack at its start, and each segment of its stack gets one (SEC 2). `SNDL_SHADOW=0` leaves it off, and so does `shadowStack = false` in the program's manifest.

**Linux on arm64**

- Built: the same flags as on x64.
- Built: signed return addresses. A function signs its return address before it goes on the stack and checks it before the return, so a program whose return address was overwritten stops there. It needs a processor with pointer authentication (ARMv8.3). On an older one the program runs with no check. A program can turn it off in its own manifest, and a dependency cannot.
- Built: a function that may be reached by a pointer begins with a branch-target mark. The file does not say so, so the system does not enforce the marks.
- Not built: a shadow stack.

**Windows on x64**

- Built: the load address is random, with high entropy, and the data is not executable.
- Built: the program is marked as one that works with a shadow stack, so Windows turns it on where the processor has it, and each segment of the stack has its own.
- Built: the frames of the program are in `.pdata`, so Windows can unwind them.

**Windows on arm64**

- Built: the load address is random, and the data is not executable.
- Built: signed return addresses, as on Linux.
- Built: the frames of the program in `.pdata`, so Windows, a debugger and a profiler can walk its stack.
- No shadow stack: Windows has one for x64 only. Signed return addresses are the protection of a return here.

**macOS on arm64**

- Built: position independent, signed ad hoc with the hardened runtime flag. Nothing is notarized.
- Not built: signed return addresses. macOS turns the keys off for a program of the plain `arm64` kind.

**Every system**

- Built: `Entropy` for secrets, `Secret<T>` with a wipe, `fs.rooted(dir)`, a keyed hash with a seed per run for `Table`, rule X17 that a dependency with no `allow` line uses no effect, and the list of packages inside every program, with the effects and grants of the program, which `sndl audit` prints.
- Planned: a sandbox from the effects of `main` in 0.2, fuzz tests and a checked run mode in 0.2 or later and a rule that keeps operations on a `Secret` constant in time.

## Known holes

These are known today. Each is a bug in the compiler or the runtime, not a rule of the language.

- **Leaks.** A cycle of counted values is never freed: a value that holds a `Shared` that leads back to itself. `Weak` breaks it. `sndl test` prints `alive:` lines when a test leaves objects behind.
- **A resume while its own block runs.** A continuation cannot be resumed while a copy of its block still runs. A compiled program stops with a bug that says so. The interpreter runs it.
- **`note` shows nothing.** The text after `note` is never printed, and the compiler warns about it. An exit has no trace. A bug has one.
- **No shadow stack on ARM64.** Programs for Windows x64 and Linux x64 use it (Intel CET) where the system gives it. A Linux kernel must be built with it, and many are not, WSL's among them. The ARM64 back end has none on any system: Windows gives one to x64 programs only, and the one of Linux (the Guarded Control Stack) is not built. Signed return addresses stand in for it on Linux and Windows, and are weaker: a signature on Linux is as short as 7 bits, so a guess can pass, and an old signed address of the same place on the stack passes too.
- **`fs.rooted` can race.** It checks a path and then opens it. A writer that puts a link between the two can leave the directory. It becomes safe when the host opens relative to a handle.
- **Other messages of the checker.** A message on a dependency, other than an error, does not stop a build.
- **The checker and the parser are not fuzzed.** Random valid programs are run by the interpreter, as native code and against a model of the reference, and compared. They cover a part of the language, and nothing feeds the compiler random or hostile source.
- **macOS programs are signed ad hoc.** The signature has the hardened runtime flag and no name of a developer, and nothing is notarized. The tool builds itself on a Mac, to the same bytes a Linux machine builds for macOS.

If you find a program the checker accepts that breaks a promise above, that is the most useful report you can send. Send the smallest one.

## What is not promised

- That a program of today builds tomorrow. The language may change until 1.0.
- That a program is fast. The optimizer is small.
- That a secret leaks nowhere. A copy of a revealed secret is not wiped, and text made from one is not covered.
- That a build is hardened against a hostile source. Compile-time code has no effects, but the compiler has not been fuzzed.
- Constant-time code. The ciphers of `std/crypto` are written for it, and their machine code for x86-64 was checked, but no rule of the compiler keeps it so.
- That the ciphers are right beyond the published vectors. No expert outside the project has reviewed them.
