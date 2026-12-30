# crypto.signature

The owner of a secret key signs a message, and everyone with the public key can check it: Ed25519.

```
import std/crypto.signature as signature

let key = signature.newKey()
let s = key.sign(message)

if not signature.verify(
    key.publicKey, message, s) then
  exit forged
```

What [crypto.cipher](cipher.md) says about a review holds here too: **no expert outside the project has reviewed this code.**

## Keys

```
pub unique opaque data Key

pub fn newKey(): Key needs Entropy
pub fn keyOf(bytes: Secret<Bytes>): Key
    | badSize
pub fn revealKey<U, ..R>(k: &Key,
    f: Bytes -> U ..R): U ..R
pub fn publicKey(k: &Key): Bytes

pub let keySize: Int = 32
pub let signatureSize: Int = 64
```

- A `Key` is the secret key. It cannot be printed, encoded or compared, and its bytes are wiped at its end.
- `publicKey` gives the 32 bytes that `verify` takes. They are no secret, but the one who checks must have them from a source it trusts.
- `keyOf` takes 32 bytes that were kept, and `revealKey` lends them. Some formats keep 64 bytes for a key: the first 32 are the ones, and the rest is the public key.
- A key for [crypto.exchange](exchange.md) is another type. Do not use the bytes of one for the other.

## Sign and verify

```
pub fn sign(k: &Key,
            message: Bytes): Bytes
pub fn verify(key: Bytes, message: Bytes,
              signature: Bytes): Bool
```

- A signature has 64 bytes. The same key and message give the same one, so no random bytes are needed.
- `verify` gives false for a key or a signature of a wrong size too.
- The message is in memory whole. For a large file, sign its hash, and let the message say that it is one.
- An old message that is sent again is still signed. Put a number or a time into it where that matters.
- **The owner of a key can make a bad one,** under which one signature fits several messages. Where the owner may cheat, a signature does not prove which message was meant.
- Two libraries may differ on signatures that only such a bad key makes. This one follows the check of OpenSSL there.

## What was checked

- **The results:** the 1,024 signatures that the authors of Ed25519 published, all vectors of Wycheproof, and random messages compared with OpenSSL. `scripts/check-vectors.sh` runs them.
- **Constant time:** making a key and signing take no branch and no address from the secret key. The machine code for x86-64 was run under valgrind, as for the ciphers: `scripts/check-secret-marks.sh`. `verify` handles no secret, and its time depends on what it is given.

The machine code for ARM64 was not looked at. The code multiplies words that depend on the key, and asks of the processor that every product takes the same time. [crypto.cipher](cipher.md) has the rest of what is not guaranteed.
