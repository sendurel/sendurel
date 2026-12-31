#!/bin/sh
# cli/scripts/check-program.sh
# Program files: a body as `main`, its exit code, the
# manifest in `//:` lines, the lockfile beside the
# file, `#!`, `sndl <file>`, `add --file` and
# `new --from`. SNDL is the tool. Run from the root.
# It needs git.
SNDL=$(realpath "${SNDL:-out/p9/fp/gen2}")
export SNDL_HOME=$(pwd)
unset SNDL_OUT
D=$(mktemp -d)
trap 'rm -rf "$D"' EXIT
export SNDL_CONFIG= SNDL_CACHE_DIR=$D/cache
export GIT_CONFIG_GLOBAL=$D/gitconfig GIT_CONFIG_NOSYSTEM=1
git config --global user.name t
git config --global user.email t@example.org
git config --global init.defaultBranch main
bad=0
# expect <what> <exit code> <text in the output> <args...>
expect() {
  what=$1; code=$2; text=$3; shift 3
  out=$("$SNDL" "$@" 2>&1); c=$?
  case "$out" in *"$text"*) has=yes ;; *) has=no ;; esac
  if [ "$c" = "$code" ] && [ $has = yes ]; then echo "pass  $what"
  else bad=1; echo "FAIL  $what: exit $c, expected $code"
    echo "  expected: $text"; echo "  found: $out"; fi
}
# same <what> <file> <expected text>
same() {
  if [ "$(cat "$2")" = "$3" ]; then echo "pass  $1"
  else bad=1; echo "FAIL  $1"; echo "  expected: $3"
    echo "  found: $(cat "$2")"; fi
}
gone() {
  if [ -e "$2" ]; then bad=1; echo "FAIL  $1: $2 is there"
  else echo "pass  $1"; fi
}
mkdir -p "$D/w" && cd "$D/w" || exit 1
"$SNDL" version > /dev/null || exit 1

# the body, its arguments and its exit code
cat > count.sndl <<'F'
#!/usr/bin/env -S sndl run
// count.sndl

let limit = 3

fn shout(s: Str): Str = "{s.upper}!"

let words = args.map(shout)
for w in words
  print(w)
if words.size > limit then return 4

test "shout" {
  assert shout("a") == "A!"
}

print("{words.size} words")
F
expect "a program file runs" 0 "2 words" run count.sndl -- a b
expect "the words after the file are its own" 0 "--RELEASE!" \
  run count.sndl a --release
expect "the file alone is a command" 0 "1 words" count.sndl a
expect "a return is the exit code" 4 "D!" count.sndl a b c d
expect "options stand before the file" 0 "0 words" \
  run --release count.sndl
gone "run leaves no out/" out
expect "eval runs it too" 4 "A!" eval count.sndl -- a b c d
expect "check" 0 "0 errors, 0 warnings" check count.sndl
expect "test runs the blocks and not the body" 0 "1 passed" \
  test count.sndl
expect "build writes out/bin" 0 "out/bin/count" build count.sndl
out/bin/count x > got.txt
same "the program built" got.txt "X!
1 words"
expect "clean" 0 "" clean count.sndl
expect "the layout keeps it" 0 "" fmt --check count.sndl

# as a script of the system
mkdir bin && ln -s "$SNDL" bin/sndl
cp count.sndl tally && chmod +x tally
PATH=$D/w/bin:$PATH ./tally one > got.txt
same "a script with no ending" got.txt "ONE!
1 words"
expect "by its path" 0 "0 words" ./tally
cp tally run
expect "a command's name is the command" 2 "" run --nosuch
expect "a path is the file" 0 "0 words" ./run

# where a program file does not go
expect "a file that is not there" 1 "nope.sndl is not there" nope.sndl
printf 'print("a")\nargs.size\n' > number.sndl
expect "a value that is no code" 1 "gives \`Int\` here" check number.sndl
printf 'print("a")\nfn main() = ()\n' > both.sndl
expect "a body and a main" 1 "not both" check both.sndl
"$SNDL" new acme/lib > /dev/null 2>&1
sed -i 's/kind    = "app"/kind = "library"\nexports = ["lib"]/' \
  lib/package.toml
rm lib/src/lib/main.sndl lib/tests/lib.sndl
printf 'pub fn twice(n: Int): Int = n * 2\n' > lib/src/lib/lib.sndl
printf 'print("a")\n' > lib/src/lib/loose.sndl
expect "a statement in a package" 1 "a module holds no statement" check lib
rm lib/src/lib/loose.sndl

# its manifest
mkdir tools
cat > tools/use.sndl <<'F'
// use.sndl
import acme/lib

print("{lib.twice(args.size)}")
F
expect "a package it does not name" 1 "acme/lib" check tools/use.sndl
expect "add writes a line" 0 "path = \"../lib\"" \
  add acme/lib --path lib --file tools/use.sndl
same "the line" tools/use.sndl '// use.sndl
//: [dependencies]
//: "acme/lib" = { path = "../lib" }

import acme/lib

print("{lib.twice(args.size)}")'
expect "it runs with it" 0 "4" tools/use.sndl a b
gone "a folder needs no lockfile" tools/use.sndl.lock
expect "add changes the line" 0 "allow" \
  add acme/lib --allow Fs --file tools/use.sndl
