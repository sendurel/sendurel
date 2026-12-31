#!/bin/sh
# compiler/passes/scripts/check-left.sh
# What the passes leave of the programs under
# tests/left/: for each line `// left: <unit> <n>
# <pattern>`, the unit's text after every pass has
# n lines that match the extended regular
# expression. Run from the root, after
#   out/p9/sndl build -o out/p7/passes \
#     compiler/passes/tools/main.sndl
T=${PASSES:-out/p7/passes}
total=0
bad=0
for f in compiler/passes/tests/left/*.sndl; do
  while read -r _ _ unit want pattern; do
    total=$((total + 1))
    if ! text=$("$T" counts --passes --no-pos --fn "$unit" "$f" 2> /dev/null); then
      echo "$f: $unit: the passes leave a finding"
      bad=$((bad + 1))
      continue
    fi
    # the first lines of the text name the module
    body=$(printf '%s\n' "$text" | grep -vE '^(sym |module |sndl |counts: )')
    got=$(printf '%s\n' "$body" | grep -cE -- "$pattern")
    if ! printf '%s\n' "$body" | grep -qE '^(fn|global) '; then
      echo "$f: no unit $unit"
      bad=$((bad + 1))
    elif [ "$got" != "$want" ]; then
      echo "$f: $unit: $got lines match '$pattern', not $want"
      printf '%s\n' "$body" | sed 's/^/    /'
      bad=$((bad + 1))
    fi
  done <<LINES
$(grep '^// left: ' "$f")
LINES
done
echo "left: $total counts, $((total - bad)) as written, $bad not"
[ $total -gt 0 ] && [ $bad -eq 0 ]
