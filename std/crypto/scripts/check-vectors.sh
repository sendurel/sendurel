#!/bin/sh
# std/crypto/scripts/check-vectors.sh <folder>
#   [count] [seed]
# Checks std/crypto against every vector of Wycheproof,
# NIST, the RFCs and the authors of Ed25519 and BLAKE3
# that fits, and against `count` random cases made with
# OpenSSL (3000).
# scripts/vectors.py says where each comes from. The
# files are downloaded to <folder> when they are not
# there. Runs with the processor's instructions and
# with SNDL_CPU=plain.
#
# Run from the root of the repository; SNDL=path is the
# tool (out/p9/sndl). Needs python3 with the packages
# pip and cryptography.
set -e
D=${1:?usage: check-vectors.sh <folder> [count] [seed]}
COUNT=${2:-3000}
SEED=${3:-1}
S=$(realpath "${SNDL:-out/p9/sndl}")
R=$(pwd)
W=cb2308fa39a7451e03405ef4796d62dc9924d82d
mkdir -p "$D/vectors/src/app"
D=$(realpath "$D")
if [ ! -d "$D/wycheproof-$W" ]; then
  curl -sSfL -o "$D/wycheproof.tar.gz" \
    "https://codeload.github.com/C2SP/wycheproof/tar.gz/$W"
  tar -xzf "$D/wycheproof.tar.gz" -C "$D"
fi
if [ ! -d "$D/nist" ]; then
  python3 -m pip download -q --no-deps -d "$D" cryptography_vectors==46.0.3
  mkdir -p "$D/nist.new"
  unzip -q "$D"/cryptography_vectors-46.0.3-*.whl -d "$D/nist.new"
  mv "$D/nist.new" "$D/nist"
fi
if [ ! -f "$D/blake3.json" ]; then
  curl -sSfL -o "$D/blake3.json" \
    "https://raw.githubusercontent.com/BLAKE3-team/BLAKE3/1.8.2/test_vectors/test_vectors.json"
fi
P=std/crypto/scripts/vectors.py
python3 -I $P "$D/wycheproof-$W" "$D/nist/cryptography_vectors" \
  "$D/blake3.json" > "$D/kept.txt"
cmp "$D/kept.txt" std/crypto/data/vectors.txt
python3 -I $P --all "$D/wycheproof-$W" "$D/nist/cryptography_vectors" \
  "$D/blake3.json" > "$D/all.txt"
python3 -I $P --random "$COUNT" "$SEED" > "$D/random.txt"
cp std/crypto/scripts/check_vectors.sndl "$D/vectors/src/app/main.sndl"
cd "$D/vectors"
cat > package.toml <<'P'
[package]
name    = "local/app"
version = "0.1.0"
kind    = "app"
P
SNDL_HOME=$R "$S" build > log 2>&1 || { cat log; exit 1; }
out/bin/app "$D/all.txt" "$D/random.txt"
SNDL_CPU=plain out/bin/app "$D/all.txt" "$D/random.txt"
