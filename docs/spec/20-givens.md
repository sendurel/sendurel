# Givens

**Ad-hoc polymorphism** is done with givens. An interface with a type parameter, such as `Show<T>`, is declared once. A `given` implements it for one concrete type. A call such as `show(x)` finds the given from the type of `x`, at compile time.

```
codata Show<T> =
  .show(x: T): Str
  .literal(x: T): Str = show(x)

given Show<Int> =
  .show(n) => n.digits

given Show<Money> =
  .show(m) => "{m.amount} {m.currency}"

fn describe<T>(xs: List<T>): Str =
  xs.map(show).join(", ")
// inferred: needs Show<T>
```

An operation of an interface writes the types of its parameters and its result, as a function does. A default body does not change that: `.literal(x) = show(x)` is refused.

Use `given` when a type has one canonical behavior: equality, hashing, a text form, serialization, the natural order of numbers and strings.

**A given is found by type, never by scope.** There is one given for an interface and a type in the whole program, and `with` cannot replace it. `with` installs providers for effects only.

`given Trace = noTrace` names the default provider of an effect, which `with` does replace. It is a different thing that uses the same word, with one meaning in common: a value the compiler supplies when the program names none. Effects and providers describes it.

- What differs per collection or per field is a named given, which the last section describes. A wrapper type with its own given does it too: a legacy API that wants dates as Unix seconds may use a field of type `UnixSeconds`.
- What differs per call is an argument, as a later paragraph shows.
- What depends on where the program is running, such as the user's locale, is an effect. A function that formats for a reader takes the locale as a parameter, with the effect as its default.
- A set or a map can therefore never be built under one order and searched under another.

```
data UnixSeconds = (at: Instant)

given Codec<UnixSeconds> = ...

data LegacyOrder =
  (id: Int, placed: UnixSeconds)
  derives Codec
```

- An interface is used this way when it has a type parameter and givens. Its operations are called by bare name, as `show(x)`, or with a dot, as `x.show`.
- A function that is generic in the type lists the given in its `needs` clause, as `needs Show<T>`. The caller supplies it from the type, with nothing to write.
- A call whose given does not exist is a compile error that names it: `show(x)` for a type with no `Show`, or `a == b` on a data type with no `Eq`.

**A given with nothing to write ends after its interface.** This is so when every operation has a default, or when the interface has only laws and needs.

```
codata Number<T>
    needs Add<T, T => T>,
      Mul<T, T => T>,
      IntLiteral<T> =
  law unit(a: T) = a * 1 == a

given Number<Int>
```

- The type must have each given that the interface needs.
- What an interface needs comes with it. A function that `needs Number<T>` may use `+`, `*` and a literal on a `T`.
- A need that two interfaces bring is one need: `needs Real<T>, Field<T>` has one `Number<T>`.
- An interface may need another one more than once, for other types: `codata Scale<V, S> needs Mul<V, S => V>, Mul<S, V => V>`. A function that needs only `Scale<V, S>` has both. Interfaces of one name from two modules are two interfaces: `codata Both<T> needs a.Tag<T>, b.Tag<T>` brings each.

**A value of an interface type.** An interface is a codata type, so a value of it can be written as a type, built as an object and returned. It is an ordinary value. It is passed as an argument and its operations are called with a dot. It is never installed, and the lookup of givens never finds it.

```
fn euros(): Show<Money> =
  .show(m) => "EUR {m.cents / 100}"

fn receipt(m: Money,
           fmt: Show<Money>): Str =
  "Total: " + fmt.show(m)

receipt(total, euros())
```

- A bare `show(m)` always uses the one given for `Money`.
- `with` installs providers for effects only, so `with Show<Money> = euros()` is a compile error.
- A function that walks a collection takes a collection that has `Seq`, not a `Seq` value.

**A type that the given fixes** is written after `=>`.

```
codata Seq<pinned C => pinned T> =
  .each(c: &C) needs Yield<&T>

codata Add<A, B => Out> =
  .add(a: A, b: B): Out

given<T> Seq<Tree<T> => T> = ...
given Add<Matrix, Vec3 => Vec3> = ...
```

