# core.cpu

What the processor can do. [FFI and unsafe code](../../../docs/spec/31-ffi-and-unsafe.md) has the rules of `@cpu` and says what each feature is on each architecture.

```
if cpu.has(Crc32c) then
  unsafe step(crc, w)
else plainStep(crc, w)
```

```
pub data CpuFeature =
  | Sse4 | Avx2 | Fma | Avx512 | Bmi
  | Aes | ClMul | WideAes
  | Sha1 | Sha256 | Sha512
  | Crc32c | Crc32

pub let cpu: Cpu
pub fn has(c: Cpu, f: CpuFeature): Bool

pub annotation cpu(..features: CpuFeature)
  on fn, extern
```

- `cpu.has(f)` is false on the interpreter, at compile time, and in a program run with `SNDL_CPU=plain`.
- The program asks the processor once, at the first question. A question after it reads one word.
- `@cpu(F)` marks a function that needs the feature. The checker refuses a use of it where nothing asked.
- `HashKind` has the cases `Sha256` and `Sha512` too. Where nothing expected says which type is meant, write `HashKind.Sha256` or `CpuFeature.Sha256`.
