#!/bin/sh
# compiler/form/scripts/check-sndf.sh
# Tries the binary form (`.sndf`) on every unit
# of the corpus of
# compiler/core/scripts/check_core.py, with
# the tool of sndl.form (out/p3/form): each
# module's bytes read back to an equal tree, and
# its text read back gives the same bytes. With
# `--damage n` each module is damaged n times
# and read. Run from the root, after
#   sndl build -o out/p3/form \
#     compiler/form/tools/main.sndl
# as
#   ./compiler/form/scripts/check-sndf.sh
#     [--group g]... [--damage n] [--show n]
exec python3 compiler/form/scripts/check_sndf.py "$@"
