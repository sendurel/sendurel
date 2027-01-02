#!/bin/sh
# cli/scripts/check-audit.sh
# What a program says of itself: the list of packages
# that `sndl build` puts into a program for Linux,
# Windows and macOS, read back by `sndl audit`, also
# after `strip`, and the same bytes from a second
# build; `sndl audit` of the project; the builds and
# checks that `[licenses]` refuses; and the bill of
# materials of `sndl audit --spdx` and of a release
# build with `spdx = true`, which pyspdxtools
# validates when it is installed; and what `sndl
# audit` does with a broken program of someone else.
# No program is run.
# SNDL is the tool. Run from the root.
SNDL=$(realpath "${SNDL:-out/p9/fp/gen2}")
SNDL_HOME=$(pwd)
D=$(mktemp -d)
SNDL_CONFIG=""
SNDL_CACHE_DIR=$D/cache
SOURCE_DATE_EPOCH=1798848000
export SNDL_HOME SNDL_CONFIG SNDL_CACHE_DIR SOURCE_DATE_EPOCH
unset SNDL_MUSL SNDL_OUT SNDL_NOT_BUILT SNDL_LINKER
bad=0
expect() {
  if [ "$2" = "$3" ]; then echo "pass  $1"
  else bad=1; echo "FAIL  $1"; echo "  expected: $2"; echo "  found: $3"; fi
}
# a command must fail and say a text
refuses() {
  name=$1; text=$2; shift 2
  if "$SNDL" "$@" > "$D/log" 2>&1; then
    bad=1; echo "FAIL  $name: it passes"
  elif grep -qF -- "$text" "$D/log"; then echo "pass  $name"
  else bad=1; echo "FAIL  $name"; echo "  expected: $text"
    sed 's/^/  /' "$D/log"; fi
}
mkdir -p "$D/libz" "$D/zlib/src/zlib" "$D/fetch/src/fetch" "$D/app/src/app"
cat > "$D/libz/package.toml" <<'X'
[package]
name    = "demo/libz"
version = "1.3.1"
kind    = "native"
license = "Zlib"

[native]
lib      = "z"
link     = "shared"
provider = "system"

[native.linux]
system = "libz.so.1"

[native.windows]
system = "zlib1.dll"

[native.macos]
system = "/usr/lib/libz.1.dylib"
X
cat > "$D/zlib/package.toml" <<'X'
[package]
name    = "demo/zlib"
version = "0.1.0"
exports = ["zlib"]
license = "MIT OR Apache-2.0"

[dependencies]
"demo/libz" = { path = "../libz" }
X
cat > "$D/zlib/src/zlib/zlib.sndl" <<'X'
extern "C" lib "z"
  fn crc32(crc: Int, buf: Ptr<U8>, n: Int): Int

pub fn crcOf(b: Bytes): Int =
  var a = Array<U8>(b.size)
  for i in 0..b.size
    a[i] = b[i]
  unsafe crc32(0, unsafe a.ptr, b.size)
X
cat > "$D/fetch/package.toml" <<'X'
[package]
name    = "demo/fetch"
version = "0.3.0"
exports = ["fetch"]
X
cat > "$D/fetch/src/fetch/fetch.sndl" <<'X'
import std/net
import std/net { Connect, Place }

pub fn reach(name: Str): Bool needs Connect =
  use c = net.connect(Local(name)) on net(e) => return false
  true
X
cat > "$D/base.toml" <<'X'
[package]
name    = "demo/app"
version = "0.1.0"
kind    = "app"
license = "MIT"

[dependencies]
"demo/zlib" = { path = "../zlib", grant = ["native", "unsafe"] }
"demo/fetch" = { path = "../fetch", allow = ["Connect"] }

[build.linux]
link = "system"

[build.windows]
link = "system"
X
cat > "$D/app/src/app/app.sndl" <<'X'
import std/net
import std/net { Connect }
import demo/zlib
import demo/fetch

fn main(args: List<Str>) =
  with Connect = net.outgoing()
  print("{zlib.crcOf("hello".bytes)}")
  if args.size > 5 then print("{fetch.reach("/tmp/none")}")
