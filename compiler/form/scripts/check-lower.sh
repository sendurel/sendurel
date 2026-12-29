#!/bin/sh
# compiler/form/scripts/check-lower.sh
# Lowers every unit of the corpus of
# compiler/check/scripts/check-outcomes.sh to the
# form with the tool of sndl.form (out/p3/lower):
# for each module of the unit, writes its text,
# reads it back and compares the trees, and runs
# the checker of the form. Prints the totals per
# group: units, lowered, the same when read back,
# refused by the checker, with something not built,
# crashed; then the reasons of what is not built,
# counted; then compares the text of each program
# of compiler/form/tests/lower with its pinned text
# (the same name, `.sndft`). Run from the root, after
#   out/p9/sndl build -o out/p3/lower \
#     compiler/form/tools/main.sndl
# as
#   ./compiler/form/scripts/check-lower.sh
#     [--group g]... [--show n] [--pin] [--list]
# `--pin` writes the pinned texts anew; `--list`
# names each unit with something not built.
exec python3 compiler/form/scripts/check_lower.py "$@"
