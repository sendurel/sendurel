#!/bin/sh
# compiler/syntax/scripts/check-tolerant.sh [n] [seed]
# Reads n broken copies of the files of the corpus
# (default 2000) and checks that sndl.syntax does
# not crash and prints each copy back. Run from the
# root of the repository, after building
# out/p1/syntax. The last line has the totals.
exec python3 compiler/syntax/scripts/tolerant.py "${1:-2000}" "${2:-1}"
