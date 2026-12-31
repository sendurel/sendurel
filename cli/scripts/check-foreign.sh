#!/bin/sh
# cli/scripts/check-foreign.sh
# Functions of C in a program: `extern "C" lib`
# through a package of kind `native`, functions of
# the C library, the DLLs of Windows, and the
# messages when a library is not found. It runs
# programs for linux-x64-glibc, with the system's
# libz.so.1, and only builds those for the other
# targets, where `grep` finds the library's name.
# With gcc it also makes a static library of C, puts
# it in a package, and runs programs with it for
# linux-x64-musl and linux-x64-glibc, and a shared
# library that the package carries, for glibc;
# without gcc those checks are left out.
# SNDL is the tool. Run from the root.
SNDL=$(realpath "${SNDL:-out/p9/sndl}")
export SNDL_HOME=$(pwd)
D=$(mktemp -d)
bad=0
expect() {
  if [ "$2" = "$3" ]; then echo "pass  $1"
  else bad=1; echo "FAIL  $1"; echo "  expected: $2"; echo "  found: $3"; fi
}
# the build of an app must fail with a text
refuses() {
  if "$SNDL" build --target "$2" -o $D/x "$3" >$D/log 2>&1; then
    bad=1; echo "FAIL  $1: it builds"
  elif grep -qF -- "$4" $D/log; then echo "pass  $1"
  else bad=1; echo "FAIL  $1"; echo "  expected: $4"; sed 's/^/  /' $D/log; fi
}
mkdir -p $D/zsys $D/zlib/src/zlib $D/app/src/app
cat > $D/zsys/package.toml <<'X'
[package]
name    = "ext/zlib"
version = "1.3.1"
kind    = "native"

[native]
lib      = "z"
link     = "shared"
provider = "system"

[native.linux]
system = "libz.so.1"

[native.windows]
system = "zlib1.dll"

[native.macos]
system = "/usr/lib/libz.1.dylib"
X
cat > $D/zlib/package.toml <<'X'
[package]
name    = "demo/zlib"
version = "0.1.0"
exports = ["zlib"]

[dependencies]
"ext/zlib" = { path = "../zsys" }
X
cat > $D/zlib/src/zlib/zlib.sndl <<'X'
extern "C" lib "z"
  fn crc32(crc: Int, buf: Ptr<U8>, n: Int): Int

pub fn crcOf(b: Bytes): Int =
  var a = Array<U8>(b.size)
  for i in 0..b.size
    a[i] = b[i]
  unsafe crc32(0, unsafe a.ptr, b.size)
X
cat > $D/app/package.toml <<'X'
[package]
name    = "demo/app"
version = "0.1.0"
kind    = "app"

[dependencies]
"demo/zlib" = { path = "../zlib", grant = ["native", "unsafe"] }
X
cat > $D/app/src/app/app.sndl <<'X'
import demo/zlib

fn main() = print(zlib.crcOf(b"123456789"))
X
cat > $D/libc.sndl <<'X'
extern "C"
  fn toupper(c: Int): Int
  fn hypot(x: Float, y: Float): Float

fn main() =
  print("{unsafe toupper(97)} {unsafe hypot(3.0, 4.0)}")
X
cat > $D/win.sndl <<'X'
extern "C" lib "kernel32"
  fn lstrlenA(p: Ptr<U8>): Int

fn main() =
  var a = Array<U8>(4)
  print(unsafe lstrlenA(unsafe a.ptr))
X
cat > $D/lone.sndl <<'X'
extern "C" lib "z"
  fn zlibVersion(): Ptr<U8>

fn main() =
  let _ = unsafe zlibVersion()
X
glibc=linux-x64-glibc
# a library that must be installed needs a build on
# the system; one of the system itself does not
refuses "a library to install, self-contained" $glibc $D/app \
  "a self-contained build takes no such library: write link = \"system\" under [build.linux] in"
refuses "a self-contained program" linux-x64-musl $D/app \
  "a self-contained program cannot load one"
