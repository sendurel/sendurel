#!/bin/bash
# compiler/machine/scripts/check-windows.sh
#     [--split] [--run] [--suite [group..]] [--self] [--all]
#     [--suite-build [group..]] [case..]
# The proper compiler's programs for Windows.
#
# With no option (the cloud, no Windows): each
# case of compiler/machine/tests/native.d/ and
# of its windows.d/ (not `// linux: only`, nor `// unix: only`)
# and the machine tool itself are built for Windows into
# out/p8/win/. Each program must pass
# compiler/link/scripts/verify-pe.py against its
# ELF object and the routines object of
# sndl.link, and verify-unwind.py on x64 or
# verify-unwind-arm.py on ARM64, and import from ucrtbase.dll
# and kernel32.dll only. A case with `// build: fails`
# must not build.
#
# With `--split`, the cases are built with one
# object for each module (SNDL_SPLIT=1), as the
# `sndl` tool builds them, here and with
# `--run`; the runners stay whole.
#
# Names of cases, as `hostfs` or `forms.pkg`, take only
# these; with a suite the names are its groups.
#
# SHARD=k/n takes only the k-th of n parts of
# the cases (k from 1), so n runs at once share
# them; the machine tool is in the first part.
#
# With `--suite-build [group..]` (the cloud):
# the runner of each target of check-run.sh is
# built for Windows, and not run.
#
# The other modes run the programs, so they need
# Windows: run them in WSL, where `.exe` files
# start.
# - `--run`: each case is built and run as
#   check-native.sh runs it on Linux; stdout,
#   stderr, the exit code and the objects live at
#   the end are compared, with the differences on
#   purpose that its windows.txt lists.
# - `--suite [group..]`: check-run.sh with the
#   machine's runner built for Windows, then each
#   block's outcome compared with the one on
#   Linux (out/p8/mcache-linux/, made first when
#   missing).
# - `--self`: the machine tool that the Linux
#   tool builds for Windows (A) builds itself for
#   Windows on Windows (B); A and B must be the
#   same bytes.
# - `--all`: --run, --suite and --self.
#
# TARGET=windows-arm64 builds for Windows on
# ARM64. RUNNER is a command that starts the
# programs where they do not start alone, such as
# one that runs Wine; it gives 8 bits of an exit
# code.
#
# A case that sets a variable to the empty text
# (`// env: NAME=`) needs MinGW's C compiler with
# `--run`: start-env.c starts it, since WSL drops
# such a variable.
#
# A case with `// beside: NAME` runs with a batch
# file of that name in its own folder.
#
# With `--run` and `--suite` the programs start in
# a new folder of a Windows drive, since cmd.exe refuses the
# \\wsl.localhost path of the repository. It is
# made in the folder WORK, by default the temp
# folder of Windows when the script runs in WSL.
#
# MACHINE=path names the Linux tool (default
# out/p6/machine), LINKTOOL the tool of
# sndl.link (default out/link/main, built when
# missing by the sndl tool, SNDL, out/p9/sndl).
# Run from the root.
M=${MACHINE:-out/p6/machine}
L=${LINKTOOL:-out/link/main}
SNDL=${SNDL:-out/p9/sndl}
X=compiler/machine/tests/native.d
W=$X/windows.txt
T=${TARGET:-windows-x64}
O=out/p8/win
[ $T = windows-x64 ] || O=out/p8/$T
RUNNER=${RUNNER:-}
cc=x86_64-w64-mingw32-gcc
[ $T = windows-arm64 ] && cc=aarch64-w64-mingw32-gcc
here=$(dirname "$0")
mkdir -p $O
split=0; run=0; suite=0; self=0; sbuild=0
groups=()
for a in "$@"; do
  case $a in
    --split) split=1; export SNDL_SPLIT=1 ;;
    --run) run=1 ;;
    --suite) suite=1 ;;
    --self) self=1 ;;
    --all) run=1; suite=1; self=1 ;;
    --suite-build) sbuild=1 ;;
    *) groups+=("$a") ;;
  esac
done
tmp=$(mktemp -d)
total=0; passed=0; failed=0
ok() { passed=$((passed + 1)); }
no() { echo "$1"; failed=$((failed + 1)); }

