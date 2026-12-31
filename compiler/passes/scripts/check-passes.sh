#!/bin/bash
# compiler/passes/scripts/check-passes.sh [--all]
# Runs every pass with the policy of the
# form alone (`main counts --each`) over the
# programs of tests/ (not the refused ones) and of
# compiler/machine/tests/native.d, and runs the
# checker of the form and the rule of the counts
# on the result and after each pass. Prints each program with a
# finding or a crash, then the totals. With
# `--all` the modules of std/ that a program
# uses are checked too. A program marked
# `// windows: only` does not pass the checker
# for this system, and is left out, as is one with
# `// build: fails`. A package, a folder with a
# `package.toml` and a `src/`, is one program. Run
# from the root, after
#   out/p9/sndl build -o out/p7/passes \
#     compiler/passes/tools/main.sndl
T=${PASSES:-out/p7/passes}
ALL=""
[ "$1" = "--all" ] && ALL="--all"
tmp=$(mktemp -d)
packages=$(find tests compiler/machine/tests/native.d -name package.toml \
  -not -path '*/reject/*' -not -path 'tests/foreign/*' | sort | while read p; do
    [ -d "${p%/*}/src" ] && echo "${p%/*}"
  done)
# a `*.test.sndl` is a file of the module it lies
# beside, and does not compile alone
find tests compiler/machine/tests/native.d -name '*.sndl' \
  -not -path '*/reject/*' -not -path 'tests/support/*' -not -name '*.test.sndl' \
  | sort | while read f; do
    for p in $packages; do
      case "$f" in "$p/src/"*) continue 2 ;; esac
    done
    grep -qE '^// (windows: only|build: fails)$' "$f" || echo "$f"
  done > "$tmp/list"
for p in $packages; do
  grep -rqE '^// (windows: only|build: fails)$' "$p/src" || echo "$p"
done >> "$tmp/list"
one() {
  out=$("$T" counts --each --quiet $ALL "$1" 2>&1)
  rc=$?
  last=$(printf '%s\n' "$out" | tail -1)
  case "$last" in
    "counts: "*", 0 findings of the counts, 0 findings of the form")
      echo "clean $1" ;;
    "counts: "*) echo "found $1"; printf '%s\n' "$out" | grep -v '^counts:' \
      | sed 's/^/    /' ;;
    *) echo "crashed $1 ($rc)"; printf '%s\n' "$out" | tail -3 \
      | sed 's/^/    /' ;;
  esac
}
export T ALL
export -f one
# a file for each program, as the lines of two
# programs may not mix
mkdir "$tmp/parts"
export parts="$tmp/parts"
nl -nrz "$tmp/list" | xargs -P "${JOBS:-4}" -L 1 \
  bash -c 'one "$2" > "$parts/$1"' bash
cat "$tmp"/parts/* > "$tmp/out"
# After a `return` the lowering still makes the unit
# of a lambda, and the passes drop the line that
# makes it. The unit stays, and nothing runs it. A
# finding of this kind only is told, and is no failure.
gap='form: shape: .*: no line makes the unit #[0-9]*$'
awk -v gap="$gap" '
  function say() {
    if (n == 0) return
    if (n > 1 && other == 0) sub(/^found /, "unmade ", line[1])
    for (i = 1; i <= n; i++) print line[i]
  }
  /^(clean|found|crashed) / { say(); n = 0; other = 0 }
  { line[++n] = $0
    if (n > 1 && $0 !~ gap || $0 ~ /^crashed /) other = 1 }
  END { say() }' "$tmp/out" > "$tmp/told"
mv "$tmp/told" "$tmp/out"
grep -v '^clean ' "$tmp/out"
n=$(grep -c '' "$tmp/list")
c=$(grep -c '^clean ' "$tmp/out")
fo=$(grep -c '^found ' "$tmp/out")
un=$(grep -c '^unmade ' "$tmp/out")
cr=$(grep -c '^crashed ' "$tmp/out")
echo "passes: $n programs, $c clean, $fo with findings, $cr crashed," \
  "$un with a unit no line makes"
rm -rf "$tmp"
[ "$fo" -eq 0 ] && [ "$cr" -eq 0 ]
