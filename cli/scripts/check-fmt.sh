#!/bin/sh
# cli/scripts/check-fmt.sh
# `sndl fmt` on a small package: what it prints,
# its exit codes, the imports it leaves out and the
# files it passes over. SNDL is the tool. Run from
# the root.
SNDL=$(realpath "${SNDL:-out/p9/fp/gen2}")
export SNDL_HOME=$(pwd)
D=$(mktemp -d)
bad=0
expect() {
  if [ "$2" = "$3" ]; then echo "pass  $1"
  else bad=1; echo "FAIL  $1"; echo "  expected: $2"; echo "  found: $3"; fi
}
mkdir -p $D/src/app $D/src/kinds $D/data $D/out
printf '[package]\nname = "acme/app"\nversion = "0.1.0"\nkind = "app"\n' \
  > $D/package.toml
printf 'pub data Kind = | Big | Small\n\npub data Other = | One\n' \
  > $D/src/kinds/kinds.sndl
cat > $D/src/app/main.sndl <<'X'
import kinds { Other, Kind }
import std/fs
import std/time { Clock, Date }
import gone { Thing }

fn main() =
    let k = Big
    print("a" )
X
cat > $D/want <<'X'
import std/time { Clock }
import gone { Thing }
import kinds { Kind }

fn main() =
  let k = Big
  print("a")
  let t = now()
X
echo '    let t = now()' >> $D/src/app/main.sndl
cp $D/src/app/main.sndl $D/data/kept.sndl
cp $D/src/app/main.sndl $D/out/kept.sndl
cp $D/src/app/main.sndl $D/before
cd $D || exit 1
out=$("$SNDL" fmt --check); c=$?
expect "--check names the file" "src/app/main.sndl 1" \
  "$(printf '%s\n' "$out" | head -1) $c"
expect "--check shows what would change" "--- src/app/main.sndl
+++ src/app/main.sndl
@@ -1,9 +1,8 @@" "$(printf '%s\n' "$out" | sed -n 2,4p)"
expect "a line that would go and one that would come" \
  "-import std/fs
+  let k = Big" \
  "$(printf '%s\n' "$out" | grep -x -e '-import std/fs' -e '+  let k = Big')"
cmp -s before src/app/main.sndl
expect "--check changes nothing" 0 $?
expect "fmt names the file" "src/app/main.sndl
0" \
  "$("$SNDL" fmt; echo $?)"
expect "the result" "$(cat want)" "$(cat src/app/main.sndl)"
expect "data/ and out/ are passed over" "same" \
  "$(cmp before data/kept.sndl && cmp before out/kept.sndl && echo same)"
expect "a second run does nothing" "0" "$("$SNDL" fmt; echo $?)"
out=$("$SNDL" fmt --check data/kept.sndl); c=$?
expect "a file by its name" "data/kept.sndl 1" \
  "$(printf '%s\n' "$out" | head -1) $c"
expect "the standard input" "fn f() =
  1
0" "$(printf 'fn  f() =\n      1\n' | "$SNDL" fmt -; echo $?)"
expect "the standard input, checked" "--- <stdin>
+++ <stdin>
@@ -1,2 +1,2 @@
-fn  f() =
-      1
+fn f() =
+  1
1" "$(printf 'fn  f() =\n      1\n' | "$SNDL" fmt --check -; echo $?)"
expect "the standard input in the layout" "0" \
  "$(printf 'fn f() =\n  1\n' | "$SNDL" fmt --check -; echo $?)"
expect "the standard input stands alone" 2 \
  "$("$SNDL" fmt - data/kept.sndl 2> err < /dev/null; echo $?)"
echo 'fn f( = 1' > src/app/broken.sndl
expect "a mistake is a failure" 1 "$("$SNDL" fmt 2> err; echo $?)"
expect "the message has its place" "src/app/broken.sndl:1:" \
  "$(head -1 err | cut -c1-22)"
expect "the file is left" 'fn f( = 1' "$(cat src/app/broken.sndl)"
expect "an unknown option" 2 "$("$SNDL" fmt --width 80 2> err; echo $?)"
expect "a missing input" 1 "$("$SNDL" fmt nowhere 2> err; echo $?)"
rm -r "$D"
exit $bad
