#!/bin/sh
# compiler/eval/scripts/check-secret.sh
# Whether the tool wipes the bytes of a secret
# before it frees them. A hook on `free`
# (secret/hook.c, built with cc) reports each
# freed block that holds the marker the programs
# build. The programs under secret/ that keep
# the marker in a `Secret` must give no report;
# plain.sndl, which keeps it in plain bytes, must
# give one, to show the hook sees it. Linux only.
# Run from the root of the repository, after
# building the tool of sndl.eval as out/p3/eval-glibc
# with `--target linux-x64-glibc`: a static program
# on musl loads no hook. MAIN=<tool> names another.
# It runs with SNDL_MALLOC, as blocks of the
# runtime's own region never reach `free`.
M=${MAIN:-out/p3/eval-glibc}
S=compiler/eval/scripts/secret
H=${TMPDIR:-/tmp}/eval-hook.$$.so
cc -shared -fPIC -o "$H" "$S/hook.c" -ldl || exit 1
n=0; bad=0
for f in "$S"/*.sndl; do
  n=$((n + 1))
  hits=$(SNDL_MALLOC=1 LD_PRELOAD="$H" timeout 60 "$M" run "$f" 2>&1 \
    | grep -c '^hook:')
  case "$f" in
    */plain.sndl) want=some ;;
    *) want=none ;;
  esac
  if [ "$want" = none ] && [ "$hits" -ne 0 ]; then
    bad=$((bad + 1)); echo "NOT WIPED $f"
  elif [ "$want" = some ] && [ "$hits" -eq 0 ]; then
    bad=$((bad + 1)); echo "THE HOOK SAW NOTHING $f"
  fi
done
rm -f "$H"
echo "secret: $n programs, $((n - bad)) as expected, $bad not"
[ $bad -eq 0 ]
