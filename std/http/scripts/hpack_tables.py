#!/usr/bin/env python3
# std/http/scripts/hpack_tables.py <text.xml>
# Writes the two tables of the header coding of HTTP/2
# and the tests of its examples from the text of the
# standard (RFC 7541) in the XML form of its authors,
# so that no number of them is typed by hand:
#   std/http/src/http/hpack/tables.sndl
#   std/http/tests/hpack_examples.sndl
# Run from the root, and `sndl fmt` on the two files
# after it.
import html
import re
import sys

src = open(sys.argv[1], encoding="utf-8").read()


def section(anchor):
    a = src.index('<section anchor="%s">' % anchor)
    depth, k = 0, a
    for m in re.finditer(r"<section\b|</section>", src[a:]):
        depth += 1 if m.group(0).startswith("<section") else -1
        if depth == 0:
            k = a + m.end()
            break
    return src[a:k]


def lit(text):
    out = ""
    for c in text.encode("utf-8"):
        ch = chr(c)
        if ch in '"\\{':
            out += "\\" + ch
        elif 32 <= c < 127:
            out += ch
        else:
            out += "\\x%02x" % c
    return 'b"%s"' % out


# ---- the static table
static = []
for row in re.findall(r"<tr>(.*?)</tr>", section("static.table.definition"), re.S):
    cells = re.findall(r"<td[^>]*?(?:/>|>(.*?)</td>)", row, re.S)
    if len(cells) == 3:
        static.append((int(cells[0]), html.unescape(cells[1].strip()), html.unescape(cells[2].strip())))
assert [i for i, _, _ in static] == list(range(1, len(static) + 1)), "the static table has a gap"

# ---- the Huffman code
codes = re.findall(r"\(\s*(\d+)\)\s+\|[01|]+\s+([0-9a-f]+)\s+\[\s*(\d+)\]", section("huffman.code"))
huff = [(int(s), int(c, 16), int(n)) for s, c, n in codes]
assert [s for s, _, _ in huff] == list(range(257)), "the Huffman code has a gap"
# no code is the start of another
seen = set()
for _, c, n in sorted(huff, key=lambda x: x[2]):
    bits = format(c, "0%db" % n)
    assert not any(bits[:k] in seen for k in range(1, n + 1)), "a code starts another"
    seen.add(bits)

out = ["// std/http/src/http/hpack/tables.sndl",
       "// The static table and the Huffman code of the header",
       "// coding of HTTP/2. Written by scripts/hpack_tables.py",
       "// from the text of the standard; do not change it by",
       "// hand.",
       "",
       "// the entries of the static table, the first with index 1",
       "let staticEntries: List<(Bytes, Bytes)> = ["]
for _, n, v in static:
    out.append("  (%s, %s)," % (lit(n), lit(v)))
out[-1] = out[-1][:-1] + "]"
out += ["", "// the code of each byte and of the end of a text (256),",
        "// in its lowest bits", "let huffmanCodes: List<Int> = ["]
for k in range(0, 257, 6):
    out.append("  " + ", ".join("0x%x" % c for _, c, _ in huff[k:k + 6]) + ",")
out[-1] = out[-1][:-1] + "]"
out += ["", "// how many bits each code has", "let huffmanLengths: List<Int> = ["]
for k in range(0, 257, 16):
    out.append("  " + ", ".join("%d" % n for _, _, n in huff[k:k + 16]) + ",")
out[-1] = out[-1][:-1] + "]"
# the code as a tree: a node is two numbers, where a 0
# bit and a 1 bit lead; n >= 0 is a node, -1 - s the
# symbol s
tree = [None, None]
for s_, c, n in huff:
    at = 0
    for k in range(n - 1, -1, -1):
        bit = (c >> k) & 1
        if k == 0:
            assert tree[2 * at + bit] is None
            tree[2 * at + bit] = -1 - s_
        else:
            if tree[2 * at + bit] is None:
                tree += [None, None]
                tree[2 * at + bit] = len(tree) // 2 - 1
            at = tree[2 * at + bit]
            assert at >= 0
assert None not in tree, "the Huffman code leaves a path open"
out += ["", "// the code as a tree: node n has two numbers, at 2n",
        "// where a 0 bit leads and at 2n + 1 where a 1 bit leads;",
        "// a number from 0 is a node, and -1 - s the symbol s",
        "let huffmanTree: List<Int> = ["]
for k in range(0, len(tree), 10):
    out.append("  " + ", ".join("%d" % v for v in tree[k:k + 10]) + ",")
out[-1] = out[-1][:-1] + "]"
open("std/http/src/http/hpack/tables.sndl", "w").write("\n".join(out) + "\n")


# ---- the examples
def arts(part):
    got = {}
    for label, body in re.findall(r"<t[^>]*>([^<]*?):</t>\s*<artwork[^>]*><!\[CDATA\[(.*?)\]\]></artwork>",
                                  part, re.S):
        got[label.strip().lower()] = body
    return got


def hexOf(dump):
    return "".join(line.split("|")[0].replace(" ", "") for line in dump.strip().splitlines())


def fieldsOf(text):
    out = []
    for line in text.strip().splitlines():
        name, value = line[1:].split(": ", 1) if line.startswith(":") else line.split(": ", 1)
        out.append(((":" if line.startswith(":") else "") + name, value))
    return out


