# net

Addresses for the network: IP addresses and ranges, a host with a port, and URIs.

```
import std/net.ip { * }
import std/net.uri { * }

fn mayFetch(text: Str): Bool =
  let u = uri(text) orelse return false
  let h = u.server(Some(443))
    orelse return false
  // a name must be looked up first
  let e = h.endpoint orelse return false
  e.ip.isPublic
```

Everything here is plain values and needs no effect. The package opens no connection yet, and the module `net` itself holds nothing.

| Page | What it holds |
| --- | --- |
| [net.ip](docs/ip.md) | `Ip`, `IpRange`, `Endpoint` and `Host` |
| [net.uri](docs/uri.md) | `Uri`: its parts, joining, changing, one spelling |

## Text from outside

Both modules read text that a stranger may have written.

- **They read strictly and repair nothing.** What programs read in different ways is refused, such as the address `010.0.0.1`, or a URI with two `@` before its host.
- A text that is refused is the exit `bad` with a `ParseError`, which has the place of the mistake. No text is a `bug`.
- The time to read a text grows in step with its size.

**A name must be checked after it is looked up.** A name such as `example.org` may stand for a private address. So a server that fetches what its users name asks `isPublic` of each address the name gives, and connects to that address.

## Preludes

- `net.ip`: `Ip`, `IpRange`, `Endpoint`, `Host`, `ip`, `ipRange`, `endpoint`, `host`.
- `net.uri`: `Uri`, `uri`.
