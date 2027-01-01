# crypto.cipher

Encryption that also finds every change: AES-GCM and ChaCha20-Poly1305.

```
import std/crypto.cipher {
  newKey, open, seal
}

let key = newKey()
let box = key.seal(text.bytes)
let back = key.open(box)
  orelse return badFile()
```

**No expert outside the project has reviewed this code.** It gives the published results, and it was looked at as "What was checked" says. For data whose loss would be grave, use a library that has been reviewed, until this one has been.

## Seal and open

```
pub fn seal(k: &Key, plain: Bytes,
            extra: Bytes = b""): Bytes
    needs Entropy
pub fn open(k: &Key, sealed: Bytes,
            extra: Bytes = b""): Bytes
    | forged
```

- `seal` makes a new random nonce for each message. The result is the nonce, the encrypted bytes and the tag: 28 bytes more than `plain`.
- `open` checks the tag over all of it first. When one bit is not the one of the seal, it leaves through `forged` and gives no byte of the data.
- `forged` does not say what is wrong. Another key, other `extra` bytes and a cut give the same exit.
- `extra` is for what both sides know and is not hidden, such as the name of the file or the number of the user. It is not in the result. A sealed message moved to another place then does not open there.

```
let box = key.seal(note, path.bytes)
```

- The size of the data is not hidden: the result is as long as the data and 28 bytes.
- An old message that is sent again opens again. Put a number or a time into `extra` or the data where that matters.
- The whole message is in memory. A large file is cut into parts by the caller, with the number of the part, and whether it is the last, in `extra`.

## Keys

```
pub data Cipher =
  | Aes128Gcm
  | Aes256Gcm
  | ChaCha20Poly1305
  derives Eq, Show

pub unique opaque data Key

pub fn newKey(c: Cipher = Aes256Gcm): Key
    needs Entropy
pub fn keyOf(c: Cipher,
             bytes: Secret<Bytes>): Key
    | badSize
pub fn revealKey<U, ..R>(k: &Key,
    f: Bytes -> U ..R): U ..R
pub fn keySize(c: Cipher): Int

pub let nonceSize: Int = 12
pub let tagSize: Int = 16
```

- A `Key` knows its cipher, so a key for one is not used with another by accident.
- It holds a `Secret`: it cannot be printed, encoded or compared, and its bytes are wiped at its end.
- `keySize` gives the bytes in a key, 16 or 32. A nonce has `nonceSize` bytes and a tag `tagSize`, for every cipher.
- `keyOf` takes bytes that were kept, or that come from [crypto.kdf](kdf.md). **A password is not a key.** Make one from it with `argon2id`.
- `revealKey` lends the bytes, to keep them somewhere safe.
- **Make a new key before one has sealed 2^32 messages,** about four billion. The nonces are random and 12 bytes long, and past that number two could be the same.

| Cipher | Key | Choose it |
| --- | --- | --- |
| `Aes256Gcm` | 32 bytes | By default |
| `Aes128Gcm` | 16 bytes | Where a format asks for it |
| `ChaCha20Poly1305` | 32 bytes | Where the processor has no instructions for AES |

## A nonce of your own

```
pub fn sealWith(k: &Key, nonce: Bytes,
    plain: Bytes,
    extra: Bytes = b""): Bytes
pub fn openWith(k: &Key, nonce: Bytes,
    sealed: Bytes,
    extra: Bytes = b""): Bytes
    | forged
```

These are for a protocol or a format that says which nonce to use. The nonce is 12 bytes, another size is a `bug`, and it is not in the result: the encrypted bytes come first, then the tag of 16 bytes.

**Never use a nonce twice with one key.** Two messages with one nonce give both away, and let anyone forge more. `seal` cannot make this mistake.

## What was checked

- **Two ways to the same bytes:** AES-GCM runs on the processor's instructions for AES where it has them, and in Sendurel where not. Each check here was run on both.
- **The results:** every vector of Wycheproof and of NIST's files for GCM with a nonce of 12 bytes and a tag of 16, the example of RFC 8439, and random messages compared with OpenSSL. `scripts/check-vectors.sh` runs them all.
- **Constant time:** the code reads no table at an index that depends on a key or on data, and takes no branch on one. The compiler could add such a branch, so the machine code for x86-64 was run under valgrind with keys and data marked as secret. It finds none but the question whether the tag is right. `scripts/check-secret-marks.sh` runs it.

## What is not guaranteed

- **The language has no rule that keeps code constant in time.** The check above holds for this code, this compiler and x86-64. Another version of the compiler needs it again. The code for ARM64 comes from the same source, but the routines for its AES instructions are its own, and valgrind was not run on either.
- **A processor may take more time for some products than for others.** The sums that make the tag multiply words that depend on the key: in ChaCha20-Poly1305 always, in AES-GCM where the processor has no instructions for it. The processors of today for x86-64 and ARM64 take the same time for all, as far as their makers say, and some small ones do not.
- **What else leaks from a machine is not looked at:** its power, its heat, or what it runs ahead of time on a wrong guess.
- **Not everything is wiped.** The key, the keys of the rounds and the blocks made from them are set to zero after each call. What a register or the stack held for a moment is not, and neither are the data and copies of it.
- The interpreter, and so compile-time code, promises nothing about time.

There is no encryption without a tag here, as AES-CTR or AES-CBC, on purpose: a change of such data is not found.

## The encryption of zip archives

```
pub fn winzipSeal(password: &Secret<Bytes>,
    data: Bytes, bits: Int = 256): Bytes
    needs Entropy
pub fn winzipOpen(password: &Secret<Bytes>,
    sealed: Bytes, bits: Int = 256): Bytes
    | wrongPassword | forged
```

These are the AES of WinZip for one entry of a zip archive (AE-1 and AE-2), which `std/archive` uses. Use them for nothing else: the format makes the key from the password with 1,000 rounds of PBKDF2 and SHA-1, so a short password is found by trying. For other data take `seal` of a `Key`.

- `winzipSeal` gives a new salt, two bytes that tell a wrong password, the encrypted bytes and a check of 10 bytes. `bits` is 128, 192 or 256; any other is a `bug`.
- `winzipOpen` checks before it decrypts. A wrong password is `wrongPassword`, but about one in 65,536 passes that and is `forged`. Changed or cut bytes are `forged`.
- There is no counter mode without its check.
