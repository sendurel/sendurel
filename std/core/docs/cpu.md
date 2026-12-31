# core.cpu

What the processor can do. [FFI and unsafe code](../../../docs/spec/31-ffi-and-unsafe.md) has the rules of `@cpu` and says what each feature is on each architecture.

```
if cpu.has(Crc32cNi) then
  unsafe step(crc, w)
else plainStep(crc, w)
```

```
pub data CpuFeature =
  | Sse4 | Avx2 | Fma | Avx512 | Bmi
  | AesNi | ClMul | WideAesNi
  | Sha1Ni | Sha256Ni | Sha512Ni
  | Crc32cNi | Crc32Ni

pub let cpu: Cpu
pub fn has(c: Cpu, f: CpuFeature): Bool

pub annotation cpu(..features: CpuFeature)
  on fn, extern
```

- `cpu.has(f)` is false on the interpreter, at compile time, and in a program run with `SNDL_CPU=plain`.
- The program asks the processor once, at the first question. A question after it reads one word.
- `@cpu(F)` marks a function that needs the feature. The checker refuses a use of it where nothing asked.
- A group of instructions has the name its maker gives it. One that serves a single algorithm has the name of the algorithm with `Ni`, as in AES-NI: so `AesNi` and `Sha256Ni`, on ARM64 too.
