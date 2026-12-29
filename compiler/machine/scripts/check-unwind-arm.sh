#!/bin/bash
# compiler/machine/scripts/check-unwind-arm.sh <out.exe>
# Builds check-unwind.c for Windows on ARM64 on a
# machine with no compiler for that system: clang
# and lld-link, the headers of MinGW (the package
# mingw-w64-common), and no C library. What the
# tool calls is listed here by its DLL, and
# llvm-dlltool makes the libraries of that. Run
# from the root.
set -e
OUT=${1:?usage: check-unwind-arm.sh <out.exe>}
H=${MINGW_HEADERS:-/usr/share/mingw-w64/include}
T=$(mktemp -d)
lib() {
  local dll=$1
  shift
  { echo "LIBRARY $dll"; echo EXPORTS; printf '%s\n' "$@"; } > "$T/$dll.def"
  llvm-dlltool -m arm64 -d "$T/$dll.def" -l "$T/$dll.lib"
}
lib kernel32.dll CloseHandle CreateFileA CreateProcessA ExitProcess \
  FlushInstructionCache GetExitCodeProcess GetLastError GetModuleHandleA \
  GetProcAddress GetThreadContext ReadProcessMemory ResumeThread \
  SetLastError Sleep SuspendThread TerminateProcess WaitForSingleObject \
  WriteProcessMemory
lib dbghelp.dll StackWalk64 SymCleanup SymFunctionTableAccess64 \
  SymGetModuleBase64 SymGetModuleInfo64 SymInitialize SymRefreshModuleList
lib msvcrt.dll __getmainargs _stricmp atoi memcpy memset printf strcat \
  strcmp strlen
clang --target=aarch64-w64-mingw32 -O2 -DNO_C_LIBRARY -isystem "$H" \
  -fno-builtin -fno-stack-protector -mno-stack-arg-probe \
  -c compiler/machine/scripts/check-unwind.c -o "$T/cu.obj"
lld-link /entry:mainCRTStartup /subsystem:console /nodefaultlib \
  "/out:$OUT" "$T/cu.obj" "$T/kernel32.dll.lib" "$T/dbghelp.dll.lib" \
  "$T/msvcrt.dll.lib"
rm -rf "$T"
ls -l "$OUT"
