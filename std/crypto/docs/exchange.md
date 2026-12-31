# crypto.exchange

Two sides that know each other's public key agree on a secret, over a line that anyone may read: X25519.

```
import std/crypto.exchange as exchange
import std/crypto.kdf { hkdf }

let mine = exchange.newKey()
send(mine.publicKey)
let theirs = receive(32)
let shared = mine.agree(theirs)
  orelse return refused()
let key = hkdf(shared, 32,
  mine.publicKey + theirs)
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
```

- A `Key` is the secret key of one side. It cannot be printed, encoded or compared, and its bytes are wiped at its end.
- `publicKey` gives the 32 bytes that go to the other side. They are no secret.
- `keyOf` takes 32 bytes that were kept, and `revealKey` lends them, to keep them somewhere safe. **A password is not a key.**
- Make a new key for each connection where both sides are there at once. Then a key that is stolen later opens nothing of before.

## Agree

```
pub fn agree(k: &Key, theirs: Bytes)
    : Secret<Bytes>
    | badKey
```

- Both sides get the same 32 bytes, each from its own secret key and the public key of the other.
- **Do not use the bytes as a key.** They are not evenly random. Make keys from them with [hkdf](kdf.md), with both public keys in `info`, in an order both sides know.
- **It does not tell who the other side is.** One in the middle can agree with both. Sign the public keys with [crypto.signature](signature.md), or compare them over another way.
- `badKey` is for a public key that has not 32 bytes, and for the few that give zeros with every secret key.

## What was checked

- **The results:** the vectors of RFC 7748 and all of Wycheproof for X25519, and random keys compared with OpenSSL. `scripts/check-vectors.sh` runs them.
- **Constant time:** no branch and no address depends on a secret key, but the question whether the shared secret is zeros. The machine code for x86-64 was run under valgrind, as for the ciphers: `scripts/check-secret-marks.sh`.

The machine code for ARM64 was not looked at. The code multiplies words that depend on the key, and asks of the processor that every product takes the same time. [crypto.cipher](cipher.md) has the rest of what is not guaranteed.
