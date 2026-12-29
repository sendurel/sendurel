#!/bin/sh
# compiler/syntax/scripts/check-docs.sh [--list]
# Reads every fenced block of docs/syntax-sheet.md and
# docs/spec/*.md with sndl.syntax (MAIN,
# out/p1/syntax), as `parse --fragment`: the top level
# of a fragment holds declarations or statements. A
# block fenced as ```grammar is left out. Any other
# that gives a message must have its class in
# docs-classes.txt beside this script:
#   not-sndl   the block is not Sendurel: a table, a
#              grammar, a shell line
#   elision    the block leaves a part out on purpose
# Any other such block fails the check, and so does a
# class of a block that is gone or gives no message.
# --list prints the blocks that have a class too. The
# last line has the totals. Run from the root, after
#   out/p9/sndl build -o out/p1/syntax \
#     compiler/syntax/tools/main.sndl
exec python3 compiler/syntax/scripts/check_docs.py "$@"
