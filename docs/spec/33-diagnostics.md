# Diagnostics

This page is the design of traces for exits. Of it, `note` is accepted, its text is never shown, and the compiler warns about it. The rest is not built. What works is the trace of a bug, in Bugs and assertions, and the messages of the compiler, each with a code such as `[B01]`. [Confusing messages, explained](../messages.md) takes the hard ones by their code.

Exits are cheap jumps with no stack unwinding, so the trace is built as an exit propagates. Each hop appends one code address to a small buffer, the technique Zig uses for error return traces.

```
let cfg = load(path)
  note "loading config {path}"

// printed on an unhandled exit:
// io: file not found
//   at fs.open        fs:41
//   at config.load    config:12
//      loading config /etc/app.toml
//   at main           main:5
```

- The trace shows the path the failure traveled, including across `par` branches and suspended tasks, where ordinary stack traces break down.
- `note` attaches context to any exit passing through that point.
- `Trace` is an effect: on in debug builds, off or sampled in release. Its default provider is declared with `given` in its module, and the generated entry point installs the one that fits the build, as Effects and providers describes.

**`note` is a clause like `on`.** `note "..."` follows a call, on the same line or on an indented line below it. It adds its text to a failure that leaves the call. `note` is a word with a meaning in this construct only.

```
let cfg = load(path) note "config"

let cfg = load(path)
  note "loading config {path}"
```

**Spans** use the same scoping as every other provider, so they follow work into concurrent branches.

```
span("getInvoice") {
  par
    u = fetchUser(id)   // same span
    o = fetchOrders(id)
}
```

**Debugging.** Providers are lexically scoped, so a debugger can show the provider stack (which `Clock`, which `Db`) beside the call stack.