- The types before `=>` find the given. The types after it come out of it.
- Where a call asks for another type after `=>` than the given fixes, it is an error. A `List<Int>` does not go to a function that `needs Seq<C => Float>`. The same holds for a `needs` clause that answers.
- `=>` is written at every use: in the declaration, in a given, in a `needs` clause and in a type. So a reader sees which types come out without opening the declaration.
- Two givens with the same types before `=>` clash, whatever stands after it.
- Every type variable of a given stands in a type before `=>`. Otherwise nothing could fill it.
- Exits and effects stand behind the output they belong to, as in `Index<Json, Str => Json | none>`.
- An interface with no such type has no `=>`, as `Show<T>`.
- This replaces the member `type Out` that the operator interfaces had.

`View<T, V>` has no `=>`: both types find the given. A type may have several views, and the case in the pattern says which one is meant. The module of a view type can add a view to a type of a library.

**A refinement type uses some givens of its base type,** though it is a type of its own: `Eq`, `Ord`, `Hash`, `Show` and `Codec` of core. A `Port` is shown, compared and hashed as its `Int` is. An alias has the givens of the type it names.

- Its `Codec` writes the value as the base does. It checks what it reads: a value that does not fit is the exit `bad`.
- Any other interface needs a given for the refinement itself, since a given of the base may make a value that does not fit. So the `sum` of a `List<Port>` is written `ports.map(p => p.value).sum`.

- A refinement derives nothing. `derives` on one is a compile error at the `derives` line, since it has those of its base already.

**Tuples derive the four.** Core says that every tuple derives `Eq`, `Ord`, `Hash` and `Show`, with the derives of core. A tuple's shape is a record with the fields `0`, `1` and so on, and no name.

- So a tuple has a given when each of its parts has one, and `(2, "ann") < (2, "bob")`.
- Its `Show` is `(2, "ann")`, each part in its literal form.

**A given that depends on another** declares its type variables after `given` and lists what it needs, as a function does. The list is written in full, as on a public function: nothing is worked out from the body. A given is always public, since it is found from every module, and `pub` is not written on one.

```
given<T> Show<List<T>> needs Show<T> =
  .show(xs) =>
    "[" + xs.map(literal).join(", ") + "]"
```

Each entry in the `needs` of a given names only type variables of its head and is smaller than the head, counting type names and type variables together. So choosing a given always ends. An entry may hold a type variable inside a type, as `needs Show<Pair<T, Int>>`. A given whose need is as large as its head is a compile error.

```
// refused: the need is not smaller
given<T> Show<Box<T>>
    needs Show<List<Box<T>>>
```

The parts of a list are written in their literal form, which the paragraph on `Show` below describes.

- Two givens that could match one type are a compile error. `given<T> Show<T>` beside `given Show<Int>` is rejected. Nothing is ranked, and no given is a special case of another.
- When the two are in different packages, the error is reported in the module that sees both. `given<T> Label<T>` in the package of `Label` and `given Label<Money>` in the package of `Money` clash in a module that imports both.
- Adding a given with a type variable to a published interface is therefore a breaking change.
- So there is no catch-all given with exceptions. A type has its own given, or gets one with `derives`.

**A law of an interface** is written inside it, with the word `law`. It is a named condition that every given of the interface must keep.

```
codata Ord<T> needs Eq<T> =
  .less(a: T, b: T): Bool

  law irreflexive(a: T) =
    not less(a, a)

  law transitive(a: T, b: T, c: T) =
    not (less(a, b) and less(b, c))
      or less(a, c)

  law equal(a: T, b: T) =
    (not less(a, b) and not less(b, a))
      == (a == b)
```

