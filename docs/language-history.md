# History of language versions

What each version of the language added, newest first. One version number covers the language, the standard library and the tool. This page lists the language. It is not the changelog, which says what each release of the toolchain changed.

Until version 1.0, a version may also break programs that the one before accepted. [The roadmap](roadmap.md) has what later versions are planned to add.

## Version 0.1

The first version. It is not released yet.

**Source and values**

- [Source text](spec/01-source-text.md) and [comments](spec/02-comments.md), with doc comments.
- [Literals](spec/03-literals.md) and the format specifier in a text insertion.
- [Primitive types](spec/04-primitive-types.md): sized integers, floats and `Decimal`.
- [Text and bytes](spec/05-text-and-bytes.md).
- [Data and codata](spec/06-data-and-codata.md), with refinement types.
- [Values and updates](spec/07-values-and-updates.md).
- [Data formats](spec/08-data-formats.md): derived codecs and their annotations.

**Code**

- [Blocks and control flow](spec/09-blocks-and-control-flow.md) and [patterns](spec/10-patterns.md).
- [Operators](spec/11-operators.md).
- [Functions and exits](spec/12-functions-and-exits.md) and [railway style](spec/13-railway-style.md).
- [Bugs and assertions](spec/14-bugs-and-assertions.md).
- [Calling functions](spec/15-calling-functions.md) and [function values](spec/16-function-values.md).

**Effects and resources**

- [Effects and providers](spec/17-effects-and-providers.md).
- [Handlers and generators](spec/18-handlers-and-generators.md), with more than one `resume`.
- [Saved continuations](spec/19-saved-continuations.md).
- [Givens](spec/20-givens.md), named givens and laws.
- [Resources](spec/21-resources.md), [state and borrowing](spec/22-state-and-borrowing.md), [objects](spec/23-objects.md) and the [memory model](spec/24-memory-model.md).

**Tasks and search**

- [Concurrency](spec/25-concurrency.md) on one thread or several: `par`, `race`, `select`, scopes, channels, `threadPool` and `background`.
- [Cancellation](spec/26-cancellation.md).
- [Search and logic](spec/27-search-and-logic.md).

**Programs and libraries**

- [Modules and imports](spec/28-modules-and-imports.md).
- [Opaque types and views](spec/29-opaque-types-and-views.md).
- [Compile time](spec/30-compile-time.md): `comptime`, `shape<T>`, `derive`, values in types.
- [FFI and unsafe code](spec/31-ffi-and-unsafe.md): C libraries, pointers, callbacks and `unsafe`.
- [Diagnostics](spec/33-diagnostics.md).

Some things the reference describes come in a later version, as quoted code and the network do. The roadmap says which.
