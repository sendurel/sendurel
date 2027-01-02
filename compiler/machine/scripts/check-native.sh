#!/bin/sh
# compiler/machine/scripts/check-native.sh [name...]
# The programs of compiler/machine/tests/native.d/,
# built by the machine level (out/p6/machine
# build) and run: stdout against `.out`,
# stderr against `.err` (else empty, or anything
# with `// err: any`), the exit
# code against `// exit: N` (else 0), with
# `// args:` and `// env:`.
# A file `<name>.in` is the standard input of the
# program, which has none without it.
# `// mem: N` caps the memory of the run at N
# megabytes. A program with
# `// build: fails` must not build. Every
# program runs with SNDL_LIVE=1: when it ends
# normally, its stderr ends with
# `live objects: N`, which should be 0, or the
# number of `// live: N`. A program that ends
# with other live objects is listed and
# counted; with LIVE=strict it fails. The line
# is taken off before stderr is compared.
# A program with `// runner` is run
# with `main test`. A folder `<name>.pkg/` is a
# package, compared with its `expected.out`;
# with `expected.err` it must not build, and
# its first message names the same place.
# The `sndl` tool (MACHINE=out/p9/sndl) reads no
# SNDL_LIBC: a case with `// env: SNDL_LIBC=glibc`
# is built with `--target linux-x64-glibc`.
# POISON=1 runs each program, and not the compiler,
# with SNDL_POISON=1: it keeps the memory it frees
# and fills it, so a later use shows. Such a
# program gets 120 seconds.
# A case with `// x64: only` runs on Linux x64 alone.
# With TARGET=linux-arm64 the programs are built
# for that target, and RUNNER runs them, such as
# RUNNER="qemu-aarch64". For macos-arm64 that is
# RUNNER="qemu-aarch64 macho-run", built from
# macho-run.c beside this script.
# LIMIT=n gives each program n seconds in place of
# 20, for a slow RUNNER.
# KEEP=dir keeps each program built as
# dir/<name>, and PROGS=dir takes them from
# there and builds nothing, on a machine with
# no compiler: the cases that need one (a
# runner, a build that fails, a package) are
# left out.
# On macOS a case `// linux: only` is left out. On
# Windows (the bash of Git, with the sndl tool) so
# are these and `// unix: only`, the cases of
# windows.d/ run too, and windows.txt has what
# differs there on purpose.
# Each failure is listed with its first lines.
# Ends with the totals. Run from the root.
M=${MACHINE:-out/p6/machine}
RUNNER=${RUNNER:-}
# kept memory takes long to fill
if [ -n "${POISON:-}" ]; then
  poison=SNDL_POISON=1 LIMIT=${LIMIT:-120}
else
  poison='' LIMIT=${LIMIT:-20}
fi
export SNDL_RUNNER="$RUNNER"
X=compiler/machine/tests/native.d
sys=$(uname -s)
case "$sys" in
  MINGW* | MSYS*) win=1 exe=.exe ;;
  *) win="" exe="" ;;
esac
# `timeout` is of GNU, which macOS has not got
limited() {
  if command -v timeout > /dev/null; then timeout "$@"
  else perl -e 'alarm shift; exec @ARGV' "$@"; fi
}
# a line of windows.txt: its value, or ""
override() {
  [ -n "$win" ] || return 0
  # windows.txt is written for a machine with no
  # `sh`, and the bash of Git brings one
  [ "$1 $2" != "hostfs stdout" ] || return 0
  sed -n "s#^$1 $2 \(.*\)\$#\1#p" $X/windows.txt | head -1
}
# a program of Windows ends its lines with both
plain() {
  [ -z "$win" ] || { tr -d '\r' < "$1" > "$1.lf" && mv "$1.lf" "$1"; }
}
if [ -n "$win" ]; then
  # a folder by a name that Windows takes too
  mkdir -p out
  tmp=$(mktemp -d out/native.XXXXXX)
else
  tmp=$(mktemp -d)
fi
total=0; passed=0; failed=0; nobuild=0; leaky=0
only="$*"
# a name that is no case would run nothing
for w in $only; do
  [ -f "$X/$w.sndl" ] || [ -d "$X/$w" ] ||
    { [ -n "$win" ] && [ -f "$X/windows.d/$w.sndl" ]; } || {
      echo "$w: no such case"
      failed=$((failed + 1))
    }
