# net.ip

IP addresses, ranges of them, and a host with a port.

```
import std/net.ip { * }

let office = ipRange("10.0.0.0/8")
let i = ip("10.2.0.7")
office.holds(i)      // true
office.last          // 10.255.255.255
i.within(16)         // 10.2.0.0/16
```

Each type is a plain value with `Eq`, `Ord`, `Hash`, `Show` and `Codec`, so it is a key of a `Map` and a field of a record that derives. A `Codec` writes the text of `Show`.

## An address

```
pub opaque data Ip

pub fn ip(text: Str): Ip
    | bad: ParseError
pub fn isV4(i: Ip): Bool
pub fn plain(i: Ip): Ip
pub fn toBytes(i: Ip): Bytes
pub fn fromBytes(b: Bytes): Ip
pub fn isPublic(i: Ip): Bool
```

- One type holds IPv4 and IPv6. In its order, every IPv4 address comes first.
- `Show` writes IPv6 by RFC 5952: small letters, no zeros before a number, and `::` for the longest run of zeros.
- **`ip` reads IPv4 as four plain numbers only.** `010.0.0.1`, `127.1` and `0x7f.0.0.1` are `bad`, since some programs read them as other addresses.
- `ip` reads each form of IPv6 that RFC 4291 has. The name of an interface, as in `fe80::1%eth0`, belongs to an `Endpoint`.
- `fromBytes` takes 4 or 16 bytes. Another size is a `bug`.

```
ip("2001:DB8:0:0:0:0:0:1")
  // 2001:db8::1
ip("127.1")         // takes bad
```

**IPv4 inside IPv6.** `::ffff:10.0.0.1` stands for `10.0.0.1`, and a socket that takes both versions gives its IPv4 clients in that form. The two are not equal. `plain` gives the IPv4 address of such a one, and every other address as it is.

**`isPublic`** says whether the whole internet can reach an address, by the two lists of special addresses that IANA keeps.

- Private, local, reserved and multicast addresses are not public, and neither are those for documents and tests.
- An address that carries an IPv4 one is judged by that one: `::ffff:127.0.0.1` and `64:ff9b::7f00:1` are not public.
- The old tunnels 6to4 and Teredo are not public.

## A range

```
pub opaque data IpRange

pub fn ipRange(text: Str): IpRange
    | bad: ParseError
pub fn within(i: Ip, prefix: NonNegInt)
    : IpRange
pub fn prefix(r: IpRange): Int
pub fn holds(r: IpRange, i: Ip): Bool
pub fn overlaps(a: IpRange, b: IpRange)
    : Bool
pub fn first(r: IpRange): Ip
pub fn last(r: IpRange): Ip
pub fn netmask(r: IpRange): Ip
pub fn halves(r: IpRange)
    : (IpRange, IpRange) | none
pub fn merged(rs: List<IpRange>)
    : List<IpRange>
```

- **`ipRange("10.0.0.1/8")` is `bad`,** because a bit after the prefix is set. It may be meant as one address. `ip("10.0.0.1").within(8)` says it on purpose.
- A prefix that `within` cannot take, as 33 for IPv4, is a `bug`.
- **`holds` takes an IPv4 address in either form.** `10.0.0.0/8` holds `::ffff:10.0.0.1`, so a list of forbidden ranges has no hole there. A range of IPv4 inside IPv6, as `::ffff:10.0.0.0/104`, counts as `10.0.0.0/8`. Any other range of IPv6 holds no IPv4 address in its short form.
- `merged` gives the fewest ranges that hold the same addresses, in order.
- `halves` takes `none` for a range of one address.
- A mask that is no prefix, as `255.0.255.0`, is not supported.

```
import std/net.ip { merged }

let parts = [ipRange("10.0.0.0/25"),
  ipRange("10.0.0.128/25")]
merged(parts)       // one: 10.0.0.0/24
ipRange("10.0.0.0/8").netmask
                    // 255.0.0.0
```

## An address with a port

```
pub opaque data Endpoint

pub fn endpoint(text: Str): Endpoint
    | bad: ParseError
pub fn at(i: Ip, port: PortNumber)
    : Endpoint
pub fn ip(e: Endpoint): Ip
pub fn port(e: Endpoint): Int
pub fn zone(e: Endpoint): Str | none

pub alias PortNumber =
  Int where 0 <= it <= 65535
```

- The text is `10.0.0.1:80`, and for IPv6 `[2001:db8::1]:80`. The brackets are needed.
- The zone names a network interface, as in `[fe80::1%eth0]:80`. It is letters, digits and the signs `-`, `.`, `_` and `~`.
- A port has no zero before it.

```
let e = endpoint("[fe80::1%eth0]:22")
e.ip              // fe80::1
e.port            // 22
e.zone            // eth0
ip("10.0.0.1").at(80)   // 10.0.0.1:80
```

## A host

```
pub opaque data Host

pub fn host(text: Str,
            port: Option<Int> = None): Host
    | bad: ParseError
pub fn name(h: Host): Str
pub fn port(h: Host): Int
pub fn endpoint(h: Host): Endpoint
    | none
```

A `Host` is a name or an address, with a port, as a person types it.

- A text with no port is `bad`, unless the call gives the port to take.
- `endpoint` gives the address of a host that was typed as one. It takes `none` for a name, which must be looked up.
- A name is kept in small letters. It has at most 253 characters, in parts of 1 to 63 letters, digits, `-` and `_`.
- **A name whose last part is a number is `bad`,** as `127.1`, `2130706433` or `0x7f000001`. Many systems read these as `127.0.0.1`, and a check that looks for an address would take them for names.
- A letter outside ASCII is `bad`. The `xn--` form of the name is read.

```
let h = host("Example.org",
  port: Some(443))
h               // example.org:443
h.name          // example.org
host("127.1:80")    // takes bad
```