- A law is a condition over the operations of the interface. It gives a `Bool`, and it has no effects and no exits.
- It is not an operation. A given cannot replace it, and it is not in the program that ships.
- It is checked for types like an operation with a default body. So it uses what the `needs` of the interface names: `a < b` takes `Ord<T>` there. Only `==` needs no such line. A type that has no `Eq` may still have a given, and `sndl test` lists a law that compares its values as not built.
- Its name is no name of an operation of the same interface.
- Its parameters are values that `sndl test` makes. None is in-out or has a default.
- `sndl test` tries the laws of every given a package declares, on generated values. Testing has the rules.
- A given is the one instance for the whole program, so a wrong `Ord<Money>` reaches every `Map` keyed by `Money`. The laws are what reports it.

The interfaces of core have these laws:

- `Eq`: `reflexive`, `symmetric` and `transitive`.
- `Ord`: `irreflexive`, `transitive`, `equal` as above, and `agreeing`: `greater`, `atMost` and `atLeast` say what `less` says.
- `Hash`: `equal`. Equal values have equal hashes.
- `Seq`: `sized`. `isEmpty` is true just when `size` is 0.
- `CodecKey`: `readBack`. The text of a key reads back as the key. It needs the `Eq` of the key.
- `Monoid`: `unchanged` and `associative`. Adding the neutral element, on either side, changes nothing. `(a + b) + c` is `a + (b + c)`, so a sum is the same however it is grouped.

- `Number`: `zero` and `unit`. Adding 0 and multiplying by 1 change nothing.
- `Real`: `order`. `toFloat` keeps the order.
- `Integer`: `parts` and `side`. `(a / b) * b + a % b` is `a`, and a rest has the sign of the divisor.
- `Field`: `same` and `halves`. `a / 1` is `a`, and two halves are the whole.

`Float` keeps them: floats have a total order, so a NaN equals itself. Its sums round, so two groupings may differ in the last digits, and `associative` allows for that.

**A `Monoid` whose addition rounds** says when two sums are close enough, with `nearSum`. `nearSum(x, y, parts)` is whether `x` and `y`, two sums of `parts`, differ by no more than rounding explains.

```
data Spot = (x: Float, y: Float)

given Monoid<Spot> =
  .neutral() => Spot(0.0, 0.0)
  .nearSum(p, q, parts) =>
    nearSum(p.x, q.x, parts.map(.x))
      and nearSum(p.y, q.y, parts.map(.y))
```

- Core gives `nearSum` for `Float`, `F32` and `Decimal`. A type that holds them builds on those.
- A type that adds exactly leaves it out. The default is `false`: its two sums are equal, or the law is broken.
- `nearSum` is not an equality. How far apart two sums may be depends on how large the parts are.

**What a clause of a given may use.** A given is not installed anywhere, so it has no scope to take effects from.

- An operation may declare a `needs` of its own in the interface. The caller of the operation supplies it. `Seq` does this: `.each(c: &C) needs Yield<&T>`, and the `yield` reaches the `for` loop that walks the collection. A given in such a `needs`, as in `.render<U>(c: C, x: U): Str needs Show<U>`, is one more that the clause may use.
- Apart from that, a clause may use only other givens, through the `needs` of its given.
- A given cannot read the clock or the database on the quiet. A `Show` that calls `now()` is a compile error.

```
codata Seq<pinned C => pinned T> =
  .each(c: &C) needs Yield<&T>

given<T> Seq<Tree<T> => T> =
  .each(t) => walk(t)   // yields

for x in tree     // receives them
  print(x)
```

- In generic code a given is an argument that the compiler passes. An object made there captures it like any other value, and can use it after the function that made it has returned.

**An interface that requires another** lists it with `needs`, in the place where a function does.

```
codata Ord<T> needs Eq<T> =
  .less(a: T, b: T): Bool

fn dedupe<T>(xs: List<T>): List<T>
    needs Ord<T>
// may use == as well
```

- `needs Ord<T>` brings `Eq<T>` with it.
- The same holds for an operator. With `codata Ring<T> needs Mul<T, T => T>`, a function with `needs Ring<T>` writes `x * x`.
- A given for `Ord<Version>` is rejected when there is no `Eq<Version>`. So `derives Ord` alone is an error, and `derives Eq, Ord` is the form.
- In core, `Ord` and `Hash` both require `Eq`.
- The compiler does not check that the two agree, for example that `a == b` whenever neither is less. That is the law `equal` of `Ord`, which `sndl test` tries.

