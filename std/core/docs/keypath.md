# core.keypath

`KeyPath<T, V>`: the way from a value of `T` to a part of it of type `V`, as a value.

```
pub fn get<T, V>(p: KeyPath<T, V>, x: T): V
pub fn set<T, V>(p: KeyPath<T, V>, x: T,
                 v: V): T
```

- `get` reads the part.
- `set` gives a copy of `x` with the part replaced.
- Two paths join with `+`.

```
let city: KeyPath<User, Str> =
  .address.city
city.get(user)
city.set(user, "Pécs")

let street = address + .street
```
