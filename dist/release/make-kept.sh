#!/bin/bash
# dist/release/make-kept.sh
# Makes the kept archives of the commit that is
# checked out, for all seven targets, and tries
# the one of this machine: it must build the tool
# to the bytes of the tool that made it. Then writes
# their names and sums into dist/release/KEPT.
#   JOBS=n    archives at once (2)
#   TARGETS=  only these; KEPT is then left alone
# It publishes nothing. It prints the commands that
# do, for a machine that may make a release. The
# files are in out/release/kept/, the tool in
# out/kept/. docs/internals/07-kept-compiler.md has the rule.
# About 15 minutes. Needs bash, python3 and what
# tools/ci/kept.sh needs. Run from the root, on a
# tree with nothing left to commit.
# The sums hold for the bytes that the usual zlib
# writes. zlib-ng, in Fedora's python3, writes others
# for the same contents, so it is refused at once.
# PYTHON=<python> names one with the usual zlib.
set -euo pipefail
if [ -n "${PYTHON:-}" ]; then
  # make-archive.sh and the rest call python3
  P=$(mktemp -d)
  trap 'rm -rf "$P"' EXIT
  ln -s "$(command -v "$PYTHON")" "$P/python3"
  export PATH="$P:$PATH"
fi
python3 - <<'P'
import hashlib, sys, zlib
text = b"".join(b"%s line %d\n" % (
    hashlib.sha256(b"%d" % (i * i % 997)).hexdigest().encode(), i)
    for i in range(20000))
c = zlib.compressobj(9, zlib.DEFLATED, -15)
h = hashlib.sha256(c.compress(text) + c.flush()).hexdigest()
if h != "4675485d7ad02b313b3c3281c59cfab22b590f5b7c1a13fbbaf20e5fd9b94e67":
    sys.exit("make-kept: the zlib of this python3 (%s) writes other bytes "
             "than the usual one. PYTHON=<python> names another python"
             % zlib.ZLIB_RUNTIME_VERSION)
P
if [ -n "$(git status --porcelain)" ]; then
  echo "make-kept: the tree has changes that are in no commit" >&2
  exit 1
fi
ALL="linux-x64-musl linux-x64-glibc linux-arm64-musl
  linux-arm64-glibc macos-arm64 windows-x64 windows-arm64"
COMMIT=$(git rev-parse HEAD)
TAG=kept-$(echo "$COMMIT" | cut -c1-8)
ROOT=$(pwd)
D=out/release/kept
HOST=$(python3 tools/ci/host.py)
rm -rf $D out/kept
mkdir -p out/kept

echo "== the tool of $TAG, from the archive before"
OLD=$(bash tools/ci/kept.sh "$HOST" | tail -1)
bash cli/scripts/bootstrap.sh "$OLD" out/kept/tool > out/kept/tool.log 2>&1 ||
  { tail -5 out/kept/tool.log >&2; exit 1; }

echo "== the archives"
DRAFT=
[ -f LICENSE ] || DRAFT=--draft
export SNDL=$ROOT/out/kept/tool DRAFT
# shellcheck disable=SC2016
echo ${TARGETS:-$ALL} | xargs -n 1 -P "${JOBS:-2}" sh -c \
  'bash dist/release/make-archive.sh --kept $DRAFT --target "$0" \
     > "out/kept/$0.log" 2>&1 && echo "made  $0" ||
   { tail -5 "out/kept/$0.log" >&2; exit 255; }'

if ls $D/*-"$HOST".tar.gz > /dev/null 2>&1; then
  echo "== the one of this machine builds the tool"
  mkdir out/kept/try
  python3 dist/release/unpack.py $D/*-"$HOST".tar.gz out/kept/try
  bash cli/scripts/bootstrap.sh "$ROOT"/out/kept/try/* out/kept/again \
    > out/kept/again.log 2>&1 ||
    { tail -5 out/kept/again.log >&2; exit 1; }
  cmp out/kept/tool out/kept/again
  echo "the same bytes"
fi
[ -z "${TARGETS:-}" ] || exit 0

python3 - "$TAG" $ALL <<'P'
import glob, hashlib, re, sys
tag, targets = sys.argv[1], sys.argv[2:]
p = "dist/release/KEPT"
s = open(p, encoding="utf-8").read()
s = re.sub(r"^(?:tag|name|version|(?:linux|macos|windows)-\S+) .*\n", "", s,
           flags=re.M)
names, sums = set(), ""
for t in targets:
    f, = [f for f in glob.glob("out/release/kept/*-%s.*" % t)
          if not f.endswith(".sha256")]
    names.add(re.match(r".*/([a-z]+)-(\d.*?)-%s\." % t, f).groups())
    sums += "%s %s\n" % (t, hashlib.sha256(open(f, "rb").read()).hexdigest())
(name, version), = names
with open(p, "w", encoding="utf-8", newline="\n") as out:
    out.write("%stag %s\nname %s\nversion %s\n%s"
              % (s, tag, name, version, sums))
P
REPO=$(awk '$1 == "repo" { print $2 }' dist/release/KEPT)
cat <<X
== KEPT names $TAG. To publish, once it is approved:
gh release create $TAG -R $REPO --prerelease \\
  --target $COMMIT --title "Kept compiler ${TAG#kept-}" \\
  --notes "The compiler that builds the compiler, made from commit ${TAG#kept-}. It is not a release for users. docs/internals/07-kept-compiler.md has the rule. This release must stay: old commits are built with it." \\
  $D/*.tar.gz $D/*.zip
Then commit dist/release/KEPT, and only after that
anything under compiler/ that needs the archive.
X
