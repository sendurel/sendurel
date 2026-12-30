#!/bin/bash
# tools/ci/signoff.sh <base> [<head>]
# Fails when a commit of <head> (HEAD) that <base> does
# not have lacks a line
#   Signed-off-by: Name <address>
# at its end with the address of its author. A merge
# commit needs none. It names a commit by its hash
# alone, as the log of a CI job obeys some lines, and
# the texts are those of strangers. Run in the
# repository, with its history.
set -euo pipefail
base=${1:?usage: signoff.sh <base> [<head>]}
head=${2:-HEAD}
commits=$(git rev-list --reverse --no-merges "$base..$head" --)
n=0
bad=0
for c in $commits; do
  n=$((n + 1))
  author=$(git log -1 --no-mailmap --format=%ae "$c")
  signed=$(git log -1 --format='%(trailers:key=Signed-off-by,valueonly,unfold)' "$c" |
    sed -n 's/^.*<\([^<>]*\)>[[:space:]]*$/\1/p')
  if [ -z "$author" ] || ! grep -qixF -e "$author" <<< "$signed"; then
    echo "signoff: ${c:0:12} has no Signed-off-by of its author"
    bad=$((bad + 1))
  fi
done
echo "signoff: $n commits, $bad without the line"
[ "$bad" -eq 0 ] || {
  echo "CONTRIBUTING.md says what the line means. To add it to your commits:"
  echo "  git rebase --signoff main"
  echo "  git push --force-with-lease"
  exit 1
}