X
cp "$D/base.toml" "$D/app/package.toml"
cd "$D/app" || exit 1
TOOL=$("$SNDL" version | sed -n 's/^sndl //p')

# ---- the list inside a program ----
listed() {
  cat <<X
format = 1
tool = "$TOOL"
target = "$1"
effects = ["Async", "Connect", "Console"]
grants = ["native", "unsafe"]

[[package]]
name = "demo/app"
version = "0.1.0"

[[package]]
name = "demo/fetch"
version = "0.3.0"
effects = ["Connect"]

[[package]]
name = "demo/libz"
version = "1.3.1"
grants = ["native", "unsafe"]
link = "system"

[[package]]
name = "demo/zlib"
version = "0.1.0"
grants = ["native", "unsafe"]
X
}
for t in linux-x64-glibc linux-arm64-glibc windows-x64 windows-arm64 \
    macos-arm64; do
  exe=; case $t in windows*) exe=.exe;; esac
  "$SNDL" build --target $t -o "$D/out/$t$exe" > "$D/log" 2>&1 || cat "$D/log"
  expect "the list in a program for $t" "$(listed $t)" \
    "$("$SNDL" audit "$D/out/$t$exe" 2>&1)"
done
P=$D/out/linux-x64-glibc
if command -v strip > /dev/null; then
  cp "$P" "$D/out/stripped" && strip "$D/out/stripped"
  expect "strip leaves the list" "$(listed linux-x64-glibc)" \
    "$("$SNDL" audit "$D/out/stripped" 2>&1)"
fi
if command -v objcopy > /dev/null; then
  objcopy --remove-section .sndl.packages "$P" "$D/out/without"
  refuses "a program with no list says so" \
    "is a program with no list of packages" audit "$D/out/without"
fi
"$SNDL" build --no-cache --target linux-x64-glibc -o "$D/out/again" \
  > "$D/log" 2>&1 || cat "$D/log"
expect "a second build gives the same bytes" same \
  "$(cmp -s "$P" "$D/out/again" && echo same || echo other)"
"$SNDL" build --target linux-x64-glibc -o "$D/out/kept" > "$D/log" 2>&1
expect "a build from the cache gives them too" same \
  "$(cmp -s "$P" "$D/out/kept" && echo same || echo other)"
refuses "what is no program is refused" \
  "the file is no program for Linux, Windows or macOS" audit package.toml
refuses "an input that is not there is told" "there is no nowhere" \
  audit nowhere
printf 'fn main() = print("hello")\n' > "$D/hello.sndl"
expect "a program of one file lists no package" \
  "$(listed linux-x64-musl | sed -n '1,3p'; echo 'effects = ["Console"]';
     echo 'grants = []')" \
  "$("$SNDL" audit --target linux-x64-musl "$D/hello.sndl" 2>&1)"

# ---- the project ----
project() {
  listed linux-x64-glibc | awk -v c="$1" '
    { print }
    /^version = "0.1.0"$/ && n == 0 { print "license = \"MIT\""; n = 1; next }
    /^effects = \["Connect"\]$/ && c != "" { print "checked = true" }
    /^link = / { print "license = \"Zlib\"" }
    /^grants = / && n == 1 && ++g == 2 { print "license = \"MIT OR Apache-2.0\"" }'
}
expect "the list of the project, with the licenses" "$(project)" \
  "$("$SNDL" audit --target linux-x64-glibc 2>&1)"

# ---- the allowed licenses ----
with() { cp "$D/base.toml" package.toml; printf '%b' "$1" >> package.toml; }
OURS='"Apache-2.0", "SunPro", "BSD-2-Clause", "Unicode-3.0"'
with "\n[licenses]\nallow = [\"MIT\", \"Zlib\", $OURS]\n"
refuses "a package with no license stops the build" \
  'package.toml: the package `demo/fetch` has no `license` in its manifest' \
  build --target linux-x64-glibc -o "$D/out/no"
refuses "and the message names the line to add" \
  'or write the line `"demo/fetch" = "checked"` under [licenses]' \
  build --target linux-x64-glibc -o "$D/out/no"
refuses "and the check" \
  'package.toml: the package `demo/fetch` has no `license` in its manifest' \
  check --target linux-x64-glibc
