# net

Connections over TCP, datagrams over UDP, socket files, and the names of hosts.

```
import std/net
import std/net { * }

fn main() =
  with Connect = net.outgoing()
  use c = connect("example.org", 80)
    orelse return
  let to = c.writer()
  to.write(b"GET / HTTP/1.0\r\n\r\n")
    orelse return
  let page = c.reader().readAll()
    orelse return
  print(page.size)
```

- A call that waits for the network lets the other tasks run. No function is marked for it.
- A cancel ends a wait, and the `use` closes the connection. `timeout` is the only limit on time.
- Small writes are sent at once. A write to a closed connection is an error and no signal. A program started from this one does not get the sockets.

The interpreter has the network in memory only: a socket of the system is for compiled code.

## Three rights

```
pub effect Connect =
  .dial(to: Place): PlainConn
      | net: NetError
  .lookup(host: Str): List<Ip>
      | net: NetError
pub effect Listen =
  .open(at: Place): PlainListener
      | net: NetError
pub effect Udp =
  .bind(at: Endpoint): PlainUdp
      | net: NetError
```

- `Connect` opens connections and looks up names. `Listen` takes connections. `Udp` sends and receives datagrams.
- A right does not bring another. A library that is given `Connect` can neither listen nor send a datagram.
- The operations give plain values, which nothing closes by itself. They are for a provider that keeps connections, as a pool does. A program calls `connect`, `listen` and `udp`, which give resources.

## The providers of the system

```
pub fn outgoing(
    to: List<IpRange> = everywhere,
    local: List<Place> = []): Connect
    needs Async
pub fn incoming(
    at: List<IpRange> = everywhere,
    local: List<Place> = []): Listen
pub fn datagrams(
    at: List<IpRange> = everywhere): Udp
pub let everywhere: List<IpRange>
```

- **A provider reaches only what it is given.** Another place is `net(Denied)`.
- An address is checked after its name was looked up. So a name that stands for an address inside a company is caught.
- **No socket file is allowed until `main` names it.** Whoever reaches the socket of a service such as Docker or ssh-agent can act as its user.
- The system looks up a name, on a thread of its own, so the other tasks go on.

```
with Connect = net.outgoing(
  to: [ipRange("10.0.0.0/8")
    orelse return],
  local: [local(agentPath)])
```

## A place

```
pub data Place =
  | Remote(at: Endpoint)
  | Local(path: Str)
  | Pipe(name: Str)

pub fn local(path: Str): Place
pub fn pipe(name: Str): Place
pub let loopback: Ip   // 127.0.0.1
pub let anyV4: Ip      // 0.0.0.0
pub let anyV6: Ip      // ::
```

- `Remote` is an address with a port, `Local` a socket file, and `Pipe` a named pipe of Windows.
- On a system without the kind, a place is `net(Unsupported)`.
- `Place` has `Eq`, `Ord`, `Hash` and `Show`.

## Connections

```
pub fn connect(host: Str, port: PortNumber)
    : Conn | net: NetError
    needs Connect, Async
pub fn connect(to: Endpoint): Conn
    | net: NetError needs Connect
pub fn connect(to: Place): Conn
    | net: NetError needs Connect

pub resource codata Conn =
  .peer(): Place
  .local(): Place
  .reader(): Reader
  .writer(): Writer
  .state(): ConnState
  .shutdown()
  .peerUser(): Int | none
  .plain(): PlainConn
  .split(): (ReadHalf, WriteHalf)
  .close()

pub data ConnState =
  | Quiet | Ready | Gone
```

- `connect` with a name looks it up and tries its addresses in turn: one of IPv6 first, then one of each kind by turns.
- **The next address is tried after 250 ms.** An address that has not answered by then goes on trying, and the next one starts beside it. An address that fails gives way at once. So a host whose first address is dead costs a quarter of a second, not the system's time limit.
- **The first that answers is the connection, and every other try is closed.** That holds when `connect` is canceled or runs into a `timeout` too.
- When no address answers, the exit is `net(NoneAnswered(tried))`: each address with its reason, in the order they failed. A host with one address has the reason of that address itself.
- `connect` with a name needs `Async`, for the tries that run side by side.
- A text that is an address is not looked up.
- `shutdown()` ends the writing side. The other end then reads to the end, and may still answer.
- The reader and the writer take the exit `io`: `Closed` for a closed connection, and `Other` with the words of the `NetError` for the rest.
- `peerUser()` is the number of the user at the other end of a socket file. Another connection has `none`.
- **`state()` says what waits to be read. It never waits, and it takes no byte.** `Quiet` is nothing yet, `Ready` is bytes, and `Gone` is the end: the other side closed or ended its writing, the connection failed, or this end is closed. A pool asks it before it uses a kept connection again.