**A given chosen from the result type.** Some operations take no value of the type, so the call itself picks nothing. The expected type picks the given, or a type argument does. An expected type reaches one step: from a written type on a `let`, a parameter type, the result type or a field. It does not reach through an operator or a dot chain. The one exception is the other side of a comparison, `::` or an assignment operator, which Operators describes: it gives a type to an empty literal or a case, not a result type to a call.

```
let s: Str = neutral()    // Monoid<Str>
let n = neutral<Int>()    // Monoid<Int>
let x = neutral()         // error
let m: Int = neutral() + 1
// error: write neutral<Int>() + 1
```

A `<` starts type arguments only when it touches the name before it and the closing `>` touches the `(`. Anywhere else `<` is a comparison, so `a < b` is never read as the start of a call.

When neither fixes the type, the call is a compile error that asks for one. A bare function name used as a value follows the same rule.

**`Show` is the plain text form,** as `ToString` is in C#. It is pure and invariant: no locale, no effect, the same text everywhere. It suits logs, keys and test output. Text for a reader in a given language is formatting, which is a separate function that takes a locale.

**`Show` has two forms.** The interface has two operations.

- `show` gives the plain form. `print` and a string insertion use it.
- `literal` gives the literal form, which reads back as code. In a string insertion it is written with the specifier `?`, as `"{x:?}"`.
- In the literal form, text and characters are quoted and escaped. For a number the two forms are the same.
- A derived `Show` uses the literal form for its parts. So does the `Show` of a list, a map, a set, a tuple, an `Option`, a `Result` and the other containers, and the message of a failed `assert`.
- A case with no fields is written by its name alone, with no parentheses.

```
print("Ann")    // Ann
print('a')      // a
print(user)
// User(name: "Ann", tags: ["a", "b"])
print(["a"])    // ["a"]
print(Green)    // Green
```

A failed `assert name == "Bob"` reports `assert failed: name == "Bob" (name = "Ann")`.

```
codata Show<T> =
  .show(x: T): Str
  .literal(x: T): Str = show(x)
```

- The literal form defaults to the plain one, so a given writes it only when the two differ, as `Show<Str>` and `Show<Char>` do.
- A given writes a clause for every operation that has no default. A missing one is a compile error, and so is a clause for a name the interface does not have.

**Behavior that varies per call is an argument, not a provider.** Users have no canonical order, so the sort key is passed in.

```
users.sortBy(.name)
users.sortBy(.age, Descending)
users.sortBy(u => (u.country, u.name))

[3, 1, 2].sort   // natural order
[3, 1, 2].sort(Descending)
```

A comparer says what smaller means, and a direction says which end comes first. `sort` and `sortBy` both take `order: SortOrder = Ascending` and then `less`, which is passed by name. `SortOrder` is a data type with the cases `Ascending` and `Descending`. Equal keys keep their input order in both directions.

A comparer is an optional argument whose default is the given. A call that leaves it out needs `Ord`: for the key's type in `sortBy` and for the element type in `sort`. `Ord` is given only for types with a natural order. The order of `Str` is by code point. An order for a language is a comparer built from a locale.

```
names.sort
names.sort(less: collator(hu))
vs.sort(Descending, less: newer)
```

A `given` for a type may be declared only in the module that defines the type or the interface, so two libraries cannot supply conflicting ones. A type from a library that lacks a given gets a named given, or is wrapped in a type of your own.

- The type is the one at the top of a type before `=>`. A type inside a type argument does not count: `given Show<List<Money>>` may not stand with `Money`. It follows from `Show<List<T>>` and `Show<Money>`.
- With two types before `=>`, either will do. `given Add<Matrix, Vec3 => Vec3>` may stand with `Add`, with `Matrix` or with `Vec3`.
- So the compiler looks for a given in those modules only, and never searches the program.
- Two packages may each declare `Add<A, B>` for a type of the other. The module that sees both reports the clash.

