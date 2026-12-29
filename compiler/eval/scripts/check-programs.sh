#!/bin/sh
# compiler/eval/scripts/check-programs.sh
# Runs the test blocks of each program under
# scripts/programs/ with the tool; every block
# must pass. Then programs of the native tests
# (compiler/machine/tests/native.d/), such as those
# of `quit`: their output, errors and exit code
# are the same here.
# Prints one line of totals. Run from the root of
# the repository, after building out/p3/eval.
M=${MAIN:-out/p3/eval}
n=0; bad=0
for f in compiler/eval/scripts/programs/*.sndl; do
  n=$((n + 1))
  out=$(timeout 120 "$M" test "$f" 2>&1)
  last=$(printf '%s\n' "$out" | tail -1)
  case "$last" in
    *" 0 failed, 0 not built, "*) ;;
    *) bad=$((bad + 1)); printf '%s\n%s\n' "== $f" "$out" ;;
  esac
done
N=compiler/machine/tests/native.d
tmp=$(mktemp -d)
for f in $N/quit_*.sndl $N/cancel_lands_once.sndl \
    $N/provider_value.sndl $N/reserve.sndl $N/console_log.sndl; do
  n=$((n + 1))
  code=$(sed -n 's#^// exit: \([0-9]*\)$#\1#p' "$f")
  timeout 120 "$M" run "$f" > "$tmp/out" 2> "$tmp/err"
  got=$?
  want=/dev/null
  [ -f "${f%.sndl}.err" ] && want="${f%.sndl}.err"
  if [ "$got" != "${code:-0}" ] \
    || ! cmp -s "$tmp/out" "${f%.sndl}.out" \
    || ! cmp -s "$tmp/err" "$want"; then
    bad=$((bad + 1)); printf '%s: exit %s\n' "== $f" "$got"
    cat "$tmp/out" "$tmp/err"
  fi
done
rm -r "$tmp"
echo "programs: $n files, $((n - bad)) pass, $bad do not"
[ $bad -eq 0 ]