```
if kept.state() != Quiet then
  kept.close()
```

### Two tasks at one connection

A `Conn` is a resource, so two branches of a `par` may not both use it. `split()` gives its two halves, each a resource of its own.

```
use c = connect(at)
use (from, to) = c.split()
par
  _ = ask(to, question)
  answer = from.reader().readAll()

fn ask(to: WriteHalf, q: Bytes) =
  use w = to
  w.writer().write(q)
```

```
pub resource codata ReadHalf =
  .peer(): Place
  .local(): Place
  .reader(): Reader
  .state(): ConnState
  .peerUser(): Int | none
  .close()

pub resource codata WriteHalf =
  .peer(): Place
  .local(): Place
  .writer(): Writer
  .close()
```

- **Closing the writing half ends the writing side,** as `shutdown()` does. The other side reads to the end, and may still answer.
- Closing the reading half sends nothing. What still comes is dropped when the connection is closed.
- **The connection is closed when the second half is closed,** in either order.
- A connection is split once, and the halves are not joined again. After `split()` the `Conn` knows its places and its state only: its reader, its writer, `shutdown()`, `plain()` and a second `split()` are a bug, and its `close` does nothing.
- An exit or a cancel in one branch of the `par` ends the other branch, so both halves close.
- A half goes to a task as a connection does: a function takes it and binds it with `use`.
- A named pipe has one end for both ways, so closing its writing half sends nothing.
- `plain()` is for a provider that keeps connections. Its value is not a resource, and nothing closes it by itself.

## Listening

```
pub fn listen(port: PortNumber): Listener
    | net: NetError needs Listen
pub fn listen(at: Endpoint): Listener
    | net: NetError needs Listen
pub fn listen(at: Place): Listener
    | net: NetError needs Listen

pub resource codata Listener =
  .at(): Place
  .accept(): Conn | net: NetError
  .close()
```

- **`listen(port)` listens on `127.0.0.1` only.** A server for other machines names the address: `listen(net.anyV6.at(80))`.
- Port 0 lets the system choose a port, and `at()` tells which.
- A listener at an IPv6 address takes IPv4 clients too, and shows them as `::ffff:1.2.3.4`.
- A port that a server left a moment ago can be taken again at once.

```
pub fn serve<..E>(l: &Listener,
    handler: keep (Conn -> () needs ..E),
    most: PositiveInt = 1024)
    | net: NetError
    needs Async, ..E
```

- `serve` gives each connection a task. The handler owns its connection, and binds it with `use`.
- At most `most` connections are served at a time. The next client waits until one ends.
- **A system with no room does not end `serve`.** While `accept` is `net(NoRoom)`, `serve` waits, from 5 ms up to a second, and asks again. Room comes back when a connection ends.
- A system limits the files a program has open, often to 1,024, so a server for many clients raises it, or gives a smaller `most`.
- `serve` ends when it is canceled or the listener fails. The open connections are canceled then, and each one's cleanup runs.

```
use l = listen(net.anyV6.at(7))
serve(&l, c => echo(c))

fn echo(c: Conn) =
  use own = c
  let _ = copy(&own.reader(),
    &own.writer()) orelse 0
```

## Socket files

```
use c = connect(local(agentPath))
use l = listen(local("/run/my/app.sock"))
```

- A socket file is made for its owner only.
- It is removed when its listener closes.
- **A file that a crashed program left is taken over:** it is removed when it is a socket and nobody answers on it. Where somebody answers, `listen` is `net(InUse)`. A file that is no socket is never removed.
- A path has at most 107 bytes on Linux and Windows, and 103 on macOS.
- On Windows the file has the rights of its folder, and a name of a zone is not looked up.

## Named pipes

```
use c = connect(pipe("docker_engine"))
use l = listen(pipe("my-app"))
```

- A pipe is a place of Windows, `\\.\pipe\` and its name. On another system it is `net(Unsupported)`.
- It is a `Conn` like any other, so a protocol runs over it with no change.
- **A pipe has one end for both ways.** `shutdown()` does nothing there, so a protocol over a pipe must say where a message ends.
- A listener takes no client from another machine.
- A server may learn who its client is, and may not act as the client.
- `peerUser()` is `none`.

## Datagrams

```
pub fn udp(port: PortNumber = 0,
    at: Ip = anyV4): UdpSocket
    | net: NetError needs Udp