## Named givens

**A given may have a name.** A named given is never found by type. It is used only where its name is written, after a type argument, and the name is part of the type.

```
given Eq<Str> as noCase =
  .eq(a, b) => a.lower == b.lower

given Ord<Str> as noCase =
  .less(a, b) => a.lower < b.lower

var tags: Set<Str by noCase> = Set.empty
tags = tags.add(name)
for t in tags
  print(t)        // t is a Str
```

- `as` after the head of a given, and `by` after a type argument, are special only there.
- The default is untouched. A program that writes no name behaves as before.
- `Str by noCase` stands where a type argument does. Its values are `Str` values. Only the givens that generic code receives differ.
- A name makes another type. `Set<Str by noCase>` and `Set<Str>` are different types, and neither is passed for the other. So a set is never built under one order and searched under another.
- A name covers what it can. `Str by noCase` gives `Eq` and `Ord` from `noCase`, and every other interface from the default. A name that gives nothing where it stands is a compile error.
- A name keeps an interface with what it requires. A named `Ord` with no `Eq` of the same name is a compile error.
- Any module may declare a named given. No lookup searches for one, so two packages cannot clash. Two names that are the same are told apart by their module, and a name is imported as a function is.
- No module may make a name its default. That would be finding by scope.
- A type with no default may have named givens only. `Set<User by name>` is fine, and `Set<User>` is an error.
- `sndl test` tries the laws of a named given as it does those of a default.
- Adding a named given is a minor change. A name in a public type is part of the signature.

**A name in a call.** A name may stand in any type argument of a call.

```
fn bigger<T>(a: T, b: T): T
    needs Ord<T> =
  if a < b then b else a

bigger<Str by noCase>("a", "B")   // B

fn smallest<T>(s: Set<T>): T | none
    needs Ord<T>

smallest(tags)   // a Str
```

- A type variable stands for one type with one set of givens. Each need on `T` comes from the name where the name gives that interface, and from the default otherwise. Two names, or a name and none, are two types: a function that wants both takes two type variables.

**Every interface may take a name,** the operators and the interfaces behind syntax too.

```
given Add<Int, Int => Int> as clock =
  .add(a, b) => (a + b) % 24

fn twice<T>(a: T): T
    needs Add<T, T => T> =
  a + a

twice<Int by clock>(15)   // 6
```

Core has two such names for the whole number types, `wrap` and `saturating`:

```
fn power<T>(x: T, n: Int): T
    needs Number<T>

power(3, 60)             // a bug
power<Int by wrap>(3, 60)
power<U8 by saturating>(3, 60)   // 255
```

- A value carries no name. On a known type, `a + b`, `a < b`, `for`, `x[k]` and a literal use the default. In generic code they use the given that was passed, named or not.
- So with `xs: List<Int by wrap>`, `xs[0] + xs[1]` adds by the default. The checker warns where a variable's type names a given that its syntax does not use.
- Where the type has a default, a named given fixes the same types after `=>` as the default does. With no default, it fixes what it says. So the result type of a call never changes with a name.

**A named given may have type variables,** under the rule that each need is smaller than the head.

```
given<T> Eq<T> as reversed needs Eq<T> =
  .eq(a, b) => a == b

given<T> Ord<T> as reversed needs Ord<T> =
  .less(a, b) => b < a

var top: Heap<Int by reversed> =
  Heap.empty
```

**An alias may hold a name.** `alias Tag = Str by noCase` stands where a type argument does, as `Set<Tag>`. A refinement keeps its base's defaults; a named given for it is declared for the refinement type.

**A field of a type that derives may name a given.** The derive uses it for that field in place of the field type's default.

```
data LegacyOrder =
  (id: Int,
   placed: Instant by unixSeconds)
  derives Codec
```

- The field is an `Instant`. No wrapper type is needed.
- A name on a field is allowed only where the type derives an interface the name gives. Otherwise it is a compile error.
