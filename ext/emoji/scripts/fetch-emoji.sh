#!/bin/sh
# ext/emoji/scripts/fetch-emoji.sh <folder> [tag] [gemoji tag]
# Downloads the files that emoji_tables.py and
# check-emoji.sh read: Unicode's emoji-test.txt,
# from the Consortium's repository unicodetools, and
# the short codes of GitHub, from its repository
# gemoji. The version of Unicode is in the tag, and
# should be the one of std/text. The repository
# keeps the files of a version under `dev` until the
# next one starts, so its tag has them there.
set -e
D=${1:?usage: fetch-emoji.sh <folder> [tag] [gemoji tag]}
TAG=${2:-final-18.0-20260916}
CODES=${3:-v4.1.0}
RAW=https://raw.githubusercontent.com
mkdir -p "$D"
curl -sSf -o "$D/emoji-test.txt" \
  "$RAW/unicode-org/unicodetools/$TAG/unicodetools/data/emoji/dev/emoji-test.txt"
curl -sSf -o "$D/gemoji.json" "$RAW/github/gemoji/$CODES/db/emoji.json"
curl -sSf -o "$D/gemoji-LICENSE" "$RAW/github/gemoji/$CODES/LICENSE"