same "the line changed" tools/use.sndl '// use.sndl
//: [dependencies]
//: "acme/lib" = { allow = ["Fs"], path = "../lib" }

import acme/lib

print("{lib.twice(args.size)}")'
printf '//: [publish]\nprint("a")\n' > pub.sndl
expect "a section it does not take" 1 "takes no [publish]" run pub.sndl
printf '//: [package]\n//: name = "tidy"\n//: version = "2.0.0"\n\nprint("t")\n' \
  > named.sndl
expect "its name" 0 "out/bin/tidy" build named.sndl
# a file with the line endings of Windows
cr=$(printf '\r')
sed "s/\$/$cr/" named.sndl > ends.sndl
expect "a manifest with carriage returns" 0 "t" run ends.sndl
expect "add in such a file" 0 "path = \"lib\"" \
  add acme/lib --path lib --file ends.sndl
if grep -qv "$cr\$" ends.sndl; then
  bad=1; echo "FAIL  each line still ends with one"
else echo "pass  each line still ends with one"; fi
expect "it runs after it" 0 "t" run ends.sndl
expect "check takes it" 0 "0 errors, 0 warnings" check ends.sndl
printf 'print("a")\n//: [package]\n' > late.sndl
expect "a manifest line below the code" 1 "above the first line" \
  check late.sndl
# a package.toml above it is not read
printf 'this is no TOML\n' > package.toml
expect "nothing above it is read" 0 "4" tools/use.sndl a b
rm package.toml

# an extended package, as the page of program files has it
mkdir some && touch some/a.md some/b.md some/c.txt
printf 'print("a")\n' > glob.sndl
expect "add an extended package" 0 "ext/glob = \"0." \
  add ext/glob --file glob.sndl 2> /dev/null
cat > some/find.sndl <<'F'
//: [dependencies]
//: "ext/glob" = { version = "0.1",
//:   allow = ["Fs"] }

import std/fs
import std/fs { Fs, path }
import ext/glob

let g = glob.glob(args.first orelse "**")
  orelse return 2

with Fs = fs.hostFs
let all = list(path("some")) orelse return 2
let found = all.filter(p =>
  g.matches(fs.name(p)))
print("{found.size} files")
F
expect "it finds files" 0 "2 files" some/find.sndl "*.md"
expect "a wrong pattern" 2 "" some/find.sndl ""

# a lockfile, only when something is pinned
cp -r lib "$D/repo" && git init -q "$D/repo"
git -C "$D/repo" add -A && git -C "$D/repo" commit -qm one
git -C "$D/repo" tag v0.1.0
printf 'import acme/lib\n\nprint("{lib.twice(3)}")\n' > git.sndl
expect "add from a repository" 0 "v0.1.0" \
  add acme/lib --git "file://$D/repo" --file git.sndl
if grep -q "acme/lib" git.sndl.lock; then echo "pass  the lockfile"
else bad=1; echo "FAIL  the lockfile"; fi
expect "it runs as pinned" 0 "6" run --locked git.sndl
rm git.sndl.lock
expect "--locked needs the lockfile" 1 "git.sndl.lock" run --locked git.sndl

# an archive: a path counts from the working folder, and
# in the line from the folder of the file
sed -i 's/^name .*/&\ndescription = "Twice"\nlicense = "MIT"/' \
  lib/package.toml
"$SNDL" pack lib > log 2>&1 || cat log
mkdir packs && cp lib/out/pack/*.sndlib packs/lib.sndlib
cp git.sndl tools/pack.sndl
sed -i '/^\/\/:/d' tools/pack.sndl
expect "add from an archive" 0 "../packs/lib.sndlib" \
  add acme/lib --url packs/lib.sndlib --file tools/pack.sndl
expect "it runs with the archive" 0 "6" run --locked tools/pack.sndl
sed -i 's/hash = "blake3:..../hash = "blake3:0000/' tools/pack.sndl.lock
expect "another hash names the lockfile" 1 "and pack.sndl.lock says" \
  run tools/pack.sndl
expect "and how to take the new one" 1 "--file tools/pack.sndl\`" \
  run tools/pack.sndl
expect "that takes it" 0 "blake3:" \
  add acme/lib --url packs/lib.sndlib --file tools/pack.sndl
expect "it runs again" 0 "6" run --locked tools/pack.sndl

# a package of it
expect "new --from" 0 "use.sndl, which stays" \
  new acme/use --from tools/use.sndl
same "its source" use/src/use.sndl '// use.sndl

import acme/lib

fn main(args: List<Str>) =
  print("{lib.twice(args.size)}")'
expect "it runs as before" 0 "4" run use -- a b
expect "new --from with a code" 0 "in count" new acme/count --from count.sndl
expect "it gives the code" 4 "A!" run count -- a b c d
expect "and none at its end" 0 "1 words" run count -- a
expect "its tests" 0 "1 passed" test count
expect "a name that is taken" 1 "there already" \
  new acme/count --from count.sndl

[ $bad = 0 ] && echo "check-program: all pass"
exit $bad
