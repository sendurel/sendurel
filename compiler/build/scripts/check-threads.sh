#!/bin/bash
# compiler/build/scripts/check-threads.sh
# A build on several threads (`build.threads`):
# 1. the program and every file of the cache are
#    the same for each number of threads, with a
#    cache and with none;
# 2. an object that cannot be written stops the
#    build with the same message;
# 3. a build that is interrupted leaves no half
#    file, and the next one with its cache gives
#    the same program.
# SNDL=path names the tool (default
# out/ci/sndl). Run from the root.
S=$(realpath "${SNDL:-out/ci/sndl}")
export SNDL_HOME=${SNDL_HOME:-$(pwd)} SNDL_CONFIG=
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
bad=0
fail() { echo "FAIL $1"; bad=1; }
ok() { echo "ok   $1"; }

cat > "$tmp/prog.sndl" <<'X'
import std/json
import std/crypto

fn main() = print("hello")
X
# build <threads> <cache> <output> [options]
build() {
  local n=$1 c=$2 out=$3
  shift 3
  SNDL_BUILD_THREADS=$n SNDL_CACHE_DIR=$c "$S" build "$@" -o "$out" \
    "$tmp/prog.sndl"
}
sums() { (cd "$1/obj" && find . -type f | sort | xargs sha256sum); }

# 1
build 1 "$tmp/c1" "$tmp/one/prog" > "$tmp/log" 2>&1 \
  || { cat "$tmp/log"; echo "FAIL the build on one thread"; exit 1; }
sums "$tmp/c1" > "$tmp/sums1"
echo "$(grep -c '\.o$' "$tmp/sums1") objects"
for n in 2 3 9; do
  # the forms are kept, the objects made again
  cp -r "$tmp/c1" "$tmp/c$n"
  rm -rf "$tmp/c$n/obj"
  # the index of the last build would link at once
  rm -rf "$tmp/c$n/unit"
  build $n "$tmp/c$n" "$tmp/n$n/prog" > "$tmp/log" 2>&1 || cat "$tmp/log"
  cmp -s "$tmp/one/prog" "$tmp/n$n/prog" \
    && ok "$n threads: the same program" || fail "$n threads: the program"
  sums "$tmp/c$n" | cmp -s - "$tmp/sums1" \
    && ok "$n threads: the same cache" || fail "$n threads: the cache"
done
build 4 "$tmp/c1" "$tmp/none/prog" --no-cache > "$tmp/log" 2>&1 \
  || cat "$tmp/log"
cmp -s "$tmp/one/prog" "$tmp/none/prog" \
  && ok "no cache: the same program" || fail "no cache: the program"
[ -z "$(find "$tmp/none" -name '*.o' -o -name '*.meta')" ] \
  && ok "no cache: no object is left" || fail "no cache: objects are left"

# 2: a file stands where two folders of the cache
# would be
broken() {
  cp -r "$tmp/c1" "$tmp/b$1"
  rm -rf "$tmp/b$1/obj" "$tmp/b$1/unit"
  mkdir "$tmp/b$1/obj"
  for d in $(ls "$tmp/c1/obj" | sed -n '5p;40p'); do
    : > "$tmp/b$1/obj/$d"
  done
  build "$1" "$tmp/b$1" "$tmp/broken$1/prog" 2>&1 | sed "s|$tmp/b$1|CACHE|"
  echo "exit ${PIPESTATUS[0]}"
}
x=$(broken 1)
y=$(broken 4)
case "$x" in
  *"cannot be written"*"exit 1") ok "a write that fails: $(echo "$x" | tail -1)" ;;
  *) fail "a write that fails: $x" ;;
esac
[ "$x" = "$y" ] && ok "a write that fails: the same message" \
  || fail "a write that fails: $x / $y"

# 3
python3 - "$S" "$tmp" <<'X' && ok "interrupted: no half file" \
  || fail "interrupted"
import glob, os, shutil, signal, subprocess, sys, time
tool, tmp = sys.argv[1:]
cache = tmp + "/c9"
env = dict(os.environ, SNDL_CACHE_DIR=cache, SNDL_BUILD_THREADS="4")
def files(end):
    return {f[:-len(end)] for f in glob.glob(cache + "/obj/*/*" + end)}
done = 0
for wait in (0, 0.1, 0.3):
    shutil.rmtree(cache + "/obj")
    shutil.rmtree(cache + "/unit", ignore_errors=True)
    # a shell starts a command beside it with
    # the signal ignored
    p = subprocess.Popen([tool, "build", "-o", tmp + "/cut/prog",
        tmp + "/prog.sndl"], env=env, stdout=subprocess.DEVNULL,
        preexec_fn=lambda: signal.signal(signal.SIGINT, signal.SIG_DFL))
    while p.poll() is None and not files(".o"):
        time.sleep(0.005)
    time.sleep(wait)
    p.send_signal(signal.SIGINT)
    code = p.wait(20)
    print("  exit", code, "with", len(files(".o")), "objects")
    if code == 130:
        done += 1
    if files(".tmp") or files(".meta") - files(".o"):
        sys.exit("a half file is left")
sys.exit(done == 0)
X
build 4 "$tmp/c9" "$tmp/after/prog" > "$tmp/log" 2>&1 || cat "$tmp/log"
cmp -s "$tmp/one/prog" "$tmp/after/prog" \
  && ok "interrupted: the next build is right" \
  || fail "interrupted: the next build"

[ $bad = 0 ] && echo "check-threads: all passed"
exit $bad
