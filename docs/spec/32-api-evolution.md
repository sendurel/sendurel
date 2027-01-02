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

- **A function stays open to new failures through the type its exit carries.** A public signature lists every exit, and a new exit breaks each caller that does not handle it. A new case of the `open data` that an exit carries changes no signature.

```
// a later release adds a case, and
// `find` above stays as it is
pub open data DbError =
  | Timeout | Conflict | Locked
```

- A caller that passes `fail` on, or handles it without looking inside, writes nothing for the new case. One that looks inside has the default branch.
- The same holds where a pattern must not fail: a `let` on the only case of an `open data` of another package needs an `orelse`.

**An open record** may get fields, and never a case. It is written as a record, `pub open data P = (x: Int)`. So another package reads it by the names of its fields, and its pattern ends in `..`, which stands for the fields to come. Written with a case of its own name, `pub open data P = | P(x: Int)`, the type may get cases instead, and is read as any open type.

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
- The fields of a case are fixed, on an open type too: a pattern in another package reads them by place. A new field in a case is a breaking change, also with a default. A case that is to grow holds one field, an open record.
- A new field can still meet a function of that name that another module wrote for the record, which is an error at that function. Its author gives the function another name.
- A new operation or a new given can meet a name in the same way: a bare call in another module may then fit two effects, or two interfaces of one type may offer the name. It is an error at that call, which its author writes in the full form. None of these clashes makes the addition a breaking change.
- Adding a given with a type variable to a published interface is a breaking change, because it can overlap a given of another package.

**The libraries of this repository** mark as open every error type that an exit carries, as `ParseError` and `IoError`, and every record of options, as the `Options` of `std/json`. A program that looks inside such an error has a default branch, and one that reads such a record names its fields.

**What breaks a caller in another package,** and what does not:

| Change | Breaks |
| --- | --- |
| A public name gone or renamed | yes |
| A parameter, a result or a field changed | yes |
| A new exit, or an exit with another type | yes |
| An exit gone | yes |
| A new `needs` | yes |
| A new case of a type that is not open | yes |
| A case gone or changed | yes |
| `open` put on a type that callers use | yes |
| A new operation with no default body | yes |
| A new public name | no |
| A new parameter with a default | no |
| A need gone | no |
| A new case of an `open data` | no |
| A new last field with a default, on an open record | no |
| A new operation with a default body | no |
| `open` taken off a type | no |

- An exit that is gone breaks a caller that handles it: an `on` clause for an exit the call cannot take is a compile error.
- Putting `open` on a type breaks each `match` that names every case. So a library marks a type before its first release, or when it breaks its callers anyway.
- Taking `open` off leaves a default branch that is never reached, which is a warning.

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
