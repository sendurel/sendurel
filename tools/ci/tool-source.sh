#!/bin/bash
# tools/ci/tool-source.sh
# Prints one hash of all the tool is built from: the
# kept compiler's name, the scripts that build it,
# and the source of the compiler, the tool, the
# standard library and vendor/, but pages and tests.
# Two trees with one hash build the same tool, so the
# cache of CI keeps a tool under it. A file that is
# missing here makes a pull request test with an
# older tool; the run before a merge builds its own.
# Run from the root.
set -euo pipefail
git ls-files -s -- compiler cli std vendor workspace.toml \
    dist/release/KEPT tools/ci/kept.sh tools/ci/tool.sh tools/ci/host.py |
  grep -vE '\.md$|/(tests|docs)/' |
  git hash-object --stdin
