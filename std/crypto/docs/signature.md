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
- **`verify` refuses the weak public keys,** where OpenSSL accepts them. They are the 8 points of small order, which no honest side makes. Under such a key one signature fits many messages, so its owner could sign one text and later claim another. Where such a key is refused, a signature fits one message.
- It refuses a key whose number is written in a second way too, as RFC 8032 asks. OpenSSL accepts some of these.
- On every other key its answer is meant to be that of OpenSSL. Libraries differ on some signatures that only the owner of a key can make, so do not count on every program giving the same answer for those.

## What was checked

- **The results:** the 1,024 signatures that the authors of Ed25519 published, all vectors of Wycheproof, and random messages compared with OpenSSL. `tests/keys.sndl` has every weak key, with a signature that OpenSSL accepts under it. `scripts/check-vectors.sh` runs them.
- **Constant time:** making a key and signing take no branch and no address from the secret key. The machine code for x86-64 was run under valgrind, as for the ciphers: `scripts/check-secret-marks.sh`. `verify` handles no secret, and its time depends on what it is given.

The machine code for ARM64 was not looked at. The code multiplies words that depend on the key, and asks of the processor that every product takes the same time. [crypto.cipher](cipher.md) has the rest of what is not guaranteed.
