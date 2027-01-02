#!/bin/sh
# cli/scripts/check-lsp.sh
# `sndl lsp` with a recorded session of an editor on
# the package cli/data/lsp/shop: open, an edit with a
# mistake, its repair, a message with two places,
# hover, go to a definition, completion in unfinished
# lines, the hints, formatting. What the server
# answers is compared with cli/data/lsp/session.txt.
# A second session, spelled.jsonl, is of an editor
# that spells its addresses in its own way.
# Then one session each on a file of std/json and of
# compiler/check, whose times are printed and not
# compared. SNDL is the tool. Run from the root.
#
#   check-lsp.sh           compare
#   check-lsp.sh --accept  keep what the server answers
SNDL=$(realpath "${SNDL:-out/p9/fp/gen2}")
export SNDL_HOME=$(pwd)
D=$(mktemp -d)
export SNDL_CACHE_DIR=$D/cache
HERE=cli/data/lsp
bad=0
cp -r $HERE/shop $D/shop
python3 cli/scripts/lsp-session.py "$SNDL" $HERE/session.jsonl $D/shop \
  > $D/session.txt 2>&1
if [ "$1" = "--accept" ]; then
  cp $D/session.txt $HERE/session.txt
  echo "kept  $HERE/session.txt"
elif cmp -s $D/session.txt $HERE/session.txt; then
  echo "pass  the session on shop"
else
  bad=1
  echo "FAIL  the session on shop"
  diff $HERE/session.txt $D/session.txt | head -40
fi
# the same session again, on the cache the first filled
python3 cli/scripts/lsp-session.py "$SNDL" $HERE/session.jsonl $D/shop \
  > $D/again.txt 2>&1
if cmp -s $D/session.txt $D/again.txt; then
  echo "pass  the session again, on a filled cache"
else
  bad=1
  echo "FAIL  the session again, on a filled cache"
  diff $D/session.txt $D/again.txt | head -40
fi
# a server that writes nothing beside the cache
if [ -z "$(cd $D/shop && find . -newer $D/session.txt -type f)" ] \
    && [ "$(cd $D/shop && find . -type f | wc -l)" = 3 ]; then
  echo "pass  the package has the files it had"
else
  bad=1
  echo "FAIL  the package has the files it had"
  (cd $D/shop && find . -type f)
fi
# an editor that spells its addresses in its own way
python3 cli/scripts/lsp-session.py "$SNDL" $HERE/spelled.jsonl $D/shop \
  > $D/spelled.txt 2>&1
if [ "$1" = "--accept" ]; then
  cp $D/spelled.txt $HERE/spelled.txt
  echo "kept  $HERE/spelled.txt"
elif cmp -s $D/spelled.txt $HERE/spelled.txt; then
  echo "pass  addresses in the spelling of the editor"
else
  bad=1
  echo "FAIL  addresses in the spelling of the editor"
  diff $HERE/spelled.txt $D/spelled.txt | head -40
fi
# a word after `lsp` is refused
"$SNDL" lsp here > $D/word.txt 2>&1 < /dev/null
if [ $? = 2 ] && grep -q 'it takes no input' $D/word.txt; then
  echo "pass  a word after lsp is refused"
else
  bad=1
  echo "FAIL  a word after lsp is refused"
  cat $D/word.txt
fi
# the input ends with no `exit`: the server ends with 1
"$SNDL" lsp > /dev/null 2>&1 < /dev/null
if [ $? = 1 ]; then echo "pass  an input that ends early ends the server"
else bad=1; echo "FAIL  an input that ends early ends the server"; fi
for s in in-std:std/json in-check:compiler/check; do
  python3 cli/scripts/lsp-session.py "$SNDL" $HERE/${s%%:*}.jsonl ${s#*:} \
    --times > $D/times.txt 2>&1
  if tail -1 $D/times.txt | grep -q 'ended with 0' \
      && ! grep -q '^false$' $D/times.txt; then
    echo "pass  a session on ${s#*:}"
  else
    bad=1
    echo "FAIL  a session on ${s#*:}"
  fi
  grep -A1 '^== ' $D/times.txt | grep -v '^--$' | paste - - \
    | sed 's/^== /        /; s/\t[{ ]*/  /'
done
rm -rf $D
exit $bad
