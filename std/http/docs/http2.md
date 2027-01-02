# HTTP/2 as bytes

The parts of HTTP/2 that are pure functions over bytes: the coding of headers by RFC 7541. The client and the server do not speak HTTP/2 yet; these parts are what they will be built on.

## The coding of headers

```
import std/http.hpack { * }
```

HTTP/2 sends the headers of a message as a list of fields, packed into a block of bytes. Each end keeps a table of the fields that went before, so a field that is sent again takes one byte. The table belongs to one direction of one connection: a block is read by the decoder that read every block before it, in the order they were sent.

```
pub data HeaderField = (
  name: Bytes, value: Bytes,
  secret: Bool = false)

pub fn encoder(most: NonNegInt = 4096)
    : Encoder
pub fn encode(e: Encoder,
    fields: List<HeaderField>,
    huffman: Huffman = Shorter)
    : (Encoder, Bytes)

pub fn decoder(limit: NonNegInt = 4096,
    listMost: NonNegInt = 65536): Decoder
pub fn decode(d: Decoder, block: Bytes)
    : Decoded | bad: CodingError

pub data Decoded = (
  fields: List<HeaderField>,
  next: Decoder, over: Bool)
```

An encoder and a decoder are values. Writing or reading a block gives the next one.

```
// src/app/headers.sndl
import std/http.hpack { * }

fn there(): List<HeaderField>
    | bad: CodingError =
  let list = [
    HeaderField(b":method", b"GET"),
    HeaderField(b":path", b"/")]
  let (_, block) = encoder().encode(list)
  decoder().decode(block).fields
```

- **A name is written as it is given.** HTTP/2 wants names in lower case; the coding does not look.
- **A secret field goes into no table.** It is written in the form that tells every program on the way not to keep it either. Mark a password or a token so, since a table that holds one can be guessed by its size.
- **A field that the table cannot hold is not put in.**
- **`huffman` says when a text is written in the Huffman code:** `Never`, `Shorter` for where that takes fewer bytes, or `Always`.

### The size of the table

The size of a table counts the bytes of each name and value and 32 more for each field. The reading end says the most it allows, 4096 at the start, and the writing end may use less.

```
pub fn sized(e: Encoder, most: NonNegInt)
    : Encoder
pub fn allowing(d: Decoder,
    limit: NonNegInt): Decoder
```

`sized` changes the size of an encoder's table, and the next block says so at its start. `allowing` changes the most a decoder allows. After a lower limit, the next block must start with a change to it or to less.

`entries` gives the fields of a table, the newest first, and `size` its size.

### What is refused

A block that is not what the standard allows ends with `bad`. The table is then no longer the other end's, so the connection cannot go on.

- an index of 0, or past the end of the table
- a number or a text that is cut off, and a number over 2,147,483,647 or of more than six bytes
- a change of the table's size after a field, or to more than the limit
- a block that lacks the change to a lower limit
- in the Huffman code: the sign of the end, more than seven bits of filling, and filling that is not all ones

### A list that is too large

A block of a few bytes can name a large field of the table many times. `listMost` limits the list that one block gives, counted as the table counts. A list over it is cut: `over` is true and `fields` holds its start. The rest of the block is still read, so the table stays right and the connection can go on.

### The Huffman code

```
import std/http.hpack { huffmanDecode,
  huffmanEncode, huffmanSize }

pub fn huffmanSize(t: Bytes): Int
pub fn huffmanEncode(t: Bytes, n: Int)
    : Bytes
pub fn huffmanDecode(b: Bytes): Bytes
    | bad: CodingError
```

The code is fixed by the standard. `huffmanEncode` takes the size that `huffmanSize` gave.

### The tables of the standard

`src/http/hpack/tables.sndl` holds the static table and the Huffman code. `scripts/hpack_tables.py` writes it, and the tests of the standard's examples, from the text of RFC 7541. `scripts/hpack_compare.py` compares this coding with the `hpack` package of Python.
