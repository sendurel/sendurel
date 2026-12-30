#!/bin/sh
# tests/check-suite.sh [--part i/n] [--eval]
#   [--target t] [--accept] [--list] [group..]
# Runs every test block of std/*, of tests/ (not
# tests/foreign), of the packages
# under compiler/ and of cli/ with the sndl tool, and
# compares the outcomes with the kept ones,
# tests/outcomes/. Exits with 1 when a block passes
# no more, passes now and did not, is gone or is new.
#   --part i/n   the i-th of n parts of the targets,
#                for machines that share the work
#   --eval       the interpreter (EVAL, the tool of
#                compiler/eval) in place of native
#                code; it leaves out compiler/ and cli
#   --target t   builds for that system. Where
#                tests/outcomes/native.<t>.txt has a
#                target, its outcomes win
#   --accept     writes the outcomes as the kept ones;
#                with groups, only theirs
#   --list       prints the targets, runs nothing
# A group is a package of std/ or a folder of tests/,
# or compiler/, such as std/csv or tests/lang;
# std, tests and compiler name all of theirs.
#   SNDL=path    the tool (out/p9/sndl)
#   JOBS=n       targets at once (one per processor)
#   LIMIT=s      seconds a target may take (600)
#   SNDL_POISON=1  the tool and the tests keep what
#                they free and fill it, so a later use
#                of it stops the program
#   LOG=dir      keeps what each target printed
# Run from the root.
exec python3 tests/check_suite.py "$@"
