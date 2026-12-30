#!/bin/bash
# tools/ci/changes.sh [--self-test]
# Reads the names of the changed files, one a line,
# and prints what the change can reach:
#   docs   pages only: docs/, the docs/ of a package,
#          a README.md, a .md file of the root,
#          tests/list.md
#   ext    extended packages only, with or without
#          pages
#   full   anything else, or no name at all
# A page under data/, tests/, resources/ or vendor/
# is a file that a test or a build reads, so it is
# not a page here. The workflow runs the script of
# the base of a pull request, not the one the pull
# request brings.
set -euo pipefail

# kind <file>: docs, ext or full
kind() {
  case "/$1" in
    /tests/list.md | /tests/README.md) echo docs; return ;;
    */data/* | */tests/* | */resources/* | /vendor/*) ;;
    /docs/* | /std/*/docs/* | /ext/*/docs/*) echo docs; return ;;
    */README.md) echo docs; return ;;
    /*/*) ;;
    /*.md) echo docs; return ;;
  esac
  case "$1" in
    ext/*) echo ext ;;
    *) echo full ;;
  esac
}

# reach: the widest kind of the names on its input
reach() {
  local all="" k f
  while IFS= read -r f; do
    [ -n "$f" ] || continue
    k=$(kind "$f")
    case "$k:$all" in
      full:*) all=full ;;
      ext:full) ;;
      ext:*) all=ext ;;
      docs:) all=docs ;;
    esac
  done
  echo "${all:-full}"
}

if [ "${1:-}" = --self-test ]; then
  bad=0
  expect() {
    got=$(printf '%s\n' "${@:2}" | reach)
    if [ "$got" = "$1" ]; then echo "ok   $1: ${*:2}"
    else bad=1; echo "FAIL expected $1, got $got: ${*:2}"; fi
  }
  expect docs README.md docs/overview.md docs/related-work.md
  expect docs std/log/README.md std/log/docs/files.md
  expect docs ext/glob/README.md tools/ci/README.md
  expect docs CONTRIBUTING.md tests/list.md tests/README.md
  expect docs docs/images/logo.svg
  expect ext ext/glob/src/glob/glob.sndl
  expect ext ext/glob/README.md ext/glob/package.toml
  expect ext ext/markdown/data/spec.md docs/libraries.md
  expect ext ext/glob/tests/page.sndl
  expect full std/log/src/log/log.sndl
  expect full ext/glob/src/glob/glob.sndl cli/package.toml
  expect full docs/overview.md .github/workflows/ci.yml
  expect full tools/ci/changes.sh
  expect full LICENSE
  expect full THIRD-PARTY-NOTICES
  expect full std/markdown/tests/data/a.md
  expect full compiler/check/data/docs/README.md
  expect full tests/lang/data/samples/README.md
  expect full vendor/README.md
  expect full workspace.toml
  expect full ""
  exit $bad
fi
reach