pub resource codata UdpSocket =
  .at(): Endpoint
  .receive(): Datagram | net: NetError
  .send(to: Endpoint, data: Bytes)
      | net: NetError
  .broadcast() | net: NetError
  .join(group: Ip) | net: NetError
  .close()

pub data Datagram =
  (from: Endpoint, data: Bytes)
```

```
use s = udp(port: 5353)
let m = s.receive()
s.send(m.from, answer(m.data))
```

- **A datagram keeps its edges.** One `receive` gives one datagram, whole. An empty one comes too.
- `receive()` of a socket takes up to 65,535 bytes. `receive(max)` of a `PlainUdp` takes up to `max`, and a longer datagram is `net(Cut)`: it is never cut in silence, and it is gone.
- A datagram too long to send is `net(Cut)`.
- `broadcast()` allows sending to a broadcast address. `join(group)` takes the datagrams of a multicast group, on the interface that the system chooses.

## The network in memory

```
pub codata MemoryNet =
  .connect: Connect
  .listen: Listen
  .udp: Udp

pub fn memoryNet(
    names: Map<Str, List<Ip>> = [:])
    : MemoryNet needs Async
```

```
test "the server answers" {
  with Async = deterministic(seed: 1)
  let m = net.memoryNet()
  with Connect = m.connect
  with Listen = m.listen
  use l = listen(80)
  ...
}
```

- The three members are the providers of one network. What `listen` opens there, `connect` reaches, with the real protocol and no port of the machine.
- Under `deterministic` the order of the tasks is the seed's, so a test gives the same result each time.
- `lookup` reads `names`, and `localhost` is `127.0.0.1`.
- Port 0 gives the next free port from 49152 up. A listener at `0.0.0.0` or `::` is reached at any address with its port.
- A datagram that nobody receives is lost, and so is one for a socket whose 64 places are full.
- `join` is `net(Unsupported)`.

## Errors

```
pub data NetError =
  | Refused | Unreachable | TimedOut
  | Reset | Closed | InUse | Denied
  | Unsupported | Cut | UnknownHost
  | NoRoom
  | NoneAnswered(tried: List<Tried>)
  | Other(code: Int, message: Str)

pub data Tried =
  (at: Endpoint, why: NetError)
```

| Case | When |
| --- | --- |
| `Refused` | Nobody listens at the place |
| `Unreachable` | No way to the network or the host |
| `TimedOut` | The system gave up waiting |
| `Reset` | The other end dropped the connection |
| `Closed` | This end is closed |
| `InUse` | Another listener has the place |
| `Denied` | The provider was not given the place, or the system refuses it |
| `Unsupported` | This system has no such kind of place |
| `Cut` | A datagram is longer than its room |
| `UnknownHost` | A name has no address |
| `NoRoom` | The system has no room for one more socket: the program has as many files open as it may, or memory is short |
| `NoneAnswered` | A host has several addresses, and none gave a connection |
| `Other` | Any other error, with the code and the words of the system |

## Plain values, for a provider

```
pub codata PlainConn =
  .peer(): Place
  .local(): Place
  .read(max: PositiveInt): Bytes
      | end | net: NetError
  .write(data: Bytes) | net: NetError
  .state(): ConnState
  .shutdown()
  .peerUser(): Int | none
  .close()

pub codata PlainListener =
  .at(): Place
  .next(): PlainConn | net: NetError
  .close()

pub codata PlainUdp =
  .at(): Endpoint
  .receive(max: PositiveInt): Datagram
      | net: NetError
  .send(to: Endpoint, data: Bytes)
      | net: NetError
  .broadcast() | net: NetError
  .join(group: Ip) | net: NetError
  .close()

pub fn own(c: PlainConn): Conn
pub fn own(l: PlainListener): Listener
pub fn own(s: PlainUdp): UdpSocket
```

- A plain value may be kept in a list and handed to any task. **Whoever holds it closes it:** nothing else does, and a socket that is not closed stays open until the program ends.
- `close()` may be called twice. After it, each operation is `net(Closed)`, and a task that waits at the socket goes on with that.
- `own` gives the resource of a plain value, which closes it.

Not decided:

- All names of this page.
- What `listen` says of a pipe that another program has.
- Who may open a pipe that a program listens at.
- Whether `connect` with a name tries the next address after 250 ms, before the first has answered.
- A socket joined to one peer, `udp(to: peer)`, and the interface of a multicast group.
