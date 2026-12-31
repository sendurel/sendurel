#!/bin/bash
# cli/scripts/check-ext.sh
# The extended packages that come with the toolchain,
# on a toolchain made
# here with two of them:
# 1. A line with a version alone names an extended package,
#    and one extra may name another so.
# 2. With no line the import is refused; a name
#    the toolchain lacks, and a version it does
#    not have, are refused with what is there.
# 3. `sndl add ext/<name>` writes the line.
# 4. The program owes the extra's notice.
# 5. The program has the same bytes wherever the
#    toolchain is, and a lockfile that is there
#    gets the name and the version alone.
# 6. `import ext/<name> { * }` takes the names of
#    the extra's prelude.
# 7. An extra has the version of the workspace of
#    the toolchain's checkout. While that is a
#    pre-release, `sndl add` names it whole.
# SNDL=path names the tool (default
# out/p9/sndl). Run from the root.
S=$(realpath "${SNDL:-out/p9/sndl}")
R=$(pwd)
export SNDL_CONFIG=
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
export SNDL_CACHE_DIR=$tmp/cache
bad=0
expect() {
  if [ "$2" = "$3" ]; then echo "ok   $1"
  else echo "FAIL $1: expected '$2', got '$3'"; bad=1; fi
}
has() { # <what> <text> <file>
  if grep -qF -- "$2" "$3"; then echo "ok   $1"
  else echo "FAIL $1: no '$2' in:"; sed 's/^/     /' "$3"; bad=1; fi
}
toolchain() { # <folder>
  mkdir -p "$1/ext/greet/src/greet" "$1/ext/words/src/words"
  ln -s "$R/std" "$1/std"
  ln -s "$R/compiler/runtime" "$1/runtime"
  ln -s "$R/vendor" "$1/vendor"
  cat > "$1/ext/greet/package.toml" <<'P'
[package]
name    = "ext/greet"
version = "0.1.0"
kind    = "library"
exports = ["greet"]

[dependencies]
"ext/words" = "0.1"
P
  cat > "$1/ext/greet/src/greet/greet.sndl" <<'P'
// src/greet/greet.sndl
import ext/words

pub fn hello(name: Str): Str =
  "{words.greeting}, {name}"
P
  echo "Greetings by A. Writer" > "$1/ext/greet/NOTICE"
  cat > "$1/ext/words/package.toml" <<'P'
[package]
name    = "ext/words"
version = "0.1.0"
kind    = "library"
exports = ["words", "words.more"]

[preludes]
words = ["greeting"]
"words.more" = ["farewell"]
P
  cat > "$1/ext/words/src/words/words.sndl" <<'P'
// src/words/words.sndl
pub let greeting: Str = "Hello"
P
  mkdir -p "$1/ext/words/src/words/more"
  cat > "$1/ext/words/src/words/more/more.sndl" <<'P'
// src/words/more/more.sndl
pub let farewell: Str = "Bye"
P
}
toolchain "$tmp/one"
toolchain "$tmp/elsewhere/two"
export SNDL_HOME=$tmp/one

app() { # <folder> <dependency lines>
  mkdir -p "$1/src/app"
  printf '[package]\nname = "local/app"\nversion = "0.1.0"\nkind = "app"\n%s' \
    "$2" > "$1/package.toml"
  cat > "$1/src/app/main.sndl" <<'P'
// src/app/main.sndl
import ext/greet

fn main() =
  print(greet.hello("ext"))
P
}

# 1
app "$tmp/a" '
[dependencies]
"ext/greet" = "0.1"
'
cd "$tmp/a" || exit 1
"$S" build > "$tmp/log" 2>&1 || cat "$tmp/log"
expect "a line with a version names an extended package" "Hello, ext" \
  "$(out/bin/app 2>&1)"
expect "no lockfile is written for it" "no" \
  "$([ -e package.lock ] && echo yes || echo no)"

# 4
has "the program owes the extra's notice" "A. Writer" out/bin/app.notices.txt
has "under the extended package's name" "ext/greet 0.1.0" out/bin/app.notices.txt

