# crypto.password

A password kept for a login: as a text that tells whether a password is the right one, and not which one it is.

```
import std/crypto { secret }
import std/crypto.password {
  hash, verify
}

let kept = hash(secret(typed.bytes))
...
let right =
  verify(secret(typed.bytes), kept)
    orelse return damaged()
```

What [crypto.cipher](cipher.md) says about a review holds here too: **no expert outside the project has reviewed this code.**

## Hash and verify

```
pub fn hash(password: &Secret<Bytes>,
            cost: Cost = Cost()): Str
    needs Entropy
pub fn verify(password: &Secret<Bytes>,
              kept: Str): Bool
    | badText
```

- `hash` makes a new random salt for each password and runs Argon2id. The text has all that `verify` needs, so nothing else is kept.
- The text has the form that other libraries for Argon2id write and read: `$argon2id$v=19$m=65536,t=3,p=4$salt$hash`.
- `verify` takes as long as `hash` with the cost in the text. It compares in constant time.
- `badText` says that the text is not of this form, or asks for more than 4 GiB. It says nothing about the password.
- **Give `verify` only texts from your own store.** One that an attacker wrote could ask for much memory and time.

## The cost

```
pub data Cost =
  (memory: Int = 65536, passes: Int = 3,
   lanes: Int = 4)
  derives Eq, Show
```

- `memory` is in KiB, so the default is 64 MiB. With 3 passes and 4 lanes it is what RFC 9106 recommends where memory is short. Raise it as far as the machine has room for the logins that come at one time.
- A cost may be raised later: old texts keep their own, and `verify` still reads them. Make a new text at the next login of each user.
- A cost that [argon2id](kdf.md) does not take is a `bug`.

```
let strong = Cost(memory: 262144)
let kept = hash(password, strong)
```

[crypto.kdf](kdf.md) says why Argon2id is not constant in time.
