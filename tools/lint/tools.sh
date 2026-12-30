#!/bin/bash
# tools/lint/tools.sh
# Fetches the linters of tools/lint/check.sh into
# out/lint/bin, each at the version named here, and
# checks the sha256 of what it fetched. One that is
# there at that version is left. For Linux on x64 and
# arm64, and macOS on arm64. On Windows, run it in
# WSL. To move to a new version, change the version
# and the three sums of its line. Run from the root.
set -euo pipefail
ACTIONLINT=1.7.12
SHELLCHECK=0.11.0
RUFF=0.16.9

case "$(uname -s)-$(uname -m)" in
  Linux-x86_64) S=linux-x64 ;;
  Linux-aarch64 | Linux-arm64) S=linux-arm64 ;;
  Darwin-arm64) S=macos-arm64 ;;
  *) echo "tools: no linters for $(uname -s) on $(uname -m)" >&2; exit 1 ;;
esac
B=out/lint/bin
mkdir -p "$B"
T=$(mktemp -d)
trap 'rm -rf "$T"' EXIT

sum() {
  if command -v sha256sum > /dev/null; then sha256sum "$1" | cut -d' ' -f1
  else shasum -a 256 "$1" | cut -d' ' -f1; fi
}

# fetch <name> <version> <address> <sha256> <path in the archive>
fetch() {
  if [ "$(cat "$B/$1.version" 2> /dev/null)" = "$2" ] && [ -x "$B/$1" ]; then
    return
  fi
  echo "tools: $1 $2"
  curl -sSLf -o "$T/$1.tar" "https://github.com/$3"
  got=$(sum "$T/$1.tar")
  if [ "$got" != "$4" ]; then
    echo "tools: $1 $2 has the sha256 $got, not $4" >&2
    exit 1
  fi
  mkdir -p "$T/$1"
  tar -xf "$T/$1.tar" -C "$T/$1"
  cp "$T/$1/$5" "$B/$1"
  chmod +x "$B/$1"
  echo "$2" > "$B/$1.version"
}

case $S in
  linux-x64)
    a=linux_amd64 as=8aca8db96f1b94770f1b0d72b6dddcb1ebb8123cb3712530b08cc387b349a3d8
    s=linux.x86_64 ss=8c3be12b05d5c177a04c29e3c78ce89ac86f1595681cab149b65b97c4e227198
    r=x86_64-unknown-linux-gnu rs=1bfbb819b5d4f9af501748862276b60e412d336034d99387691a4d4bce7a6f13 ;;
  linux-arm64)
    a=linux_arm64 as=325e971b6ba9bfa504672e29be93c24981eeb1c07576d730e9f7c8805afff0c6
    s=linux.aarch64 ss=12b331c1d2db6b9eb13cfca64306b1b157a86eb69db83023e261eaa7e7c14588
    r=aarch64-unknown-linux-gnu rs=a13061e8f471b49c9d2aa284c32dd54a0e5534d702d1a44e1d7f4c875569586d ;;
  macos-arm64)
    a=darwin_arm64 as=aba9ced2dee8d27fecca3dc7feb1a7f9a52caefa1eb46f3271ea66b6e0e6953f
    s=darwin.aarch64 ss=56affdd8de5527894dca6dc3d7e0a99a873b0f004d7aabc30ae407d3f48b0a79
    r=aarch64-apple-darwin rs=33d35394499094cf6eb90f730dc82f11c0fab05d176378ae4f67de985ecc4146 ;;
esac
fetch actionlint $ACTIONLINT \
  "rhysd/actionlint/releases/download/v$ACTIONLINT/actionlint_${ACTIONLINT}_$a.tar.gz" \
  $as actionlint
fetch shellcheck $SHELLCHECK \
  "koalaman/shellcheck/releases/download/v$SHELLCHECK/shellcheck-v$SHELLCHECK.$s.tar.xz" \
  $ss "shellcheck-v$SHELLCHECK/shellcheck"
fetch ruff $RUFF \
  "astral-sh/ruff/releases/download/$RUFF/ruff-$r.tar.gz" \
  $rs "ruff-$r/ruff"
