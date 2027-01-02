# crypto

Hashes, encryption, signatures, keys, bytes nobody can guess, and a type for secrets.

```
import std/crypto
import std/crypto {
  Entropy, Secret, secret
}

fn sessionKey(): Secret<Bytes>
    needs Entropy =
  secret(crypto.randomBytes(32))

fn main() =
  print("{crypto.sha256(b"abc")}")
  let key = sessionKey()
  print("{key.reveal(k => k.size)}")
```

Functions are called with the prefix, as `crypto.sha256(data)`. Types, effects and `secret` are imported by name.

## Modules

| Module | Has |
| --- | --- |
| `crypto` | Hashes, checksums, `Entropy` and `Secret`: this page |
| [crypto.cipher](docs/cipher.md) | `seal` and `open`: AES-GCM and ChaCha20-Poly1305, and the encryption of zip archives |
| [crypto.kdf](docs/kdf.md) | Keys from other secrets: HKDF, Argon2id and PBKDF2 |
| [crypto.password](docs/password.md) | A password kept for a login |
| [crypto.exchange](docs/exchange.md) | Two sides agree on a secret: X25519 |
| [crypto.signature](docs/signature.md) | Signatures: Ed25519 |

**No expert outside the project has reviewed the code of this package.** It gives the published results. The page of `crypto.cipher` says what was checked and what is not guaranteed.

There is no TLS here yet.

## Hashes

```
pub fn sha256(data: Bytes): Bytes
pub fn sha384(data: Bytes): Bytes
pub fn sha512(data: Bytes): Bytes
pub fn sha3(data: Bytes,
            size: Sha3Size = 32): Bytes
pub fn sha1(data: Bytes): Bytes
pub fn md5(data: Bytes): Bytes
pub fn blake3(data: Bytes,
              size: NonNegInt = 32): Bytes
pub fn blake3Keyed(key: Bytes, data: Bytes,
                   size: NonNegInt = 32)
    : Bytes
pub fn hmac(key: Bytes, data: Bytes,
            hash: HashKind = Sha256): Bytes
pub fn sameBytes(a: Bytes, b: Bytes): Bool
```

- `sha256` gives 32 bytes, `sha384` gives 48 and `sha512` gives 64.
- `sha3` is SHA3-256, or with a `size` of 28, 48 or 64 bytes SHA3-224, SHA3-384 or SHA3-512. Each size is a hash of its own, so a shorter one is not the start of a longer. `Sha3Size` is an `Int` with one of the four values. Another number written at the call is a compile error, and one worked out by the program is a `bug`.
- `sha1` gives 20 bytes. **SHA-1 is broken:** two inputs with the same hash can be made. It is here for the formats that name it, such as git and WebSocket. Never use it for a signature or a password.
- `md5` gives 16 bytes. **MD5 is broken** more badly: two inputs with the same hash are made in seconds. It is here for the old formats that name it, such as FLAC.
- `blake3` gives `size` bytes, 32 by default. More bytes go on from the same output: the first 32 of a longer one are the hash.
- `blake3Keyed` takes a key of 32 bytes. Another size is a `bug`, and so is a negative `size`.
- `hmac` is HMAC with SHA-256, or with SHA-512 for `hash: Sha512`. `HashKind` is core's. The key has any size.
- These functions take the whole message at once. A `Hasher`, below, takes it in pieces.
- `sameBytes` compares in constant time: it reads every byte, so the time does not tell where two values differ. It does tell whether the sizes are the same. Use it for a code or a token.
- The time of `hmac` and `blake3Keyed` depends on the sizes of the key and the data, and not on their bytes. `scripts/check-secret-marks.sh` looks at the machine code for x86-64.

```
let tag = crypto.hmac(key, message)
if not crypto.sameBytes(tag, sent) then
  exit forged
```

## A hash in pieces

A large file need not be in memory whole to be hashed.

```
pub fn sha256Hasher(): Hasher
pub fn sha384Hasher(): Hasher
pub fn sha512Hasher(): Hasher
pub fn sha3Hasher(
    size: Sha3Size = 32): Hasher
pub fn blake3Hasher(): Hasher
pub fn sha1Hasher(): Hasher
pub fn md5Hasher(): Hasher

pub fn hmacHasher(key: Bytes,
    hash: HashKind = Sha256): Hasher
pub fn blake3KeyedHasher(key: Bytes)
    : Hasher

pub unique codata Hasher =
  .add(data: Bytes)
  .digest(): Bytes
```

```
fn hashOf(file: Path): Bytes
    | io: IoError
    needs Fs =
  use f = fs.open(file)
  let r = f.reader()
  let h = crypto.sha256Hasher()
  loop
    h.add(r.read(65536) on end => break)
  h.digest()
```

- `digest` gives the same bytes as `sha256` and its like for the whole, however the data was cut.
- `digest` changes nothing. More may be added after it, and the next `digest` covers all of it.
- `hmacHasher` gives what `hmac` gives, and `blake3KeyedHasher` what `blake3Keyed` gives. Compare a code that was sent with `sameBytes`.
- The two hashers of BLAKE3 give 32 bytes.
- The state of a hasher with a key is not wiped at its end.

