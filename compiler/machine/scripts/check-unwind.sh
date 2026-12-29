#!/bin/bash
# compiler/machine/scripts/check-unwind.sh [name..]
# Checks, on Windows, what only Windows can say
# of the programs that check-windows.sh --run
# leaves in out/p8/win/. Run in WSL, from the
# root, after it.
# 1. The compiler as a Windows program has its
#    shadow stack on while it runs (a processor
#    and a Windows that have none say OFF).
# 2. Windows walks the stacks of running
#    programs through their unwind tables
#    (check-unwind.c says how). A walk that ends
#    in the wrong place fails, and so does a
#    program that no walk met.
# With names, only those programs are walked.
# Needs x86_64-w64-mingw32-gcc, or CU=path, the
# tool already built. It stops only the
# programs it started.
O=out/p8/win
SRC=compiler/machine/tools/main.sndl
failed=0
if [ -z "$CU" ]; then
  CU=out/p8/check-unwind.exe
  if [ ! "$CU" -nt compiler/machine/scripts/check-unwind.c ]; then
    x86_64-w64-mingw32-gcc -O2 -o "$CU" \
      compiler/machine/scripts/check-unwind.c -ldbghelp || exit 2
  fi
fi
W=$(wslpath -w "$PWD/$O")

walk() {
  local name=$1 n=$2 out rc
  shift 2
  if [ ! -f "$O/$name.exe" ]; then
    echo "$name: not built"
    failed=$((failed + 1))
    return
  fi
  out=$(timeout 300 "$CU" -n "$n" "$W\\$name.exe" "$@" < /dev/null |
    tr -d '\r'; exit "${PIPESTATUS[0]}")
  rc=$?
  echo "$name: $out"
  if [ $rc != 0 ]; then
    echo "  FAILED, exit $rc"
    failed=$((failed + 1))
  fi
}

if [ $# -gt 0 ]; then
  for p in "$@"; do walk "$p" 100; done
else
  if [ -f $O/machine.exe ]; then
    # started from WSL: PowerShell's
    # Start-Process of a file on \\wsl.localhost
    # opens a dialog of Windows and waits for a
    # click. PowerShell finds it by its path.
    "$O/machine.exe" build --target windows-x64 -o $O/again.exe $SRC \
      > /dev/null 2>&1 < /dev/null &
    job=$!
    sleep 10
    tail="${PWD##*/}\\${O//\//\\}\\machine.exe"
    on=$(powershell.exe -NoProfile -Command "
      Get-Process machine |
        Where-Object { \$_.Path -and \$_.Path.EndsWith('\\$tail') } |
        Sort-Object StartTime | Select-Object -Last 1 |
        ForEach-Object {
          (Get-ProcessMitigation -Id \$_.Id).UserShadowStack.UserShadowStack
          Stop-Process -Id \$_.Id
        }" < /dev/null | tr -d '\r')
    kill $job 2> /dev/null
    wait $job 2> /dev/null
    echo "shadow stack of machine.exe: ${on:-no answer}"
    if [ -z "$on" ]; then failed=$((failed + 1)); fi
    walk machine 2000 build --target windows-x64 -o $O/again.exe $SRC
  fi
  # generators, busy for long enough
  walk generators_long 2000 200000
  for f in compiler/machine/tests/native.d/*.sndl; do
    grep -q '^// build: fails$' "$f" && continue
    grep -qE '^// (linux|unix): only$' "$f" && continue
    p=$(basename "$f" .sndl)
    [ $p = generators_long ] || walk "$p" 100
  done
fi
echo "unwind: $failed failed"
[ $failed = 0 ]