with "\n[licenses]\nallow = [\"MIT\", $OURS]\n\"demo/fetch\" = \"checked\"\n"
refuses "a license outside the list stops the build" \
  'the package `demo/libz` has the license `Zlib`, and `allow` of [licenses] has not "Zlib"; add it to `allow`' \
  build --target linux-x64-glibc -o "$D/out/no"
refuses "and the check" 'the package `demo/libz` has the license `Zlib`' \
  check --target linux-x64-glibc
with "\n[licenses]\nallow = [\"MIT\", \"Zlib\"]\n\"demo/fetch\" = \"checked\"\n"
refuses "the toolchain's packages count as any other" \
  'package.toml: the toolchain (`' build --target linux-x64-glibc -o "$D/out/no"
with "\n[licenses]\nallow = [\"MIT\", \"Zlib\", $OURS]\n\"demo/fetch\" = \"checked\"\n"
"$SNDL" build --target linux-x64-glibc -o "$D/out/let" > "$D/log" 2>&1
expect "a line lets a package through" "build: $D/out/let" \
  "$(head -1 "$D/log")"
expect "and the check passes" "check: 0 errors, 0 warnings" \
  "$("$SNDL" check --target linux-x64-glibc 2>&1 | tail -1)"
expect "and the audit names it" "$(project checked)" \
  "$("$SNDL" audit --target linux-x64-glibc 2>&1)"
sed -i.bak 's/^license = .*/license = "Zlib license"/' "$D/libz/package.toml"
refuses "a license that is no expression stops the build" \
  'has the license `Zlib license`, which is no SPDX expression' \
  build --target linux-x64-glibc -o "$D/out/no"
mv "$D/libz/package.toml.bak" "$D/libz/package.toml"

