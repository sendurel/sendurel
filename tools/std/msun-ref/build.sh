#!/bin/sh
# Builds the reference program for std/math: FreeBSD's lib/msun as it is,
# with each function renamed ref_*, so that the C library of this machine
# takes no part. Usage: build.sh <empty work folder>. The program is
# <work folder>/ref. It reads lines "name a b" and prints the result and
# its bits. tools/std/math_cases.py turns its answers into test files.
set -e
here=$(cd "$(dirname "$0")" && pwd)
work=$1
mkdir -p "$work/machine"
base=https://raw.githubusercontent.com/freebsd/freebsd-src/main/lib/msun/src
files="e_exp.c e_log.c e_log2.c e_log10.c s_cbrt.c e_hypot.c k_sin.c k_cos.c
k_tan.c s_sin.c s_cos.c s_tan.c e_rem_pio2.c k_rem_pio2.c e_asin.c e_acos.c
s_atan.c e_atan2.c e_sinh.c e_cosh.c s_tanh.c s_expm1.c k_exp.c e_sqrt.c
s_scalbn.c s_floor.c s_fabs.c s_copysign.c e_pow.c"
# math.special
special="s_erf.c e_lgamma_r.c e_j0.c e_j1.c e_jn.c s_sincos.c s_sinpi.c
s_cospi.c s_ceil.c s_frexp.c s_ilogb.c"
files="$files $special"
files="$files s_log1p.c s_asinh.c e_acosh.c e_atanh.c s_exp2.c"
for f in $files k_log.h math_private.h; do
  curl -sSf -o "$work/$f" "$base/$f"
done
for f in k_sincos.h k_sinpi.h k_cospi.h; do
  curl -sSf -o "$work/$f" "$base/$f"
done
# b_tgamma.c includes b_exp.c and b_log.c
for f in b_tgamma.c b_exp.c b_log.c; do
  curl -sSf -o "$work/$f" "$base/../bsdsrc/$f"
done
files="$files b_tgamma.c"
cp "$here/shim.h" "$here/math.h" "$here/main.c" "$work/"
cp "$here/machine/endian.h" "$work/machine/"
# the names that shim.h and math.h do not have
for f in log1p asinh acosh atanh exp2; do
  echo "#define $f ref_$f" >> "$work/shim.h"
  echo "double $f(double);" >> "$work/math.h"
done
# rnintl is for long double, which this build does not use
python3 - "$work/math_private.h" <<'PY'
import re, sys
p = sys.argv[1]
s = open(p).read()
s = re.sub(r"return \(x \+ __CONCAT\(0x1\.8p, LDBL_MANT_DIG\) / 2 -\n.*?\);",
           "return x;", s, flags=re.S)
open(p, "w").write(s)
PY
cd "$work"
for f in $files main.c; do
  flags="-O1 -ffp-contract=off -fno-builtin -I."
  if [ "$f" = main.c ]; then gcc $flags -c "$f"
  else gcc $flags -include shim.h -c "$f"; fi
done
gcc -o ref *.o -lm
