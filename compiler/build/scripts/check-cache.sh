#!/bin/sh
# compiler/build/scripts/check-cache.sh
# Checks the cache of objects: a program built
# with the cache has the same bytes as the one
# built with none, after each of a list of
# edits, and only the objects whose inputs
# changed are made again. Each line says how
# many objects were made and how many forms of
# modules were lowered and read; a build with
# no change links what the index of the last
# build kept. The last steps build for glibc. It copies std/ and
# the runtime into a folder of its own, so it
# can edit core too. SNDL=path names the tool
# (out/p9/sndl). Run from the root.
set -e
ROOT=$(pwd)
SNDL=${SNDL:-$ROOT/out/p9/sndl}
case "$SNDL" in /*) ;; *) SNDL=$ROOT/$SNDL ;; esac
W=$(mktemp -d)
trap 'rm -rf "$W"' EXIT
mkdir -p "$W/home/compiler" "$W/home/vendor/musl"
cp -r std "$W/home/std"
cp -r compiler/runtime "$W/home/compiler/runtime"
cp -r vendor/musl/x64 "$W/home/vendor/musl/x64"
export SNDL_HOME="$W/home" SNDL_CACHE_DIR="$W/cache"
unset SNDL_MUSL SNDL_CACHE_MAX_SIZE
# no settings file of the user is read
export SNDL_CONFIG=
mkdir -p "$W/util/src/util" "$W/app/src/app"
cat > "$W/util/package.toml" <<'E'
[package]
name    = "acme/util"
version = "0.1.0"
kind    = "library"
exports = ["util"]
E
cat > "$W/util/src/util/util.sndl" <<'E'
// src/util/util.sndl
pub data Box = (n: Int)

pub fn twice(b: Box): Int = b.n * 2
E
cat > "$W/app/package.toml" <<'E'
[package]
name    = "acme/app"
version = "0.1.0"
kind    = "app"

[dependencies]
"acme/util" = { path = "../util" }
E
cat > "$W/app/src/app/main.sndl" <<'E'
// src/app/main.sndl
import acme/util
import acme/util { Box }

fn main() =
  print("{util.twice(Box(21))}")
E
fails=0
step() {
  # step <name> <expected output> [--target t]
  cd "$W/app"
  made=$("$SNDL" build --verbose $3 2>&1 | sed -n 's/^\([0-9]*\) modules: \([0-9]*\) made[^;]*\(.*\)/\2 of \1\3/p')
  cp out/bin/app "$W/cached"
  got=$(./out/bin/app)
  "$SNDL" build --no-cache $3 -o "$W/fresh" >/dev/null 2>&1
  # no object stays beside a program
  # shellcheck disable=SC2010  # the names are the tool's
  if ls out/bin/*.o "$W"/fresh.* 2>/dev/null | grep -E '\.(o|meta)$'; then
    echo "$1: an object is left"; fails=$((fails + 1))
  fi
  if cmp -s "$W/cached" "$W/fresh"; then same=same; else same=DIFFERENT; fails=$((fails + 1)); fi
  if [ "$got" != "$2" ]; then out="output $got, not $2"; fails=$((fails + 1)); else out="output ok"; fi
  echo "$1: made $made, $same bytes, $out"
  cd "$ROOT"
}
step "first build" 42
step "no change" 42
sed -i 's/b.n \* 2/b.n * 2 + 1/' "$W/util/src/util/util.sndl"
step "a body of util" 43
printf '\npub fn three(): Int = 3\n' >> "$W/util/src/util/util.sndl"
step "a new function in util" 43
sed -i 's/twice(Box(21))/twice(Box(20))/' "$W/app/src/app/main.sndl"
step "a body of the app" 41
sed -i 's/pub data Box = (n: Int)/pub data Box = (n: Int, tag: Int = 7)/' "$W/util/src/util/util.sndl"
step "a field of a type of util" 41
sed -i '1a // a comment that moves every line' "$W/home/std/core/src/core/list/list.sndl"
step "a line more in core" 41
sed -i 's/twice(Box(20))/twice(Box(21))/' "$W/app/src/app/main.sndl"
step "the body of the app back" 43
mkdir -p "$W/util/src/util/extra"
printf '// src/util/extra/extra.sndl\npub fn four(): Int = 4\n' \
  > "$W/util/src/util/extra/extra.sndl"
step "a new module in util" 43
printf '\nfn spare(): Int = 5\n' >> "$W/app/src/app/main.sndl"
step "a new function in the app" 43
# compile time: a value the app's block makes
# with a function of util, and with the shape of
# a type of util
cp "$W/app/src/app/main.sndl" "$W/main.kept"
cat >> "$W/util/src/util/util.sndl" <<'E'

pub fn powers(n: Int): List<Int> =
  toList {
    for i in 0..n
      yield(i * i)
  }

pub data Pair = (left: Int, right: Int)
E
cat > "$W/app/src/app/main.sndl" <<'E'
// src/app/main.sndl
import acme/util { powers, Pair }

let table: List<Int> = comptime {
  powers(5)
}

let names: List<Str> = comptime {
  match shape<Pair>
    Record(fs) => fs.map(f => f.name)
    _ => []
}

fn main() =
  print("{table} {names}")
E
step "a comptime block" '[0, 1, 4, 9, 16] ["left", "right"]'
step "a comptime block, no change" '[0, 1, 4, 9, 16] ["left", "right"]'
sed -i 's/yield(i \* i)/yield(i + 1)/' "$W/util/src/util/util.sndl"
step "a body of util the block runs" '[1, 2, 3, 4, 5] ["left", "right"]'
sed -i 's/right: Int/mid: Int/' "$W/util/src/util/util.sndl"
step "a field the block reads" '[1, 2, 3, 4, 5] ["left", "mid"]'
# a copy of a function for its types (`@specialize`) is
# not taken for the one with a named given
copies() {
  cat > "$W/app/src/app/main.sndl" <<E
// src/app/main.sndl
given Ord<Int> as falling =
  .less(a, b) => b < a

given Eq<Int> as falling =
  .eq(a, b) => a == b

@specialize
fn first<T>(xs: List<T>): T needs Ord<T> =
  var m = xs[0]
  for x in xs
    if x < m then m = x
  m

fn main() =
  let xs: List<$1> = [2, 3, 1]
  print("{first(xs)}")
E
}
copies Int
step "a copy" 1
copies "Int by falling"
step "a copy for a named given" 3
copies Int
step "the first copy again" 1
cp "$W/main.kept" "$W/app/src/app/main.sndl"
step "for glibc" 43 "--target linux-x64-glibc"
step "for glibc, no change" 43 "--target linux-x64-glibc"
# an error of the checker in util stops a build,
# with the cache as with none, until it is gone,
# and the message names the package
cp "$W/util/src/util/util.sndl" "$W/util.kept"
printf '\nfn wrong(): Int = "x"\n' >> "$W/util/src/util/util.sndl"
for c in "" "" --no-cache; do
  cd "$W/app"
  if "$SNDL" build $c -o "$W/bad" > "$W/said" 2>&1 \
      || ! grep -q 'util.sndl:.*in the package `acme/util`.*\[B01\]' \
        "$W/said"; then
    echo "an error in util: the build $c did not stop for it"
    fails=$((fails + 1))
  else
    echo "an error in util: the build $c stopped"
  fi
  cd "$ROOT"
done
cp "$W/util.kept" "$W/util/src/util/util.sndl"
step "the error in util gone" 43
# one in core, which every program reads, stops
# `build`, `run` and `check` alike, and the message
# names the package and the place
L=$W/home/std/core/src/core/list/list.sndl
cp "$L" "$W/list.kept"
printf '\nfn wrong(): Int = "x"\n' >> "$L"
for c in "build" "build --no-cache" run check; do
  cd "$W/app"
  # shellcheck disable=SC2086  # a command and its option
  if "$SNDL" $c > "$W/said" 2>&1 \
      || ! grep -q 'list.sndl:.*in the package `std/core`.*\[B01\]' \
        "$W/said"; then
    echo "an error in core: $c did not stop for it"
    fails=$((fails + 1))
  else
    echo "an error in core: $c stopped"
  fi
  cd "$ROOT"
done
cp "$W/list.kept" "$L"
step "the error in core gone" 43
# the order of the modules is the same whatever another
# program left in the cache: acme/mid reaches `left` and
# `right`, and the other program loads `right` first
for p in left right mid one other; do
  mkdir -p "$W/$p/src/$p"
  kind=library
  case $p in one|other) kind=app ;; esac
  printf '[package]\nname = "acme/%s"\nversion = "0.1.0"\nkind = "%s"\n' \
    $p $kind > "$W/$p/package.toml"
done
for p in left right mid; do
  printf 'exports = ["%s"]\n' $p >> "$W/$p/package.toml"
done
for p in left right; do
  printf '// src/%s/%s.sndl\npub fn size(): Int = 21\n' $p $p \
    > "$W/$p/src/$p/$p.sndl"
done
for p in mid one other; do
  printf '\n[dependencies]\n"acme/left" = { path = "../left" }\n"acme/right" = { path = "../right" }\n' \
    >> "$W/$p/package.toml"
done
for p in one other; do
  printf '"acme/mid" = { path = "../mid" }\n' >> "$W/$p/package.toml"
done
cat > "$W/mid/src/mid/mid.sndl" <<'E'
// src/mid/mid.sndl
import acme/left
import acme/right

pub fn both(): Int = left.size() + right.size()
E
printf '// src/one/main.sndl\nimport acme/mid\n\nfn main() = print(mid.both())\n' \
  > "$W/one/src/one/main.sndl"
printf '// src/other/main.sndl\nimport acme/right\nimport acme/mid\n\nfn main() = print(mid.both())\n' \
  > "$W/other/src/other/main.sndl"
cd "$W/other"
"$SNDL" build -o "$W/other.out" > /dev/null 2>&1
cd "$W/one"
"$SNDL" build -o "$W/cached" > /dev/null 2>&1
"$SNDL" build --no-cache -o "$W/fresh" > /dev/null 2>&1
if cmp "$W/cached" "$W/fresh"; then
  echo "after another program: same bytes"
else
  echo "after another program: DIFFERENT bytes"
  fails=$((fails + 1))
fi
# an entry says the same whatever program made it. The
# first program of a new cache may keep its own core
# under another key, as the derive of `asks` does with
# its known call: then the runtime is the first to keep
# the core that the next program reads. `SPECIALIZE=off`
# does the same. A table holds addresses, and an index
# the places of a program, so these are not compared.
cat > "$W/asks.sndl" <<'E'
codata Named<T> =
  .tag(x: T): Str

fn loud(s: Str): Str = s.upper

derive Named<T> =
  let name = loud(typeName<T>())
  .tag(x) => "{name}"

data P = (n: Int) derives Named

fn main() = print(P(1).tag)
E
cat > "$W/next.sndl" <<'E'
fn main() =
  let b = Bytes.repeat(7, 3)
  print("{b.size} {[3, 1, 2].sort}")
E
cd "$W"
SNDL_CACHE_DIR="$W/empty" "$SNDL" build next.sndl -o "$W/next" \
  > /dev/null 2>&1
SNDL_CACHE_DIR="$W/asked" "$SNDL" build asks.sndl -o "$W/asks.out" \
  > /dev/null 2>&1
SNDL_CACHE_DIR="$W/plain" SNDL_SPECIALIZE=off "$SNDL" build asks.sndl \
  -o "$W/asks.out" > /dev/null 2>&1
for c in asked plain; do
  SNDL_CACHE_DIR="$W/$c" "$SNDL" build next.sndl -o "$W/$c.out" \
    > /dev/null 2>&1
  other=0
  both=0
  for k in forms obj surface checked; do
    for f in $(cd "$W/empty" && find $k -type f); do
      [ -f "$W/$c/$f" ] || continue
      both=$((both + 1))
      cmp -s "$W/empty/$f" "$W/$c/$f" || other=$((other + 1))
    done
  done
  if cmp "$W/next" "$W/$c.out" && [ "$other" -eq 0 ] \
      && [ "$both" -gt 0 ]; then
    echo "a cache that was filled, $c: same bytes, same entries"
  else
    echo "a cache that was filled, $c: DIFFERENT, $other of $both entries"
    fails=$((fails + 1))
  fi
done
cd "$ROOT"
# pruning: the cache is summed at most once an
# hour, so the mark of the last sum goes first
rm -f "$W/cache/pruned"
before=$(du -sb "$W/cache" | cut -f1)
SNDL_CACHE_MAX_SIZE="1 MB" step "pruned to 1 MB" 43
after=$(du -sb "$W/cache" | cut -f1)
echo "prune: $before bytes, then $after bytes"
if [ "$after" -gt 1000000 ]; then fails=$((fails + 1)); fi
step "after pruning" 43
echo "cache: $fails failures"
[ $fails -eq 0 ]