mkdir -p $D/zlib/tests
printf 'import demo/zlib\n\ntest "crc" {\n  assert zlib.crcOf(b"") == 0\n}\n' \
  > $D/zlib/tests/crc.sndl
"$SNDL" test --target linux-x64-musl $D/zlib >$D/log 2>&1
if grep -qF "test with --target linux-x64-glibc" $D/log; then
  echo "pass  a test of a self-contained program"
else bad=1; echo "FAIL  a test of a self-contained program"; cat $D/log; fi
for p in app zlib; do
  sed -i 's/^\[dependencies\]/[build]\nlink = "system"\n\n&/' \
    $D/$p/package.toml
done
"$SNDL" build --target $glibc -o $D/a $D/app >$D/log 2>&1 || cat $D/log
expect "a library of the system" "3421780262" "$($D/a 2>&1)"
# the index of the last build has the libraries
"$SNDL" build --target $glibc -o $D/b $D/app >$D/log 2>&1 || cat $D/log
expect "the same, from the cache" "3421780262" "$($D/b 2>&1)"
for l in linux-x64-musl $glibc; do
  "$SNDL" build --target $l -o $D/c $D/libc.sndl >$D/log 2>&1 || cat $D/log
  expect "the C library, $l" "65 5.0" "$($D/c 2>&1)"
done
has() {
  "$SNDL" build --target $1 -o $D/$1 "$2" >$D/log 2>&1 || cat $D/log
  if grep -qaF -- "$3" $D/$1; then echo "pass  $3 on $1"
  else bad=1; echo "FAIL  $3 on $1"; fi
}
has linux-arm64-glibc $D/app libz.so.1
has windows-x64 $D/app zlib1.dll
has windows-arm64 $D/app zlib1.dll
has macos-arm64 $D/app /usr/lib/libz.1.dylib
has windows-x64 $D/win.sndl lstrlenA
# with musl such a program loads the machine's musl
has linux-x64-musl $D/app /lib/ld-musl-x86_64.so.1
has linux-x64-musl $D/app libz.so.1
has linux-arm64-musl $D/app /lib/ld-musl-aarch64.so.1
"$SNDL" test --target $glibc $D/zlib >$D/log 2>&1
expect "a test with a library of the system" "1" \
  "$(grep -c "1 passed, 0 failed" $D/log)"
refuses "a DLL of Windows on Linux" $glibc $D/win.sndl \
  "is a library of Windows"
refuses "a file in no package" $glibc $D/lone.sndl "needs a package"

# a function for C with a name that the runtime calls
cat > $D/taken.sndl <<'X'
export "C" fn getrandom(d: Ptr<U8>, n: CSize, k: CInt): CSize = n
fn main() = print("{getrandom.isNull}")
X
refuses "an export of a name the runtime calls" $glibc $D/taken.sndl \
  "\`getrandom\` is a function of libc.so.6 that the runtime calls"
refuses "the same, self-contained" linux-x64-musl $D/taken.sndl \
  "that the runtime calls: give this one another name in C"
sed -i '1i @symbol("my_random")' $D/taken.sndl
"$SNDL" build --target $glibc -o $D/x $D/taken.sndl >$D/log 2>&1
expect "its name in C is another" "false" "$($D/x)"
sed -i '/native.windows/,+1d' $D/zsys/package.toml
refuses "no file for a system" windows-x64 $D/app \
  "has no library for windows-x64: no [native.windows] in"
sed -i 's/, grant = .*]//' $D/app/package.toml
refuses "no grant" $glibc $D/app "needs the grant \`native\`"
echo '"ext/zlib" = { path = "../zsys" }' >> $D/app/package.toml
sed -i 's#"../zlib"#"../zlib", grant = ["native", "unsafe"]#' $D/app/package.toml
sed -i '/ext.zlib/d' $D/zlib/package.toml
refuses "a library of a package not listed" $glibc $D/app \
  "write a line for \"ext/zlib\""
