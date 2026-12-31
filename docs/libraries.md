# The libraries

Every package that comes with the toolchain. Each has its pages in its own folder: `README.md` is the main page, and `docs/` has more when one page is not enough. The source is beside them, under `src/`, with a doc comment on every public name.

## The standard library

The group `std`. Core needs no import, and no package of `std` needs a line in the manifest.

```
import std/json
```

| Package | What it has |
| --- | --- |
| [core](../std/core/README.md) | Numbers, text, lists, maps, options, sequences, tasks |
| [archive](../std/archive/README.md) | Zip and tar, safe unpacking, an archive as a provider of `Fs`, office packages |
| [cli](../std/cli/README.md) | Flags, options, subcommands, the help text and completion in a shell |
| [collections](../std/collections/README.md) | A hashing table, a heap, a deque, a set of bits |
| [compress](../std/compress/README.md) | Deflate, zlib and gzip, and reading Zstandard, at once and as streams |
| [configuration](../std/configuration/README.md) | Settings joined from files, the environment and the arguments |
| [crypto](../std/crypto/README.md) | Hashes, encryption, signatures, key agreement, keys from passwords, bytes for a key or a token, and a type for secrets |
| [csv](../std/csv/README.md) | Rows of text fields |
| [encoding](../std/encoding/README.md) | Bytes as text: hex, Base32, Base64, percent encoding; numbers as bytes in `encoding.binary` |
| [fs](../std/fs/README.md) | Files, directories and paths |
| [graphs](../std/graphs/README.md) | A graph, walks, a topological order, cheapest paths |
| [http](../std/http/README.md) | The headers of HTTP: checked names and values, and their lines |
| [io](../std/io/README.md) | Readers and writers of bytes |
| [json](../std/json/README.md) | Reading and writing JSON |
| [log](../std/log/README.md) | Logging with levels, fields and named loggers; files that rotate |
| [math](../std/math/README.md) | Functions on numbers |
| [net](../std/net/README.md) | Connections, listeners and datagrams, socket files, IP addresses and ranges, URIs |
| [numerics](../std/numerics/README.md) | Number types: integers of 128 bits, integers, floats and decimals of any size, fractions, complex numbers, 16-bit floats |
| [os](../std/os/README.md) | Arguments, the environment, processes, the standard streams, libraries loaded by name |
| [random](../std/random/README.md) | Random numbers behind an effect |
| [search](../std/search/README.md) | Search as an effect: first, all, by depth, by breadth, cheapest first |
| [semver](../std/semver/README.md) | Versions by Semantic Versioning: reading, order, compatible ranges |
| [service](../std/service/README.md) | Services that stop in order, restarts, a timer that repeats |
| [stats](../std/stats/README.md) | Mean, variance, median, quantiles, correlation |
| [sync](../std/sync/README.md) | Channels, latches, locks, semaphores, atomic values, work in parallel |
| [terminal](../std/terminal/README.md) | Color, keys, the mouse and the whole screen of a terminal, and a terminal in memory |
| [test](../std/test/README.md) | Expected bugs, mocks, steps, cases and fixtures |
| [text](../std/text/README.md) | Regular expressions, Unicode, other encodings |
| [time](../std/time/README.md) | The clock, the calendar, time as text |
| [tls](../std/tls/README.md) | TLS for a client or a server over any carrier of bytes, and who trusts a certificate |
| [toml](../std/toml/README.md) | Reading and writing TOML |
| [uuid](../std/uuid/README.md) | Identifiers of 128 bits: text forms, ULID, version 4 and version 7 behind an effect |
| [xml](../std/xml/README.md) | Reading and writing XML |
| [yaml](../std/yaml/README.md) | Reading and writing YAML |

## The extended packages

The group `ext`: official packages that are useful to many programs but not to most, and freer to change than `std`. They come in the same archive. A program names one in its manifest by a version alone, and `sndl add ext/<name>` writes the line.

```
[dependencies]
"ext/markdown" = "0.2"
```

| Package | What it has |
| --- | --- |
| [cbor](../ext/cbor/README.md) | CBOR, a binary data format: data types, tags, sorted keys |
| [collections](../ext/collections/README.md) | Search trees, heaps, range structures, caches, spatial indexes, sketches |
| [color](../ext/color/README.md) | Colors: CSS text, color spaces, mixing, gamuts, difference, contrast by WCAG |
| [diff](../ext/diff/README.md) | The differences of two texts or lists, patches, and the merge of three |
| [emoji](../ext/emoji/README.md) | Emoji by name, by short code and in a text |
| [glob](../ext/glob/README.md) | File patterns, walking a folder, `.gitignore` rules |
| [graphs](../ext/graphs/README.md) | Strong components, paths with costs below zero, spanning trees, flow and cuts |
| [image](../ext/image/README.md) | Pictures as pixels, files of six formats (PNG, JPEG, WebP, GIF, BMP, ICO), other sizes, blurs, turns and colors, shapes and lines drawn with smooth edges |
| [jsonschema](../ext/jsonschema/README.md) | Checking JSON against a JSON Schema, and the schema of a data type |
| [layout](../ext/layout/README.md) | Wrapped text, tables, short sizes and times |
| [libsqlite3](../ext/libsqlite3/README.md) | The library under `sqlite3`: SQLite |
| [locale](../ext/locale/README.md) | Numbers, money, dates, plurals, lists, sorting and names in 107 languages |
| [markdown](../ext/markdown/README.md) | Markdown as a tree, and as HTML |
| [math](../ext/math/README.md) | Special functions such as `erf`, gamma and Bessel, least squares, eigenvalues, singular values, derivatives, primes, polynomials, integrals, distributions |
| [msgpack](../ext/msgpack/README.md) | MessagePack, a binary data format |
| [qr](../ext/qr/README.md) | QR codes as text or as a picture |
| [sndltls](../ext/sndltls/README.md) | The library under `std/tls`: rustls with aws-lc-rs |
| [sqlite3](../ext/sqlite3/README.md) | SQLite databases: statements with bound values, rows, transactions |
| [svg](../ext/svg/README.md) | SVG drawings, read, changed and drawn as pictures of any size |
| [template](../ext/template/README.md) | Texts and HTML pages from a template with conditions and loops |
| [text](../ext/text/README.md) | Structures that find text: words by their beginning, words nearly the same, every place of a pattern |
| [translate](../ext/translate/README.md) | The texts of a program in several languages, in MessageFormat 2, checked by the compiler |
| [tui](../ext/tui/README.md) | Windows, buttons, fields, an editor, charts and prompts in a terminal |
| [xlsx](../ext/xlsx/README.md) | Excel workbooks: cells, days, results of formulas, rows as a data type, large sheets row by row, tables with filters |
| [zones](../ext/zones/README.md) | Time zones by name, with summer time, and their names in Windows |

## How to read a package

- `sndl test std/json` runs the tests of a package. The examples in its doc comments run with them.
- A declaration marked `@builtin` has no body. The compiler supplies it.
- A package says in its manifest which effects it uses. A program allows them in its own manifest, as [Packages](toolchain/03-packages.md) describes.
