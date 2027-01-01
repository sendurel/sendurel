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

**An open record** may get fields, and never a case. So another package reads it by the names of its fields, and its pattern ends in `..`, which stands for the fields to come.

```
// report/src/report/report.sndl
pub open data Options =
  (indent: Int,
   strict: Bool,
   sortKeys: Bool = false)
```

```
// app/src/app/app.sndl
let o = report.Options(2, true)

let (indent: n, ..) = o
let Options(strict: s, ..) = o
```

- A pattern by place, as `Options(n, _, _)`, is a compile error in another package. So is a pattern that names fields and has no `..`.
- Such a pattern cannot fail, so it needs no default branch and no `orelse`.
- Building the record is as for any record. A default fills a field that is not given, so a new last field with a default breaks no caller.
- The package that declares the record may match it in every form.

- **Defaults for new effects.** A function that starts to need a new effect breaks no private caller and no `main` when the effect has a default provider, declared with `given` in the effect's module. The effect is still written in `needs`, like any other, so a public caller adds it to its own clause when it upgrades: a one-line change. Effects and providers describes it.
- **A check of versions** that compares the public signatures of two releases is planned, not in version 0.1. [The roadmap](../roadmap.md) says when. Until then the author of a package judges what breaks.
- **A new operation with a default body** breaks no provider: one that does not write it gets the default. So a `match` on a `Call<E>` of another package's effect ends in `_`, as a `match` on an `open data` does. Inside the package of the effect it may name every operation. A new operation with no default is a breaking change.

```
pub effect Log =
  .write(e: Entry)
  .wanted(l: Level): Bool = true
```

- Adding a field to a public record that is not open is a breaking change: a pattern by place in another package stops compiling. A new last field with a default on an open record breaks no pattern and no call that builds it.
- A new field can still meet a function of that name that another module wrote for the record, which is an error at that function. Its author gives the function another name.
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