cp -r $D/zsys $D/ng
sed -i 's#ext/zlib#ext/ng#' $D/ng/package.toml
echo '"ext/ng" = { path = "../ng" }' >> $D/app/package.toml
refuses "two packages with one library" $glibc $D/app \
  "two packages hold the library \`z\`"
cat > $D/symbol.sndl <<'X'
extern "C"
  @symbol("toupper")
  fn big(c: CInt): CInt

@symbol("tolower")
extern "C" fn small(c: CInt): CInt

fn main() = print("{unsafe big(97)} {unsafe small(65)}")
X
"$SNDL" build --target $glibc -o $D/s $D/symbol.sndl >$D/log 2>&1 || cat $D/log
expect "another name with @symbol" "65 97" "$($D/s 2>&1)"

# ---- a static library ----

# library <link> <provider> <line>...: the package
# ext/t, with more lines for its manifest
library() {
  cat > $D/tlib/package.toml <<X
[package]
name    = "ext/t"
version = "1.0.0"
kind    = "native"

[native]
lib      = "t"
link     = "$1"
provider = "$2"
X
  shift 2
  for l in "$@"; do echo "$l" >> $D/tlib/package.toml; done
}
N=$D/tlib/native
mkdir -p $N/linux-x64 $D/tapp/src/tapp
echo "The notice of t." > $D/tlib/NOTICE
echo "The license of t." > $D/tlib/LICENSE
library static bundled
cat > $D/tapp/package.toml <<'X'
[package]
name    = "demo/tapp"
version = "0.1.0"
kind    = "app"

[dependencies]
"ext/t" = { path = "../tlib", grant = ["native", "unsafe"] }
X
cat > $D/tapp/src/tapp/tapp.sndl <<'X'
extern "C" lib "t"
  fn t_order(): Int
  fn t_vars(): Int
  fn t_thread(): Int
  fn t_switch(n: Int): Int
  fn t_common(): Int
  fn t_libc(): Int

fn main() =
  let some = [unsafe t_switch(1), unsafe t_switch(3), unsafe t_switch(6),
    unsafe t_switch(9)]
  print("{unsafe t_order()} {unsafe t_vars()} {unsafe t_thread()} "
    + "{unsafe t_vars()} {unsafe t_common()} {unsafe t_libc()}")
  print(some)
X
refuses "no static library for the target" linux-x64-musl $D/tapp \
  "has no static library for linux-x64-musl: there is no "
refuses "no static library for Windows" windows-x64 $D/tapp \
  "has no static library for windows-x64: there is no "
refuses "no static library for macOS" macos-arm64 $D/tapp \
  "has no static library for macos-arm64: there is no "
library static system
refuses "a static library of the system" $glibc $D/tapp \
  "a build reads no library of its machine"
library shared bundled
refuses "no shared library for the target" $glibc $D/tapp \
  "has no shared library for linux-x64-glibc: there is no "
refuses "a carried shared library with musl" linux-x64-musl $D/tapp \
  "is one static file that loads no library"
refuses "no shared library for Windows" windows-x64 $D/tapp \
  "has no shared library for windows-x64: there is no "
library static bundled
if ! command -v gcc >/dev/null || [ "$(uname -m)" != x86_64 ]; then
  echo "left out: the static library, which takes gcc on x86-64"
else
# no header is read, so one library is for musl and
# for glibc
cat > $D/a.c <<'X'
typedef unsigned long size;
extern void *malloc(size);
extern void free(void *);
extern void qsort(void *, size, size, int (*)(const void *, const void *));
extern size strlen(const char *);
extern int pthread_create(size *, const void *, void *(*)(void *), void *);
extern int pthread_join(size, void **);
int shared;               // common, 4 bytes
char room[8];             // common, 4096 in b.c
_Thread_local int one = 40;
static _Thread_local int two;
extern _Thread_local long far;
int add(int), common(void);
static char order[8];
static int on;
__attribute__((constructor)) static void c3(void) { order[on++] = 3; }
__attribute__((constructor(202))) static void c2(void) { order[on++] = 2; }
__attribute__((constructor(101))) static void c1(void) { order[on++] = 1; }
long t_order(void) { return order[0] * 100 + order[1] * 10 + order[2]; }
long t_vars(void) { one += 1; two += 2; far += 3;
  return one * 100 + two * 10 + far; }
