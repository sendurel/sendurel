#!/bin/sh
# compiler/machine/scripts/check-slices.sh
# Items of a slice are read and stored in place, as
# those of a whole array are. The program
# compiler/machine/tests/slices/whole_and_part.sndl
# does the same work on both; the machine tool
# (out/p6/machine, or $MACHINE) builds it. It fails
# when the outputs differ, or when the slice takes
# more than $BOUND (default 3) times the CPU time
# of the array, each the least of three runs. It is
# below 2 in place, and 8 with a call for each item.
# Run from the root.
M=${MACHINE:-out/p6/machine}
F=compiler/machine/tests/slices/whole_and_part.sndl
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
if ! $M build -o "$tmp/prog" "$F" > "$tmp/build" 2>&1; then
  echo "it does not build"; head -5 "$tmp/build"
  exit 1
fi
python3 - "$tmp/prog" "${BOUND:-3}" <<'P'
import os, subprocess, sys

def run(args):
    best, out = None, None
    for _ in range(3):
        a = os.times()
        r = subprocess.run([sys.argv[1]] + args, capture_output=True)
        b = os.times()
        if r.returncode != 0:
            sys.exit("the program ended with %d" % r.returncode)
        t = b.children_user - a.children_user
        best = t if best is None or t < best else best
        out = r.stdout
    return best, out

whole, x = run([])
part, y = run(["part"])
ratio = part / max(whole, 0.001)
print("array %.2f s, slice %.2f s, ratio %.1f (bound %s)"
      % (whole, part, ratio, sys.argv[2]))
if x != y:
    sys.exit("the outputs differ")
sys.exit(1 if ratio > float(sys.argv[2]) else 0)
P
