#!/usr/bin/env python3
# std/http/scripts/h2_numbers.py <text.xml>
# Writes the numbers of HTTP/2 from the text of the
# standard (RFC 9113) in the XML form of its authors, so
# that none of them is typed by hand: the kinds of
# frames, their flags, the settings, the error codes and
# the bytes a client starts with.
#   std/http/src/http/h2/numbers.sndl
# Run from the root, and `sndl fmt` on the file after it.
import re
import sys

src = open(sys.argv[1], encoding="utf-8").read()


def camel(name):
    return "".join(p.capitalize() for p in name.lower().split("_"))


# the kinds: each layout says `Type (8) = 0x..`
kinds = re.findall(r"^([A-Z_]+) Frame \{[^}]*?Type \(8\) = 0x([0-9a-f]+),", src, re.M)
kinds = [(n, int(v, 16)) for n, v in kinds]
assert [v for _, v in kinds] == list(range(len(kinds))) and len(kinds) == 10, kinds

# the flags: the same name has the same bit in every kind
flags = {}
for n, v in re.findall(r"<dt>([A-Z_]+) \(0x([0-9a-f]+)\):</dt>", src[src.index('anchor="FrameTypes"'):src.index('anchor="ErrorCodes"')]):
    assert flags.setdefault(n, int(v, 16)) == int(v, 16), n
assert len(flags) == 5, flags

settings = [(n, int(v, 16)) for n, v in re.findall(r'<dt anchor="SETTINGS_[A-Z_]+">\s*SETTINGS_([A-Z_]+)\s*\(0x([0-9a-f]+)\):\s*</dt>', src)]
assert [v for _, v in settings] == list(range(1, 7)), settings

part = src[src.index('anchor="ErrorCodes"'):]
part = part[:part.index("</section>")]
errors = [(n, int(v, 16)) for n, v in re.findall(r"<dt>\s*([A-Z_0-9]+)\s*\(0x([0-9a-f]+)\):\s*</dt>", part)]
assert [v for _, v in errors] == list(range(14)), errors

preface = re.search(r"0x(505249[0-9a-f]+)", src).group(1)
assert len(preface) == 48 and bytes.fromhex(preface).startswith(b"PRI * HTTP/2.0")

out = ["// std/http/src/http/h2/numbers.sndl",
       "// The numbers of HTTP/2. Written by scripts/h2_numbers.py",
       "// from the text of the standard; do not change it by",
       "// hand.",
       "",
       "// the kinds of frames"]
for n, v in kinds:
    out.append("let kind%s = 0x%02x" % (camel(n), v))
out += ["", "// the flags of a frame"]
for n, v in flags.items():
    out.append("let flag%s = 0x%02x" % (camel(n), v))
out += ["", "// the settings"]
for n, v in settings:
    out.append("let setting%s = 0x%02x" % (camel(n), v))
out += ["",
        "/// Why a stream or a connection of HTTP/2 ended, as",
        "/// the standard numbers it.",
        "pub data ErrorCode: U32 ="]
for n, v in errors:
    name = camel(n)
    out.append("  | %s = %d" % ("Http11Required" if n == "HTTP_1_1_REQUIRED" else name, v))
out += ["  | OtherError(code: U32)", "  derives Eq", "",
        "/// The bytes a client starts a connection with.",
        "pub let clientPreface: Bytes ="]
text = bytes.fromhex(preface).decode("ascii").replace("\r", "\\r").replace("\n", "\\n")
out.append('  b"%s"' % text)
open("std/http/src/http/h2/numbers.sndl", "w").write("\n".join(out) + "\n")
print("%d kinds, %d flags, %d settings, %d error codes" % (len(kinds), len(flags), len(settings), len(errors)))