# whether the case is among the names given, if any
named() {
  [ $((suite + sbuild)) != 0 ] && return 0
  [ ${#groups[@]} = 0 ] && return 0
  local g
  for g in "${groups[@]}"; do [ "$g" = "$1" ] && return 0; done
  return 1
}

# the folder the programs start in
rootdir=$PWD
work=$PWD
made=""
root=${WORK:-}
if [ $((run + suite)) != 0 ] && [ -z "$root" ] &&
    command -v wslpath > /dev/null; then
  root=$(cd /mnt/c && cmd.exe /c 'echo %TEMP%' 2> /dev/null | tr -d '\r')
  root=$(wslpath -u "$root")
fi
if [ $((run + suite)) != 0 ] && [ -n "$root" ]; then
  made=$(mktemp -d "$root/sndl-check.XXXXXX") ||
    { echo "no folder in $root"; exit 1; }
  work=$made
  # some cases write into out/
  mkdir "$work/out"
fi

# the path of a file as Windows writes it; Wine
# has the whole disk as Z:
winpath() {
  if command -v wslpath > /dev/null; then wslpath -w "$1"
  else echo "Z:${1//\//\\}"; fi
}

# the variables that WSL passes on to Windows
export WSLENV="SNDL_POISON:SNDL_LIVE:SNDL_STACK_MB:SNDL_LIVE_BLOCKS:SNDL_RUN_OUT${WSLENV:+:$WSLENV}"

# a line of windows.txt: its value, or ""
override() {
  [ -f "$W" ] || return
  sed -n "s#^$1 $2 \(.*\)\$#\1#p" "$W" | head -1
}

# the DLLs a program imports, one a line
dlls() {
  python3 compiler/link/scripts/verify-pe.py --dlls "$1" | sort -u
}

# a program checked against its object: the
# relocations by verify-pe.py, the DLLs it names
checkpe() {
  local exe=$1 name=$2
  "$L" start $T "$tmp/start.obj"
  local how=() objs=("$exe.o")
  if [ -f "$exe.m0.o" ]; then
    how=(--entry sndl_winmain)
    objs+=("$exe".m*.o)
  fi
  if ! python3 compiler/link/scripts/verify-pe.py "${how[@]}" "$exe" \
      "$tmp/start.obj" "${objs[@]}" > "$tmp/v.log" 2>&1; then
    no "$name: verify-pe.py fails"
    head -3 "$tmp/v.log" | sed 's/^/    /'
    return
  fi
  if [ $T = windows-x64 ] &&
      ! python3 compiler/machine/scripts/verify-unwind.py "${objs[@]:1}" \
      "${objs[0]}" > "$tmp/v.log" 2>&1; then
    no "$name: verify-unwind.py fails"
    head -3 "$tmp/v.log" | sed 's/^/    /'
    return
  fi
  if [ $T = windows-arm64 ] &&
      ! python3 compiler/machine/scripts/verify-unwind-arm.py \
      "${objs[@]:1}" "${objs[0]}" > "$tmp/v.log" 2>&1; then
    no "$name: verify-unwind-arm.py fails"
    head -3 "$tmp/v.log" | cut -c1-300 | sed 's/^/    /'
    return
  fi
  # `Host` of std/os asks advapi32.dll for the user
  local bad more=kernel32.dll
  [ "$name" = hostjob ] && more=advapi32.dll
  bad=$(dlls "$exe" | grep -v -x -i \
    -e ucrtbase.dll -e kernel32.dll -e $more)
  if [ -z "$(dlls "$exe")" ]; then
    no "$name: no DLL is found in its imports"
    return
  fi
  if [ -n "$bad" ]; then
    no "$name: imports $bad"
    return
  fi
  ok
}

# the shards run at once: see build-into.sh
if [ ! -x "$L" ]; then
  echo "building $L"
  sh compiler/link/scripts/build-into.sh "$SNDL" "$L" \
    compiler/link/tools/main.sndl || exit 1
fi

# ---- the cases, built (and with --run, run)

shard=${SHARD:-1/1}
turn=0
# whether the next case is in this part
mine() {
  turn=$((turn + 1))
  [ $((turn % ${shard#*/})) = $((${shard%/*} % ${shard#*/})) ]
}

runcase() {
  local f=$1 base name code args fails envs runner wcode outf errf
  base="${f%.sndl}"
  name=$(basename "$base")
  code=$(sed -n 's#^// exit: \([0-9]*\)$#\1#p' "$f" | head -1)
  args=$(sed -n 's#^// args: \(.*\)$#\1#p' "$f" | head -1)
  fails=$(grep -c '^// build: fails$' "$f")
  envs=$(sed -n 's#^// env: \(.*\)$#\1#p' "$f" | head -1)
  runner=$(grep -c '^// runner$' "$f")
  [ -z "$code" ] && code=0
  local exe=$O/$name.exe
  rm -f "$exe".m*.o
  total=$((total + 1))
  if [ "$fails" -gt 0 ]; then
    if $M build --target $T -o "$exe" "$f" > /dev/null 2>&1
    then no "$name: builds, and must not"
    else ok; fi
    return
  fi
  if [ "$runner" -gt 0 ]; then
    if ! SNDL_RUN_OUT=$exe $M test --target $T --no-run "$f" \
        > "$tmp/bout" 2> "$tmp/berr"; then
      no "$name: the runner does not build"
      head -5 "$tmp/bout" "$tmp/berr" | sed 's/^/    /'
      return
    fi
  # shellcheck disable=SC2086
  elif ! env $envs $M build --target $T -o "$exe" "$f" > "$tmp/bout" 2> "$tmp/berr"
  then
    no "$name: does not build"
    head -5 "$tmp/berr" | sed 's/^/    /'
    return
  fi
  if [ $run = 0 ]; then
    checkpe "$exe" "$name"
    return
  fi
  wcode=$(override "$name" exit)
  [ -n "$wcode" ] && code=$wcode
  outf="$base.out"
  local wout werr
  wout=$(override "$name" stdout)
  [ -n "$wout" ] && outf="$X/$wout"
  errf="$base.err"
  werr=$(override "$name" stderr)
  [ "$werr" = none ] && errf=""
  [ -n "$werr" ] && [ "$werr" != none ] && errf="$X/$werr"
  # WSL drops a variable that is empty, so
  # start-env.exe sets those
  local empty=""
  for e in $envs; do
    export WSLENV="${e%%=*}:$WSLENV"
    [ -z "${e#*=}" ] && empty="$empty ${e%%=*}"
  done
  local start="$rootdir/$exe"
  if [ -n "$empty" ]; then
    # under a name of its own, then moved, as
    # another shard may build it too
    [ -f $O/start-env.exe ] || {
      $cc -O2 -municode -o $O/start-env.$$.exe "$here/start-env.c" &&
        mv -f $O/start-env.$$.exe $O/start-env.exe
    } || { no "$name: start-env.c does not build"; return; }
    start="$rootdir/$O/start-env.exe$empty -- $(winpath "$rootdir/$exe")"
  fi
  # shellcheck disable=SC2086
  local input=/dev/null beside
  beside=$(sed -n 's#^// beside: \(.*\)$#\1#p' "$f" | head -1)
  [ -z "$beside" ] ||
    printf '@echo planted\r\n' > "$O/$beside"
  [ -f "${f%.sndl}.in" ] && input="${f%.sndl}.in"
  (cd "$work" && env SNDL_LIVE=1 $envs timeout 60 $RUNNER $start $args) \
    > "$tmp/raw" 2> "$tmp/eraw" < "$input"
  local got=$?
  if [ "$code" -gt 255 ] && [ -n "$RUNNER" ]; then
    code=$((code % 256))
  elif [ "$code" -gt 255 ]; then
    # WSL gives back 8 bits of an exit code
    got=$(cd "$work" && powershell.exe -NoProfile -Command \
      "& '$(wslpath -w "$rootdir/$exe")' $args *> \$null; Write-Output \$LASTEXITCODE" |
      tr -d '\r')
  fi
  tr -d '\r' < "$tmp/raw" > "$tmp/out"
  tr -d '\r' < "$tmp/eraw" | grep -v '^live objects: ' > "$tmp/err"
  local good=1 live seen
  # what is live at the end, as in check-native.sh
  live=$(sed -n 's#^// live: \([0-9]*\)$#\1#p' "$f" | head -1)
  seen=$(tr -d '\r' < "$tmp/eraw" |
    sed -n 's#^live objects: \([0-9]*\)$#\1#p' | head -1)
  if { [ "$got" = 0 ] || [ "$runner" -gt 0 ]; } \
      && [ "$seen" != "${live:-0}" ]; then
    echo "$name: ${seen:-no} live objects at the end, not ${live:-0}"
    good=0
  fi
  if [ "$got" != "$code" ]; then
    echo "$name: exit $got, not $code"; good=0
  fi
  if [ -f "$outf" ]; then
    if ! cmp -s "$tmp/out" "$outf"; then
      echo "$name: stdout differs"
      diff "$outf" "$tmp/out" | head -6 | sed 's/^/    /'
      good=0
    fi
  elif [ -s "$tmp/out" ]; then
    echo "$name: stdout not empty"; good=0
  fi
  if [ -n "$errf" ] && [ -f "$errf" ]; then
    # how many calls fit the stack before it is
    # full depends on the system and on where
    # the stack starts
    local calls='s/^  and [0-9]* more calls$/  and N more calls/'
    sed "$calls" "$errf" > "$tmp/want"
    sed -i "$calls" "$tmp/err"
    if ! cmp -s "$tmp/err" "$tmp/want"; then
      echo "$name: stderr differs"
      diff "$tmp/want" "$tmp/err" | head -6 | sed 's/^/    /'
      good=0
    fi
  elif grep -q '^// err: any$' "$f"; then
    # not the same in every run (check-native.sh)
    :
  elif [ -s "$tmp/err" ]; then
    echo "$name: stderr not empty"
    head -3 "$tmp/err" | sed 's/^/    /'
    good=0
  fi
  if [ $good = 1 ]; then ok; else failed=$((failed + 1)); fi
}

if { [ $suite = 0 ] && [ $self = 0 ] && [ $sbuild = 0 ]; } || [ $run = 1 ]
then
  for f in $X/*.sndl $X/windows.d/*.sndl; do
    grep -qE '^// (linux|unix): only$' "$f" && continue
    named "$(basename "$f" .sndl)" || continue
    mine || continue
    runcase "$f"
  done
  for d in $X/*.pkg; do
    named "$(basename "$d")" || continue
    mine || continue
    name=$(basename "$d" .pkg)
    total=$((total + 1))
    exe=$O/$name.exe
    rm -f "$exe".m*.o
    if [ -f "$d/expected.err" ]; then
      want=$(head -1 "$d/expected.err" | cut -d' ' -f1)
      if ! $M build --target $T -o "$exe" "$d" > /dev/null 2> "$tmp/berr" \
          && grep -qF "$want" "$tmp/berr"
      then ok
      else no "$name: builds, or its message is not at $want"; fi
      continue
    fi
    if ! $M build --target $T -o "$exe" "$d" > /dev/null 2> "$tmp/berr"; then
      no "$name: does not build"
      head -3 "$tmp/berr" | sed 's/^/    /'
      continue
    fi
    if [ $run = 0 ]; then checkpe "$exe" "$name"; continue; fi
    (cd "$work" && timeout 60 $RUNNER "$rootdir/$exe") < /dev/null 2> "$tmp/eraw" | tr -d '\r' > "$tmp/out"
    tr -d '\r' < "$tmp/eraw" | grep -v '^live objects: ' > "$tmp/err"
    if cmp -s "$tmp/out" "$d/expected.out" && [ ! -s "$tmp/err" ]
    then ok
    else no "$name: its output differs"; fi
  done
  # the machine tool for Windows
  if [ "${shard%/*}" != 1 ] || [ ${#groups[@]} != 0 -a $((suite + sbuild)) = 0 ]; then :
  elif total=$((total + 1)); rm -f $O/machine.exe.m*.o; $M build --target $T -o $O/machine.exe \
      compiler/machine/tools/main.sndl > "$tmp/bout" 2> "$tmp/berr"; then
    if [ $run = 0 ]; then checkpe $O/machine.exe machine
    else ok; fi
  else
    no "machine: does not build for Windows"
    head -5 "$tmp/berr" | sed 's/^/    /'
  fi
  echo "windows cases: $total programs, $passed as expected, $failed not"
fi

# ---- the suite's runners, built for Windows

if [ $sbuild = 1 ]; then
  n=0; built=0; both=0
  for t in $(python3 compiler/machine/scripts/check_run.py --targets \
      "${groups[@]}"); do
    n=$((n + 1))
    if SNDL_RUN_OUT=out/p8/suite-test.exe timeout 600 \
        $M test --target $T --no-run "$t" > "$tmp/out" 2>&1
    then built=$((built + 1))
    elif ! SNDL_RUN_OUT=out/p8/suite-test timeout 600 \
        $M test --no-run "$t" > /dev/null 2>&1; then
      # not built for Linux either
      both=$((both + 1))
    else
      echo "$t: built for Linux, not for Windows"
      grep -v '^built: ' "$tmp/out" | head -3 | sed 's/^/    /'
    fi
  done
  echo "suite for Windows: $n targets, $built runners built," \
    "$both not built for Linux either"
  [ $((built + both)) = $n ] || failed=$((failed + 1))
fi

# ---- the suite on Windows, against Linux

if [ $suite = 1 ]; then
  lin=out/p8/mcache-linux
  win=out/p8/mcache-windows
  # the totals of a run; all it says after them when
  # it fails: files that leave more objects live
  # than live-objects.txt says
  suite_run() {
    local code=0
    python3 compiler/machine/scripts/check_run.py "${groups[@]}" \
      > "$tmp/suite" 2>&1 || code=$?
    grep '^all [0-9]* blocks' "$tmp/suite"
    [ $code = 0 ] && return
    echo "check_run.py failed on $1 (exit $code):"
    if grep -q '^all [0-9]* blocks' "$tmp/suite"; then
      sed '1,/^all [0-9]* blocks/d' "$tmp/suite"
    else tail -20 "$tmp/suite"; fi | sed 's/^/  /'
    failed=$((failed + 1))
  }
  echo "== the suite on Linux (cached in $lin)"
  MCACHE=$lin suite_run Linux
  echo "== the suite on Windows (cached in $win)"
  # some tests start cmd.exe, which refuses the
  # \\wsl.localhost path of the repository, and some
  # read its files: they run in a copy of the tree
  # on the Windows drive, when there is one
  if [ -n "$made" ]; then
    git ls-files -z | tar -c --null -T - | tar -x -C "$made" || exit 1
    mkdir -p "$made/out/p8" "$rootdir/$win"
  fi
  MACHINE=$(realpath "${MACHINE:-out/p6/machine}")
  EVAL=$(realpath -m "${EVAL:-out/p3/eval}")
  EVCACHE=$(realpath -m "${EVCACHE:-out/p6/evcache}")
  export MACHINE EVAL EVCACHE
  cd "$work" || exit 1
  MCACHE=$rootdir/$win TARGET=$T SNDL_RUN_OUT=out/p8/check-run-test.exe \
    suite_run Windows
  cd "$rootdir" || exit 1
  python3 - "$lin" "$win" "$MACHINE" <<'EOF'
# each block's outcome on Windows against Linux
import hashlib, os, re, sys
# only the outcomes of this tool, by the name of
# the file (check_run.py)
with open(sys.argv[3], "rb") as f:
    END = ".%s.txt" % hashlib.sha256(f.read()).hexdigest()[:12]
LINE = re.compile(r"^(pass|fail|not built|skip|xfail)\s+(.*)$")
def parse(d):
    out = {}
    for f in sorted(os.listdir(d)):
        if not f.endswith(END):
            continue
        cur = None
        for l in open(os.path.join(d, f), errors="replace"):
            l = l.rstrip("\n").rstrip("\r")
            if l.startswith("== "):
                cur = l[3:].strip(); continue
            m = LINE.match(l)
            if m and cur:
                name = m.group(2).split(": ", 1)[0].strip()
                out[(cur, name)] = m.group(1)
    return out
a, b = parse(sys.argv[1]), parse(sys.argv[2])
same = sum(1 for k in a if b.get(k) == a[k])
print("suite: %d blocks on Linux, %d with the same outcome on Windows"
      % (len(a), same))
for k in sorted(a):
    if b.get(k) != a[k]:
        print("  %s: %s: linux %s, windows %s" % (k[0], k[1], a[k],
              b.get(k, "missing")))
sys.exit(0 if same == len(a) else 1)
EOF
  [ $? = 0 ] || failed=$((failed + 1))
fi

# ---- the self-build on Windows

if [ $self = 1 ]; then
  echo "== A: the Linux tool builds the tool for Windows"
  $M build --target $T -o $O/machine.exe compiler/machine/tools/main.sndl ||
    exit 1
  echo "== B: A builds the tool for Windows, on Windows"
  $RUNNER $O/machine.exe build --target $T -o $O/machine-b.exe \
    compiler/machine/tools/main.sndl || exit 1
  if cmp -s $O/machine.exe $O/machine-b.exe; then
    echo "self-build: A and B are the same ($(wc -c < $O/machine.exe) bytes)"
  else
    echo "self-build: A and B differ"
    cmp $O/machine.exe $O/machine-b.exe | head -1
    failed=$((failed + 1))
  fi
fi

rm -rf "$tmp"
[ -z "$made" ] || rm -rf "$made"
[ $failed = 0 ]
