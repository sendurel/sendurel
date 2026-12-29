# Domain-specific languages

A domain-specific language here is ordinary, type-checked code. Nothing adds new syntax. These features combine so that code reads like a notation.

| Feature | What it gives a notation |
| --- | --- |
| Blocks in braces | Nested structure and custom constructs |
| Providers installed by a function | Words that exist only inside a block |
| Statement functions | Commands that read like keywords |
| Named and default arguments | Readable options |
| Dot shorthand and key paths | Field references without lambdas |
| Operators through givens | Arithmetic for the domain's own types |
| String templates | Embedded languages, checked at compile time |
| Annotations and `comptime` values | Declarative registration |
| Values in types | Units and dimensions |

**A custom construct** is a function that takes a block.

```
fn retry<T>(times: Int, body: {T}): T =
  for attempt in 1..times
    return body() orelse continue
  body()

let page = retry(3) { fetch(url) }
```

The block's exits belong to the caller, so `retry` needs no annotation for them. The last attempt's exit propagates.

**A builder** installs a provider, and the words inside the block are functions that need it.

```
effect Html =
  .element(tag: Str, attrs: Attrs, body: {})
  .text(s: Str)

fn div(class: Str = "", body: {}) =
  element("div", ["class": class], body)

fn card(user: User) =
  div(class: "card") {
    h1 { text(user.name) }
    for tag in user.tags
      span { text(tag) }
    if user.isAdmin then
      badge("admin")
  }

let page = html { card(user) }
```

- `html` installs the `Html` provider and returns what was built.
- `for` and `if` are the ordinary ones. There is no separate template language.
- `card` is inferred to need `Html`, so it can be called only inside a builder.

**Scoped words.** A word is valid only where its provider is installed, and the compiler enforces it.

```
table {
  row(["Name", "Total"])
  for i in invoices
    row([i.name, i.total.show])
}

// error: no provider for Rows
row(["stray"])
```

**Registration** uses plain calls or annotations.

```
routes {
  get("/invoices/:id", getInvoice)
  post("/invoices", createInvoice)
  group("/admin", needs: Admin) {
    get("/stats", stats)
  }
}
```

**Limits**

- No new operators and no new keywords. A notation is built from functions, blocks and the fixed operators.
- No macros. Code that must be generated comes from a `derive` or a `comptime` value, which add a given or a value and cannot change how source is read.
- Every notation is checked by the same type checker and formatted by the same formatter.
- Translating code to another target, such as SQL, needs quoted code. It is planned, not in version 0.1. [The roadmap](../roadmap.md) says when.