## Checksums

```
pub fn crc32(data: Bytes,
             from: U32 = 0): U32
pub fn crc32c(data: Bytes,
              from: U32 = 0): U32
pub fn adler32(data: Bytes,
               from: U32 = 1): U32
```

- A checksum finds damage that happens by chance. **It is not a hash for security:** anyone can make data with a given checksum.
- `crc32` is the checksum of zip, gzip and PNG. `crc32c` is the one of iSCSI, ext4 and Snappy. `adler32` is the one of zlib; it starts at 1.
- `from` is the checksum of what came before, so data can be checked in parts.

```
let first = crypto.crc32(head)
let all = crypto.crc32(rest, from: first)
assert all == crypto.crc32(head + rest)
```

## The processor's instructions

Many processors have instructions for SHA, for a CRC and for AES. A program asks its processor once, at the first use, and uses them where they are. Where they are not, the code in Sendurel runs. Both give the same bytes.

| Function | x86-64 | ARM64 |
| --- | --- | --- |
| `sha1`, `sha256` | The SHA instructions | The SHA instructions |
| `sha384`, `sha512` | A routine on plain registers | The SHA-512 instructions |
| `crc32` | A table, 8 bytes at a time | The CRC instructions |
| `crc32c` | The `crc32` instruction | The CRC instructions |
| AES-GCM in [crypto.cipher](docs/cipher.md) | AES-NI and `pclmulqdq` | The AES instructions and `pmull` |

- The environment variable `SNDL_CPU=plain` turns the instructions off for a run. It is for testing the code in Sendurel, and to find a fault again.
- The interpreter, and so compile-time code, always runs the code in Sendurel.
- `adler32` sums 8 bytes in one word on every processor. `md5`, `sha3`, `blake3`, ChaCha20-Poly1305, X25519 and Argon2id have no instructions of their own. `hmac`, `hkdf`, `pbkdf2` and Ed25519 gain from the hash under them.

## Entropy

Random bytes for a key or a token come from an effect of their own.

```
pub effect Entropy =
  .fill(n: NonNegInt): Bytes

pub fn randomBytes(n: NonNegInt): Bytes
    needs Entropy
pub fn systemEntropy(): Entropy
pub fn fixedEntropy(seed: U64)
    : unique Entropy
```

- A function that makes a secret says `needs Entropy`. Its signature tells that the bytes must not be guessable, and `Random` does not: the default provider of `Random` can be guessed.
- `fill(n)` gives `n` bytes. `randomBytes(n)` calls it, and a negative `n` is a `bug`.
- `Entropy` has a default provider, `systemEntropy()`. `main` gets it without asking. It takes every byte from the operating system: `getrandom` on Linux, `getentropy` on macOS and `ProcessPrng` on Windows.
- `fixedEntropy(seed)` gives the same bytes for the same seed. It is for a test, and its bytes can be guessed.

```
fn token(): Bytes needs Entropy =
  crypto.randomBytes(16)

test "a token has 16 bytes" {
  with Entropy = crypto.fixedEntropy(
    1.wrapU64)
  assert token().size == 16
}
```

## Secret

A type for a key, a password or a token.

```
@builtin
pub unique opaque data Secret<T>

pub fn secret<T>(x: T): Secret<T>
pub fn reveal<T, U, ..R>(
    s: &Secret<T>, f: T -> U ..R): U ..R
pub fn sameSecret(a: &Secret<Bytes>,
                  b: &Secret<Bytes>): Bool
```

- **It has no `Show`, `Codec`, `Eq` or `Hash`.** A record that holds a secret cannot be printed, logged, encoded or compared by a derive: the missing given is a compile error at the line that tries.
- **It is read through `reveal`,** which lends the value to a function. A search for `reveal` finds every place a secret is used.
- **It is unique.** There is one copy, it moves, and its end is known.
- **It is wiped at its end.** The bytes of a `Bytes` and the text of a `Str` are set to zero before their memory is freed.
- **It is compared by `sameSecret`,** in constant time.

```
data Login = (user: Str,
              key: Secret<Bytes>)

fn check(l: &Login, sent: Bytes): Bool =
  l.key.reveal(k =>
    crypto.sameBytes(k, sent))
```

What it does not cover:

- What the function of `reveal` makes of the value is an ordinary value. A text built from a revealed secret is not wiped.
- A value that something else still holds when the secret is made is not wiped: the secret has not the only copy.
- Of a value with parts, as a record or a list of texts, the parts are not wiped.
- A copy the operating system wrote to disk when memory was short is out of reach.

## Prelude

The list of each module is empty, so `import std/crypto { * }` brings nothing.

## Code and data of others

- `NOTICE` has the license of BearSSL, which part of the ciphers follows.
- The test vectors in `data/vectors.txt` are from Wycheproof, under the license in `data/vectors-LICENSE`, from the files NIST publishes, from the RFCs, and from the authors of Ed25519 and BLAKE3. No program holds them.
