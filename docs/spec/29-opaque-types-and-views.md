# Opaque types and views

**Opaque data** is a new, distinct type whose inside is visible only in its own module. It is not an alias: an `InvoiceId` is not an `Int`, even though it is stored as one.

```
// src/billing/ids.sndl

pub opaque data InvoiceId = InvoiceId(Int)
pub alias Cents = Int

pub fn invoiceId(n: Int): InvoiceId
    | invalid =
  if n <= 0 then exit invalid
  InvoiceId(n)

pub fn number(id: InvoiceId): Int =
  match id
    InvoiceId(n) => n
```

From another module:

```
let a = invoiceId(42) orelse return usage()
find(a)                // ok

let b: InvoiceId = 42  // error: not an Int
let c = InvoiceId(42)  // error: private
let d = a + 1          // error: not an Int

let e: Cents = 42      // ok: same type
```

|  | Plain `data` | `opaque data` | `alias` |
| --- | --- | --- | --- |
| A distinct type | Yes | Yes | No |
| Other modules can construct it | Yes | No | Same as the original |
| Other modules can match on it | Yes | No | Same as the original |

- Two opaque types over the same representation cannot be mixed. Passing a `CustomerId` where an `InvoiceId` is expected is a compile error.
- The module controls every way to make a value, so an invariant such as "always positive" holds everywhere.
- The representation can change later, for example from `Int` to a UUID, without breaking callers.
- There is no runtime cost. A data type with one field is stored as that field.
- `derives Eq, Hash, Codec` still works. Callers get those behaviors without seeing the structure.

## Patterns over opaque types

An opaque type hides its constructor, so code outside the module cannot match on it directly. Two mechanisms give patterns back without exposing the representation, and neither adds a declaration kind.

- **Record patterns observe.** A name in a record pattern can be a field or a pure function of the value.
- **Views give constructors.** A `View` given lets the constructors of a plain data type be used as patterns on the opaque type.

The split is by shape. A type that is one bundle of properties exports functions. A type with alternative shapes exports a view.

**The library.** A mail library hides how addresses and bodies are stored.

```
// src/mail/address.sndl
pub opaque data Email = Raw(Str)

pub fn email(s: Str): Email | invalid = ...
pub fn user(e: Email): Str = ...
pub fn domain(e: Email): Str = ...
```

```
// src/mail/body.sndl
pub opaque data Body =
  Raw(kind: Str, bytes: Bytes)

pub data BodyView =
  | Text(text: Str)
  | Html(source: Str)
  | Binary(bytes: Bytes)

given View<Body, BodyView> =
  .view(b) =>
    match b.kind
      "text/plain" =>
        Text(b.bytes.decodeLossy)
      "text/html" =>
        Html(b.bytes.decodeLossy)
      _            => Binary(b.bytes)
```

```
// src/mail/message.sndl
pub data Message =
  (from: Email, subject: Str, body: Body)
```

**The client** matches on both types.

```
fn route(m: Message): Folder =
  match m
    (from: (domain: "acme.com", ..), ..) =>
      Work
    (subject:
       (stripPrefix("[ci] "): job, ..),
     ..) =>
      Builds(job)
    (body: Html(src), ..)
        if src.bytes.size > 1.mb =>
      Bulk
    (from: (user: "noreply", ..),
     body: Text(_), ..) =>
      Notices
    _ => Inbox
```

1. `from` is a real field. `domain` is not a field of `Email`, so it resolves as the dot call `m.from.domain`, and the result is compared.
2. `stripPrefix` takes an argument and has an exit: `fn stripPrefix(s: Str, p: Str): Str | none`. If it returns, `job` is bound. If it exits, the case does not match.
3. `Html` is a constructor of `BodyView`, not of `Body`. The compiler finds `View<Body, BodyView>` and matches on `view(m.body)`.
4. Both mechanisms work in one case.
5. The fallback is required, because every case above can fail.

**A complete match** needs no fallback. The view is plain data, so the usual check applies. Adding a fourth constructor to `BodyView` later turns every such match into a compile error.

```
fn preview(b: Body): Str =
  match b
    Text(t)       => t.takeChars(80)
    Html(src)     =>
      stripTags(src).takeChars(80)
    Binary(bytes) => "{bytes.size} bytes"
```

**Other pattern positions** work the same way. The `let` is allowed because `user` and `domain` have no exits, so the pattern cannot fail.

```
let (user: u, domain: d, ..) = m.from
if m.body is Html(_) then warn()
```

**What the compiler generates.** Each function is called only when a case reaches it, and its result is shared between cases.

```
// the Html and Text cases, roughly
let v = view(m.body)   // at most once
if v is Html(src)
  and src.bytes.size > 1.mb then
  ...
```

**Rules**

- A name in a record pattern is a field, or a pure function whose first parameter is the matched value. It resolves exactly like a dot call.
- Extra arguments go in parentheses after the name.
- An exit means no match. A function with effects is a compile error in a pattern.
- A `View` must be pure and have no exits, and its target must be plain data. There is one per pair of types.
- `View` joins the fixed set of givens the compiler knows, next to the operator givens.
- The hidden constructor stays hidden. `Raw(s)` outside the module is still an error.

**Evolution.** If `Message` later becomes opaque and exports `from`, `subject` and `body` as functions, every pattern above compiles unchanged. A type can also go opaque and keep its old constructors as the view.

**Not covered**

- A view constructor in an expression builds the view, not the opaque type. Construction usually validates and has exits, so it stays a function such as `email(s)`. Making a type opaque still breaks callers that construct it.
- A match can now run library code, the same trade as `+` on a user type. A `view` is expected to be cheap.
- When two views of one type both have a case of the name a pattern uses, the pattern is a compile error.
- One match uses the cases of one view. A match that mixes the cases of two views of a type is a compile error: write one match inside the other.
- A name cannot both build and match. A `pattern` declaration is an idea set aside.

