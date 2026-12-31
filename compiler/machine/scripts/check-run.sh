#!/bin/sh
# compiler/machine/scripts/check-run.sh [group..]
# Runs the test blocks of std/* (each package a
# group) and tests/ (not tests/reject/data; a group for
# each folder of the second level) with the
# machine level (`out/p6/machine test`), and
# compares the outcome of each block with the kept
# one (tests/outcomes/native.txt, which
# tests/check-suite.sh writes) and with the
# interpreter's (`out/p3/eval test`). Prints for
# each group: blocks, passed, known not to pass,
# worse than kept, the same outcome as eval,
# runs that crashed or timed out; then each block
# that is worse or better than kept, and each
# target with no block; then the totals.
# tests/check-suite.sh is the check of the suite;
# this one adds the memory, below.
# Eval's outputs are kept in out/p6/evcache/ (one
# file per group, named by the hash of the tool
# too) and read again on the next run of the same
# tool. A change of a test or of std/ is not seen:
# delete the file to run its group again. Without
# an eval build (EVAL=path, default out/p3/eval)
# its column is left out.
# The machine runs BATCH=n files (8) in one run,
# and lowers the runtime once for them; a file that
# does not end as it should runs again alone. JOBS=n
# runs go side by side: the cores but one, or fewer
# when less than 768 MiB is free for each.
# LIMIT=s is the time limit of one run (300);
# MACHINE=path runs another build of the machine;
# MCACHE=dir keeps its outputs as the caches do;
# TARGET=windows-x64 builds its runners for
# Windows (compiler/machine/scripts/
# check-windows.sh --suite).
# `--targets` lists the targets of the groups.
# The machine's runners run with freed memory
# filled (SNDL_POISON) and say how many objects
# are live at their end (SNDL_LIVE). The files
# known to leave some are in compiler/machine/
# tests/live-objects.txt; the check fails when a
# file leaves more than it says there, and names
# the blocks (SNDL_LIVE_BLOCKS). A file that leaves
# fewer is listed, and `--keep-live` writes the list
# again for the groups that ran.
# Run from the root:
# ./compiler/machine/scripts/check-run.sh
exec python3 compiler/machine/scripts/check_run.py "$@"