# ---- the bill of materials ----
cp "$D/base.toml" package.toml
# the packages of the toolchain change with it: the
# kept text has those of the project
ours() {
  awk '
    /^    \{$/ { block = $0; inside = 1; next }
    inside { block = block "\n" $0
      if ($0 ~ /^    \},?$/) { inside = 0
        if (block !~ /"name": "(std\/|sndl\/runtime|musl)/) print block }
      next }
    /relatedSpdxElement": "SPDXRef-Package-[0-9]+-(std|sndl|musl)/ { next }
    { print }' "$1" | sed 's/\(documentNamespace.*-\)[0-9a-f]*"/\1HASH"/'
}
"$SNDL" audit --spdx --target linux-x64-glibc -o "$D/app.spdx.json" \
  > "$D/log" 2>&1 || cat "$D/log"
expect "the bill of materials" "$(sed "s/TOOL/$TOOL/" <<'X'
{
  "spdxVersion": "SPDX-2.3",
  "dataLicense": "CC0-1.0",
  "SPDXID": "SPDXRef-DOCUMENT",
  "name": "demo/app-0.1.0",
  "documentNamespace": "https://spdx.org/spdxdocs/demo-app-0.1.0-HASH",
  "creationInfo": {
    "created": "2027-01-02T00:00:00Z",
    "creators": ["Tool: sndl-TOOL"]
  },
  "packages": [
    {
      "SPDXID": "SPDXRef-Package-1-demo-app",
      "name": "demo/app",
      "versionInfo": "0.1.0",
      "downloadLocation": "NOASSERTION",
      "filesAnalyzed": false,
      "licenseConcluded": "NOASSERTION",
      "licenseDeclared": "MIT",
      "copyrightText": "NOASSERTION",
      "primaryPackagePurpose": "APPLICATION"
    },
    {
      "SPDXID": "SPDXRef-Package-2-demo-fetch",
      "name": "demo/fetch",
      "versionInfo": "0.3.0",
      "downloadLocation": "NOASSERTION",
      "filesAnalyzed": false,
      "licenseConcluded": "NOASSERTION",
      "licenseDeclared": "NOASSERTION",
      "copyrightText": "NOASSERTION",
      "primaryPackagePurpose": "LIBRARY"
    },
    {
      "SPDXID": "SPDXRef-Package-3-demo-libz",
      "name": "demo/libz",
      "versionInfo": "1.3.1",
      "downloadLocation": "NOASSERTION",
      "filesAnalyzed": false,
      "licenseConcluded": "NOASSERTION",
      "licenseDeclared": "Zlib",
      "copyrightText": "NOASSERTION",
      "primaryPackagePurpose": "LIBRARY"
    },
    {
      "SPDXID": "SPDXRef-Package-4-demo-zlib",
      "name": "demo/zlib",
      "versionInfo": "0.1.0",
      "downloadLocation": "NOASSERTION",
      "filesAnalyzed": false,
      "licenseConcluded": "NOASSERTION",
      "licenseDeclared": "MIT OR Apache-2.0",
      "copyrightText": "NOASSERTION",
      "primaryPackagePurpose": "LIBRARY"
    },
  ],
  "relationships": [
    {"spdxElementId": "SPDXRef-DOCUMENT", "relationshipType": "DESCRIBES", "relatedSpdxElement": "SPDXRef-Package-1-demo-app"},
    {"spdxElementId": "SPDXRef-Package-1-demo-app", "relationshipType": "DEPENDS_ON", "relatedSpdxElement": "SPDXRef-Package-2-demo-fetch"},
    {"spdxElementId": "SPDXRef-Package-4-demo-zlib", "relationshipType": "DYNAMIC_LINK", "relatedSpdxElement": "SPDXRef-Package-3-demo-libz"},
    {"spdxElementId": "SPDXRef-Package-1-demo-app", "relationshipType": "DEPENDS_ON", "relatedSpdxElement": "SPDXRef-Package-4-demo-zlib"},
  ]
}
X
)" "$(ours "$D/app.spdx.json")"
"$SNDL" audit --spdx --target linux-x64-glibc > "$D/second.json" 2> "$D/log"
expect "it is the same again" same \
  "$(cmp -s "$D/app.spdx.json" "$D/second.json" && echo same || echo other)"
"$SNDL" audit --spdx --target linux-x64-musl "$D/hello.sndl" \
  > "$D/hello.spdx.json" 2> "$D/log"
expect "a self-contained program for musl holds musl" 1 \
  "$(grep -c '"name": "musl"' "$D/hello.spdx.json")"
if command -v pyspdxtools > /dev/null; then
  for f in app hello; do
    expect "pyspdxtools takes $f.spdx.json" "" \
      "$(pyspdxtools -i "$D/$f.spdx.json" 2>&1)"
  done
else echo "skip  pyspdxtools is not installed: no document is validated"; fi
with "\n[build]\nspdx = true\n"
"$SNDL" build --target linux-x64-glibc -o "$D/out/rel" > "$D/log" 2>&1
expect "a release build with spdx = true writes it" "build: $D/out/rel.spdx.json" \
  "$(tail -1 "$D/log")"
expect "and it is that of the audit" same \
  "$(cmp -s "$D/app.spdx.json" "$D/out/rel.spdx.json" && echo same || echo other)"
rm "$D/out/rel.spdx.json"
"$SNDL" build --target linux-x64-glibc -o "$D/out/rel" > "$D/log" 2>&1
expect "a build from the cache writes it again" same \
  "$(cmp -s "$D/app.spdx.json" "$D/out/rel.spdx.json" && echo same || echo other)"
"$SNDL" build --debug --target linux-x64-glibc -o "$D/out/dbg" > "$D/log" 2>&1
expect "a debug build writes none" no \
  "$([ -f "$D/out/dbg.spdx.json" ] && echo yes || echo no)"

# ---- what the program's own code does with the network ----
effects() { "$SNDL" audit --target linux-x64-glibc "$1" 2>&1 | sed -n 4p; }
mkdir -p "$D/dial/src/dial" "$D/wait/src/wait" "$D/far/src/far" \
  "$D/through/src/through"
for p in dial wait through; do
  printf '[package]\nname    = "demo/%s"\nversion = "0.1.0"\nkind    = "app"\n' \
    $p > "$D/$p/package.toml"
done
cat > "$D/dial/src/dial/dial.sndl" <<'X'
import std/net
import std/net { Connect, Place }

fn go(): Int =
  let at = Local("/tmp/none")
  with Connect = net.outgoing(local: [at])
  use c = net.connect(at) on net(e) => return 2
  1

fn main() = print("{go()}")
X
expect "a program that makes the provider of Connect says so" \
  'effects = ["Async", "Connect", "Console"]' "$(effects "$D/dial")"
cat > "$D/wait/src/wait/wait.sndl" <<'X'
import std/net
import std/net { Listen, Place }

fn main() =
  with Listen = net.incoming(local: [Local("/tmp/none")])
  print("1")
X
expect "and one that makes the provider of Listen" \
  'effects = ["Console", "Listen"]' "$(effects "$D/wait")"
# a package that makes the provider itself: the
# program that calls it connects
cat > "$D/far/package.toml" <<'X'
[package]
name    = "demo/far"
version = "0.1.0"
exports = ["far"]
X
cat > "$D/far/src/far/far.sndl" <<'X'
import std/net
import std/net { Connect, Place }

fn inner(name: Str): Bool needs Async =
  with Connect = net.outgoing()
  use c = net.connect(Local(name)) on net(e) => return false
  true

pub fn reach(name: Str): Bool needs Async = inner(name)
X
printf '\n[dependencies]\n"demo/far" = { path = "../far", allow = ["Async"] }\n' \
  >> "$D/through/package.toml"
cat > "$D/through/src/through/through.sndl" <<'X'
import demo/far

fn main() = print("{far.reach("/tmp/none")}")
X
expect "and one that reaches it through a package" \
  'effects = ["Async", "Connect", "Console"]' "$(effects "$D/through")"
(cd "$D/through" && "$SNDL" build --target linux-x64-glibc -o "$D/out/through" \
  > "$D/log" 2>&1) || cat "$D/log"
expect "from a cache as without one" 'effects = ["Async", "Connect", "Console"]' \
  "$("$SNDL" audit "$D/out/through" 2>&1 | sed -n 4p)"

# ---- a file of someone else ----
if command -v python3 > /dev/null; then
  python3 - "$P" "$D/out" <<'X'
import struct, sys
b = open(sys.argv[1], 'rb').read()
sh, = struct.unpack_from('<Q', b, 40)
n, si = struct.unpack_from('<HH', b, 60)
no, = struct.unpack_from('<Q', b, sh + 64 * si + 24)
ix = [i for i in range(n) if b[no + struct.unpack_from('<I', b, sh + 64 * i)[0]:]
      .startswith(b'.sndl.packages\0')][0]
for name, at in (('shoff', 40), ('names', sh + 64 * si + 24),
                 ('nsize', sh + 64 * si + 32), ('off', sh + 64 * ix + 24),
                 ('size', sh + 64 * ix + 32)):
    for k, v in enumerate((0x7fffffffffffffff, 0x8000000000000000,
                           0xffffffffffffff00)):
        c = bytearray(b)
        struct.pack_into('<Q', c, at, v)
        open('%s/far-%s-%d' % (sys.argv[2], name, k), 'wb').write(c)
o, = struct.unpack_from('<Q', b, sh + 64 * ix + 24)
c = bytearray(b)
h = b'\x1b]0;owned\x07\x1b[2Jformat = 1\n'
c[o:o + len(h)] = h
open(sys.argv[2] + '/escape', 'wb').write(c)
# 65,000 sections whose names start in one long
# text with no zero
N = 65000
names = b'a' * 4000000
hdr = bytearray(64)
hdr[:6] = b'\x7fELF\x02\x01'
struct.pack_into('<Q', hdr, 40, 64)
struct.pack_into('<HHH', hdr, 58, 64, N, 1)
sec = bytearray(64 * N)
struct.pack_into('<QQ', sec, 64 + 24, 64 + 64 * N, len(names))
open(sys.argv[2] + '/many', 'wb').write(bytes(hdr) + bytes(sec) + names)
X
  far=0
  for f in "$D"/out/far-*; do
    "$SNDL" audit "$f" > "$D/log" 2>&1
    grep -q "the file ends before a table of its sections does" "$D/log" \
      || { far=1; echo "  $f"; sed 's/^/  /' "$D/log"; }
  done
  expect "a number near the end of Int in a table is refused" 0 $far
  expect "a control character of the list is written out" \
    '\u{1b}]0;owned\u{7}\u{1b}[2Jformat = 1' \
    "$("$SNDL" audit "$D/out/escape" 2>&1 | head -1)"
  expect "65,000 sections with no end of a name are read at once" \
    "is a program with no list of packages" \
    "$(timeout 10 "$SNDL" audit "$D/out/many" 2>&1 \
       | grep -o "is a program with no list of packages")"
else echo "skip  python3 is not installed: no broken program is made"; fi

# ---- the bill of materials of packages from git ----
if command -v git > /dev/null; then
  mkdir -p "$D/lone/src/lone" "$D/near/src/near" "$D/mid/src/mid" \
    "$D/top/src/top"
  printf '[package]\nname    = "demo/lone"\nversion = "0.3.0"\nexports = ["lone"]\nlicense = "LicenseRef-Own OR MIT"\n' \
    > "$D/lone/package.toml"
  printf 'pub fn one(): Int = 1\n' > "$D/lone/src/lone/lone.sndl"
  printf '[package]\nname    = "demo/near"\nversion = "0.1.0"\nexports = ["near"]\nlicense = "MIT"\n' \
    > "$D/near/package.toml"
  printf 'pub fn two(): Int = 2\n' > "$D/near/src/near/near.sndl"
  for p in lone near; do
    (cd "$D/$p" && git init -q . && git add -A && git -c user.name=t \
      -c user.email=t@example.org commit -q -m one)
  done
  SECRET="https://me:token@example.org/demo/lone.git?key=k"
  LONE="{ git = \"$SECRET\", rev = \"$(git -C "$D/lone" rev-parse HEAD)\" }"
  cat > "$D/mid/package.toml" <<X
[package]
name    = "demo/mid"
version = "0.1.0"
exports = ["mid"]
license = "MIT"

[dependencies]
"demo/lone" = $LONE
X
  printf 'import demo/lone\npub fn three(): Int = lone.one() + 2\n' \
    > "$D/mid/src/mid/mid.sndl"
  cat > "$D/top/package.toml" <<X
[package]
name    = "demo/top"
version = "0.1.0"
kind    = "app"
license = "MIT"

[dependencies]
"demo/lone" = $LONE
"demo/near" = { git = "file://$D/near", rev = "$(git -C "$D/near" rev-parse HEAD)" }
"demo/mid" = { path = "../mid" }
X
  cat > "$D/top/src/top/top.sndl" <<'X'
import demo/lone
import demo/near
import demo/mid

fn main() = print("{lone.one() + near.two() + mid.three()}")
X
  (cd "$D/top" && GIT_CONFIG_COUNT=1 \
    GIT_CONFIG_KEY_0="url.file://$D/lone.insteadOf" \
    GIT_CONFIG_VALUE_0="$SECRET" \
    "$SNDL" audit --spdx --target linux-x64-glibc -o "$D/top.spdx.json" \
    > "$D/log" 2>&1) || cat "$D/log"
  expect "an address of git loses its name, password and query" \
    "      \"downloadLocation\": \"git+https://example.org/demo/lone.git@$(git -C "$D/lone" rev-parse HEAD)\"," \
    "$(grep -A3 '"name": "demo/lone"' "$D/top.spdx.json" | grep downloadLocation)"
  expect "so the document holds no secret" 0 \
    "$(grep -c -e token -e 'key=k' "$D/top.spdx.json")"
  expect "an address of this machine is not given" \
    '      "downloadLocation": "NOASSERTION",' \
    "$(grep -A3 '"name": "demo/near"' "$D/top.spdx.json" | grep downloadLocation)"
  expect "a license name of the project's own is described" \
    '      "licenseId": "LicenseRef-Own",' \
    "$(grep licenseId "$D/top.spdx.json")"
  expect "a package that two use is tied to both" 2 \
    "$(grep -c 'DEPENDS_ON.*demo-lone"' "$D/top.spdx.json")"
  if command -v pyspdxtools > /dev/null; then
    expect "pyspdxtools takes top.spdx.json" "" \
      "$(pyspdxtools -i "$D/top.spdx.json" 2>&1)"
  fi
else echo "skip  git is not installed: no package comes from git"; fi
cd / && rm -rf "$D"
exit $bad
