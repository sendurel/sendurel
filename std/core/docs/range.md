# core.range

`Range<T>`: the values from a start to an end.

```
0..10       // 0 to 9
0..=10      // 0 to 10
```

- `a..b`, `a..=b` and range patterns are part of the language.
- A range is a `Seq`. It answers `has` and `size` by arithmetic. A `size` that does not fit an `Int` is a `bug`.
- A range whose end is before its start is empty.
- A range may end at the largest value of its type, as `0..=255` of `U8`.

## Functions

```
pub fn by<T>(r: Range<T>, step: T): Range<T>
pub fn reverse<T>(r: Range<T>): Range<T>
```

- `by` takes every `step`-th value. A step of zero or below is a `bug`.
- A `by` of a range with a step takes every `step`-th of its values, so the steps multiply.
- `reverse` walks from the end to the start. A `reverse` of a reversed range walks up again.

```
for i in (0..10).by(2)       // 0 2 4 6 8
for i in (0..3).reverse      // 2 1 0
for i in (0..10).by(3).by(2) // 0 6
```
