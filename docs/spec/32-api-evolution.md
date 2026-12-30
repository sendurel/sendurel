# API evolution

Effects and exits are inferred inside a module and declared at its public boundary. That keeps private code concise and makes every public change deliberate.

```
pub fn find(id: Id): Invoice
    | missing
    | fail: DbError
    needs Db

pub open data DbError =
  | Timeout | Conflict

given Trace = noTrace
```

- **`open data`** forces callers to include a default branch, so adding a case is not a breaking change. A `match` in another package that names every case and has no `_` is a compile error. The package that declares the type needs no default branch, and its compiler points out the places to change when a case is added.

```
match e        // another package
  Timeout => retry()
  Conflict => ask()
  _ => giveUp()
```

- The same holds where a pattern must not fail: a `let` on the only case of an `open data` of another package needs an `orelse`.
- A pattern with field names, as `(x: a, y: b)`, counts as reading the fields. It needs no default branch.
- **Defaults for new effects.** A function that starts to need a new effect breaks no private caller and no `main` when the effect has a default provider, declared with `given` in the effect's module. The effect is still written in `needs`, like any other, so a public caller adds it to its own clause when it upgrades: a one-line change. Effects and providers describes it.
- **A check of versions** that compares the public signatures of two releases is planned, not in version 0.1. [The roadmap](../roadmap.md) says when. Until then the author of a package judges what breaks.
- Adding a field to a public record whose fields are visible is a breaking change, because a function of that name in another module becomes an error.
- Adding a given with a type variable to a published interface is a breaking change, because it can overlap a given of another package.

**`@obsolete`** marks a declaration that should no longer be used. Every use of it is reported with the message, and the declaration keeps working.

```
@obsolete("use totalWithTax")
pub fn total(i: Invoice): Money = ...
```

- Marking a declaration obsolete is not a breaking change. Removing it is.
- It can stand in every place an annotation has: on a type, a case, a field, a function, an operation of an interface or an effect, a given, a test, a `let`, a `var` and a file.

- A use is a warning. With `error: true` it is a compile error, for the last release before the declaration is removed.
- A use inside the module that declares it is not reported.
- It records no version and no date.

```
@obsolete("use totalWithTax", error: true)
pub fn total(i: Invoice): Money = ...
```

A new required effect with no default is still a breaking change. Unlike Java's checked exceptions, it breaks only at the public boundary and the composition root, because every function in between is inferred.
