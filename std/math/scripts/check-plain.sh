#!/bin/sh
# std/math/scripts/check-plain.sh
# Runs the tests of std/math twice: as the
# processor allows, and with SNDL_CPU=plain,
# where the sums of Vector and Matrix run their
# code in Sendurel. Run from the root of the
# repository, with the sndl tool in SNDL
# (out/p9/sndl). Other arguments go to
# `sndl test`, as `--target linux-arm64-musl`
# with SNDL_RUNNER=qemu-aarch64.
S=${SNDL:-out/p9/sndl}
"$S" test "$@" std/math || exit 1
SNDL_CPU=plain "$S" test "$@" std/math || exit 1
echo "std/math: the same with the routines by hand and without"