static void *body(void *p) { *(long *)p = t_vars(); return 0; }
long t_thread(void) {
  size t; long r = 0;
  if (pthread_create(&t, 0, body, &r)) return -1;
  pthread_join(t, 0);
  return r;
}
long t_switch(long n) {
  switch (n) {
    case 0: return t_order(); case 1: return 11; case 2: return strlen("ab");
    case 3: return n * 7; case 4: return add(5); case 5: return -5;
    case 6: return add(on); case 7: return 1000; default: return -1;
  }
}
long t_common(void) { shared = 5; room[7] = 3; return common(); }
static void *(*volatile take)(size) = malloc;
static void (*volatile give)(void *) = free;
static int up(const void *a, const void *b) {
  return *(const int *)a - *(const int *)b;
}
long t_libc(void) {
  int *p = take(3 * sizeof(int));
  p[0] = 9; p[1] = 2; p[2] = 5;
  qsort(p, 3, sizeof(int), up);
  long r = p[0] * 100 + p[1] * 10 + p[2];
  give(p);
  return r;
}
X
cat > $D/b.c <<'X'
int shared;
char room[4096];
_Thread_local long far;
int add(int x) { return x + 100; }
int common(void) { room[4095] = 1; return shared * 100 + room[7]; }
X
# archive <folder> <flags>...
archive() {
  dir=$N/$1; shift
  mkdir -p $dir
  gcc -O2 -w -fno-stack-protector "$@" -c -o $D/a.o $D/a.c
  gcc -O2 -w -fno-stack-protector "$@" -c -o $D/b.o $D/b.c
  rm -f $dir/libt.a
  ar rcs $dir/libt.a $D/a.o $D/b.o
}
want="123 4123 4123 4246 503 259
[11, 21, 103, -1]"
runs() {
  "$SNDL" build --target $2 -o $D/t $D/tapp >$D/log 2>&1 || cat $D/log
  expect "$1, $2" "$want" "$($D/t 2>&1)"
}
for l in linux-x64-musl $glibc; do
  archive linux-x64 -fPIC -fcommon
  runs "a static library of C" $l
  runs "the same, from the cache" $l
  for m in "-ftls-model=initial-exec" "-ftls-model=local-exec" \
      "-mtls-dialect=gnu2" "-fno-plt"; do
    archive linux-x64 -fPIC -fcommon $m
    runs "a static library with $m" $l
  done
done
if grep -q "The notice of t" $D/t.notices.txt &&
    grep -q "The license of t" $D/t.notices.txt; then
  echo "pass  the notice of a static library"
else bad=1; echo "FAIL  the notice of a static library"; fi
# a library of the C library's own folder comes first
archive $glibc -fPIC -fcommon
sed -i 's/return shared \* 100/return shared * 200/' $D/b.c
archive linux-x64 -fPIC -fcommon
runs "the folder of the whole target" $glibc
archive $glibc -fPIC -fcommon
want=$(echo "$want" | sed 's/ 503 / 1003 /')
runs "a library that has changed" $glibc
rm -r "${N:?}/$glibc"
archive linux-x64 -fno-pie -fcommon
refuses "a library with no -fPIC" $glibc $D/tapp \
  "build the library with -fPIC"
archive linux-x64 -fPIC -fno-common
refuses "a variable in two files" $glibc $D/tapp \
  "is defined twice: in libt.a(a.o) and in libt.a(b.o)"