def tableOf(text):
    out = []
    joined = re.sub(r"\n\s{6,}(?!Table size)", " ", text)
    for line in joined.strip().splitlines():
        m = re.match(r"\[\s*\d+\] \(s =\s*\d+\) (.*)$", line.strip())
        if m:
            out += fieldsOf(m.group(1))
    size = int(re.search(r"Table size:\s*(\d+)", text).group(1)) if "Table size" in text else 0
    return out, size


def pairs(fs, indent="    "):
    if not fs:
        return "[]"
    inner = indent + "  "
    def one(n, v):
        line = "%s(%s, %s)" % (inner, lit(n), lit(v))
        if len(line) > 78:
            line = "%s(%s,\n%s  %s)" % (inner, lit(n), inner, lit(v))
        return line
    return "[\n" + ",\n".join(one(n, v) for n, v in fs) + "]"


def hexlit(hx, indent="    "):
    parts = [hx[k:k + 60] for k in range(0, len(hx), 60)] or [""]
    if len(hx) <= 40:
        return 'hex("%s")' % hx
    inner = indent + "  "
    return "hex(\n" + ("\n" + inner + "+ ").join(('"%s"' % q) for q in parts).join([inner, ")"])


t = ["// std/http/tests/hpack_examples.sndl",
     "// The examples of the standard of the header coding, Appendix C of",
     "// RFC 7541. Written by scripts/hpack_tables.py from its text; do not",
     "// change it by hand.",
     "",
     "import std/http.hpack { * }",
     "",
     "fn hex(text: Str): Bytes =",
     "  var out: List<U8> = []",
     "  var k = 0",
     "  while k + 1 < text.byteSize",
     "    out .= push((digit(text.bytes[k]) * 16 + digit(text.bytes[k + 1])).toU8)",
     "    k += 2",
     "  Bytes(out)",
     "",
     "fn digit(c: U8): Int =",
     "  let n = c.toInt",
     "  if n >= 97 then n - 87 else n - 48",
     "",
     "fn plain(fs: List<HeaderField>): List<(Bytes, Bytes)> =",
     "  fs.map(f => (f.name, f.value))",
     "",
     "fn fields(ps: List<(Bytes, Bytes)>): List<HeaderField> =",
     "  ps.map(((n, v)) => HeaderField(n, v))",
     ""]

single = section("header.field.representation.examples")
for part in re.split(r"(?=<section>)", single)[1:]:
    name = re.search(r"<name>(.*?)</name>", part).group(1)
    a = arts(part)
    t += ['test "%s" {' % name.lower(),
          "  let got = decoder().decode(%s)\n    orelse bug(\"decode\")" % hexlit(hexOf(a["hex dump of encoded data"])),
          "  assert plain(got.fields) == %s" % pairs(fieldsOf(a["decoded header list"]), "  ")]
    if "dynamic table (after decoding)" in a:
        tab, size = tableOf(a["dynamic table (after decoding)"])
        t += ["  assert got.next.entries == %s" % pairs(tab, "  "), "  assert got.next.size == %d" % size]
    else:
        t += ["  assert got.next.entries.isEmpty"]
    if "never indexed" in name.lower():
        t += ["  assert got.fields[0].secret"]
    t += ["}", ""]

for anchor, huffman, size in [("request.examples.without.huffman.coding", "Never", 4096),
                              ("request.examples.with.huffman.coding", "Always", 4096),
                              ("response.examples.without.huffman.coding", "Never", 256),
                              ("response.examples.with.huffman.coding", "Always", 256)]:
    sec = section(anchor)
    title = re.search(r"<name>(.*?)</name>", sec).group(1)
    t += ['test "%s" {' % title.lower(),
          "  var d = decoder(%d)" % size,
          "  var e = encoder(%d)" % size]
    for part in re.split(r"(?=<section>)", sec)[1:]:
        a = arts(part)
        hx = hexOf(a["hex dump of encoded data"])
        tab, tsize = tableOf(a["dynamic table (after decoding)"])
        want = pairs(fieldsOf(a["decoded header list"]))
        t += ["  // " + re.search(r"<name>(.*?)</name>", part).group(1).lower(),
              "  d = check(d, %s,\n    %s,\n    %s, %d)" % (hexlit(hx), want, pairs(tab), tsize),
              "  e = same(e, %s,\n    %s,\n    %s)" % (huffman, pairs(fieldsOf(a["header list to encode"])), hexlit(hx))]
    t += ["}", ""]

t += ["// decodes a block and compares the fields and the table after it",
      "fn check(d: Decoder, block: Bytes, want: List<(Bytes, Bytes)>,",
      "         table: List<(Bytes, Bytes)>, size: Int): Decoder =",
      "  let got = d.decode(block) orelse bug(\"decode\")",
      "  assert plain(got.fields) == want",
      "  assert got.next.entries == table",
      "  assert got.next.size == size",
      "  got.next",
      "",
      "// an encoder that puts each new field into the table gives the bytes of",
      "// the example",
      "fn same(e: Encoder, huffman: Huffman, list: List<(Bytes, Bytes)>,",
      "        want: Bytes): Encoder =",
      "  let (next, block) = e.encode(fields(list), huffman)",
      "  assert block == want",
      "  next",
      ""]
open("std/http/tests/hpack_examples.sndl", "w").write("\n".join(t))
print("static table: %d entries; Huffman code: %d codes" % (len(static), len(huff)))
