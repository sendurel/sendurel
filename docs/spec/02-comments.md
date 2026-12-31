# Comments

There are three comment forms, and each runs to the end of the line.

```
// An ordinary comment.

/// Adds the tax for a country.
///
/// Takes the exit `unknown` when the
/// country has no rate on file.
pub fn withTax(m: Money, c: Country)
    : Money | unknown = ...
```

- `//` starts an ordinary comment.
- `///` starts a documentation comment, which belongs to the declaration that follows it. Its text is Markdown.
- `//!` at the top of a file documents the module. A module is a directory, and its text stands in the file named after it: the module `billing` is documented in `billing/billing.sndl`. A `//!` in any other file is a compile error. The module in `src/` itself has no name, so it has no `//!`: the package's `README.md` documents it. A file compiled alone, outside a package, may start with a `//!`, which documents that file.

```
// src/billing/billing.sndl
//! Invoices, taxes and payments.
```
- A `///` with no declaration after it is a compile error.
- The comment of a field may start right after the `(` of its record, on the same line.
- There are no block comments. Commenting out several lines is an editor command, and a single form avoids the question of nesting.
- Documentation comments appear in editor hints and beside the printed interface of a package.

## Tags

A line of a documentation comment that starts with `@name` opens a tagged part. The part runs to the next tag, or to the end of the comment. What stands before the first tag is the description.

```
/// The rate of a country, in percent.
///
/// @param(c) The country asked about.
/// @returns The rate, as 27 for 27%.
/// @exit(unknown) No rate is on file.
```

Core declares six tags:

| Tag | Says | The compiler checks |
| --- | --- | --- |
| `@param(name)` | What a parameter is | The declaration has it |
| `@returns` | What the value is | The function or operation gives one |
| `@exit(name)` | When an exit is taken | The function can take it |
| `@needs(Name)` | Why an effect or a given is needed | The function needs it |
| `@example` | How to use it, as code | It compiles and runs, in `sndl test` |
| `@todo` | A note for the authors | Nothing |

- A tag with a wrong name is a compile error, so a rename cannot leave a comment behind. No tag is required.
- `@param` names any parameter of the declaration: a value, a type parameter, a rest variable as `@param(R)` for `..R`, or a parameter of an annotation.
- A field is no parameter. It has a `///` of its own, above it.
- A private function may leave its exits and effects to be worked out. `@exit` and `@needs` then name one of those.
- `@returns` does not stand on a function that gives `()` or `Never`.
- A tag stands once in a comment for one name. Only `@example` and `@todo` may be repeated.
- The `@` is the first character after `///` and one blank. A line indented further goes on with the part above it.
- A `//!` may have `@example` and `@todo`. A module has nothing for the other tags to name.
- The tags of a package that a program depends on do not stop its build.

**A tag is an annotation** declared with the place `doccomment`. The text after it is its last parameter, `text: Str`. A library declares its own tags:

```
pub annotation since(version: Str,
                     text: Str)
  on doccomment

/// @since("1.2") Rounds half to even.
```

- `DocName`, the type of the bare name in `@param(c)`, is for the tags of core only.

## Links

A name in brackets, as `[rate]` or `[Money.units]`, is a link to that declaration.

- It is looked up as a name at that place in the file would be: a name of the module, of an import or of core. A name of another module that the file does not import is not found.
- `[Type.part]` is a case, a field or an operation of a type. In the comments of a type and of its parts, a part of that type needs no `Type.` before it.
- A name that is not found is a compile error. So is a parameter, which is no declaration: write it in backquotes.
- What stands in backquotes or in a fenced block is no link. Neither is `[text](address)`, nor a bracket right behind a name, as in xs[i]. `\[` writes a bracket.
- The parts of `@example` and `@todo` have no links.

## Examples

What stands indented under `@example` is the body of a test. `sndl test` compiles it and runs it, so an example cannot go stale.

```
/// Adds the tax.
///
/// @example
///   assert withTax(100) == 127
pub fn withTax(net: Int): Int = ...
```

- The test is named after the declaration: "withTax, example 1". A compile error in it names its line in the comment.
- An example of a public declaration sees what a user sees: the exported names of the module, bare and behind the module's name, as `billing.withTax`. A private name there is a compile error.
- An example of a private declaration sees what its file sees. So does one in a file directly in `src/`, or in a file alone, since no other module can import those. So does one on a given, which has no `pub`.
- It may start with imports of its own.
- A provider it needs is installed inside it with `with`, as in any test.
- `@example(run: false)` is compiled and not run, for code that would wait for a network. The runner lists it as skipped.
- `sndl check` and `sndl build` do not compile examples. They do refuse an `@example` with no code under it, with code on its own line, or with a line that is not indented.
- A fenced block of the Markdown is text and is not checked.

## A full example

A module with each kind of documentation comment: the module's own, a type, a field, a case, an effect, an operation, a provider and a function, with every tag of core.

```
// src/billing/billing.sndl
//! Invoices and the taxes on them.
//!
//! Start with [withTax]. The rates come
//! from the effect [Rates].

/// An amount in the smallest unit of its
/// currency.
pub data Money = (
  /// Cents, or the like.
  units: Int,
  /// The currency, as `"EUR"`.
  currency: Str,
)

/// Where a buyer pays tax.
pub data Country =
  | Hu
  | De
  /// Any country outside the list.
  | Other(code: Str)

/// The tax rates on file.
pub effect Rates =
  /// The rate of a country, in percent.
  ///
  /// @param(c) The country asked about.
  /// @exit(unknown) No rate is on file.
  .rate(c: Country): Int | unknown

/// Rates that are the same everywhere,
/// for tests.
///
/// @param(p) The rate, in percent.
pub fn fixedRates(p: Int): Rates =
  .rate(c) => p

/// Adds the tax for a country.
///
/// The rate is the one [Rates] gives
/// today. Money is rounded down to
/// its smallest unit.
///
/// @param(m) The net amount.
/// @param(c) The country of the buyer.
/// @returns The gross amount, in the
///   currency of `m`.
/// @exit(unknown) The country has no
///   rate on file.
/// @needs(Rates) To look up the rate.
/// @example
///   with Rates = fixedRates(27)
///   let net = Money(100, "EUR")
///   let gross = withTax(net, Hu)
///     orelse bug("no rate")
///   assert gross.units == 127
/// @todo Round half up, as the law asks.
pub fn withTax(m: Money, c: Country)
    : Money
    | unknown
    needs Rates =
  let r = rate(c)
  Money(m.units + m.units * r / 100,
        m.currency)
```

- The text before the first tag is the description.
- A line that continues a tag's text is indented here. Only the code of `@example` has to be.
- `@param(m)` and `@exit(unknown)` name a parameter and an exit of the signature below. `@param(amount)` there would be a compile error.
- `@needs(Rates)` says why the function needs the effect.
- What stands indented under `@example` is a test. It sees what a user of the module sees, so it installs its own provider.
- `@todo` is a note for the authors.
- `[withTax]` and `[Rates]` are links. Each name is looked up where the comment stands.

The manifest is a separate format and uses `#` for its comments.
