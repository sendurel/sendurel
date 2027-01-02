#!/bin/sh
# compiler/check/scripts/check-outcomes.sh
#   [--group g]... [--part i/n] [--show n]
#   [--accept]
# Runs `sndl check` (SNDL, out/p9/sndl) on every
# unit of the corpus and compares the messages of
# each, whole, with the kept ones:
# compiler/check/tests/outcomes/messages.txt. A unit
# that is not in the file gives no message. The
# groups: std, std-tests, cases, tests, reject,
# compiler and cli. --part takes the i-th of n parts
# of the units.
#
# It also checks the `// expect:` lines, which say
# what must come whatever is kept:
# - in compiler/check/tests/cases.d,
#   `// expect: [X07] text` is met by one message of
#   that rule that holds the text, at the line of the
#   comment, or at the line below when the comment
#   stands alone (in decls/, at any line). No other
#   message may come;
# - in tests/reject/data and compiler/check/tests/reject.d, a
#   message holds the text, and the check fails.
#   Each line marked `// error` gets a message, so
#   that no mistake of a program is let through
#   unseen; a mark in a comment of its own is about
#   the next line of code. A
#   program with `// build: fails` is built, since its
#   mistake is found at compile time. It is built for
#   Linux x64, whose messages are kept, and on any
#   other machine for that one as well.
#
# --accept writes the messages as the kept ones. An
# `// expect:` line that is not met still fails.
# Exits with 1 on any difference. Run from the root.
exec python3 compiler/check/scripts/check_outcomes.py "$@"
