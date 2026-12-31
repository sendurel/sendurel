#!/bin/sh
# std/crypto/scripts/check-secret-marks.sh <folder>
# Looks for a branch or an address that depends on a
# secret in the machine code of crypto.cipher,
# crypto.kdf, crypto.exchange, crypto.signature, hmac
# and blake3Keyed, for x86-64.
# scripts/secret_marks.sndl runs them on bytes that
# were never written, and valgrind says where the
# time depends on one.
#
# The check fails when valgrind finds a place, but for
# the two in `open` that ask whether the tag is right,
# the one in `agree` that asks whether the secret is
# zeros, and the ones in the three functions of Argon2id
# that choose a block of the memory by what is in it, as
# RFC 9106 says. It fails too when it does not find the
# branch and the table that are there to be found.
#
# It runs with the processor's instructions and with
# SNDL_CPU=plain. It says nothing about an instruction
# whose own time depends on its values, as a product
# has on some processors.
#
# <folder> gets the program. Run from the root of the
# repository; SNDL=path is the tool (out/p9/sndl).
# Needs valgrind.
set -e
D=${1:?usage: check-secret-marks.sh <folder>}
S=$(realpath "${SNDL:-out/p9/sndl}")
R=$(pwd)
mkdir -p "$D/marks/src/app"
cp std/crypto/scripts/secret_marks.sndl "$D/marks/src/app/main.sndl"
cd "$D/marks"
cat > package.toml <<'P'
[package]
name    = "local/app"
version = "0.1.0"
kind    = "app"
P
SNDL_HOME=$R "$S" build --release --target linux-x64-glibc > log 2>&1 ||
  { cat log; exit 1; }

# found <count of places> <SNDL_CPU> [argument]
found() {
  want=$1
  cpu=$2
  shift 2
  SNDL_CPU=$cpu valgrind -q --error-limit=no out/bin/app "$@" > seen 2>&1 ||
    { cat seen; exit 1; }
  n=$(grep -c "uninitiali[sz]ed value" seen || true)
  if [ "$n" != "$want" ]; then
    cat seen
    echo "check-secret-marks: $n places in place of $want: ${*:-seal} $cpu"
    exit 1
  fi
}
for cpu in "" plain; do
  found 0 "$cpu"
  found 2 "$cpu" open
  found 1 "$cpu" agree
  SNDL_CPU=$cpu valgrind -q --error-limit=no out/bin/app argon2id > seen 2>&1
  if grep " at 0x" seen | grep -qvE "crypto.kdf:(source|segment|mixed) "; then
    cat seen
    echo "check-secret-marks: another place in Argon2id"
    exit 1
  fi
done
found 1 "" branch
found 2 "" table
echo "std/crypto: no branch and no address depends on a secret"
