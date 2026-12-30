# crypto.kdf

Keys made from other secrets: from a strong one with HKDF, from a password with PBKDF2.

```
import std/crypto.kdf { hkdf, pbkdf2 }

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

## From a password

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

- PBKDF2 needs little memory, so a graphics card guesses fast. Argon2id is stronger against that, and is not here yet.
- The time tells the number of rounds and the size of the salt, and whether a password is longer than a block of the hash, 64 or 128 bytes. It does not tell the password.
- `HashKind` is core's, with the cases `Sha256` and `Sha512`.