echo 'static int f(int x) { return x; }
static void *pick(void) { return f; }
int add(int) __attribute__((ifunc("pick")));
int shared; int common(void) { return 0; } char room[8];
_Thread_local long far;' > $D/b.c
archive linux-x64 -fPIC -fcommon
refuses "a function picked at the start" $glibc $D/tapp \
  "libt.a(b.o): add is an ifunc"
rm $N/linux-x64/libt.a
ar rcs $N/linux-x64/libt.a $D/a.o
echo 'fn main() = print(1)' > $D/tapp/src/tapp/tapp.sndl
sed -i '1i extern "C" lib "t"\n  fn t_none(): Int\n' $D/tapp/src/tapp/tapp.sndl
refuses "a function that the library lacks" $glibc $D/tapp \
  '`t_none` is not in the static library'

# ---- what a static library needs, and the system's copy ----

echo 'long t_none(void) { return 7; }' > $D/n.c
printf 'extern "C" lib "t"\n  fn t_none(): Int\n\nfn main() = %s\n' \
  'print(unsafe t_none())' > $D/tapp/src/tapp/tapp.sndl
gcc -O2 -fPIC -c -o $D/n.o $D/n.c
ar rcs $N/linux-x64/libt.a $D/n.o
# needed <name> <library>: the program names it
needed() {
  "$SNDL" build --target $glibc -o $D/t $D/tapp >$D/log 2>&1 || cat $D/log
  if grep -qaF -- "$2" $D/t; then echo "pass  $1"
  else bad=1; echo "FAIL  $1"; fi
}
library static bundled '[native.linux]' 'needs = ["libdl.so.2"]'
needed "a library of glibc that a static library needs" libdl.so.2
expect "the program runs with it" "7" "$($D/t 2>&1)"
library static bundled '[native.linux]' 'needs = ["libnone.so.3"]'
refuses "a library to install that a static library needs" $glibc $D/tapp \
  "needs libnone.so.3, which somebody must install"
sed -i 's/^\[dependencies\]/[build.linux]\nlink = "system"\n\n&/' \
  $D/tapp/package.toml
needed "the same, in a build on the system" libnone.so.3
library static bundled '[native.linux]' 'system = "libt.so.9"'
needed "the system's copy in a build on the system" libt.so.9
sed -i '/^\[build.linux\]/,+2d' $D/tapp/package.toml
"$SNDL" build --target $glibc -o $D/t $D/tapp >$D/log 2>&1 || cat $D/log
if grep -qaF libt.so.9 $D/t; then
  bad=1; echo "FAIL  the carried library in a self-contained build"
else echo "pass  the carried library in a self-contained build"; fi

# ---- a shared library that the package carries ----

# a way of its own for glibc: musl takes the static one
library static bundled '[native.linux-x64-glibc]' 'link = "shared"' \
  'provider = "bundled"'
mkdir -p $N/$glibc $D/far
gcc -O2 -fPIC -shared -o $N/$glibc/libt.so $D/n.c
"$SNDL" build --target $glibc -o $D/bin/t $D/tapp >$D/log 2>&1 || cat $D/log
expect "the build names the file beside the program" \
  "build: beside the program, and needed where it runs: $D/bin/libt.so" \
  "$(grep beside $D/log)"
expect "a carried shared library" "7" "$(cd $D/far && ../bin/t 2>&1)"
rm $D/bin/libt.so
"$SNDL" build --target $glibc -o $D/bin/t $D/tapp >$D/log 2>&1 || cat $D/log
expect "the same, from the cache" "7" "$(cd $D/far && ../bin/t 2>&1)"
"$SNDL" build --target linux-x64-musl -o $D/t $D/tapp >$D/log 2>&1 ||
  cat $D/log
expect "the static one of the same package with musl" "7" "$($D/t 2>&1)"
if grep -q "The license of t" $D/bin/t.notices.txt; then
  echo "pass  the notice of a carried shared library"
else bad=1; echo "FAIL  the notice of a carried shared library"; fi
echo 'long t_other(void) { return 7; }' > $D/n.c
gcc -O2 -fPIC -shared -o $N/$glibc/libt.so $D/n.c
refuses "a function that the shared library lacks" $glibc $D/tapp \
  '`t_none` is not in the shared library libt.so'
