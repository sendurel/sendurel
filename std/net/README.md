# net

The network: connections over TCP, datagrams over UDP, socket files and the names of hosts, and the addresses they use: IP addresses and ranges, a host with a port, and URIs.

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

`net.ip` and `net.uri` are plain values and need no effect. The module `net` opens connections, and each right to do so is an effect.

| Page | What it holds |
| --- | --- |
| [net](docs/net.md) | `Connect`, `Listen` and `Udp`, connections, listeners, datagrams, socket files, the network in memory |
| [net.ip](docs/ip.md) | `Ip`, `IpRange`, `Endpoint` and `Host` |
| [net.uri](docs/uri.md) | `Uri`: its parts, joining, changing, one spelling |

## Text from outside

Both modules read text that a stranger may have written.

- **They read strictly and repair nothing.** What programs read in different ways is refused, such as the address `010.0.0.1`, or a URI with two `@` before its host.
- A text that is refused is the exit `bad` with a `ParseError`, which has the place of the mistake. No text is a `bug`.
- The time to read a text grows in step with its size.

**A name must be checked after it is looked up.** A name such as `example.org` may stand for a private address. So a server that fetches what its users name asks `isPublic` of each address the name gives, and connects to that address.

## Preludes

- `net`: `NetError`, `Place`, `Conn`, `ConnState`, `ReadHalf`, `WriteHalf`, `Listener`, `UdpSocket`, `Datagram`, `Connect`, `Listen`, `Udp`, `connect`, `listen`, `udp`, `serve`, `local`, `pipe`.
- `net.ip`: `Ip`, `IpRange`, `Endpoint`, `Host`, `ip`, `ipRange`, `endpoint`, `host`.
- `net.uri`: `Uri`, `uri`.
