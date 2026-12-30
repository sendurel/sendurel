#!/bin/sh
# cli/scripts/check-shared-cache.sh [builds] [rounds]
# Several builds beside each other into one empty
# cache: each of [builds] copies of a first package
# (default 6) is built at once, [rounds] times
# (default 3), each round into a new cache. Every
# build must end with 0, and its program must say
# Hello. The copies have the same modules, so the
# builds write the same objects under the same
# names at the same time.
#   SNDL=path   the tool (out/p9/sndl)
# Run from the root.
N=${1:-6}
R=${2:-3}
S=${SNDL:-out/p9/sndl}
case "$S" in /* | ?:*) ;; *) S=$(pwd)/$S ;; esac
export SNDL_HOME=${SNDL_HOME:-$(pwd)} SNDL_CONFIG=""
tmp=$(mktemp -d)
bad=0
i=1
while [ $i -le "$N" ]; do
  (cd "$tmp" && mkdir p$i && cd p$i &&
    "$S" new acme/hello > /dev/null 2>&1) ||
    { echo "check-shared-cache: no package"; exit 1; }
  i=$((i + 1))
done
r=1
while [ $r -le "$R" ]; do
  SNDL_CACHE_DIR=$tmp/cache$r
  export SNDL_CACHE_DIR
  i=1
  while [ $i -le "$N" ]; do
    (cd "$tmp/p$i/hello" && rm -rf out &&
      "$S" build > build.log 2>&1; echo $? > code) &
    i=$((i + 1))
  done
  wait
  i=1
  while [ $i -le "$N" ]; do
    d=$tmp/p$i/hello
    # shellcheck disable=SC2211  # hello or hello.exe
    if [ "$(cat "$d/code")" != 0 ]; then
      echo "round $r, build $i: exit $(cat "$d/code")"
      head -3 "$d/build.log" | sed 's/^/    /'
      bad=$((bad + 1))
    elif [ "$("$d"/out/bin/hello* 2> /dev/null | tr -d '\r')" != Hello ]
    then
      echo "round $r, build $i: the program does not say Hello"
      bad=$((bad + 1))
    fi
    i=$((i + 1))
  done
  r=$((r + 1))
done
rm -rf "$tmp"
echo "check-shared-cache: $N builds at once, $R rounds, $bad failed"
[ $bad = 0 ]
