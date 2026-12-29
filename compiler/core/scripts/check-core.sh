#!/bin/sh
# compiler/core/scripts/check-core.sh
# Lowers every unit of the corpus of
# compiler/check/scripts/check-outcomes.sh with
# the tool of sndl.core (out/p3/core) and prints
# the totals per group: units, lowered, with
# Unsupported, crashed; then the reasons of
# Unsupported counted by name; then compares the
# dump of each program of compiler/core/tests/cases
# with its pinned dump (the same name, `.core`).
# Run from the root, after
#   out/p9/sndl build -o out/p3/core \
#     compiler/core/tools/main.sndl
# as
#   ./compiler/core/scripts/check-core.sh
#     [--group g]... [--show n] [--pin] [--list]
# `--pin` writes the pinned dumps anew; `--list`
# names each unit with Unsupported, with the
# tool's exit code (1: the checker gave errors).
exec python3 compiler/core/scripts/check_core.py "$@"
