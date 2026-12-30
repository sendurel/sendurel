#!/bin/sh
# ext/markdown/scripts/fetch.sh <folder>
# Downloads what the scripts beside this one read:
# WHATWG's list of entities, for entities.py, and
# the texts of CommonMark and of GitHub's Markdown,
# whose examples check-spec.sh runs. The two texts
# are under CC BY-SA 4.0, so they are read from here
# and not kept in this repository. A file with other
# bytes than the known ones is refused.
set -e
D=${1:?usage: fetch.sh <folder>}
RAW=https://raw.githubusercontent.com
mkdir -p "$D"
get() {
  curl -sSf -o "$D/$1" "$RAW/$2"
  echo "$3  $D/$1" | sha256sum -c - > /dev/null
}
get entities.json \
  whatwg/html-build/283a3531a61106d07d9a7d9fb3e6f3b9bfd33d70/entities/out/entities.json \
  d741d877ac77c4194c4ad526b5b4a19aef8dfe411ab840a466891cdbb9f362e6
get commonmark.txt \
  commonmark/commonmark-spec/0.31.2/spec.txt \
  257c41ad946f7a1414a499aca402a1aa8fdac3678532266611348c1cf54f4b80
get github.txt \
  github/cmark-gfm/0.29.0.gfm.13/test/spec.txt \
  7d8e5814befec287ac116786d81ff14e0adc9b13295b4494649e995408fd871c
get github-more.txt \
  github/cmark-gfm/0.29.0.gfm.13/test/extensions.txt \
  a2a45e98be9fca95f564f927265a0f63beea6cae5369d1cf4bde44caa51b2a3a
