#!/bin/sh
# ext/sqlite3/scripts/check-refused.sh
# Builds a program whose `sql"..."` literals the
# check of the template must refuse, and looks for
# the three messages. The check runs at compile
# time, so the C library is not needed.
# SNDL names the tool (out/ci/sndl).
set -eu
root=$(cd "$(dirname "$0")/../../.." && pwd)
SNDL=${SNDL:-$root/out/ci/sndl}
SNDL_HOME=${SNDL_HOME:-$root}
export SNDL_HOME
dir=$(mktemp -d)
trap 'rm -rf "$dir"' EXIT
mkdir "$dir/src"
cat > "$dir/package.toml" <<END
[package]
name    = "try/refused"
version = "0.1.0"
kind    = "app"

[dependencies]
"ext/sqlite3" = { path = "$root/ext/sqlite3", grant = [
  "native", "unsafe"], allow = ["Async"] }
END
cat > "$dir/src/main.sndl" <<'END'
// src/main.sndl
import ext/sqlite3 { * }

fn main() =
  let name = "ann"
  let a = sql"select * from t where name = '{name}'"
  let b = sql"select * from t where id = ?"
  let c = sql"select 1; drop table t"
  print(a.text + b.text + c.text)
END
if "$SNDL" build "$dir" > "$dir/out.txt" 2>&1; then
  echo "check-refused: the program was built" >&2
  exit 1
fi
bad=0
want() {
  if ! grep -qF "$1" "$dir/out.txt"; then
    echo "check-refused: no message: $1" >&2
    bad=1
  fi
}
want 'main.sndl:6:14: `sql` refuses this template: a value stands inside quotes'
want 'main.sndl:7:14: `sql` refuses this template: a `?` stands in the text'
want 'main.sndl:8:14: `sql` refuses this template: there is more than one statement'
want 'compile time gives 3 messages'
if [ "$bad" = 1 ]; then
  cat "$dir/out.txt" >&2
  exit 1
fi
echo "check-refused: 3 templates refused"
