#!/bin/sh
# std/crypto/scripts/check-plain.sh
# Runs the tests of std/crypto twice: as the
# processor allows, and with SNDL_CPU=plain,
# where the hashes and the checksums run their
# code in Sendurel. Run from the root of the
# repository, with the sndl tool in SNDL
# (out/p9/sndl). Other arguments go to
# `sndl test`, as `--target linux-arm64-musl`
# with SNDL_RUNNER=qemu-aarch64.
S=${SNDL:-out/p9/sndl}
"$S" test "$@" std/crypto || exit 1
SNDL_CPU=plain "$S" test "$@" std/crypto || exit 1
echo "std/crypto: the same with the processor's instructions and without"
