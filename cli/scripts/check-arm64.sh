#!/bin/sh
# cli/scripts/check-arm64.sh [group..]
# Runs test blocks for Linux on ARM64 on a machine
# with another processor: `sndl test --target
# linux-arm64-musl` builds each runner, and
# qemu-aarch64 runs it, since SNDL_RUNNER names it.
# The outcomes are compared with the kept ones, as
# tests/check-suite.sh does for the machine's own
# target. So a fault of the ARM64 back end that
# only a runner shows is seen before a merge.
# First it checks that `test` for another target
# is refused when no runner is named, and that
# `run` goes through the runner too.
# With no group it takes three packages of std/,
# which is a few minutes: core, with the most
# blocks and module values, collections and json.
# Any group of check-suite.sh can be named, and
# `std` is the whole library.
#   SNDL=path   the tool (out/p9/sndl)
# Needs qemu-aarch64, of the package qemu-user on
# Ubuntu. Run from the root.
if ! command -v qemu-aarch64 > /dev/null 2>&1; then
  echo "check-arm64: qemu-aarch64 is not on the path" >&2
  exit 2
fi
[ $# = 0 ] && set -- std/core std/collections std/json
S=${SNDL:-out/p9/sndl}
case "$S" in /*) ;; *) S=$PWD/$S ;; esac
bad=0
tmp=$(mktemp -d)
(cd "$tmp" && "$S" new acme/hello > /dev/null 2>&1)
# with no runner named, the tool says so
env -u SNDL_RUNNER "$S" test --target linux-arm64-musl "$tmp/hello" \
  > "$tmp/log" 2>&1
if [ $? != 2 ] || ! grep -q SNDL_RUNNER "$tmp/log"; then
  echo "check-arm64: test with no runner is not refused"
  bad=1
fi
got=$(SNDL_RUNNER=qemu-aarch64 "$S" run --target linux-arm64-musl \
  "$tmp/hello" 2> "$tmp/log")
if [ "$got" != Hello ]; then
  echo "check-arm64: run through the runner does not say Hello"
  head -3 "$tmp/log" | sed 's/^/    /'
  bad=1
fi
rm -rf "$tmp"
SNDL_RUNNER=qemu-aarch64 sh tests/check-suite.sh \
  --target linux-arm64-musl "$@" || bad=1
exit $bad