cp $D/n.o $N/$glibc/libt.so
refuses "a file that is no shared library" $glibc $D/tapp \
  "libt.so: the file is no shared library"

# ---- a program that loads the machine's musl ----

musl=linux-x64-musl
sed -i 's/^\[dependencies\]/[build.linux]\nlink = "system"\n\n&/' \
  $D/tapp/package.toml
library static bundled '[native.linux-x64-musl]' 'link = "shared"' \
  'provider = "bundled"'
if ! command -v musl-gcc >/dev/null || [ ! -e /lib/ld-musl-x86_64.so.1 ]; then
  echo "left out: a program over the machine's musl, which takes musl-gcc"
else
  echo 'long t_none(void) { return 7; }' > $D/n.c
  mkdir -p $N/$musl
  musl-gcc -O2 -fPIC -shared -o $N/$musl/libt.so $D/n.c
  "$SNDL" build --target $musl -o $D/mbin/t $D/tapp >$D/log 2>&1 ||
    cat $D/log
  expect "a carried shared library over the machine's musl" "7" \
    "$(cd $D/far && ../mbin/t 2>&1)"
  if grep -qaF /lib/ld-musl-x86_64.so.1 $D/mbin/t &&
      [ -f $D/mbin/libt.so ]; then
    echo "pass  it loads musl, and the library is beside it"
  else bad=1; echo "FAIL  it loads musl, and the library is beside it"; fi
  if grep -q "^musl" $D/mbin/t.notices.txt; then
    bad=1; echo "FAIL  no notice of musl, which is not in the program"
  else echo "pass  no notice of musl, which is not in the program"; fi
fi
fi

# ---- libraries for Windows and macOS ----

# These programs are built and not run. clang and
# lld make the libraries, from C that includes
# nothing.
if ! command -v clang >/dev/null || ! command -v ld.lld >/dev/null ||
    ! command -v llvm-ar >/dev/null; then
  echo "left out: libraries for Windows and macOS, which take clang," \
    "lld and llvm-ar"
else
  sed -i '/^\[build.linux\]/,+2d' $D/tapp/package.toml
  cat > $D/w.c <<'Y'
unsigned long GetCurrentProcessId(void);
unsigned long long strlen(const char *);
long t_none(void) { return 7 + (long)strlen(""); }
long t_pid(void) { return GetCurrentProcessId() != 0; }
int DllMain(void *h, unsigned r, void *p) { return 1; }
Y
  cat > $D/m.c <<'Y'
