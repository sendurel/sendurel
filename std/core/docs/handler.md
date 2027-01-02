# core.handler

One handler over a whole effect: a provider made from one function over the calls. Mocks, spies and proxies are written on it. Effects and providers has the rules.

## Types

```
@builtin pub opaque data Call<E>
@builtin pub opaque data Op<E, T ..X>
@builtin pub opaque data Answer<E>
@builtin pub opaque data Effect<E>
```

- `Call<E>` is a call of an operation of `E` as data: `.find(42)` where one is expected. It compares, hashes and shows when its arguments do, and a `match` takes it apart by its operations. A function generic in `E` writes the need for it, as `needs Eq<Call<E>>`.
- `Op<E, T ..X>` is an operation as a value: `Db.find`. `T` is its result and `X` its exits. An operation with type variables of its own has none.
- `Answer<E>` is the answer to one call: an operation, and a value or an exit of it.
- `Effect<E>` is the given the compiler writes for each effect. A function generic in an effect needs it.

## answering

```
pub fn answering<E, ..N>(
    f: keep Call<E> -> Answer<E> needs ..N)
    : E needs Effect<E>, ..N
```

- Gives a provider of `E`. Each operation called on it makes a `Call`, gives it to `f`, and answers with what `f` gives back. The caller is resumed once.
- An answer for another operation than the one called is a `bug` at the call.

```
fn logged<E>(inner: E): E
    needs Effect<E>, Log =
  answering { c =>
    info("call {c.text}")
    c.send(inner)
  }
```

## Answers

```
pub fn reply<E, T, ..X>(op: Op<E, T ..X>,
    value: T): Answer<E>
pub fn replyExit<E, T, ..X>(
    op: Op<E, T ..X>,
    e: Captured<Never ..X>): Answer<E>
pub fn send<E>(c: Call<E>, to: E): Answer<E>
    needs Effect<E>
pub fn pass<E>(c: Call<E>): Answer<E>
    needs E, Effect<E>
```

- `reply` gives a value, `replyExit` takes an exit, as `capture` gives it. Both are checked against the operation when the program is compiled.
- `send` hands the call to another provider and gives its value or exit.
- `pass` makes the call again where it stands and gives its value or exit. In the function given to `answering` the call goes to what is around the place where the provider was made. In a clause of a `handle` it goes to what is around the `handle`.

```
reply(Db.find, draft)
replyExit(Db.find, capture { exit missing })
```

## Reading a call

```
pub fn isOf<E, T, ..X>(c: Call<E>,
    op: Op<E, T ..X>): Bool
pub fn text<E>(c: Call<E>): Str
    needs Effect<E>
```

- `c.isOf(Db.save)` tells whether the call is of that operation.
- `c.text` writes the call in its data form, as `.find(42)`. A block argument is written `{...}`.

## The clause call of a handle

```
pub effect Called<E> =
  .called(c: Call<E>): Answer<E>
```

- `call(c: Call<E>) =>` in a `handle` is the clause for each operation of `E` that has no clause of its own. Handlers and generators has the rules.
- `call(c: Call<..R>) =>` is the clause for each call of each effect of a rest. `Call<..R>`, `Answer<..R>` and the given `Effect<..R>` are over the set of effects that the rest stands for. `text` and `pass` take such a call, and the other functions take a call of one effect.
- `Called` is the effect behind that clause. The compiler writes its uses, and a program does not name it.
