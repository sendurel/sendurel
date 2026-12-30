# crypto.kdf

Keys made from other secrets: from a strong one with HKDF, from a password with Argon2id or PBKDF2.

```
import std/crypto.kdf { argon2id, hkdf }

let k = hkdf(master, 32, b"backups v1")
```

What [crypto.cipher](cipher.md) says about a review and about constant time holds here too: **no expert outside the project has reviewed this code.**

## From a strong secret

```
pub fn hkdf(from: &Secret<Bytes>,
    size: NonNegInt, info: Bytes = b"",
    salt: Bytes = b"",
    hash: HashKind = Sha256)
    : Secret<Bytes>
```

- HKDF of RFC 5869, for a secret that is already hard to guess, as a random key or what two sides agreed on. **It is not for a password.**
- `info` says what the key is for. Another `info` gives another key, so one master key serves several uses.
- `size` is at most 255 times the size of the hash: 8,160 bytes with `Sha256`. More is a `bug`.

```
let files = keyOf(Aes256Gcm,
  hkdf(master, 32, b"files"))
let names = keyOf(Aes256Gcm,
  hkdf(master, 32, b"names"))
```

### In two steps

```
pub fn hkdfExtract(from: &Secret<Bytes>,
    salt: Bytes = b"",
    hash: HashKind = Sha256)
    : Secret<Bytes>
pub fn hkdfExpand(key: &Secret<Bytes>,
    size: NonNegInt, info: Bytes = b"",
    hash: HashKind = Sha256)
    : Secret<Bytes>
```

- `hkdf` is the two after each other. They are for a protocol that takes the steps apart, or for many keys from one secret.
- `hkdfExtract` makes one key of the size of the hash. `hkdfExpand` makes the others from it.

```
let mid = hkdfExtract(master, salt)
let files = hkdfExpand(mid, 32, b"files")
let names = hkdfExpand(mid, 32, b"names")
```

## From a password

To keep the password of a login, use [crypto.password](password.md). The functions here give a key, as for a file that a password opens.

### Argon2id

```
pub fn argon2id(
    password: &Secret<Bytes>, salt: Bytes,
    memory: Int, passes: Int,
    lanes: Int = 1, size: NonNegInt = 32,
    key: Bytes = b"", extra: Bytes = b"")
    : Secret<Bytes>
```

- Argon2id of RFC 9106. It costs memory as well as time, so that a graphics card guesses few passwords at once. **Prefer it to `pbkdf2`.**
- `memory` is in KiB. **Take at least 19,456 with 2 passes,** the numbers OWASP gives, or 65,536 with 3 passes, and more where the wait allows.
- `lanes` cuts the memory into parts that could be filled at once. They are filled one after another here, so 1 is right unless a format says another number.
- `salt` is random, 16 bytes, and new for each password. It is no secret. Keep it and the three numbers beside what the key protects.
- `key` is a secret of the server that goes in too, and `extra` is any other bytes. Most uses leave them out.
- A salt under 8 bytes, a `size` under 4, fewer than 1 pass or lane, and less than 8 KiB for each lane are each a `bug`.

```
let salt = crypto.randomBytes(16)
let key = keyOf(Aes256Gcm,
  argon2id(password, salt, 65536, 3))
```

**Argon2id is not constant in time, by its design.** After the first half of the first pass, the password decides which places of the memory are read. One who can watch the memory of the machine, from another program on it, may learn something about a password. That is the price of being dear to guess.

### PBKDF2

```
pub fn pbkdf2(password: &Secret<Bytes>,
    salt: Bytes, rounds: Int,
    size: NonNegInt = 32,
    hash: HashKind = Sha256)
    : Secret<Bytes>
```

- PBKDF2 of RFC 8018 with HMAC. It is slow on purpose, by `rounds`, so that guessing is slow too.
- **Take at least 600,000 rounds with `Sha256`, or 220,000 with `Sha512`,** the numbers OWASP gives, and more where the wait allows. Fewer than one is a `bug`.
- `salt` is random, at least 16 bytes, and new for each password. It is no secret. Keep it and the number of rounds beside what the key protects.
- Ask for no more bytes than the hash has, 32 or 64. Each part past that takes all the rounds again for you, and not for one who guesses.

```
let salt = crypto.randomBytes(16)
let key = keyOf(Aes256Gcm,
  pbkdf2(password, salt, 600_000))
```

- PBKDF2 needs little memory, so a graphics card guesses fast. Use it where a format or a rule names it.
- The time tells the number of rounds and the size of the salt, and whether a password is longer than a block of the hash, 64 or 128 bytes. It does not tell the password.
- `HashKind` is core's, with the cases `Sha256` and `Sha512`.