done
pick() {
  [ -z "$only" ] && return 0
  for w in $only; do [ "$w" = "$1" ] && return 0; done
  return 1
}
# shellcheck disable=SC2086
for f in $X/*.sndl ${win:+$X/windows.d/*.sndl}; do
  name=$(basename "$f" .sndl)
  pick "$name" || continue
  case "${TARGET:-$sys}" in
    macos* | Darwin) grep -q '^// linux: only$' "$f" && continue ;;
    windows* | MINGW* | MSYS*)
      grep -qE '^// (linux|unix): only$' "$f" && continue ;;
  esac
  # what only this back end has, as the turns of 10 ms
  case "${TARGET:-$sys-$(uname -m)}" in
    linux-x64* | Linux-x86_64) ;;
    *) grep -q '^// x64: only$' "$f" && continue ;;
  esac
  if [ -n "$PROGS" ]; then
    [ -x "$PROGS/$name" ] || continue
  fi
  total=$((total + 1))
  base="${f%.sndl}"
  expout="$base.out"
  code=$(sed -n 's#^// exit: \([0-9]*\)$#\1#p' "$f" | head -1)
  args=$(sed -n 's#^// args: \(.*\)$#\1#p' "$f" | head -1)
  fails=$(grep -c '^// build: fails$' "$f")
  envs=$(sed -n 's#^// env: \(.*\)$#\1#p' "$f" | head -1)
  runner=$(grep -c '^// runner$' "$f")
  live=$(sed -n 's#^// live: \([0-9]*\)$#\1#p' "$f" | head -1)
  [ -z "$live" ] && live=0
  mem=$(sed -n 's#^// mem: \([0-9]*\)$#\1#p' "$f" | head -1)
  [ -z "$mem" ] && mem=unlimited || mem=$((mem * 1024))
  # qemu keeps a large space of its own
  [ -n "$RUNNER" ] && mem=unlimited
  # macOS caps no address space
  [ "$sys" = Darwin ] && mem=unlimited
  [ -n "$win" ] && mem=unlimited
  topts="${TARGET:+--target $TARGET}"
  case "$(basename "$M")" in
    sndl*) case "$envs" in
      *SNDL_LIBC=glibc*)
        # only Linux has a choice of C library, and a
        # build for no target takes this machine's
        case "$(uname -m)" in
          aarch64) host=linux-arm64 ;;
          *) host=linux-x64 ;;
        esac
        [ "$sys" = Linux ] || host=""
        case "${TARGET:-$host}" in
          linux*) topts="--target ${TARGET:-$host}-glibc" ;;
        esac ;;
    esac ;;
  esac
  [ -z "$code" ] && code=0
  wcode=$(override "$name" exit)
  [ -z "$wcode" ] || code=$wcode
  # the shell gives 8 bits of an exit code there
  [ -z "$win" ] || code=$((code % 256))
  beside=$(sed -n 's#^// beside: \(.*\)$#\1#p' "$f" | head -1)
  [ -z "$win" ] || [ -z "$beside" ] ||
    printf '@echo planted\r\n' > "$tmp/$beside"
  ok=1
  if [ "$runner" -gt 0 ]; then
    # shellcheck disable=SC2086
    env SNDL_LIVE=1 $poison $envs $M test $topts "$f" > "$tmp/out" \
      2> "$tmp/err0"
    got=$?
  elif [ "$fails" -gt 0 ]; then
    env $envs $M build $topts -o "$tmp/prog$exe" "$f" > "$tmp/out" 2> "$tmp/err0"
    got=$?
    code=1
    : > "$tmp/out"
  else
    if [ -n "$PROGS" ]; then cp "$PROGS/$name" "$tmp/prog$exe"
    elif ! env $envs $M build $topts -o "$tmp/prog$exe" "$f" > "$tmp/bout" 2> "$tmp/berr"; then
      echo "$name: does not build"
      head -5 "$tmp/berr" | sed 's/^/    /'
      failed=$((failed + 1)); nobuild=$((nobuild + 1))
      continue
    fi
    [ -n "$KEEP" ] && mkdir -p "$KEEP" && cp "$tmp/prog$exe" "$KEEP/$name"
    input=/dev/null
    [ -f "$base.in" ] && input="$base.in"
    # shellcheck disable=SC2086
    (ulimit -v $mem
      # shellcheck disable=SC2163
      export SNDL_LIVE=1 $poison $envs
      limited $LIMIT $RUNNER "$tmp/prog$exe" $args) \
      < "$input" > "$tmp/out" 2> "$tmp/err0"
    got=$?
  fi
  plain "$tmp/out"
  plain "$tmp/err0"
  grep -v '^live objects: ' "$tmp/err0" > "$tmp/err"
  # the program's own count: the first line
  # (`test` adds the machine's own after it)
  seen=$(sed -n 's#^live objects: \([0-9]*\)$#\1#p' "$tmp/err0" | head -1)
  if [ "$fails" = 0 ] && { [ "$got" = 0 ] || [ "$runner" -gt 0 ]; } \
    && [ "$seen" != "$live" ]
  then
    echo "$name: ${seen:-no} live objects at the end, not $live"
    leaky=$((leaky + 1))
    [ "$LIVE" = strict ] && ok=0
  fi
  if [ "$got" != "$code" ]; then
    echo "$name: exit $got, not $code"
    ok=0
  fi
  wout=$(override "$name" stdout)
  [ -z "$wout" ] || expout="$X/$wout"
  if [ -f "$expout" ]; then
    if ! cmp -s "$tmp/out" "$expout"; then
      echo "$name: stdout differs"
      diff "$expout" "$tmp/out" | head -6 | sed 's/^/    /'
      ok=0
    fi
  elif [ -s "$tmp/out" ]; then
    echo "$name: stdout not empty"
    ok=0
  fi
  experr="$base.err"
  werr=$(override "$name" stderr)
  case "$werr" in
    "") ;;
    none) experr="" ;;
    *) experr="$X/$werr" ;;
  esac
  if [ -n "$experr" ] && [ -f "$experr" ]; then
    # how many calls fit in the stack's cap moves
    # with the system and the size of its pages
    if [ -n "$TARGET" ] || [ "$sys" != Linux ] || [ "$(uname -m)" != x86_64 ]
    then
      calls='s/and [0-9]* more calls/and N more calls/'
      sed "$calls" "$tmp/err" > "$tmp/xgot"
      mv "$tmp/xgot" "$tmp/err"
      sed "$calls" "$experr" > "$tmp/xerr"
      experr="$tmp/xerr"
    fi
    if ! cmp -s "$tmp/err" "$experr"; then
      echo "$name: stderr differs"
      diff "$experr" "$tmp/err" | head -6 | sed 's/^/    /'
      ok=0
    fi
  elif grep -q '^// err: any$' "$f"; then
    # the error output is not the same in every
    # run, as the trace of a bug that either of two
    # threads may get (check-threads.py)
    :
  elif [ -s "$tmp/err" ]; then
    echo "$name: stderr not empty"
    head -3 "$tmp/err" | sed 's/^/    /'
    ok=0
  fi
  if [ $ok = 1 ]; then passed=$((passed + 1))
  else
    failed=$((failed + 1))
    [ -s "$tmp/berr" ] && head -3 "$tmp/berr" | sed 's/^/    build: /'
  fi
  : > "$tmp/berr"
done
for d in $X/*.pkg; do
  [ -n "$PROGS" ] && break
  name=$(basename "$d")
  pick "$name" || continue
  total=$((total + 1))
  if [ -f "$d/expected.err" ]; then
    # must not build; the first message names
    # the same place as the expected one
    want=$(head -1 "$d/expected.err" | cut -d' ' -f1)
    if ! $M build ${TARGET:+--target $TARGET} -o "$tmp/prog$exe" "$d" > /dev/null 2> "$tmp/berr" \
      && grep -qF "$want" "$tmp/berr"
    then passed=$((passed + 1))
    else
      echo "$name: builds, or its message is not at $want"
      head -3 "$tmp/berr" | sed 's/^/    /'
      failed=$((failed + 1))
    fi
    continue
  fi
  if $M build ${TARGET:+--target $TARGET} -o "$tmp/prog$exe" "$d" > /dev/null 2> "$tmp/berr" \
    && limited $LIMIT env $poison $RUNNER "$tmp/prog$exe" > "$tmp/out" 2> "$tmp/err" \
    && plain "$tmp/out" && plain "$tmp/err" \
    && cmp -s "$tmp/out" "$d/expected.out" && [ ! -s "$tmp/err" ]
  then passed=$((passed + 1))
  else
    echo "$name: does not build, fails, or its output differs"
    head -3 "$tmp/berr" "$tmp/err" 2>/dev/null | sed 's/^/    /'
    failed=$((failed + 1))
  fi
done
rm -rf "$tmp"
echo "native: $total programs, $passed as expected, $failed not" \
  "($nobuild do not build); $leaky end with other live objects"
[ $failed = 0 ]
