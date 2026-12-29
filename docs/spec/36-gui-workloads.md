# GUI workloads

Version 0.1 has no library for a user interface and builds no windowed program. This page shows how the language fits one. [The roadmap](../roadmap.md) says when the kind of app comes.

Declarative user interfaces fit the design well. Classic retained-mode toolkits, built from widget objects that point at each other, fit poorly.

| Concern | How it maps |
| --- | --- |
| UI-thread affinity | A `Ui` effect that only the UI loop provides |
| Background work | `background` blocks and tasks, with results returned to the UI loop |
| Screen lifetime | A scope per screen; closing it cancels its tasks |
| View description | Trailing blocks with a builder effect |
| User input | Messages, or an event stream per component |
| Events with several listeners | `Event<T>`, with the subscription as a `use` resource |
| Reactive values | Signals owned by a `Reactive` provider |
| Observable view models | `@observable` and a `derive` |
| Two-way binding | Key paths |
| State kept per view position | Call-site ids |

**Thread affinity.** Code that touches widgets needs `Ui`. A `background` block runs on a thread of its own without that provider, so touching a widget inside it is a compile error.

```
fn refresh(id: Id) =
  spinner.show()
  let data = background { fetch(id) }
  spinner.hide()
  list.show(data)
```

`background` gives the value of its block, and its exits reach the caller. Its signature is in the `sync` package.

The function reads top to bottom, and it resumes on the UI loop after the fetch. If the screen's scope closes first, the fetch is canceled.

## Model, messages and view

```
data Model = (name: Str, count: Int)
data Msg   = | Inc | Rename(Str)

fn update(m: Model, msg: Msg): Model =
  match msg
    Inc       => m with (count: m.count + 1)
    Rename(s) => m with (name: s)

fn view(m: Model) =
  column {
    text("{m.name}: {m.count}")
    button("+1", on: Inc)
    input(m.name, on: Rename)
  }
```

- `update` is a pure function, so a test is one line: `assert update(m, Inc).count == 1`.
- The runtime compares successive results of `view` and changes only what differs.
- In-place reuse keeps `with` cheap when the model has one owner.

## Events

An event with several listeners is a library type. It fills the role of a multicast delegate in C#. A subscription is a resource, so it ends with its scope and cannot leak.

```
let saved = Event<Invoice>()

use sub = saved.subscribe(inv =>
  emit(Refresh(inv.id)))

saved.raise(invoice)
```

A stored handler cannot capture and change its owner, because a kept function cannot hold a borrow. Handlers therefore emit messages, as above, or a component reads its events as a stream in its own task.

```
for click in saveButton.clicks
  save(model)
```

## Signals

```
let count   = signal(0)
let doubled = computed { count.get() * 2 }

text(computed {
  "Double: {doubled.get()}"
})
button("+1") { count.set(count.get() + 1) }
```

- `text` takes a value, in a view of a model and with signals alike. A text that follows signals is a `computed`, so it is written again when one changes.
- The `Reactive` provider owns every cell. A signal is a handle, which is plain data, so stored handlers can capture it freely.
- Dependency tracking is a handler that records which signals a block read. When one changes, only those blocks run again.
- `@observable` on a data type generates a signal for each field.

```
@observable
data Profile = (name: Str, email: Str)

input(profile, .name)
checkbox(profile, .settings.notify)
```

A key path gives the control both read and write access to one field.

## Limits

- Object graphs with back-pointers need `Weak` and `Shared`. A design that depends on them works against the language.
- Native toolkits are object-oriented. Binding COM, Cocoa or Qt through a C interface is heavy, and subclassing a toolkit class has no direct equivalent. A tool can write bindings from metadata as a `.sndl` file.
- The practical routes are a renderer of its own over a graphics library, or a web view.
- There is no widget inheritance. Reuse is through composition and delegation.