double CFAbsoluteTimeGetCurrent(void);
unsigned long strlen(const char *);
long t_none(void) { return 7 + (long)strlen(""); }
long t_pid(void) { return CFAbsoluteTimeGetCurrent() > 0; }
Y
  printf 'extern "C" lib "t"\n  fn t_none(): Int\n  fn t_pid(): Int\n\n%s\n' \
    'fn main() = print(unsafe t_none() + unsafe t_pid())' \
    > $D/tapp/src/tapp/tapp.sndl
  # the folders of the Linux libraries make way
  mv $N $D/native-linux
  mkdir -p $N/windows-x64 $N/windows-arm64 $N/macos-arm64
  clang --target=x86_64-w64-mingw32 -O2 -c $D/w.c -o $D/w-x64.o
  clang --target=aarch64-w64-mingw32 -O2 -c $D/w.c -o $D/w-arm64.o
  clang --target=arm64-apple-macos11 -O2 -c $D/m.c -o $D/m.o
  # built <name> <target> <text>...: the build
  # works, and the program has each text
  n=0
  built() {
    name=$1 t=$2
    shift 2
    n=$((n + 1))
    B=$D/wbin$n
    if ! "$SNDL" build --target $t -o $B/t $D/tapp >$D/log 2>&1; then
      bad=1; echo "FAIL  $name"; cat $D/log; return
    fi
    for x in "$@"; do
      if ! grep -qaF -- "$x" $B/t; then
        bad=1; echo "FAIL  $name: the program has no $x"; return
      fi
    done
    echo "pass  $name"
  }
  # a carried shared library. lld needs no file of
  # the system for a library that calls nothing
  library shared bundled
  echo 'long t_none(void) { return 7; } long t_pid(void) { return 1; }' \
    > $D/m2.c
  echo 'int DllMain(void *h, unsigned r, void *p) { return 1; }' \
    | cat $D/m2.c - > $D/w2.c
  clang --target=x86_64-w64-mingw32 -O2 -c $D/w2.c -o $D/w2-x64.o
  clang --target=aarch64-w64-mingw32 -O2 -c $D/w2.c -o $D/w2-arm64.o
  ld.lld -m i386pep --shared --export-all-symbols -e DllMain \
    -o $N/windows-x64/t.dll $D/w2-x64.o
  ld.lld -m arm64pe --shared --export-all-symbols -e DllMain \
    -o $N/windows-arm64/t.dll $D/w2-arm64.o
  clang --target=arm64-apple-macos11 -O2 -c $D/m2.c -o $D/m2.o
  lld -flavor darwin -dylib -arch arm64 -platform_version macos 11.0 11.0 \
    -install_name @rpath/libt.dylib -o $N/macos-arm64/libt.dylib $D/m2.o
  built "a carried DLL for Windows on x64" windows-x64 t.dll
  [ -f $B/t.dll ] || { bad=1; echo "FAIL  the DLL beside the program"; }
  built "a carried DLL for Windows on ARM64" windows-arm64 t.dll
  built "a carried library for macOS" macos-arm64 \
    @executable_path/libt.dylib
  [ -f $B/libt.dylib ] ||
    { bad=1; echo "FAIL  the library beside the program"; }
  cp $D/w-arm64.o $N/windows-x64/t.dll
  refuses "a file that is no DLL" windows-x64 $D/tapp "t.dll: "
  ld.lld -m arm64pe --shared --export-all-symbols -e DllMain \
    -o $N/windows-x64/t.dll $D/w2-arm64.o
  refuses "a DLL of another processor" windows-x64 $D/tapp \
    "t.dll: the DLL is not for x64"
  # a static library, and what it needs
  llvm-ar rcs $N/windows-x64/t.lib $D/w-x64.o
  llvm-ar rcs $N/windows-arm64/t.lib $D/w-arm64.o
  llvm-ar rcs $N/macos-arm64/libt.a $D/m.o
  library static bundled
  refuses "a DLL that a static library does not say it needs" windows-x64 \
    $D/tapp "GetCurrentProcessId is a function of kernel32.dll"
  library static bundled '[native.windows]' 'needs = ["kernel32"]' \
    '[native.macos]' 'needs = ["CoreFoundation.framework"]'
  built "a static library for Windows on x64" windows-x64 \
    GetCurrentProcessId strlen
  built "a static library for Windows on ARM64" windows-arm64 \
    GetCurrentProcessId strlen
  built "a static library for macOS" macos-arm64 \
    /System/Library/Frameworks/CoreFoundation.framework/CoreFoundation \
    _CFAbsoluteTimeGetCurrent
  library static bundled '[native.windows]' 'needs = ["zlib1"]'
  refuses "a DLL to install that a static library needs" windows-x64 \
    $D/tapp "which is no DLL that every Windows has"
  library static bundled '[native.macos]' 'needs = ["libz.dylib"]'
  refuses "a library with no path that a static one needs" macos-arm64 \
    $D/tapp "on macOS that is a full path"
  library static bundled '[native.macos]' 'needs = ["/opt/lib/libz.dylib"]'
  refuses "a library to install that a static one needs, on macOS" \
    macos-arm64 $D/tapp "which somebody must install"
fi
[ $bad = 0 ] && echo "all passed"
rm -r $D
exit $bad
