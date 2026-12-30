# Covered by libraries

These features need no language support beyond the core and the compile-time facilities. Each is a library.

The page says what a library builds on, not that the library is there. [The libraries](../libraries.md) lists the packages that are. Quoted code is planned, not in version 0.1; [the roadmap](../roadmap.md) says when. The `Logic` effect is a proposal, and no package has it.

| Feature | Built on |
| --- | --- |
| Typestate and session types | Unique values whose type parameter changes with each operation |
| Software transactional memory | A handler that re-runs a block when its reads were invalidated |
| Reactive signals | A handler that records which values a computation read |
| Actors and supervision | Tasks, channels and `supervise` |
| Probabilistic programming | `sample` and `observe` effects with an inference handler |
| Unification and Datalog | The `Logic` effect |
| Property testing | An operation `arbitrary<T>()` with a shrinking handler. The name is proposed |
| Mocking | The handler over a whole set of effects |
| Routing tables, registration, test discovery | Annotations and `comptime` values |
| Big integers, decimals, rationals, complex numbers, intervals | Operator givens |
| Fuzzy logic | A truth type between 0 and 1, with the givens `BitAnd`, `BitOr` and `BitNot`, as Operators describes |
| Units of measure, shape-checked matrices and tensors | Values in types and operator givens |
| Symbolic algebra | `data` and pattern matching |
| Automatic differentiation | A handler that records a tape, or quoted code |
| Query translation to SQL | Quoted code and string templates |
| GPU kernels | Quoted code and FFI |
| LLM tool calling | A tool set is an effect; its schemas come from a `comptime` value |
| Structured model output | `Codec` with a generated schema |
| Prompt construction | String templates |
| Sandboxing generated code | Providers and the manifest's `allow` list |
| Events with several listeners | An event type whose subscription is a resource |
| Observable view models | An annotation and a `derive` |
| Declarative user interfaces | A builder effect, messages or signals, and key paths |
| Lazy values, shared cells, weak references | Standard library types built on unsafe code |

Training neural networks at scale still depends on a GPU backend, reached through FFI or produced from quoted code.
