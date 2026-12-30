#!/bin/sh
# cli/scripts/fixed-point.sh
# The sndl tool builds itself: gen0 is the tool
# of this tree (SNDL, out/p9/sndl), gen1 the tool
# gen0 builds, gen2 the tool gen1 builds. gen1
# and gen2 must have the same bytes. Each build
# prints its time and its peak memory (maxrss, in KiB),
# and how many objects it made and kept. The
# cache is a folder of its own under out/p9/fp/,
# emptied first; gen2 builds twice, the second
# time from the cache, which must give the same
# bytes. GEN0=path takes another gen0.
# Each build is written as `sndl` in a folder of
# its own, since the signature of a macOS program
# holds the name of its file; gen1 and gen2 are
# copies, for the scripts that read them.
# Run from the root.
set -e
D=out/p9/fp
mkdir -p $D
rm -rf $D/cache
export SNDL_HOME=$(pwd) SNDL_CACHE_DIR=$(pwd)/$D/cache
# no settings file of the user is read
export SNDL_CONFIG=
measure() {
  python3 -c '
import resource, subprocess, sys, time
t = time.time()
r = subprocess.run(sys.argv[1:])
u = resource.getrusage(resource.RUSAGE_CHILDREN)
print("  %.1f s, maxrss %d KiB" % (time.time() - t, u.ru_maxrss))
sys.exit(r.returncode)' "$@"
}
cp "${GEN0:-${SNDL:-out/p9/sndl}}" $D/gen0
echo "gen1: gen0 builds the tool"
mkdir -p $D/1 $D/2 $D/2b
measure $D/gen0 build --verbose -o $D/1/sndl cli
echo "gen2: gen1 builds the tool"
measure $D/1/sndl build --verbose -o $D/2/sndl cli
echo "gen2 again: gen1 builds the tool from the cache"
measure $D/1/sndl build --verbose -o $D/2b/sndl cli
cp $D/1/sndl $D/gen1
cp $D/2/sndl $D/gen2
if ! cmp -s $D/2/sndl $D/2b/sndl; then
  echo "the build from the cache differs"
  exit 1
fi
if cmp -s $D/gen1 $D/gen2; then
  echo "fixed point: gen1 and gen2 are the same" \
    "($(wc -c < $D/gen2) bytes)"
else
  echo "no fixed point: gen1 and gen2 differ"
  cmp $D/gen1 $D/gen2 | head -1
  exit 1
fi