# 5
cp out/bin/app "$tmp/first"
printf '# package.lock: written by sndl\nversion = 1\n' > package.lock
SNDL_HOME=$tmp/elsewhere/two "$S" build > "$tmp/log" 2>&1 || cat "$tmp/log"
expect "the same bytes from another toolchain folder" "same" \
  "$(cmp -s out/bin/app "$tmp/first" && echo same || echo differ)"
has "the lockfile names it" 'name = "ext/greet"' package.lock
has "with its version" 'version = "0.1.0"' package.lock
expect "and no place" "0" "$(grep -c 'path\|git' package.lock)"

# 2
app "$tmp/b" ''
cd "$tmp/b" || exit 1
"$S" build > "$tmp/log" 2>&1
expect "with no line the build fails" "no" \
  "$([ -e out/bin/app ] && echo yes || echo no)"
has "and says the package is not listed" "ext/greet" "$tmp/log"
app "$tmp/c" '
[dependencies]
"ext/gone" = "0.1"
'
cd "$tmp/c" || exit 1
"$S" build > "$tmp/log" 2>&1
has "a name the toolchain lacks" \
  'this toolchain has no package `ext/gone`; it has `ext/greet`, `ext/words`' \
  "$tmp/log"
app "$tmp/d" '
[dependencies]
"ext/greet" = "0.2"
'
cd "$tmp/d" || exit 1
"$S" build > "$tmp/log" 2>&1
has "a version it does not have" "the one found is 0.1.0" "$tmp/log"

# 3
app "$tmp/e" ''
cd "$tmp/e" || exit 1
"$S" add ext/greet > "$tmp/log" 2>&1
has "sndl add writes the line" '"ext/greet" = "0.1"' package.toml
"$S" build > "$tmp/log" 2>&1 || cat "$tmp/log"
expect "and the program builds" "Hello, ext" "$(out/bin/app 2>&1)"
"$S" add ext/gone > "$tmp/log" 2>&1
has "sndl add of a name it lacks" 'this toolchain has no package `ext/gone`' \
  "$tmp/log"
"$S" add ext/greet --allow Fs > "$tmp/log" 2>&1
has "sndl add --allow keeps the version" \
  '"ext/greet" = { allow = ["Fs"], version = "0.1" }' package.toml

# 6
app "$tmp/f" '
[dependencies]
"ext/words" = "0.1"
'
cd "$tmp/f" || exit 1
cat > src/app/main.sndl <<'P'
// src/app/main.sndl
import ext/words { * }
import ext/words.more { * }

fn main() =
  print("{greeting}, {farewell}")
P
"$S" build > "$tmp/log" 2>&1 || cat "$tmp/log"
expect "an import with a star takes the prelude of an extended package" "Hello, Bye" \
  "$(out/bin/app 2>&1)"

# 7
printf 'members = ["ext/*"]\n[package]\nversion = "0.2.0-dev+7"\n' \
  > "$tmp/one/workspace.toml"
sed -i 's/^version = .*/version = "workspace"/' "$tmp"/one/ext/*/package.toml
sed -i 's/"0\.1"/"0.2"/' "$tmp/one/ext/greet/package.toml"
app "$tmp/g" ''
cd "$tmp/g" || exit 1
"$S" add ext/greet > "$tmp/log" 2>&1
has "sndl add writes the two numbers of a pre-release" \
  '"ext/greet" = "0.2"' package.toml
"$S" build > "$tmp/log" 2>&1 || cat "$tmp/log"
expect "the program builds with it" "Hello, ext" "$(out/bin/app 2>&1)"
has "the notice has the workspace's version" "ext/greet 0.2.0-dev+7" \
  out/bin/app.notices.txt
line() { # <version> <what> <text>
  sed -i "s/^\"ext\/greet\" = .*/\"ext\/greet\" = \"$1\"/" package.toml
  "$S" check > "$tmp/log" 2>&1
  has "$2" "$3" "$tmp/log"
}
line 0.2.0-dev "a line may name the pre-release" "check: 0 errors"
line 0.2.0-rc.1 "a line for a later pre-release" "the one found is 0.2.0-dev+7"
line 0.2.1 "a line for a later release" "the one found is 0.2.0-dev+7"
line 0.1 "a line for an earlier one" "the one found is 0.2.0-dev+7"

[ $bad = 0 ] && echo "check-ext: all passed"
exit $bad
