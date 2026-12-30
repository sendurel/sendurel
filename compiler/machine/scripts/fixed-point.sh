#!/bin/sh
# compiler/machine/scripts/fixed-point.sh
# The proper compiler builds itself: gen0 is
# the machine tool built by the sndl tool (SNDL,
# out/p9/sndl), gen1 the
# tool gen0 builds, gen2 the tool gen1 builds.
# gen1 and gen2 must have the same bytes. Each
# build prints its time and its peak memory
# (maxrss, in KiB). GEN0=path takes a gen0
# already built. Outputs go to out/p6/fp/. Run from the
# root.
# The machine tool builds for Linux x64 when no
# target is named, so the machine's own is named:
# SNDL_HOST, else what uname says. Each build is
# written as `machine` in a folder of its own,
# since the signature of a macOS program holds
# the name of its file; gen1 and gen2 are copies.
set -e
D=out/p6/fp
SRC=compiler/machine/tools/main.sndl
mkdir -p $D
measure() {
  python3 -c '
import resource, subprocess, sys, time
t = time.time()
r = subprocess.run(sys.argv[1:])
u = resource.getrusage(resource.RUSAGE_CHILDREN)
print("  %.1f s, maxrss %d KiB" % (time.time() - t, u.ru_maxrss))
sys.exit(r.returncode)' "$@"
}
if [ -n "$GEN0" ]; then
  cp "$GEN0" $D/gen0
else
  echo "gen0: the sndl tool builds the machine tool"
  SNDL_HOME=$(pwd) measure "${SNDL:-out/p9/sndl}" build -o $D/gen0 $SRC
fi
H=${SNDL_HOST:-}
if [ -z "$H" ]; then
  case "$(uname -s)" in
    Darwin) H=macos ;;
    Linux) H=linux ;;
    *) H=windows ;;
  esac
  case "$(uname -m)" in
    arm64 | aarch64) H=$H-arm64 ;;
    *) H=$H-x64 ;;
  esac
fi
H=${H%-musl}
H=${H%-glibc}
mkdir -p $D/1 $D/2
echo "gen1: gen0 builds the machine tool"
measure $D/gen0 build --target "$H" -o $D/1/machine $SRC
echo "gen2: gen1 builds the machine tool"
measure $D/1/machine build --target "$H" -o $D/2/machine $SRC
cp $D/1/machine $D/gen1
cp $D/2/machine $D/gen2
if cmp -s $D/gen1 $D/gen2; then
  echo "fixed point: gen1 and gen2 are the same" \
    "($(wc -c < $D/gen2) bytes)"
else
  echo "no fixed point: gen1 and gen2 differ"
  cmp $D/gen1 $D/gen2 | head -1
  exit 1
fi
